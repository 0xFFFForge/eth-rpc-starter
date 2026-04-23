"""
ETH 主网实时监听 Starter
用法:
    python listener.py --mode blocks          # 新区块
    python listener.py --mode pending         # mempool pending tx
    python listener.py --mode usdt-transfer   # USDT 转账事件
"""
import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import websockets
from dotenv import load_dotenv

# 加载 .env (容器里是 ~/.env，本地是当前目录)
for env_path in [Path.home() / ".env", Path(".env")]:
    if env_path.exists():
        load_dotenv(env_path)
        break

WSS_URL = os.getenv("ETH_RPC_WSS")
if not WSS_URL:
    sys.exit("❌ 没找到 ETH_RPC_WSS, 检查 ~/.env 或 ./.env")

# USDT 合约 + Transfer event topic0 (keccak256("Transfer(address,address,uint256)"))
USDT_ADDR = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def ts():
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


def hex_to_int(h):
    return int(h, 16) if h and h.startswith("0x") else 0


async def subscribe(ws, params):
    """发送 eth_subscribe, 返回 subscription id"""
    await ws.send(json.dumps({
        "jsonrpc": "2.0", "id": 1,
        "method": "eth_subscribe", "params": params
    }))
    resp = json.loads(await ws.recv())
    if "error" in resp:
        raise RuntimeError(f"订阅失败: {resp['error']}")
    return resp["result"]


async def mode_blocks():
    """监听 newHeads"""
    print(f"[{ts()}] 连接 Alchemy WSS...")
    async with websockets.connect(WSS_URL) as ws:
        sub_id = await subscribe(ws, ["newHeads"])
        print(f"[{ts()}] ✅ 订阅成功 (sub={sub_id[:10]}...)  等待新区块...\n")

        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("method") != "eth_subscription":
                continue
            block = msg["params"]["result"]
            num = hex_to_int(block["number"])
            gas_used = hex_to_int(block.get("gasUsed", "0x0"))
            print(f"[{ts()}] 📦 Block #{num}  "
                  f"hash={block['hash'][:10]}...  gas_used={gas_used:,}  "
                  f"base_fee={hex_to_int(block.get('baseFeePerGas', '0x0'))/1e9:.2f} gwei")


async def mode_pending():
    """监听 newPendingTransactions"""
    print(f"[{ts()}] 连接 Alchemy WSS (pending tx 监听)...")
    async with websockets.connect(WSS_URL) as ws:
        sub_id = await subscribe(ws, ["newPendingTransactions"])
        print(f"[{ts()}] ✅ 订阅成功 (sub={sub_id[:10]}...)  监听 mempool...\n")

        count = 0
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("method") != "eth_subscription":
                continue
            tx_hash = msg["params"]["result"]
            count += 1
            if count % 50 == 0:  # 默认 50 条打一次，防刷屏
                print(f"[{ts()}] 📨 收到 {count} 条 pending tx  最新={tx_hash[:20]}...")


async def mode_usdt_transfer():
    """监听 USDT Transfer 事件"""
    print(f"[{ts()}] 连接 Alchemy WSS (USDT Transfer 监听)...")
    async with websockets.connect(WSS_URL) as ws:
        sub_id = await subscribe(ws, ["logs", {
            "address": USDT_ADDR,
            "topics": [TRANSFER_TOPIC]
        }])
        print(f"[{ts()}] ✅ 订阅成功 (sub={sub_id[:10]}...)  监听 USDT 转账...\n")

        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("method") != "eth_subscription":
                continue
            log = msg["params"]["result"]
            topics = log["topics"]
            from_addr = "0x" + topics[1][-40:]
            to_addr = "0x" + topics[2][-40:]
            amount = hex_to_int(log["data"]) / 1e6  # USDT 6 位小数
            print(f"[{ts()}] 💸 USDT  {from_addr[:10]}→{to_addr[:10]}  "
                  f"${amount:,.2f}  tx={log['transactionHash'][:10]}...")


MODES = {
    "blocks": mode_blocks,
    "pending": mode_pending,
    "usdt-transfer": mode_usdt_transfer,
}


async def main():
    parser = argparse.ArgumentParser(description="ETH 主网实时监听 starter")
    parser.add_argument("--mode", choices=MODES.keys(), default="blocks",
                        help="监听模式")
    args = parser.parse_args()

    try:
        await MODES[args.mode]()
    except websockets.exceptions.ConnectionClosed as e:
        print(f"\n[{ts()}] ⚠️  连接断开: {e}")
    except KeyboardInterrupt:
        print(f"\n[{ts()}] 👋 用户中断退出")


if __name__ == "__main__":
    asyncio.run(main())
