# 你这一轮的活：DRW-0016 / T01

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 已注册图纸。找 **T01「AC cases 契约落地」**：它的 `scope` / `created` / `touches` / `steps` / `done_when` / `traces` 就是你这轮的合同。
2. `F:\codist\prd\PRD-0001.md` 的 **REQ-115 / REQ-116** 与 **AC-139 / AC-140**（PRD rev28）。
3. `F:\codist\tests\test_audit_fixes.py` —— 里面 `CasesContract`（c1…c5）与 `CasesExecution`（c1…c8）两组方法**当前全是 `raise NotImplementedError`**，你的活是让它们变成真断言并变绿。
4. `F:\codist\src\codist\prd_checks.py`（`cases` 形状校验已经由督导实现，`VERIFY_FIELDS` / `VERIFY_OPTIONAL` / `_check_cases`）与 `closure.py`、`closure_model.py`、`drawing_selfproof.py`（收口与出图侧）。

## 要实现什么（只有这些）

- **收口按 case 逐条执行**：先跑验收级 `setup`（只跑一次，结果也进收据），再按声明顺序逐条跑 `cases[*].cmd` 并比对 `expect_exit`；每条 case 的 `id`、实际退出码、期望退出码、结论进收口收据。
- **fail-closed**：setup 退出码非 0 → 一条 case 都不跑且该验收不通过；任何**未被合法延期**（`ac_deferred`）的 case 未执行、结果缺失或退出码不符 → 不通过，**不得因为多数通过而放行**；失败必须点名是哪条 case。
- **确定性**：同一成品两次收口，收据除时间字段外逐字相同（case 顺序稳定）。
- **出图侧只做静态检查**：`drawing check` 不执行 case，只判声明完整与可解析；`unreachable_acs` 已经覆盖 `cases[*].cmd` 与 `verify.setup[*]`。
- **整条认领**：一个任务认领 cases 验收时，**每个 case 必须由某条步骤的执行入口覆盖**，少一条即「缺覆盖」并点名漏掉的 case 编号（REQ-116 最后一句）。
- 让 `CasesContract` 的 5 条与 `CasesExecution` 的 8 条方法变成**真的断言**：构造临时夹具 → 跑真实命令 → 断言退出码与副作用。不许 `skip`、不许空断言、不许 `try/except` 吞掉。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`、`drawings/`、`ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`。
- 你只能写：`src/codist/` 与 `tests/` 下的实现与测试，以及 `dispatch/DRW-0016/T01/` 下的自证材料。
- 不要 `git commit`、不要 `git add`；不要改图纸、不要自己判自己通过。
- 卡住就写 `dispatch/DRW-0016/T01/proposal.md`，用一行 `propose(repair | fix-only | continue)` + 理由 + 你需要的决定，然后停下。

## 退出条件（必须实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v
py -3 -m unittest tests.test_prd_cases_contract tests.test_prd_checks tests.test_prd_consistency
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
py -3 -m codist.prd check prd/PRD-0001.md
```

前两条必须绿；后两条必须 exit 0（PRD 侧只允许既有 `E_AC_UNREACHABLE` warn）。

把「改了哪些文件、每处为什么、四条命令的真实输出、还有什么没做」写进
`F:\codist\dispatch\DRW-0016\T01\result.md`，最后用不超过 15 行回复我。
