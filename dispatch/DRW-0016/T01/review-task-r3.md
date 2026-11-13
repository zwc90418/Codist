# 只读评审任务 r3：DRW-0016 / T01（rev4）AC-141 边界（修 r2 的 P1/P2/P3）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r2 的结论与本轮修法

r2 文件：`dispatch/DRW-0016/T01/codex-r2.md`（P0: 0，P1: 1，P2: 3，P3: 1，fail）。
本轮只修这 5 条，其余结论不动：

1. **P1：只读限制仍漏已知写入口。**
   - `_write_operation` 现在先归一化入口：`-m codist <sub>` 与 `-m codist.<sub>`
     都按同一模块判定；`codist.init` / `codist.scaffold` 整模块拒绝。
   - 三个 r2 反例：
     - `{python} -m codist plan`（统一入口、缺 `--check`）→ 拒；
     - `{python} -m codist.drawing check ... --stage list --stage full`
       （取**最后一个** `--stage`，与 argparse 一致）→ 拒；
     - `{python} -m codist.drawing registry rebuild`（缺 `--check`）→ 拒；
     - `... registry rebuild --check` 仍通过。
   - `ManualPolicy.test_single_readonly_command_accepted` 增加上述反例，断言
     `E_AC_UNVERIFIABLE`、`/acceptance/0/verify/cmd` 与“只读”。
2. **P2-1：c1 子串匹配把单一否定误判成两个判据。**
   - 新增 `_criterion_markers`：先从 criterion 移除否定词组（按长度倒序：
     `不通过`/`未通过`/`不合法` 先于 `通过`/`合法`），再在剩余文本找正向标记。
   - “输入校验不通过时拒绝”“合法输入通过”“非法输入被拒”三个单一判据必须通过；
     “合法输入通过；非法输入被拒”必须拒，并断言 finding 路径
     `/acceptance/0/verify/cmd`。
3. **P2-2：propose 迁移建议矛盾、替代命令丢判据。**
   - §2.1 的“不改 `verify.kind`”限定为**仅保留 manual 的条目**；标记应迁
     `cases`/`command` 的条目按迁移建议改 kind。
   - AC-43 明确“不建议保留 manual”，给出 cases 拆法；不再用“文档观感”当
     manual 的充分理由。
   - AC-06 / AC-66 不再用 `verify --full` 顶掉原判据：明确保留“归档段 /
     current 为空 / 连续两次切段 / 不产生新段”，用 setup + 多条 case 表达。
   - 计数按 r2 P3 修正：109 条 block、48 条不同 AC（30 manual + 18 command；
     command 18 AC / 19 finding，AC-64 两类都命中）。
4. **P2-3：证据缺退出码与摘要。**
   - 新增 `run/gates.log`：每条非 `ANNOTATION` 行由命令运行器追加，带
     `exit=`、`out=run/…`、64 位 `sha256=`、`cmd=`；`05` 的退出码取自本轮
     `py -m unittest discover -s tests -t .` 的实际进程退出码。
   - `08-claims.out` 是空文件，但它的 sha256 是空内容的 sha256、exit=0 在
     gates.log 里可核。
   - `03` 的第一次截断用 `Get-Content` 默认编码读 UTF-8，产生 mojibake；已用
     UTF-8 重截断 `03-prd-check.out`，并在 gates.log 追加 `ANNOTATION` 与
     `03b` 行。**旧 03 行未改写**，旧行 sha256 不再对应新文件——请判断这种
     “追加更正 + 保留旧行”是否符合 append-only 规矩，还是算 P2。
5. **P3：计数错误。** 见第 3 条。

## 必读文件

- `src/codist/closure_model.py`（`_criterion_markers`、`_write_operation`、
  `_two_criteria_findings`、`_readonly_findings`、`case_and_manual_policy`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy`；5 个方法名不变）。
- `dispatch/DRW-0016/T01/propose.md`（计数、§2.1、AC-43、AC-06/66）。
- `dispatch/DRW-0016/T01/run/gates.log`、`run/01…10`、`run/03-prd-check.full.out`。
- `tests/test_ledger_busy_real.py`（r1 P1 的修法）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r2 P1 是否真关：`{python} -m codist plan`、重复 `--stage`（最后值 full）、
   `{python} -m codist.drawing registry rebuild` 是否都被拒并点名？`registry
   rebuild --check` 是否仍通过？`_write_operation` 的入口归一化有没有新的明显
   漏判（尤其写操作藏在参数/统一入口里）？未知命令仍不拒——现在是否足以接受？
2. r2 P2-1 是否真关：单一否定“输入校验不通过”是否不再误判？“合法输入通过；
   非法输入被拒”是否仍被拒且路径是 `/acceptance/0/verify/cmd`？`_criterion_markers`
   的移除顺序有没有把真正的双判据也吃掉的边界？
3. r2 P2-2 是否真关：propose 的 109/48/30/18/19 计数是否与 `run/03-prd-check.full.out`
   的实际 JSON 一致？§2.1 是否只剩“仅保留 manual 的条目不改 kind”？AC-43 是否
   不再给“文档观感”的 manual 补法？AC-06/66 是否保留原判据？
4. r2 P2-3 是否真关：`run/gates.log` 是否每条非 ANNOTATION 行都有 exit/out/sha256/cmd？
   `03b` 的追加更正是否诚实、旧行是否未被改写？`08` 空文件的 sha256 是否等于
   空内容 hash？如果没有独立重跑，只读看文件能否确认 01/02/04/05/06/07/08/09/10
   的退出码？
5. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有测试专用旁路或存量豁免？
6. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
7. 已知红适配是否仍诚实：被改的既有测试是否只记录真实 PRD 的已知红，而不是
   “任意红都行”；有没有 `skip`/`expectedFailure`；`sample_block(compliant=True)`
   的 manual/只读适配是否只作用于测试副本，黄金向量仍用 `compliant=False`？
8. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致。
9. 全量证据：`run/05-unittest-all.out` 是否 `Ran 2592 tests ... OK`；`run/03`
   前 40 行是否能看到 `E_AC_UNVERIFIABLE` 且不再 mojibake；`run/01/02/04/06…10`
   是否与 gates.log 的 exit/sha 对得上（只读比对，不要重跑）？

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
