# DRW-0065/T01 · propose_pending 裁决 r4

结论：批准一次有界续派，先消除已授权的 agy 适配器棘轮漂移，再复用原累计 T01 包完成宿主自审/评审；不是 accept。

## 已核验事实

- wake packet SHA-256 `115be0b1a40686da0d933ba768dabfc22eeb8a59039cdc4b6b07083dbf0e5613`，trigger=`propose_pending`，proposal=`terminal:e11240342244f7faab2b5c00d300434f697350d45aca6fef3379c7adf7f923e4`。
- dispatch `D-a7e75f16375c4ea4b9ec8807e430acdb` / run `bc0b561835cf47899c4c43560659f407` 已正常结束于 seq 2049；17 个注册门禁均达预期退出码，denylist `checked=1204, changes=[], errors=[]`。
- 宿主自审回执 `E_REVIEW_RECORD_STALE: live gate facts differ from the cumulative bundle`，`report=null`；根因是 agy stdin 修复使 `channel_adapter.py` 从 475 增至 478 行，当前 `arch check` 返回 `E_ARCH_RATCHET_GROWTH`，与累计包记录的 `arch_check.exit=0` 不一致。
- T01 三份实现文件与 `tests/test_claims_strict.py` 的 SHA-256 均与 r3 冻结记录一致；`code-bundle.json` 仍为 `dacf8bdd26cd0806767fcf341d25d7549055b98898166072a8424b49e21ee602`，`task.diff` 仍为 `5b1f02a589f405cc57c2613b7cd2e90aba6cf944327b5406ef0837d7e2f2751e`。

## 处置与验证

- 按操作员 2026-12-07T07:47:01-05:00 的适配器直修授权，仅将 `src/codist/channel_adapter.py` 的三处等价换行合并，文件回到 475 行；未改变 agy stdin NDJSON、请求哈希、终态、拒绝、隔离或残余 argv 守卫行为。新 SHA-256 `199af031410b3ae9ab74d8c43b39a60464fd0eb31391efa2e0a4313596ac6d7c`。
- `python -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 0（仅既有预算未校准告警）。
- `tests.test_channel_adapter + tests.test_review_channel + tests.test_doc_review_run` 共 150 项全部通过；`git diff --check` 通过。
- 含 `tests.test_supervisor_budget` 的 165 项复跑有 4 个既有/夹具问题：3 个 B14 `E_REVIEW_RECORD_STALE`，1 个 stderr 被 ResourceWarning 前缀污染；不将其冒充为全绿，也不在本轮扩修。

## 裁决与边界

- `proposal_decision=continue`。
- 保留现有 T01 实现、累计包与原始红/绿收据；下一次官方派工在锁内绑定同一累计包，宿主自审覆盖完整 T01 diff。
- 裁决落账后必须在最新 ledger head 重新暂存累计包；暂存后不再修改任何工作区文件，直至 dispatch 消费。
- 不重做 V3 合法化链，不伪造 diff，不写 Git，不 accept，不合并 PR #3；若累计包通道再次失败，按确切证据停机，不盲目重派。
