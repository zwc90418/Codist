# DRW-0001 / T01 第二轮干跑记录

- 时间：2026-10-22 20:06–20:15（Asia/Shanghai）
- 执行器：`codex exec --sandbox workspace-write`，模型 `gpt-6.1-sol`，推理档 `xhigh`
- 工作目录：`F:\codist-dryrun2\T01`（仓库隔离副本，无 `.git`）
- 图纸版本：DRW-0001 rev2（`drawing_hash` `4878a7e8…`）
- 结论：六步全部按 `expect_exit` 落地，246 条测试通过；报出 1 处缺口，已在 rev3 补齐
- 原始 CLI 日志 774 KB，未入库；回执见 `worker.md`

## 复核（不信回执，逐条重跑）

| 复核项 | 结果 |
|---|---|
| `unittest discover` | 246 通过（干跑前 225） |
| 文件行数 | `ledger_core.py` 267 / `ledger_store.py` 256 / `ledger.py` 63，均低于上限 400 |
| `ledger_core` 的 import | 只有 `canonical`，没碰文件系统 |
| `from codist.ledger import Ledger…` | 仍可用，`EVENT_TYPES` 30 类 |
| `-m codist.ledger verify --full` | 退出 0，跨段校验 4 条事件 |
