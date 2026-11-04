P0=0 / P1=0 / P2=1

未发现未处置 P0/P1。唯一 P2 是已知的固定 fixture 持久性问题。

1. **重开冻结**

   [P0/P1 未发现] [`drawing_checks.py:304`](<仓库根>/src/codist/drawing_checks.py:304) 的 `reopen_state` 按每类事件的最大 `seq` 选最近 close/reopen；`drawing_closed` 使用该状态，因此最近 close 后的 reopen 会恢复写权，再次 close 会重新冻结。列表顺序与 `seq` 冲突时以 `seq` 为准；无 `seq` 才退回列表索引。未发现其它检查器仍采用“出现过 close 即永久冻结”的旧口径。

2. **repair/fix-only**

   [P0/P1 未发现] [`drawing_schema.py:26`](<仓库根>/src/codist/drawing_schema.py:26) 增加的两个 kind 有 REQ-74/AC-93 依据；[`drawing_arch.py:135`](<仓库根>/src/codist/drawing_arch.py:135) 同步要求 `authority_of`。重开后新增任务只接受 `repair`/`fix-only`；已受理任务的删除、改 `task_id`、改 kind 或其它字段会被整体比较拒绝。未见借 kind 改写已受理任务的路径。

3. **已受理不可改**

   [P0/P1 未发现] [`drawing_checks.py:412`](<仓库根>/src/codist/drawing_checks.py:412) 的识别口径与 `plan_model.task_ids` 一致，包含 `payload.task_id` 和 `object.id` 回退；它把 accepted 作为冻结事实，而非重新折叠成当前状态。[`drawing_checks.py:375`](<仓库根>/src/codist/drawing_checks.py:375) 要求收口 JSON 产物、字节 hash、`drawing_hash` 与 `drawing.validated` 同时匹配，缺失或改写即 fail-closed。[`drawing_checks.py:661`](<仓库根>/src/codist/drawing_checks.py:661) 比较完整任务对象，`steps.run`、`done_when.evidence`、`expected`、`traces`、`deliverables` 均覆盖。

4. **写权回收**

   [P0/P1 未发现] [`drawing_checks.py:477`](<仓库根>/src/codist/drawing_checks.py:477) 优先读取 close 快照；缺快照时只接受 hash 可核验的注册正文或历史正文，补不到即拒绝。承接图必须在注册表中。[`drawing_checks.py:580`](<仓库根>/src/codist/drawing_checks.py:580) 按同一模块最后一条 handover 判断生效属主，收回必须同时具备指回本图的 handover 与 reopen 后的 `operator.override`。图内 `capability_ref` 前缀不足以批准，删除旧 handover 也不能绕过。

5. **close/reopen CLI**

   [P0/P1 未发现] [`drawing.py:958`](<仓库根>/src/codist/drawing.py:958) 和 [`drawing.py:1011`](<仓库根>/src/codist/drawing.py:1011) 实际 append `drawing.closed`/`drawing.reopened`，payload 含 reason、scope、capability_ref；reopen 另含 approved_by。预算在 append 前检查，达到 3 次拒绝，重复同一授权参数不追加事件。close 的 actor 固定为 `validator`，reopen 固定为 `supervisor`，与 [`ledger_core.py:94`](<仓库根>/src/codist/ledger_core.py:94) 能力表一致。

   按题设信任边界，CLI 进程身份认证属于 M5 派发/督导治理面；本仓没有认证上下文，因此不计为本轮 P1。

6. **EP-01 / EP-06 / EP-07**

   EP-01 在候选 [`DRW-0004.rev5.candidate.md:133`](<仓库根>/dispatch/M3/A3/DRW-0004.rev5.candidate.md:133) 使用真实 `check --stage list`，进入 `check_file` 业务路径。EP-06/07 的 invoke/e2e 字符串一致，见 [`DRW-0004.rev5.candidate.md:204`](<仓库根>/dispatch/M3/A3/DRW-0004.rev5.candidate.md:204)；均指定 `tests/fixtures/close-cycle`，不写真实账本。静态接线未见 `E_ENTRY_RELABELED`、`E_E2E_MISMATCH`、`E_INTEGRATION_NOT_LAST` 或 `E_WIRING_UNWALKED` 风险。

   [P2] [`DRW-0004.rev5.candidate.md:847`](<仓库根>/dispatch/M3/A3/DRW-0004.rev5.candidate.md:847) 的 C-12/C-13 共用持久 fixture；重复执行会累计 reopen 预算。这是已记录的模板持久性问题，需副本运行或轮末恢复。

7. **候选图**

   候选 hash 前 8 位为 `73fd1522`。scope、REQ-74/AC-93 traces、原交付物和步骤均保留；仅新增 close/reopen 入口、接线及对应 T03/T05 证据。`confirmation` 删除只影响候选自检，首次正式注册仍需督导补签。干跑记录声明 `check --stage list` 通过；本环境没有可用 Python 解释器，无法独立重跑该只读命令。

8. **测试**

   新测试包含事件类型、payload、拒绝码、预算次数和事件数量断言，未见通过放宽旧期望来造假绿。`tests/fixtures/close-cycle/ledger/current.jsonl` 当前只有初始 validated 事件，测试代码本身使用临时 root。现有 [`dispatch/M3/A3/fullsuite.log`](<仓库根>/dispatch/M3/A3/fullsuite.log) 记录 `Ran 1354 tests ... OK`；本环境执行 `py -3` 返回 `No installed Python found`，所以该结果只能作为已有收据，不能算本次现场复跑。

9. **边界**

   当前状态未显示 `drawings/**`、`prd/**`、`reqdiscuss/**` 或真实 `ledger/` 改动；本评审未写文件、账本或 Git。`docs/DRAWING-CODES.md:232` 仅新增 §8.16.1 及三个 `E_REOPEN_*` 码。工作区另有 `dispatch/M3/A2/report.md` 等既存改动，无法归因本轮。