# ETH RPC 实时监听 Starter

基于 Alchemy ETH 主网的实时事件监听模板，开箱即用。

## 快速开始

**如果你在我给你的 VDS 容器里**：`.env` 已经预配好了，直接跳到 step 3。

```bash
# 1. 克隆
git clone https://github.com/0xFFFForge/eth-rpc-starter.git
cd eth-rpc-starter

# 2. 装依赖（如果没有 venv）
pip install -r requirements.txt

# 3. 配 RPC (容器里已有 ~/.env, 可跳过)
cp .env.example .env
# 编辑 .env 填入你的 ETH_RPC_WSS

# 4. 跑起来（3 种模式）
python listener.py --mode blocks        # 监听新区块
python listener.py --mode pending       # 监听 mempool pending tx
python listener.py --mode usdt-transfer # 监听 USDT 转账事件
```

## 模式说明

### blocks — 新区块 (最轻量)
订阅 `newHeads`，每出一个新区块打印区块号 + 哈希 + 交易数。

### pending — Mempool 监听
订阅 `newPendingTransactions`，每收到一条 pending tx 就打印。
**注意**: Alchemy 免费套餐对 `newPendingTransactions` 有限流，高频监听建议升级或用 alchemy 的 `alchemy_pendingTransactions` (带 filter)。

### usdt-transfer — 合约事件监听
监听 USDT (0xdAC1...) 的 `Transfer` 事件，实时打印每笔转账 from / to / amount。

## 改成你自己的监听

`listener.py` 里 `MODE_LOGS_USDT` 这个字典改成你关注的合约和 event signature，就能监听任意合约任意事件。

```python
{
    "address": "0xYourContract",
    "topics": ["0xKeccak256OfEventSignature"]
}
```

## 容器里的环境

- Python 3.12 + 预装 venv: `~/venv/bin/python`
- 预装库: web3 / eth-account / websockets / aiohttp / python-dotenv
- 你的工作目录: `~/bot/`
- 后台常驻用 tmux: `tmux new -s bot` 然后跑脚本，`Ctrl+B D` 脱离

## 故障排查

- WSS 连不上: `curl https://eth-mainnet.g.alchemy.com/v2/<KEY>` 看 HTTP 是否 200
- 脚本跑着就死: 用 `tmux` 常驻，或加 `supervisord` / `systemd user unit`
- 内存超了被 kill: 容器 1GB 硬上限，不要开太多协程
