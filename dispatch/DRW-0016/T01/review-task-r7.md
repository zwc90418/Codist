# 只读评审任务 r7：DRW-0016 / T01（rev4）AC-141 边界（修 r6 的 P2）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r6 的结论与本轮修法

r6 文件：`dispatch/DRW-0016/T01/codex-r6.md`（P0: 0，P1: 0，P2: 1，fail）。
r6 的 P2：`plan --check` 被特别放行，但它会取账本锁；锁文件缺失/为空时
`ledger/.lock` 会被创建或写入，所以它不满足“不写仓库”的只读定义。
本轮按 r6 的最小修法**撤销该特别放行**：

- `_readonly_violation` 删除 `codist.plan` 分支；`codist.plan` 不在
  `_READONLY_CLI` 里，因此 `{python} -m codist.plan --check` 现在按“未登记为
  只读入口”拒。
- `ManualPolicy.test_single_readonly_command_accepted` 的拒绝矩阵加入
  `{python} -m codist.plan --check`；正例矩阵不再包含 plan。
- 计数变为 **117 条 block / 56 条 AC**：30 manual（90）+ 26 command（27；
  AC-64 两类都命中）。新增 AC-42/AC-65（`plan --check` 取锁），
  `propose.md` 已列出并建议先把 `plan --check` 改成不取锁的只读读取面。

## 本轮证据

- `run/gates.log` 末尾 `01i–10i` 是最终证据（旧行只保留、不改写）；每条带
  `exit=`、`out=run/…`、64 位 `sha256=`、`cmd=`。
- `run/05-unittest-all.out`：`Ran 2592 tests ... OK`。
- `run/03-prd-check.out`：前 40 行，exit 2，含 `E_AC_UNVERIFIABLE`。
- `run/01/02/04/06/07/08/09/10`：exit 0；`08` 是空文件，sha256 为空内容 hash。

## 必读文件

- `src/codist/closure_model.py`（`_READONLY_CLI`、`_abbreviated`、
  `_readonly_violation`、`_criterion_markers`、`_two_criteria_findings`、
  `case_and_manual_policy`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy`；5 个方法名不变）。
- `dispatch/DRW-0016/T01/run/gates.log`、`run/01…10`。
- `dispatch/DRW-0016/T01/propose.md`（117/56/30/26/27，AC-42/65）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r6 P2 是否真关：`{python} -m codist.plan --check` 是否被拒并点名“只读”？
   `{python} -m codist plan --check`（统一入口）是否同样拒？测试是否覆盖？
2. 撤销 plan 后，是否还有“特别放行但会写仓库”的分支？只读能力表里仍登记的
   `doctor`/`next`/`evaluate`/`portability check`/`flow check`/
   `sources check,index`/`milestones check,propose`/`prd check`/`ledger verify`/
   `drawing check --stage list, audit, registry rebuild --check`/
   `arch check, rebuild --dry-run`/`review_debt check`/`prd_revision scan`/
   `claims check`/`scope_drift check`/`impact status,diff,check,prd-candidates`
   是否确实不写仓库（静态推导即可，给 CLI 行号）。
3. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有测试专用旁路或存量豁免？
4. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
5. 已知红适配是否仍诚实：被改的既有测试是否只记录真实 PRD 的已知红，而不是
   “任意红都行”；有没有 `skip`/`expectedFailure`；`sample_block(compliant=True)`
   的适配是否只作用于测试副本，黄金向量仍用 `compliant=False`？
6. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致。
7. 全量证据：`run/gates.log` 的 `01i–10i` 是否与文件实算 hash 对得上？
   `run/05` 是否 `Ran 2592 tests ... OK`；`run/03` 是否 exit 2 且前 40 行含
   `E_AC_UNVERIFIABLE`？`propose.md` 的 117/56/30/26/27 是否与
   `03-prd-check.full.out` 的实际 JSON 一致？（只读比对，不要重跑。）

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
