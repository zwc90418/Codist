# B6 codex 复核（第 2 轮）：只核上一轮 P1/P2 是否真修

仓库 `F:\codist`，只读；不要跑会改工作树的命令（不跑 closure check/confirm、不跑 amend/close/reopen、不跑完整套件）。

上一轮（`dispatch/M3/B6/codex.md`）结论 `P0=0 / P1=2 / P2=2`。本轮逐条核：

1. **P1-1 派工→冻结契约**：`src/codist/drawing.py` 的冻结门现在同时消费
   `dispatch.requested/ended` 的 `payload.target`（`object.kind=="dispatch"`）与旧 `payload.task_id`。
   接缝测试在 `tests/test_task_freeze.py`（`record_dispatch` 真调 `dispatch.parse_spec/request/end`）。
   请核：真实 producer 输出进冻结门后，改已派工任务的 `expected`/traces 是否真报 `E_REVISION_DROPS_ACCEPTED`；
   未派工任务放行；旧 `task_id` 口径兼容；有无用测试自证。
2. **P1-2 AC-61**：`dispatch/M3/B6/AC-61.md` 记录三种面（pending/completed 直接 accepted 被拒、
   baseline 缺 must_not 被拒、有 must_not 放行），`dispatch/M1/manual.jsonl` 的 AC-61 已 `status=verified`
   且 evidence 指向该文件。请核实测输出与记录一致，且不是凭历史投影免检。
3. **P2-1/P2-2 文档**：`docs/TODO.md` 已把旧摘要标为历史、补 M3 状态与 B3 四档债务；
   `docs/HANDOFF_TWO_MACHINES.md` 有 M3 收口段；`dispatch/M3/ROADMAP-2026-11-04.md` §8 记了 seq164/165、
   预算 +1 与已知缺口。请核是否仍与账本/事实冲突。

另外只读核对：`ledger verify --full` 0；`docs/closure/M3.json` 与 seq165 payload 一致；
`prd_revision scan` 0；三张 M3 图 audit 0。

输出：第一行 `P0=n / P1=n / P2=n`，逐条 findings；最后写“未发现未处置 P0/P1”或阻断。
