# DRW-0064/T01 rev3 最终证据收尾轮 r2 裁决

## 结论

`D-71ce4f468d734b7bae28bdb3094c7a80` / run `09664d28bf6b4cf6bad8fe8060361a66` 已官方结束于 seq 2073，terminal=`propose_pending`。C-01–C-08 在主工作区全部达预期，但活动派工内的官方 HostReview 返回 `failed / E_REVIEW_RECORD_STALE`，消息为 `live gate facts differ from the cumulative bundle`，未生成正式报告。当前**不得受理**，不得手改报告、收据、信封或账本。

根因已复现并定位为 Windows 只读评审快照与测试夹具复制的交互缺陷，不是 T01 生产代码失败：快照把文件设为 DOS read-only 后，`tests/test_worker_contract.py` 的 `Teaching.setUp` 用 `shutil.copytree` 保留只读属性，再修改副本中的 `docs/plan.milestones.json`，触发 `PermissionError`。隔离复现中 C-07 的 93 项与 C-08 的 107 项均只有这一项 error，其余门禁通过。

本裁决批准：先由独立 worker 仅修上述测试夹具可写性，督导复跑隔离门禁；随后官方 `terminal_resume(continue)`，归档旧桥请求/回执，按最新 ledger head 重新暂存同一 24 路径累计包，再派一次只读证据收尾轮。本裁决不是受理。

## 证据

- 唤醒包 `run/supervisor/wake_packet.json` SHA-256=`1c8163ecc4101c6236515172166c963a460f8ecb8bf5df16b9816d742ddd2cb0`，proposal=`terminal:f734fdddab47803a16eade1d6389b8af1e4d7d2cda65b788de86324525625204`。
- 终态信封 `run/inbox/09664d28bf6b4cf6bad8fe8060361a66.done.json` SHA-256=`f3931aab4b49e25978ff7dbeae96420de86d17a8462ead0f64364d78ed353d90`，`report_path=null`、`receipt_path=denylist.json`。
- canonical 回执 `dispatch/DRW-0064/T01/review-result-1.json` SHA-256=`4e002616949359e359a418fc6e0c148953d6b15bc503bba440b2c5d41dcf7c7d`，dispatch/run/round/request SHA 均匹配，`status=failed`、`report=null`。
- 隔离复现脚本 `run/tools/inspect-t01-live-gates.py` 使用官方 `_materialize_snapshot(readonly=True)` 与 `_run_gate_isolated`；原始摘要保存于 `run/drw0064-t01-final-r1/live-gates-before.jsonl`。`arch_check=0`，C-02–C-06 对应隔离门禁退出 0；C-07/C-08 均在 `test_r17_closure_caps_m10c_teaching_at_locked_stamp` 的夹具准备阶段因副本只读而失败。
- 累计 bundle SHA-256=`585b658587c27d8938b67bb558d20b43819a61042edca2fbb885738fd93b06c6`，diff SHA-256=`157acbf84f190cca1f2bb638b32861c3851e09f4400808eb5916e9025a4617ac`；24 条 T01 生产/测试路径未变。
- worker 结束后追加 canonical `dispatch/DRW-0064/T01/blocked.md`，使工作区指纹从 stage 时的 `669604e4…3698` 变为 `7c40051c…51e`。该文件是本轮之后的新漂移，不是原 HostReview 失败原因；r2 在全部文档与 guidance 落盘后重新暂存，消费前不再改工作区。

## 测试夹具修复

独立 worker 仅修改 `tests/test_worker_contract.py`：在 `Teaching.setUp` 完成全部复制后，对临时夹具根目录及子路径恢复 owner write，避免 Windows DOS read-only 属性被 `copytree` 保留后阻断夹具修改；未改生产代码或任何断言。

- 只读源探针修复前退出 1，精确复现 `PermissionError`；修复后退出 0，源目录模式 `0o555`、副本 `plan.milestones.json` 模式 `0o666` 且可写。
- `tests.test_ledger_time_view` 93 项通过，包含原失败用例 `test_r17_closure_caps_m10c_teaching_at_locked_stamp`。
- `Teaching` 全类仍有一项既有 `test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 失败；将新增 `chmod` 循环在运行时设为 no-op 后，同一断言以相同两个 digest 失败，证明与本修复无关。该项不进入 T01 的 C-07/C-08 门禁，不越权修改。
- 证据目录：`run/workers/readonly-fixture-repair-20261207/`。
- 督导修复后隔离复核：官方只读快照 `arch_check=0`，C-02–C-08 对应 7 道绿门禁全部退出 0；C-07 93 项、C-08 107 项均 `OK`。完整输出保存于 `run/drw0064-t01-final-r1/live-gates-after.jsonl`。主工作区 `arch check arch/ARCH-0001.md` 与 `codist.rules check` 也均退出 0。

## 裁决与边界

1. 测试夹具修复仅允许改 `tests/test_worker_contract.py`，不得改生产代码、T01 累计包 24 路径、正式评审报告、账本、注册表、图纸机器块或 Git；不得删/跳过断言或放宽门禁。
2. 督导复核 diff 后，用同一隔离复现证明 C-07/C-08 转绿，并实跑 T01 C-01–C-08 与架构检查。
3. 官方裁决本终态为 `continue`，只授权一次续派；不创建 `task.accepted`，不手补 `dispatch.*`、`review.*` 或 `task.*`。
4. 归档旧 canonical `review-request-1.json` / `review-result-1.json` 与过期 `report.md` 到旧派工 `review-runs` 历史；保留 canonical `blocked.md` 作为历史证据，避免旧报告被误当本轮交付。
5. r2 guidance 明确：HostReview 回执出现前不得写 canonical dispatch 文件；失败记录只写当前运行目录，避免再次造成 stage 漂移。正式报告通过后才写 canonical `report.md` 并正常退出。
6. 再次出现 P0/P1、live gate 不一致或回执异常时停止并上报，不盲开修复轮；按既有收敛与止损规则处置。
7. 操作员终点不变：T01 正式 accepted 并完成强制 GitHub 同步后停止，不派 T02、不继续 M10B。

## 授权引用

沿用操作员无人值守续推授权；本次测试夹具修复是恢复官方评审可执行性的最小工具修复，不扩大 T01 生产范围，不豁免 accept、评审、合并或四禁区门禁。
