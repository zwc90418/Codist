# DRW-0016/T12-fix2 只读评审（r3）

你是评审者。**只读**审查本工作区 T12-fix2 的 r2 修复，**不要运行测试套件**（会挂死；
证据已在 `dispatch/DRW-0016/T12-fix2/run/`，`run/gates.log` 是工具追加的
cmd/exit/sha256 记录）。不要修改任何文件。按 P0/P1/P2 列出问题；没有就写「0/0/0」。
只报真问题；宁可少报，不要漏 P0/P1。

## r2 结论与本轮修复

r2（`codex-r2.md`）报 2 个 P1，均已修：

1. **P1 `sources init` 等“选项在位置参数之前”的合法写法绕过隔离**：
   `{python} -m codist.sources --root . init …` 与
   `-m codist milestones --root . confirm …` 的 `argv[3]` 是 `--root` 而不是子命令。
   修：`closure.py:305-329` 的 `_command_key` 不再假定子命令位置；对
   `codist.sources` / `codist.milestones`（唯二把 `--root` 等选项放在位置参数之前的
   模块）用 `_positional_command`（`closure.py:376-392`）+ `_VALUE_OPTIONS`
   （`closure.py:332-337`）跳过“带取值的选项”，取第一个位置参数。统一入口
   （`-m codist sources --root . init`）转发后走同一逻辑。
   测试 `WriteCommandIsolationTest.test_options_before_subcommand_are_still_writers`
   与 `UNIFIED_WRITE_COMMANDS` 里的两种根形态。
2. **P1 没有处理 argparse 的无歧义前缀**：`drawing check … --sta full` 实际是 full
   （写盘），旧判据只认 `--stage`；`claims init --w` 实际是 `--write`，旧判据只认
   `--write`。修：`closure.py:340-373` 新增 `_flag_match` / `_flag_present` /
   `_option_value`，按 argparse 的“长选项无歧义前缀”语义判命中：
   - `_needs_isolation` 的 `--write` 兜底、`--help`、`_WRITE_WITH_FLAGS`、
     `_READ_ONLY_FORMS`、`_WRITE_UNLESS_FLAGS` 全部改用前缀匹配；
   - `drawing check` 的 stage 改用 `_option_value(argv, "--stage")`，支持
     `--sta full` / `--sta=full`，取最后一次；
   - `_root_argument` 改用 `_option_value`（`--ro .` / `--ro=.` 与 `--root` 同义），
     `_is_self_closure_run` 因此能识别缩写根；
   - `ledger rotate` 的“无 `--root`”特例改用 `_flag_present`；
   - `_remap_isolated_argv`（`closure.py:578-592`）把任何 `--opt=<绝对路径>` 的值
     都重映射到副本，`--ro=<绝对夹具根>` 不再指回真实工作树。
   测试 `ConditionalWriteFormTest.test_argparse_abbreviations_are_honoured`、
   `DrawingCheckFullStageTest`（含 `--stage list --sta full`）、
   `ArgparseSpellingTest`（缩写 root、自指、重映射、ledger rotate）。

r1 已接受的边界（本轮未改，请勿重复报）：`drawing amend|close|reopen` 保留原有夹具根
判据；同根 `closure confirm` 由 `_is_self_closure_run` 更早判自指跳过；
`codist.drawing register` 不存在；`drawing check` 的 full 形态在执行入口隔离、单元谓词
保持 False（既有测试锁定，r1 给的最小修法）。

## 改动文件（审查范围）

- `src/codist/closure.py`：白名单与形态表（`_WRITE_COMMANDS`、
  `_WRITE_ONLY_WITH_FLAGS`、`_WRITE_UNLESS_FLAGS`、`_READ_ONLY_FORMS`、`_VALUE_OPTIONS`）、
  `_command_key` / `_positional_command` / `_flag_match` / `_flag_present` /
  `_option_value` / `_is_write_command` / `_root_argument` / `_needs_isolation` /
  `_drawing_check_writes` / `_needs_isolation_for_execution` /
  `_remap_isolated_argv` / `_run_command` 调用点。
- `tests/test_t12fix2_write_isolation.py`（**新建**，25 条用例，全部只读）：
  白名单/只读/统一入口/选项在前的写法/argparse 缩写/条件写形态/rebuild/closure
  confirm/drawing 边界/root 缩写重映射/端到端。
- `dispatch/DRW-0016/T12-fix2/run_gates.py`（工具）与 `run/`（证据）。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`、
`src/codist/` 其它模块、既有测试、既有夹具、图纸。若发现不符，按 P0 报。

## 必须回答的四问

1. **选项在前 + 缩写是否都不漏**：`-m codist.sources --root . init`、
   `-m codist.milestones --json --root . confirm`、统一入口同形是否隔离？
   `sources --root . check` / `milestones --root . check` 是否不隔离？
   `--ro`、`--pro`、`--pre` 等取值选项前缀是否被 `_positional_command` 正确跳过？
   `--w` / `--wr`、`--che` / `--c`、`--sta` / `--stage` / `--stage=` 是否按
   argparse 语义判？有没有把只读缩写（`--che`、`--std`、`--dry`、`--c`）误判成写？
2. **重映射是否覆盖缩写/等号形态**：`--ro=<绝对夹具根>` 是否映射到副本？
   空格分隔的绝对路径是否仍映射？`--milestone=M6` 这类非路径值是否原样保留？
   `_root_argument` 用前缀匹配后，`_is_self_closure_run` 对 `--ro <本次根>` 是否仍判
   自指？`ledger rotate --ro <夹具根>` 是否仍沿用既有“带根不隔离”判据？
3. **drawing check full 与 claims 预览的边界是否仍成立**：`--stage list`（含
   `--sta list`）不隔离，缺省/full/`--stage=full`/`--stage list --sta full` 隔离？
   `claims init` 预览不隔离、`--w` 与 `--write` 隔离？执行级隔离（`_run_command`
   使用 `_needs_isolation_for_execution`）是否仍只补这一条，没有普遍放宽？
4. **有没有改既有测试 / 放宽判据**：`tests/` 下既有文件是否零改动（只新增
   `test_t12fix2_write_isolation.py`）？`test_review_closure.py` 接缝用例是否原样？
   `test_closure_isolation.py` 的 drawing 负向用例是否原样？有没有 `skipTest`、
   空断言、伪造 `isolated`？`gates.log` 是否只有 `cmd/exit/expect/out/sha256`？

## 证据（供核对，不要复跑）

- 全量 **2884 tests / OK**（`run/90-unittest-all.out`；实际数字以文件为准）。
- 9 条证据全部 exit 0，SHA256 见 `run/gates.log`。
- 端到端（`MilestoneCheckOnCopyTest`，单跑约 87s）：`%TEMP%` 整仓副本上跑
  `closure check --milestone M6 --root <副本>`，exit 0、`gaps=[]`、
  counts `30 REQ / 35 AC / 71 任务证据 / 35 AC 证据`；副本账本 `prd.resigned`
  **10 → 10（+0）**；副本 resign 夹具 PRD 字节不变；C-04 条目 `isolated=true`、
  `actual_exit=0`；C-07（review run）、C-08（review tick）同样 `isolated=true`。
- 红对照：清空白名单重跑同一副本，`prd.resigned` **10 → 11（+1）**且夹具 PRD 被改写
  ——端到端断言不是空跑。
- 真实仓库账本在全部证据跑完后仍是 **240 事件 / 10 条 `prd.resigned`**（未新增）。
- 真实仓库根**没有**跑过 `closure check|confirm`、`prd confirm|register`、
  `arch register`、`milestones confirm`。

## 输出格式

```
P0: <无 或 列表>
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
