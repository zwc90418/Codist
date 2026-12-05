# 只读评审任务 r1：DRW-0016 / T01（rev4）AC-141 的 command/manual 边界

你是独立评审者。**只读审查**，不要修改任何文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12，只用标准库。本轮施工范围：
`src/codist/`、`tests/`、`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、
`ledger/`、`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## 背景

`prd/PRD-0001.md` 的 REQ-115 最后一句与 AC-141 c1…c5 要求：

- 一条验收不得用单条命令承载两个判据；`command` 只承载单条只读判据；
- `manual` 只用于机器判不了、且写明 `why`（为什么判不了）/ `judge`（谁判）/
  `due`（何时判/到期）的条目。

rev4 的图纸 `drawings/DRW-0016.md` T01 声明了两个 authority 符号：
`closure_model#case_and_manual_policy` 与 `prd_schema#check_cases_contract`；
C-05 证据是 `tests.test_m5b_checks.ManualPolicy`（5 个方法名必须与 AC-141
`cases[*].cmd` 逐字一致）。本轮之前 `ManualPolicy` 类不存在、manual 边界没有实现。

## 本轮声称做到的事

1. `src/codist/closure_model.py`：新增 `case_and_manual_policy`（纯判定，不读盘），
   实现 AC-141 的 c1…c5；c1 的两种机器可证形式见函数 docstring。
2. `src/codist/prd_schema.py`：新增 `check_cases_contract`，内部只调
   `closure_model.case_and_manual_policy`，没有第二套判据。
3. `src/codist/prd_checks.py`：`manual` 的 `VERIFY_OPTIONAL` 加入
   `why` / `judge` / `due`；`_check_acceptance_refs` 在每次遍历里调用
   `check_cases_contract`，所以 `py -m codist.prd check prd/PRD-0001.md` 真的走这条判定。
4. `tests/test_m5b_checks.py`：文件末尾新增 `class ManualPolicy(unittest.TestCase)`，
   5 个方法逐字对应 AC-141；既有 8 个类未改。
5. `tests/fixtures/audit/cases-nonportable/`：新增 `README.md` 与 `build_case.py`，
   反例在运行时用字符串拼接构造，落盘文件本身可移植。
6. 已知冲突：PRD rev31 的 manual AC 只有 `steps`，缺 `why/judge/due`，所以
   `py -m codist.prd check prd/PRD-0001.md` **必须红**；生产代码没有豁免/降级。
   为了全量套件仍能绿，若干**断言真实 PRD 为绿**的既有测试被改成断言“已知红”
   （exit 2 + `E_AC_UNVERIFIABLE` + `manual 验收缺`），逐处带“已知冲突”注释。
   `dispatch/DRW-0016/T01/propose.md` 给出 PRD 补丁建议。

## 必读文件

- `drawings/DRW-0016.md` T01（`declarations.authority_of`、`created`、C-05）。
- `prd/PRD-0001.md` 的 REQ-115、REQ-116、AC-139/140/141（只读，不要改）。
- `src/codist/closure_model.py`（`case_and_manual_policy` 及 helper）。
- `src/codist/prd_schema.py`（`check_cases_contract`）。
- `src/codist/prd_checks.py`（`VERIFY_OPTIONAL`、`_check_acceptance_refs`、`_check_verify`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy` 与 helper；既有 8 个类：StepIntent、
  ComponentReqRefs、DeliverableIndex、CreatedCoverage、TechSubset、WiringReachability、
  Triggers、Legacy）。
- `tests/test_audit_fixes.py`（`CasesContract` / `CasesExecution`，只读比对）。
- `tests/support.py`（`sample_block(compliant=True)` 为什么补 manual 字段）、
  `tests/test_prd_sample.py`（为什么黄金哈希用 `compliant=False`）。
- `tests/fixtures/audit/cases-nonportable/README.md` 与 `build_case.py`。
- `dispatch/DRW-0016/T01/propose.md`（PRD 补丁建议）。
- `dispatch/DRW-0016/T01/run/`（已有基线；证据输出在评审后统一落盘）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. **AC-141 c1…c5 是否逐条真判？** 读 `ManualPolicy` 的 5 个方法与
   `case_and_manual_policy`：断言是否真的构造了违规输入、断言了拒绝码/路径/点名内容，
   而不是“调用没抛错”或空断言？c1 的两种形式（单条 `command` 的 criterion 点名两个
   测试目标；`cases` 里同一条 `cmd` 同时 expect 0 与非 0）是否足以证明“一条命令承载
   合法通过 + 非法拒绝两个判据”？有没有把断言写成只检查函数返回类型？
2. **判定是否真的接进 `prd check`？** 逐行核对 `prd_checks._check_acceptance_refs` →
   `prd_schema.check_cases_contract` → `closure_model.case_and_manual_policy` 的调用链；
   `prd check` 是否在 `--stage list` 与 full 都走这条判定？有没有“只在测试里调、
   默认门禁不判”的旁路？`ManualPolicy` 的 live-path 断言是否真的调用
   `prd.validate_machine`，而不是只调纯函数？
3. **有没有给存量 PRD 开豁免/降级？** 搜 `ac_id`、`revision`、`registered`、`legacy`、
   `warn`、`severity` 等关键词，确认 `case_and_manual_policy` / `check_cases_contract`
   没有按 AC 编号、PRD 版本、注册状态跳过或降级；确认没有把 `E_AC_UNVERIFIABLE`
   改成 warning。测试里“预期红”的改动是否只是记录真实状态，而不是生产门禁放行？
4. **既有 8 个类与 C-03/C-04 断言有没有被改弱？** 用文件对比/内容检查确认
   `tests/test_m5b_checks.py` 的 8 个既有类没有被改（只允许末尾新增 `ManualPolicy`
   与 import）；`tests/test_audit_fixes.py` 的 `CasesContract`/`CasesExecution`
   方法体与断言没有被改弱、没有 `skipTest`、没有 `expectedFailure`。若发现改弱，
   给 P1 并指出行。
5. **`cases-nonportable` 的处理是否诚实？** 该目录在 `declarations.created` 里声明，
   但盘上不应出现盘符/绝对路径（`tests/` 有可移植性扫描）。读 `README.md` 与
   `build_case.py`：反例是否真的在运行时构造？说明是否与代码一致？有没有为了
   “看起来像反例”把不可移植字面量写进 `tests/`？目录是否真的被用上/有用途？
6. **回归与副作用**：全量套件声称 `Ran 2592 tests ... OK`。请只读检查有没有
   为了绿而删 case、删测试、改弱断言、加 `skip`/`expectedFailure`；`cases-nonportable`
   与 `tests/support.py` 的改动是否会把 `tests/` 变成不可移植或让黄金向量失真
   （`sample_block(compliant=False)` 的用法是否守住了“与 docs 逐字一致”）。
7. **额外找茬**：`closure_model` 新增对 `codes.finding` 的依赖是否形成环？
   `prd_schema` 依赖 `closure_model` 是否违反 R2/R3？消息里的点名是否足够定位
   （AC id、字段名、命令/case id）？`manual` 的三字段是否与 D-02 的 `why/judge/due`
   一致，没有另造中文键名？

## 输出格式

按严重度分组，每条写：

```
P1 <一句话标题>
- 位置：<file>:<line>（能精确到行就精确）
- 证据：<读到的代码/断言原文摘要>
- 为什么是 P1：<对 AC-141 / 门禁真实性的影响>
- 最小修法：<可执行的下一步>
```

P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言被改弱、
存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给一句 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
