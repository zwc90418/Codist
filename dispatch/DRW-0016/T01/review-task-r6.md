# 只读评审任务 r6：DRW-0016 / T01（rev4）AC-141 边界（修 r5 的 P1/P2）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r5 的结论与本轮修法

r5 文件：`dispatch/DRW-0016/T01/codex-r5.md`（P0: 0，P1: 1，P2: 1，fail）。
r5 的 P1 是“没有确认 `-m` 是实际执行入口”，P2 是“能力表包含不存在/未闭合的入口”。
本轮只修这两条：

1. **P1：强制 `{python} -m <module> …` 前缀。**
   - `_readonly_violation` 现在要求 `tokens[0] == "{python}"` 且
     `tokens[1] == "-m"`；否则拒（`{python} -c … -m codist.doctor` 不再放行）。
   - 测试矩阵加入该反例，断言 `E_AC_UNVERIFIABLE`、`/acceptance/0/verify/cmd`、
     “只读”。
2. **P2：能力表只留真实存在的模块，并闭合嵌套子命令。**
   - 删除无实现证据的 `codist.review`、`codist.findings`、`codist.rules`；
     删除 `codist.flow inbox`、`codist.arch diff`（两者不在实际 CLI 里）。
   - `codist.drawing registry` 只允许 `rebuild --check`；`registry bogus`、缺 action
     一律拒。
   - `codist.flow` 只留 `check`；`codist.arch` 只留 `check`、`rebuild`（`rebuild`
     还要 `--dry-run`）。
   - 计数随之变为 **115 条 block / 54 条 AC**：30 manual（90）+ 24 command（25；
     AC-64 两类都命中）。`propose.md` 已更新，并列出新增的 AC-18/21/23/26/41。

## 本轮证据

- `run/gates.log` 末尾 `01h–10h` 是最终证据（旧行只保留、不改写）；每条带
  `exit=`、`out=run/…`、64 位 `sha256=`、`cmd=`。
- `run/05-unittest-all.out`：`Ran 2592 tests ... OK`。
- `run/03-prd-check.out`：前 40 行，exit 2，含 `E_AC_UNVERIFIABLE`。
- `run/01/02/04/06/07/08/09/10`：exit 0；`08` 是空文件，sha256 为空内容 hash。

## 必读文件

- `src/codist/closure_model.py`（`_READONLY_CLI`、`_abbreviated`、
  `_readonly_violation`、`_criterion_markers`、`_two_criteria_findings`、
  `case_and_manual_policy`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy`；5 个方法名不变）。
- `tests/test_prd_checks.py`（unreachable 现在同时有 warn 与 AC-141 block）。
- `dispatch/DRW-0016/T01/run/gates.log`、`run/01…10`。
- `dispatch/DRW-0016/T01/propose.md`（115/54/30/24/25，AC-13/18/21/23/26/41/43/06/66）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r5 P1 是否真关：`{python} -c open('x','w').close() -m codist.doctor` 是否被拒？
   其他非 `{python} -m` 启动形式（脚本、`-B`、前置参数）是否也拒？测试是否断言码、
   路径与“只读”？
2. r5 P2 是否真关：`codist.flow inbox`、`codist.arch diff`、`codist.review`、
   `codist.findings`、`codist.rules` 是否都不再放行？`drawing registry bogus`
   与缺 action 是否拒？`registry rebuild --check`、`arch rebuild --dry-run` 是否仍通过？
3. 只读能力表里**仍然登记**的模块/子命令是否确实只读：
   `doctor`/`next`/`evaluate`/`portability check`/`flow check`/
   `sources check,index`/`milestones check,propose`/`prd check`/`ledger verify`/
   `drawing check --stage list, audit, registry rebuild --check`/
   `arch check, rebuild --dry-run`/`review_debt check`/`prd_revision scan`/
   `claims check`/`scope_drift check`/`impact status,diff,check,prd-candidates`。
   如发现其中任一会写仓库，给具体 CLI 行号。
4. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有测试专用旁路或存量豁免？
5. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
6. 已知红适配是否仍诚实：被改的既有测试是否只记录真实 PRD 的已知红，而不是
   “任意红都行”；有没有 `skip`/`expectedFailure`；`sample_block(compliant=True)`
   的适配是否只作用于测试副本，黄金向量仍用 `compliant=False`？
7. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致。
8. 全量证据：`run/gates.log` 的 `01h–10h` 是否与文件实算 hash 对得上？
   `run/05` 是否 `Ran 2592 tests ... OK`；`run/03` 是否 exit 2 且前 40 行含
   `E_AC_UNVERIFIABLE`？`propose.md` 的 115/54/30/24/25 是否与
   `03-prd-check.full.out` 的实际 JSON 一致？（只读比对，不要重跑。）

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
