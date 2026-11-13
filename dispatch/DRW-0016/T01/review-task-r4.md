# 只读评审任务 r4：DRW-0016 / T01（rev4）AC-141 边界（修 r3 的 P1）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r3 的结论与本轮修法

r3 文件：`dispatch/DRW-0016/T01/codex-r3.md`（P0: 0，P1: 1，P2: 0，fail）。
r3 的 P1 是只读限制的两个漏口，本轮只修这两处：

1. **`--stage` 的 `=` 形式与“最后值”语义。**
   - `_write_operation` 的 `codist.drawing check` 分支现在同时解析
     `--stage list` 与 `--stage=list`，并且**后出现的值覆盖先出现的值**
     （与 argparse 的最终值一致）。
   - 反例：`{python} -m codist.drawing check ... --stage list --stage=full`
     与统一入口 `{python} -m codist drawing check ... --stage list --stage=full`
     都必须拒；`--stage list` 通过。
2. **`arch rebuild` 写入口。**
   - `_write_operation` 增加 `codist.arch rebuild`（含统一入口
     `-m codist arch rebuild`）→ 拒，并点名 `codist.arch rebuild（缺 --dry-run）`；
     `arch rebuild --dry-run` 通过。
   - `arch rebuild` 的写路径见 `src/codist/arch.py:59` 与
     `src/codist/arch_snapshot.py:230`。

`ManualPolicy.test_single_readonly_command_accepted` 已加入上述反例与只读正例，
断言 `E_AC_UNVERIFIABLE`、`/acceptance/0/verify/cmd` 与“只读”。

## 本轮证据

- `run/gates.log` 末尾 `01f–10f` 是本轮最终证据（旧行保留、只追加）；每条带
  `exit=`、`out=run/…`、64 位 `sha256=`、`cmd=`。
- `run/05-unittest-all.out`：`Ran 2592 tests ... OK`。
- `run/03-prd-check.out`：前 40 行，exit 2，含 `E_AC_UNVERIFIABLE`。
- `run/01/02/04/06/07/08/09/10`：exit 0；`08` 是空文件，sha256 为空内容 hash。

## 必读文件

- `src/codist/closure_model.py`（`_criterion_markers`、`_write_operation`、
  `_two_criteria_findings`、`_readonly_findings`、`case_and_manual_policy`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy`；5 个方法名不变）。
- `dispatch/DRW-0016/T01/run/gates.log`、`run/01…10`。
- `dispatch/DRW-0016/T01/propose.md`（计数 109/48/30/18/19，AC-43、AC-06/66）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r3 P1 的两个漏口是否真关：
   - `--stage list --stage=full`（模块入口与统一入口）是否都拒？
   - `--stage=full --stage list`（最后 list）是否通过？
   - `codist.arch rebuild` / `codist arch rebuild` 是否都拒并点名
     `缺 --dry-run`？`arch rebuild --dry-run` 是否通过？
   - 断言是否检查码、路径 `/acceptance/0/verify/cmd` 与“只读”？
2. 只读判定是否还有仓库已有的写入口没覆盖（例如 `impact record`、`flow dispatch`、
   `review waive`、`claims merge`、`sources baseline --write`、`drawing amend` 等）？
   如发现，请给具体命令和 CLI 行号；这是 r4 的主要找茬点。
3. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有测试专用旁路或存量豁免？
4. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
5. 已知红适配是否仍诚实：被改的既有测试是否只记录真实 PRD 的已知红，而不是
   “任意红都行”；有没有 `skip`/`expectedFailure`；`sample_block(compliant=True)`
   的适配是否只作用于测试副本，黄金向量仍用 `compliant=False`？
6. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致。
7. 全量证据：`run/gates.log` 的 `01f–10f` 是否与文件实算 hash 对得上？
   `run/05` 是否 `Ran 2592 tests ... OK`；`run/03` 是否 exit 2 且前 40 行含
   `E_AC_UNVERIFIABLE`？（只读比对，不要重跑。）

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
