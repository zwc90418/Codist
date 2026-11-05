# A3 施工派工：夹具隔离 + `#39` 通用判据（worker 会话）

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> 开工先实测：`git rev-parse --short HEAD`、账本行数（A2 注册后应为 **172**）、全量测试数。
> 本轮目标两件：① 让 `closure check` 不再写脏 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`；
> ② 落地 `#39` 通用判据——`expected[].kind=machine` 的 run 不得只绑“只证明退出码/帮助文本”的步骤。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **不写真实账本**（保持开工时的行数）、**不提交 Git**、**不改已注册产物**（`prd/**`、`drawings/**`、`arch/**`、`docs/plan.milestones.json`）。
2. 允许改：`src/codist/closure.py`、`src/codist/drawing_task.py`、`src/codist/drawing_codes.py`、`docs/DRAWING-CODES.md`、`tests/**`（新增/必要修订）、`dispatch/M4/A3/**`。
3. **不改图纸内容**。若 `#39` 判据会让某张已注册图变红，**停下**写 `dispatch/M4/A3/blocked.md`（列出图/任务/条目/原因），不要改图、不要放宽判据。
4. 不重收口 M1/M2/M3、不写 `milestone.closed`、不改夹具文件内容。
5. 每个新 pwsh：`$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；用 `py -3`；全量 `py -3 -m unittest discover -s tests -t .`。
6. 失败就停：`blocked.md` + `DONE.md` 记 `status: blocked`。

## 1 夹具隔离（PRE-M4 决策 (b)）

事实：`tests/fixtures/{close-cycle,amend-cycle,scope-change}` 被**图纸步骤**写脏，不是测试。根因是
`closure._needs_isolation(argv)` 只隔离 `ledger rotate`（无 `--root`）与含 `--write` 的命令；5 条
`drawing amend|close|reopen --root tests/fixtures/...` 没有 `--write`，直接在真实工作树里跑。

修法（**只选 (b)**，0 账本事件）：扩 `_needs_isolation`：当 argv 是
`[sys.executable, "-m", "codist.drawing", "<amend|close|reopen>", ...]` 且带 `--root <path>`，
且 `<path>`（规范化后）落在 `tests/fixtures/` 下时返回 `True`，让 `closure` 在整仓临时副本里执行。

要求：

1. 不改 `_run_command` 的 argv/退出码/输出归一化口径；隔离只用现成的 `_isolated_root`。
2. `--root` 是相对/绝对、正/反斜杠、`..`、大小写都要按**解析后的真实路径**判；解析失败按“不隔离”处理并记录（fail-closed 的“不隔离”不是安全失败，需在测试里锁住解析逻辑）。
3. 不改变 `--write` 与 `ledger rotate` 的既有隔离行为。
4. 单测：`tests/test_closure_isolation.py`——正的 5 条、反的（`--root build/x`、`--root tests/other`、非 drawing 命令、无 `--root`）各至少 1 条；用 `closure._needs_isolation([...])` 直接断言。
5. **端到端收据**（进 `dispatch/M4/A3/logs/`）：
   - 复位夹具：`git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change` + 删 `tests/fixtures/*/drawings/*.rev2.json`；
   - 记录三个夹具目录所有文件的 sha256（`Get-FileHash`）；
   - 连续跑两次 `py -3 -m codist.closure check --milestone M3 --json`；
   - 每次之后：`git status --porcelain -- tests/fixtures` 为空、`git diff --stat -- tests/fixtures` 为空、sha256 与跑前逐文件相同；
   - 记录两次的 `ok` / `gaps` / `event_digest_matches`，并与改动前的 M3 digest（`dispatch/PRE-M4/closure-check-m3.txt` 或账本 seq165 的 `event_digest`）对比。**允许 digest 变化**（隔离改变了执行路径），但必须解释：变化的是哪些证据、是否只是路径/临时目录归一化、有没有内容差异；**不要**为了让 digest 不变而弱化隔离。
   - 注意：`closure check` 只读账本，不写事件；两次都跑完账本行数必须不变。

## 2 `#39` 通用判据（machine run 必须断言内容）

现状：`drawing_task._check_machine_run` 只核 `run` 非空、指向本任务真实 `run.id`、且列入 evidence；
不判这条 run 是否“会断言内容”。已知反例：`{python} -m codist.drawing --help` 退出 0 但不进业务路径。

判据（本轮口径，写进 `docs/DRAWING-CODES.md`）：

- 仅对 `expected[].kind == "machine"` 且绑定到的 step `expect_exit == 0`（green）判：
  - 允许：`-m unittest` / `-m pytest`（测试运行器，断言在测试里）；或 `-m codist.<module> <subcommand>`，`subcommand` 不是 `--help/-h/--version`（检查器，断言在检查器输出里）。
  - 拒绝：`--help/-h/--version`；`-m codist.<module>` **裸模块**（无 subcommand）；无法解析的 argv。
- `expect_exit != 0`（red）**不判**：负例本来就用退出码 + `assert` 文本证明拒绝行为；保持既有 12 图不返工。
- 新码 `E_MACHINE_RUN_NOT_ASSERTING`（或等价，命名统一即可），进 `drawing_codes` 闭集，带可执行 fix；`docs/DRAWING-CODES.md` 同步（`tests/test_drawing_codes_have_fix.py` 会比对）。
- 测试 `tests/test_machine_run_assert.py`：green `--help`/裸模块/`--version` 各拒；green unittest/`codist.x check` 各过；red `--help` 不判；**变异测试**：抽掉判据函数（monkeypatch 成恒真/直接删）后该码消失。
- 回归：12 张已注册图 `py -3 -m codist.drawing check --stage list drawings/DRW-*.md` 全部 exit 0；若有一张红，**停**并报 blocked（不要改图、不要放宽判据）。
- 若 `tests/` 里已有 drawing 的 `expected` 反面夹具会用 `--help` 且是 green，按“判据正确、夹具该改”处理？**不行**——夹具是测试输入，允许改测试夹具（`tests/fixtures/**` 除三个一次性夹具外）；改之前先确认它不是已注册图纸的引用对象。

## 3 codex 评审

1. `dispatch/M4/A3/codex-task.md`：自包含；重点判：
   - 隔离是否真的不写工作树（argv/root 解析、符号链接/`..` 边界）；
   - `#39` 是否可绕过（`--help` 换个顺序、`-m codist.x -h`、`python -m codist.x` 裸模块、非 sys.executable 的 argv）；
   - 回归是否真跑（12 图 + 两次 closure + 全量）；
   - 是否有测试“假绿”（断言太松、只测函数不测路径）。
2. 命令：
   ```text
   Get-Content dispatch/M4/A3/codex-task.md -Raw -Encoding UTF8 |
     codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A3/codex.md -
   ```
   每轮存档 `codex-round<N>.md`；配额 403 停。
3. 到 `P0=0 / P1=0`；P2 逐条处置（修/记 owner+到期）。

## 4 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `src/codist/closure.py`、`src/codist/drawing_task.py`、`src/codist/drawing_codes.py` | 单测 + 回归 |
| 2 | `docs/DRAWING-CODES.md` | 新码 + fix；投影测试过 |
| 3 | `tests/test_closure_isolation.py`、`tests/test_machine_run_assert.py` | 正/反/变异 |
| 4 | `dispatch/M4/A3/logs/*.txt` | 两次 closure + 12 图 + 全量 + sha256 |
| 5 | `dispatch/M4/A3/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |
| 6 | `dispatch/M4/A3/report.md` / `DONE.md` | 督导可逐条复跑 |

## 5 汇报

`report.md`：结论；改动文件；隔离前后的 fixture 哈希对比；两次 closure 的 `ok/gaps/event_digest_matches` 与 digest 变化解释；12 图回归；`#39` 判据与码；全量测试数；账本行数（必须与开工时相同）；codex 轮次；风险/未完成；明确“未写账本、未提交、未改已注册产物”。

## 6 明确不做

- 不改图纸、不重收口任何里程碑、不写 `milestone.closed`。
- 不做 (a) 方案（不改图纸步骤）、不做 B3 四档语义（M5）、不做评审机器化（M5）。
- 不放宽 `#39` 判据来迁就旧图；不为通过而改 `drawing_task` 的 `manual`/red 语义。
