# 只读评审任务 r5：DRW-0016 / T01（rev4）AC-141 边界（修 r4 的 P1/P2）

你是独立评审者。**只读审查**，不要修改文件，**不要跑测试套件**（会挂死/超时）。
工作区 `F:\codist`，Python 3.12。施工范围：`src/codist/`、`tests/`、
`dispatch/DRW-0016/T01/`；不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、
`reviews/`、`docs/`、`dispatch/` 其它目录；不 Git。

## r4 的结论与本轮修法

r4 文件：`dispatch/DRW-0016/T01/codex-r4.md`（P0: 0，P1: 1，P2: 1，fail）。
r4 的 P1 仍是“只读限制漏已知写入口”，本轮不再补黑名单，改成**fail-closed 的只读
能力表（allow-list）**：

- `closure_model._READONLY_CLI` 登记“模块 → 允许的子命令”；`None` 表示整模块只读。
  未登记模块/子命令一律拒，不再用“没命中写 token”当放行理由。
- `unittest` 与 `codist --help` 放行；`codist.plan` 只认 `--check`。
- 显式只读开关：`drawing check --stage list`、`drawing registry rebuild --check`、
  `arch rebuild --dry-run`、`review render --check`。
- **argparse 缩写一律按“判不了”拒**：`--sta=full`、`--stage list --sta=full`、
  `--che` 等都不放行；只读判定不猜缩写。
- r4 点名的入口现在都拒：
  `codist.review_placeholder wake`（未登记）、`codist.sources baseline --wr`
  （`baseline` 不在 `sources` 的只读子命令表）、`codist.dsh_bridge new`
  （未登记）、`--sta=full`（缩写）、`codist.arch rebuild`（缺 `--dry-run`）。
- r4 的 P2（回归覆盖不完整）已在 `ManualPolicy.test_single_readonly_command_accepted`
  的同一方法内补齐矩阵：模块入口/统一入口、重复 `--stage` 的空格/等号/缩写形式、
  `--stage=full --stage list`（最后 list 通过）、`registry rebuild` / `--check`、
  `arch rebuild` / `--dry-run`、`review_placeholder wake`、`dsh_bridge new`、
  `sources baseline --wr`；arch 拒绝消息断言 `缺 --dry-run`。

## 已知冲突计数（随 allow-list 修正）

真实 PRD rev31 现在是 **110 条 block / 49 条 AC**：30 manual（90 条 finding）+
19 command（20 条 finding；AC-64 同时命中“写操作”与“两个判据”）。
command 的 19 条是：AC-06、AC-13、AC-31、AC-64、AC-66、AC-74、AC-81、AC-84、
AC-88、AC-89、AC-90、AC-97、AC-100、AC-109、AC-111、AC-120、AC-127、AC-129、AC-130。
`propose.md` 已按 110/49/30/19/20 更新。

## 本轮证据

- `run/gates.log` 末尾 `01g–10g` 是最终证据（旧 01–10、03b、01f–10f 只保留、
  不改写）；每条带 `exit=`、`out=run/…`、64 位 `sha256=`、`cmd=`。
- `run/05-unittest-all.out`：`Ran 2592 tests ... OK`。
- `run/03-prd-check.out`：前 40 行，exit 2，含 `E_AC_UNVERIFIABLE`。
- `run/01/02/04/06/07/08/09/10`：exit 0；`08` 是空文件，sha256 为空内容 hash。

## 必读文件

- `src/codist/closure_model.py`（`_READONLY_CLI`、`_abbreviated`、
  `_readonly_violation`、`_criterion_markers`、`_two_criteria_findings`、
  `case_and_manual_policy`）。
- `tests/test_m5b_checks.py`（末尾 `ManualPolicy`；5 个方法名不变）。
- `dispatch/DRW-0016/T01/run/gates.log`、`run/01…10`。
- `dispatch/DRW-0016/T01/propose.md`（110/49/30/19/20，AC-13、AC-43、AC-06/66）。

## 请逐条回答（每条给 P0/P1/P2/P3 或 PASS）

1. r4 P1 是否真关：r4 点名的 `review_placeholder wake`、`sources baseline --wr`、
   `dsh_bridge new`、`--sta=full`、`arch rebuild` 是否都拒？`--stage=full --stage list`、
   `arch rebuild --dry-run`、`registry rebuild --check` 是否通过？缩写 `--che` 是否也拒？
2. allow-list 本身是否有“登记了但实际会写”的子命令：
   - `codist.drawing registry` 只在 `--check` 时通过，`registry rebuild` 无 `--check` 拒；
   - `codist.arch rebuild` 只在 `--dry-run` 时通过；
   - `codist.review render` 只在 `--check` 时通过；
   - `codist.milestones propose`、`codist.sources index`、`codist.flow inbox` 是否确实只读；
   - 还有没有仓库已有、但未登记且会写的模块/子命令（静态推导即可）。
   这是 r5 的主要找茬点：如果 allow-list 有错误登记，给具体 CLI 行号。
3. 生产调用链是否仍只有一份判据：`prd check` 的 list/full 是否都走
   `check_cases_contract`？有没有测试专用旁路或存量豁免？
4. 既有 8 类与 C-03/C-04：`tests/test_m5b_checks.py` 的 8 个既有类是否只被追加
   import/末尾新类影响；`CasesContract`/`CasesExecution` 的方法体与断言有没有
   被改弱？如无法证明逐字未改，请明说。
5. 已知红适配是否仍诚实：被改的既有测试是否只记录真实 PRD 的已知红，而不是
   “任意红都行”；有没有 `skip`/`expectedFailure`；`sample_block(compliant=True)`
   的适配是否只作用于测试副本，黄金向量仍用 `compliant=False`？
6. `cases-nonportable` 是否仍诚实：运行时构造、落盘可移植、说明与代码一致。
7. 全量证据：`run/gates.log` 的 `01g–10g` 是否与文件实算 hash 对得上？
   `run/05` 是否 `Ran 2592 tests ... OK`；`run/03` 是否 exit 2 且前 40 行含
   `E_AC_UNVERIFIABLE`？`propose.md` 的 110/49/30/19/20 是否与 `03-prd-check.full.out`
   的实际 JSON 一致？（只读比对，不要重跑。）

## 输出格式

按严重度分组，每条写位置（file:line）、证据（代码/断言原文摘要）、为什么是该级别、
最小修法。P0 = 安全/数据损坏/门禁被绕过；P1 = 判据没真判、生产门禁没接、断言
被改弱、存量豁免；P2 = 边界遗漏、错误码/点名不足、可维护性问题；P3 = 文案/风格。
没有 P0/P1/P2 时明确写 `P0: 0, P1: 0, P2: 0`，P3 可列可不列。
最后给 `CONCLUSION: pass` 或 `CONCLUSION: fail`。
