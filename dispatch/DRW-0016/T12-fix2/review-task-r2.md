# DRW-0016/T12-fix2 只读评审（r2）

你是评审者。**只读**审查本工作区 T12-fix2 的 r1 修复，**不要运行测试套件**（会挂死；
证据已在 `dispatch/DRW-0016/T12-fix2/run/`，`run/gates.log` 是工具追加的
cmd/exit/sha256 记录）。不要修改任何文件。按 P0/P1/P2 列出问题；没有就写「0/0/0」。
只报真问题；宁可少报，不要漏 P0/P1。

## r1 结论与本轮修复

r1（`codex-r1.md`）报 3 个 P1 + 1 个 P2，全部已修：

1. **P1 统一入口绕过白名单**：`{python} -m codist prd confirm …` 的 `argv[2:4]` 是
   `("codist", "prd")`，旧表只认 `("codist.prd", "confirm")`。
   修：`closure.py:305-325` 新增 `_command_key`，用 `__main__.FORWARD`（转发表的单一
   权威）把统一入口归一化成模块入口；`_is_write_command` / `_is_self_closure_run` 之外的
   判定都走同一张表。测试 `UnifiedEntryIsolationTest` 覆盖 `prd confirm/register`、
   `arch register`、`milestones confirm`、`sources init`、`review run/tick`、
   `drawing registry rebuild` 的统一入口两种根形态。
2. **P1 `drawing check` 缺省/full 会写盘**：`drawing.py:990` 在 `stage == "full"` 成功
   校验后 `_commit` 写事件/制品/registry，只有 `--stage list` 只读。
   修：`closure.py:471-501` 新增 `_drawing_check_writes`（按最后一个 `--stage` 判）与
   `_needs_isolation_for_execution`；`_run_command`（`closure.py:628`）改用后者。
   既有测试把 `_needs_isolation(drawing check) == False` 锁成“只读”，硬规矩又不许改
   既有测试，所以**单元谓词保持兼容，执行入口补隔离**（r1 给的最小修法）。
   测试 `DrawingCheckFullStageTest` 既断言 full 形态执行时复制、真实根不被写，也断言
   `--stage list` 仍不隔离。
3. **P1 其他写入口漏表**：补入
   `("codist.sources","init")`（`sources.py:316` 重写 `coverage.json`）、
   `("codist.flow","dispatch")` / `("codist.flow","note")`、
   `("codist.review_placeholder","wake")`（`review_placeholder.py:460` 发布 note）。
   另外自查发现 r1 没点到的 **`codist.plan` 裸跑**会写 `docs/PROGRESS.md`
   （`plan.py:167`），用 `_WRITE_UNLESS_FLAGS` 覆盖：`--check` / `--stdout` 只读，
   裸跑 / `--root` 写形态隔离；统一入口同键。
4. **P2 `claims init` 预览形态被误判**：`claims.py:77` 只在 `--write` 时保存。
   修：`_WRITE_ONLY_WITH_FLAGS`（`closure.py:287-290`）把 `claims init` 归为
   “只有带 `--write` 才隔离”；预览形态不隔离、`--write` 形态隔离。
   测试 `ConditionalWriteFormTest`。

r1 已接受的边界（本轮未改，请勿重复报）：`drawing amend|close|reopen` 保留原有夹具根
判据（任务书“原有夹具判定保留”+既有测试锁定）；同根 `closure confirm` 由
`_is_self_closure_run` 更早判自指跳过；`codist.drawing register` 不存在。

## 改动文件（审查范围）

- `src/codist/closure.py`：白名单与三张形态表（`_WRITE_COMMANDS`、
  `_WRITE_ONLY_WITH_FLAGS`、`_WRITE_UNLESS_FLAGS`、`_READ_ONLY_FORMS`）、
  `_command_key`、`_is_write_command`、`_needs_isolation`、
  `_drawing_check_writes`、`_needs_isolation_for_execution`、`_run_command` 调用点。
- `tests/test_t12fix2_write_isolation.py`（**新建**，19 条用例，全部只读）：
  白名单/只读/统一入口/条件写形态/rebuild/closure confirm/drawing 边界/端到端。
- `dispatch/DRW-0016/T12-fix2/run_gates.py`（工具）与 `run/`（证据）。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`、
`src/codist/` 其它模块、既有测试、既有夹具、图纸。若发现不符，按 P0 报。

## 必须回答的四问

1. **统一入口是否真的归一化**：`_command_key` 是否用 `__main__.FORWARD` 而不是另抄
   一张表？`{python} -m codist prd confirm --resign …`、`-m codist review tick`、
   `-m codist drawing registry rebuild` 是否与模块入口得到同一个 `(模块, 子命令)`？
   统一入口的 `init` / `plan` 是否仍正确（`init` 在表里；裸 `plan` 写、`--check` 只读）？
   有没有把只读的统一入口（`prd check`、`plan --check`、`drawing check --stage list`、
   `review check`）误圈？
2. **其他写入口是否真覆盖、只读是否仍不隔离**：`sources init`、`flow dispatch`、
   `flow note`、`review_placeholder wake`、裸 `plan` 是否隔离？`claims init` 预览与
   `--write` 两种形态是否分开？`sources baseline`（无 `--write`）、`flow check`、
   `review_placeholder show/check`、`plan --stdout`、`drawing check --stage list`
   是否仍不隔离？
3. **drawing check full 的执行级隔离是否成立**：`_run_command` 是否改用
   `_needs_isolation_for_execution`？`--stage list`（最后一个 `--stage`）是否不隔离，
   缺省 / `full` / `--stage=full` / 统一入口是否隔离？`DrawingCheckFullStageTest` 的
   假模块执行测试是否证明“真实根没有 marker、副本里有 marker”，而不是只看退出码？
   单元谓词与执行判据的兼容缝是否只限于这一条（不是普遍放宽）？
4. **有没有改既有测试 / 放宽判据**：`tests/` 下既有文件是否零改动（只新增
   `test_t12fix2_write_isolation.py`）？`test_review_closure.py` 接缝用例是否原样？
   有没有 `skipTest`、空断言、伪造 `isolated`？`gates.log` 是否只有
   `cmd/exit/expect/out/sha256`（没有手写时刻）？

## 证据（供核对，不要复跑）

- 全量 **2878 tests / OK**（`run/90-unittest-all.out`，477.489s）。
- 9 条证据全部 exit 0，SHA256 见 `run/gates.log`（9 行）。
- 端到端（`MilestoneCheckOnCopyTest`，单跑约 87s）：`%TEMP%` 整仓副本上跑
  `closure check --milestone M6 --root <副本>`，exit 0、`gaps=[]`、
  counts `30 REQ / 35 AC / 71 任务证据 / 35 AC 证据`；副本账本 `prd.resigned`
  **10 → 10（+0）**；副本里的 resign 夹具 PRD 字节不变；C-04 条目
  `isolated=true`、`actual_exit=0`；C-07（review run）、C-08（review tick）同样
  `isolated=true`。
- 红对照（r1 之后、未改代码前）：清空白名单重跑同一副本，`prd.resigned` **10 → 11
  （+1）**且夹具 PRD 被改写——证明端到端断言不是空跑。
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
