# M6-fix / N1N2N3 自评审（第 1 轮）

你是独立评审者。只读、**不要跑测试套件**（会挂死）。仓库根：`F:\codist`。

## 本轮改了什么（只改工具判据 + 教程/文档；不碰 prd/arch/drawings/ledger/reviews，不 Git，不改 @7）

背景：`dispatch/RUN7/verdict.md` 的 N1/N2/N3。

1. **N1（全仓错误码）**
   - 新增 `src/codist/code_registry.py`：`KNOWN_REJECT_CODES` = `codes.CODES` ∪
     `drawing_codes.DRAWING_CODES` ∪ `drawing_codes.OTHER_CODES` ∪ `ledger_codes.LEDGER_CODES`
     ∪ `closure.InputError.ALLOWED`；`is_known_reject_code()`。
   - `src/codist/drawing_checks.py` 的 `check_wiring_negative_codes` 从 `code in DRAWING_CODES`
     改为 `is_known_reject_code(code)`；`drawing_codes.py` 两个相关码的 fix 文案同步。
   - 测试：`tests/test_code_registry.py`（账本/PRD/收口码通过、编造码仍拒、缺码仍拒、union 守门）。
2. **N2（e2e.covers 出口）**
   - `src/codist/drawing_selfproof.py` 新增 `e2e_covers_invoke()` + `judge_e2e_edge()`，
     普通入口与引用入口共用一套语义：e2e 与 invoke 不同签名时，若 `covers` 非空、e2e 是
     `-m unittest` / `-m pytest`、且 covers 等于 invoke 模块或以“模块.”开头，则放行并给
     `W_E2E_COVERS_DECLARED`（warn）；否则仍 `E_E2E_MISMATCH`，message 写两条出路。
   - `drawing_codes.py` 登记新 warning 码（8.16，owner DRW-0005）；`docs/DRAWING-CODES.md`
     加行并给 `E_E2E_MISMATCH` 补出口说明；`docs/capability-baseline.json` 加条目（REQ-24）并
     更新 `tests/test_code_capability_trace.py` 的冻结摘要。
   - 测试：`tests/test_drawing_selfproof.py`、`tests/test_entrypoint_reference.py` 各覆盖：
     命中 covers 通过 + W、covers 指错模块仍拒、产品命令 + covers 仍拒、不带 covers 的旧写法不变。
3. **N3 + P2 文档**
   - `skills/codist-flow/SKILL.md`：`@7` 步骤小节补 `do/intent/expect/done_when/consumes` 的顺序
     （≤12 行 + 4 行示例）；entrypoint 小节补 e2e 三条示例；`architecture.arch.arch_id` 示例；
     任务闭集没有 `scope`，改为按 `declarations` 写。
   - `docs/DRAWING-CODES.md` 与 `drawing_codes.py` 的 `E_CREATED_COVERAGE` 补 AST 边界说明
     （已 created 但尚未创建的文件留到实现阶段验方法）。

## 已跑证据（供你核对，不必复跑）

- 定向：`tests.test_code_registry test_drawing_selfproof test_entrypoint_reference
  test_drawing_codes_have_fix test_code_capability_trace test_drawing_checks` = 128 tests OK。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → `pass`，exit 0。
- `py -m codist.drawing check drawings/DRW-0019.md --stage list` → `pass`，exit 0。
- 全量基线（本轮改动前，HEAD bb87533）实测 **2530 tests, 9 failures**，全部是仓库状态漂移
  （PROGRESS 过期、DRW-0019 未进 REVIEW-DEBT、`test_next_stage`/`test_arch_unblock` 的硬编码期望），
  见 `.baseline-m6fix.log`；本轮改动后应保持同一组 9 条失败、不得新增。任务书声称的
  “2530 OK” 与 HEAD 实测不符，这一点请在报告里如实对待，不要把它算成本轮引入。

## 请按四个问题给结论（P0/P1/P2 分级，带文件:行号）

1. 三处改动是否**严格放宽**：有没有让原来通过的图纸失败、有没有悄悄改语义（尤其
   `judge_e2e_edge` 对同签名/不同签名/缺 e2e 的分支，以及 N1 对缺码的处理）？
2. N1 的 union 是否真的来自既有码表、有没有漏表或手写重复清单？import 方向有没有环？
3. N2 的 `covers` 出口是否可被“写个 covers 就过”绕过（重点）：产品命令、空 covers、
   指向别的模块、`covers` 是模块前缀但不是模块边界（如 `codist.ledgerX`）、引用入口链等。
4. 测试是否两向、有没有只测 happy path；守门测试是否真的能防止 union 退回单表。

只输出评审结论（P0/P1/P2 + 证据 + 建议修法），不要写代码，不要跑套件。
