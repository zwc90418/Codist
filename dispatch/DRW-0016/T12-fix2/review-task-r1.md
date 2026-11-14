# DRW-0016/T12-fix2 只读评审（r1）

你是评审者。**只读**审查本工作区的 T12-fix2 改动，**不要运行测试套件**（会挂死；证据已在
`dispatch/DRW-0016/T12-fix2/run/` 里，`run/gates.log` 是工具追加的 cmd/exit/sha256 记录）。
不要修改任何文件。按 P0/P1/P2 列出问题；没有就写「0/0/0」。每条问题给出文件:行号、
为什么是问题、最小修法。只报真问题，不要用「建议加注释」凑数；宁可少报，不要漏 P0/P1。

## 背景

第三次 M6 收口预检在副本上已经缺口 0（30 REQ / 35 AC / 71 任务证据 / 35 AC 证据），
但 `closure._needs_isolation` 旧判据只看 `--root` 是不是 `tests/fixtures/`：M6 的
`DRW-0016/T02/C-04` 是
`{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`
——**没有** `--root`，于是被判“不需要隔离”。一旦对真实仓库根跑 `codist.closure check`，
它会往真实账本追加 `prd.resigned` 并改写真实夹具 `PRD-0001.md`。

本轮把判据改成**按“这条命令会不会写账本/写工作树”判定**。

## 改动文件（审查范围）

- `src/codist/closure.py:253-296`：新增写命令白名单 `_WRITE_COMMANDS`
  （`(模块, 子命令)` 的 frozenset，只在这一处定义）与只读形态
  `_READ_ONLY_FORMS`（`arch rebuild --dry-run`、`drawing registry rebuild --check`）；
  `_is_write_command` 只查这两张表。
- `src/codist/closure.py:383-414`：`_needs_isolation` 改为查白名单；保留
  `--write` 与无 `--root` 的 `ledger rotate` 两条既有特例；`drawing amend|close|reopen`
  保留任务书要求的**原有夹具根判据**（见“已知边界”）；同根 closure 命令由
  `_is_self_closure_run` 更早判自指，`_needs_isolation` 返回 False（两个判据不重叠）。
- `tests/test_t12fix2_write_isolation.py`（**新建**，全部只读、不写真实账本）：
  - 白名单里每条写命令：带 `--root` 与不带 `--root` 都 `True`；
  - 每条只读命令：两种形态都 `False`；
  - `arch rebuild` / `drawing registry rebuild` 的写形态 `True`、只读形态 `False`；
  - `closure confirm` 带异根 `True`、同根由自指跳过（`self_skipped=True`）；
  - 端到端：`%TEMP%` 整仓副本里跑 `closure check --milestone M6 --root <副本>`，
    断言副本账本 `prd.resigned` 条数跑前跑后不变（10 → 10），并断言 C-04 的证据条目
    `isolated=True`、`actual_exit=0`，副本里的 resign 夹具 PRD 字节不变；
    顺带断言 C-07（review run）/ C-08（review tick）也被隔离。
- `dispatch/DRW-0016/T12-fix2/run_gates.py`（新建，工具）：证据运行器，只追加
  `run/gates.log`（`cmd/exit/expect/out/sha256`，不写精确时刻）。
- `dispatch/DRW-0016/T12-fix2/run/`：证据产物（`01`、`02`、`90`–`96` 的 `.out`、`gates.log`）。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`、
`src/codist/` 其它模块、既有测试、既有夹具、图纸。若发现任何一条与这句话不符，按 P0 报。

## 必须回答的四问

1. **白名单是否真覆盖写命令、有没有把只读圈进去**：逐条对照
   `_WRITE_COMMANDS` 与各模块 CLI 的 subparsers。`prd confirm/register`、
   `arch register`、`milestones confirm`、`closure confirm`、`claims init`、
   `codist init` 是否都在？`review run/request/tick/argue/waive`（都会写账本/`reviews/`）
   是否覆盖？`ledger recover`、`arch rebuild`（无 `--dry-run`）、
   `drawing registry rebuild`（无 `--check`）是否覆盖？`--write` 兜底是否仍在？
   反过来，`prd check`、`drawing check`、`milestones check`、`closure check`、
   `impact status`、`plan --check`、`review_debt check`、`doctor`、`unittest …`
   是否都**不**在表里、也没有被别的分支误伤？
2. **两种形态都判了吗**：白名单里的写命令，带 `--root`（夹具/绝对路径）与不带
   `--root` 是否都判 True？`--root` 是否仍只是解析相对路径的基准，而不是“要不要隔离”
   的开关？`arch rebuild --dry-run` / `drawing registry rebuild --check` 是否被正
   确判成只读？
3. **端到端是否真在副本里跑、断言是否真证明隔离**：`MilestoneCheckOnCopyTest` 是否
   只复制到 `%TEMP%`、只对副本根跑 `closure check`？它断言的是“副本账本
   `prd.resigned` 条数不变 + C-04 的 `isolated=True`”，还是仅仅“命令退 0”？
   若把 C-04 从白名单拿掉，这条断言是否必然变红（想一下执行路径，不必真跑）？
   副本里的 resign 夹具 PRD 字节断言是否覆盖了“改写工作树”的另一半？
4. **有没有改既有测试 / 放宽判据**：`tests/` 下既有文件是否零改动（本轮只新增一个
   `test_t12fix2_write_isolation.py`）？`tests/test_review_closure.py` 的“先判门后跑
   证据”接缝用例是否原样？有没有 `skipTest`、空断言、为了让证据变绿而改夹具/账本？
   `closure.py` 之外是否还有源码改动？

## 已知边界与判断点（请判断是否可接受，不要当成隐藏改动重复报）

- **drawing `amend|close|reopen` 保留原有夹具根判据**：任务书写的是“原有夹具判定保留，
  但不再必要”。既有 `tests/test_closure_isolation.py` 的负向用例（`--root build/x`、
  无 `--root` 等 → 不隔离）锁定了该行为；硬规矩要求“不许改既有测试”，所以本轮**没有**
  把 drawing mutators 放进无条件白名单。M6 的证据里没有 drawing 写命令（只有
  `drawing check --stage list`），真实收口不会被这条边界影响。若你认为这不可接受，
  请明确报 P1 并给出“既不改既有测试又能无条件隔离”的最小修法。
- **`closure confirm` 不带 `--root`**：`_run_command` 在隔离之前先判同根自指
  （`self_skipped=True`、`actual_exit=None`），不会执行、也不会写盘，所以
  `_needs_isolation` 返回 False；既有 `test_t12fix_self_closure.py` 锁定该行为。
- **`codist.drawing register` 不存在**：drawing CLI 只有
  `check/audit/close/reopen/amend/registry`，本轮没有为不存在的子命令造白名单项。
- **隔离只覆盖“写命令”**，不改变执行器语义：隔离仍是整仓临时副本 + 绝对路径重映射，
  `_run_command` 的退出码、摘要规范化与自指判据未改。
- 全量从 **2859 → 2870**（新增 11 条用例：白名单/只读/重建/closure confirm/drawing
  边界 10 条 + 端到端 1 条），`run/90-unittest-all.out` 记录实际数字与 `OK`。
  端到端单跑约 **89s**。

## 输出格式

```
P0: <无 或 列表>
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
