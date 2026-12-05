# codex 只读评审：A3 DRW-0004 rev5（REQ-74 + close/reopen + `--help`）

你是独立评审者。仓库 `<仓库根>`。**只读**：不修改文件、不写账本、不写 Git、不运行会写账本的命令（`drawing check --stage full` / `close` / `reopen` / `register` 都不要跑；需要时只读代码与已生成产物）。

## 上一轮（round1，已处置，请复核而不是复述）

round1 的 P0/P1/P2 见 `dispatch/M3/A3/codex.round1.md`。本轮已改：

- 已受理任务改为**整任务冻结**（`steps` / `deliverables` / `kind` 等任何字段变化都拒），不再只比 `traces/expected/done_when`；
- 收回已移交模块不再认图内 `capability_ref` 前缀：必须同时有账本 `operator.override`（`scope={drawing_id,module}`，含 reason/capability_ref）与指回本图的新 `handover`；
- 保留原向外 `handover` 的合法修复不再误报抢回；承接图未注册的移交不算生效；
- 旧 close 缺 `handover` 快照时，只从 hash 可核验的当前/历史正文补；补不到 fail-closed；
- close/reopen 事件顺序取**最大 seq**（列表与 seq 不一致也按 seq）；
- `tests/fixtures/close-cycle` 的持久性是已知 P2：T05 的 C-12/C-13 是模板上的一次性 e2e，重复跑满 3 次重开会撞预算；报告里要求督导在副本上跑或在轮末恢复模板。

## 上一轮（round2，已处置，请复核而不是复述）

round2 的 P0/P1/P2 见 `dispatch/M3/A3/codex.round2.md`。本轮已改：

- 混合 `handover` 按“同一模块最后一条生效”判定：`[outbound, self]` 必须拒，只有 `operator.override` + 最后一条指回本图才放行；补了正/反例测试。
- 文档 §8.16.1 与代码口径统一：回收批准是账本 `operator.override` 事件，不是图内 `capability_ref` 前缀。
- 候选 EP-06/EP-07 的 `auth` 从 `"none"` 改为 `"operator"`，明确它们是授权动作。

## 信任边界（请按此判定，不要重复计为代码缺陷）

本仓库**没有认证层**：`Ledger` 的能力表按事件 `actor.role` 字符串判定（REQ-03 的“能力清单只在一处判定”），调用者身份与真实授权由派发层/督导（M5 治理）保证；REQ-74 原文也只要求重开事件“带 reason、批准人、capability_ref、范围”。本轮的缓解是：

- `drawing.closed` 的 actor 仍是 `validator`（能力表规定），`drawing.reopened` 仍是 `supervisor`（能力表规定），不由用户参数决定；
- reopen 的批准人/能力出处写进 payload；回收已移交模块必须是账本 `operator.override`，图内自述不算；
- 候选入口的 `auth` 已从 `"none"` 改为 `"operator"`。

如果仍然认为“CLI 自身必须验证调用者身份/令牌”是 P1，请指出它对应哪条 REQ/AC、需要新增什么认证上下文；否则请按 P2/范围外记录（M5 治理面）。

## 本轮目标

1. 补 REQ-74 三条实现缺口：重开后恢复写权、只许 repair/fix-only 且已受理 traces/断言不可改、不得抢回已移交模块；
2. `codist.drawing` 新增真实写入口 `close` / `reopen`（写 `drawing.closed` / `drawing.reopened`，重开 ≥3 拒）；
3. DRW-0004 EP-01 的 `--help` 弱证据换成真实 `check --stage list` 命令；
4. 产出 rev5 候选图纸（不直接改 `drawings/DRW-0004.md`）与干跑段；
5. 全部离线测试。

## 必看文件

- `dispatch/M3/A3/DRW-0004.rev5.candidate.md`（rev5 候选，hash 前 8 `73fd1522`）
- `dispatch/M3/A3/drawing-diff.md`
- `dispatch/DRW-0004/dry-run.md`（rev5 段）
- `src/codist/drawing_checks.py`（`reopen_state` / `check_reopen` / `_check_reclaim`）
- `src/codist/drawing.py`（`drawing_closed` / `close_drawing` / `reopen_drawing` / CLI）
- `src/codist/drawing_schema.py`（`TASK_KINDS` 加 `repair` / `fix-only`）
- `src/codist/drawing_arch.py`（authority 要求扩到 repair/fix-only）
- `src/codist/drawing_codes.py`（三个 `E_REOPEN_*` 码）
- `docs/DRAWING-CODES.md` §8.16.1
- `tests/test_drawing_reopen.py`、`tests/test_drawing_close_cli.py`、`tests/test_drawing_lifecycle.py`
- `tests/fixtures/close-cycle/`（EP-06/EP-07 的 e2e 临时根）
- `src/codist/ledger_core.py`（`drawing.closed`/`drawing.reopened` 的能力表）

## 重点问题（逐条回答，不要泛泛而谈）

1. **重开冻结**：`drawing_closed` 是否真的把“最近一次 close 之后又重开”算进去？事件顺序用的是列表顺序还是 seq？如果调用方给的事件顺序与 seq 不一致会怎样？有没有别的检查器仍按“出现过 close 就冻结”的旧口径？
2. **repair/fix-only**：重开后是否只允许新增 `repair` / `fix-only`？`TASK_KINDS` 扩了两个值是否属于“放宽检查”而没有对应的 REQ/AC 依据？`drawing_arch` 的 authority 要求是否跟上？有没有借 `kind` 改写、删任务、改 task_id 绕过的路径？
3. **已受理不可改**：`task.accepted` 的识别是否与 `plan_model` 一致？比较 `traces` / `expected` / `done_when` 够不够？收口版本产物缺失/被改写时是否 fail-closed？有没有“改 `done_when.evidence` 但不改 expected”的绕过？
4. **写权回收**：判定是否真的依据已注册 handover（而不是本图自述）？收口事件快照缺失时的 fallback 是否会误判/漏判？`capability_ref` 以 `operator` 开头是否足以表达“operator 显式批准”？重开后把旧 handover 删掉再声明模块，能不能绕过？
5. **close/reopen CLI**：是否真的写事件、payload 形状是否满足 REQ-74（reason/scope/actor/批准人/capability_ref）？重开预算是否在每次重开前判？CLI 是否可能越权写（任何进程都能声明 supervisor/validator 角色；这是不是本轮引入的新问题）？close/reopen 的幂等/状态门是否给了绕过预算或重复事件的口子？
6. **EP-01 / EP-06 / EP-07**：EP-01 是否真的进入 `check_file` 业务路径、不是 `--help`？EP-06/EP-07 的 invoke/e2e 是否同签名、是否只写 `tests/fixtures/close-cycle` 而不碰真实账本？e2e 固定指 fixture 是否算“入口证据”注水？会否触发 `E_ENTRY_RELABELED`、`E_E2E_MISMATCH`、`E_INTEGRATION_NOT_LAST`、`E_WIRING_UNWALKED`？
7. **候选图**：`check --stage list` 是否真能过（本地实跑 `pass`/exit 0，请你复核代码路径与命令形状）；有没有删/弱化 REQ-74/AC-93 的 traces、交付物、步骤；scope/wiring 有没有被偷偷扩大或缩小；`confirmation` 删除是否会影响首次注册（督导补签）。
8. **测试**：新增测试是否真有断言（不是只比 exit 0）；有没有改旧期望来“过”、放宽检查；是否存在“全绿但没测到”的假绿；`tests/fixtures/close-cycle` 的 ledger 是否会让真实账本被写。
9. **边界**：有没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、真实 `ledger/`、Git？`docs/DRAWING-CODES.md` 的改动是否只为本轮新码登记（任务要求新码进文档）？

## 输出

- 先给 `P0=n / P1=n / P2=n`。
- 逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；P0/P1 必须给出可复现的路径或命令。
- 明确写“未发现未处置 P0/P1”或列出阻断项。
- 不要复述背景，不要修改文件。
