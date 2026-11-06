# A3 施工派工：夹具隔离 + `#39` 通用判据 + 存量豁免（worker 会话）

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> 开工先实测：`git rev-parse --short HEAD`（应为 `ebc8ab1` 或其后的督导提交）、账本行数
> （应为 **174**，M4 已收口）、全量测试数（应为 **2035**）、`git status --porcelain` 为空。
> 本轮两件事：① `closure check` 不再写脏 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`；
> ② 落地 `#39` 通用判据——`expected[].kind=machine` 且 green 的 run 不得只绑 `--help`/`--version`/
> 裸模块；**存量 3 条例外走枚举豁免文件**（见 §2），不是按时间一刀切。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **不写真实账本**（保持开工时的行数 174）、**不提交 Git**、**不改已注册产物**
   （`prd/**`、`drawings/DRW-*.md`、`drawings/REGISTRY.json`、`arch/**`、`docs/plan.milestones.json`）。
2. 允许改：`src/codist/closure.py`、`src/codist/drawing_task.py`、`src/codist/drawing_codes.py`、
   `src/codist/drawing_checks.py`（只透传 `root`）、新增 `src/codist/run_debt.py`、新增
   `drawings/RUN-DEBT.json`、`docs/DRAWING-CODES.md`、`tests/**`（新增/必要修订）、`dispatch/M4/A3/**`。
3. **不改任何图纸正文**，也不改 `drawings/REGISTRY.json`。若新判据让 13 张已注册图中**任何一张**
   除 §2 枚举的 3 条外还变红，**停下**写 `dispatch/M4/A3/blocked.md`（图/任务/run/原因），
   不要改图、不要扩豁免。
4. 不重收口 M1/M2/M3、不写 `milestone.closed`、不改夹具文件内容。
5. 每个新 pwsh：`$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；用 `py -3`；
   全量 `py -3 -m unittest discover -s tests -t .`。
6. 失败就停：`blocked.md` + `DONE.md` 记 `status: blocked`。

## 1 夹具隔离（PRE-M4 决策 (b)，0 账本事件）

事实：`tests/fixtures/{close-cycle,amend-cycle,scope-change}` 被**图纸步骤**写脏，不是测试。
根因是 `closure._needs_isolation(argv)` 只隔离 `ledger rotate`（无 `--root`）与含 `--write` 的命令；
5 条 `drawing amend|close|reopen --root tests/fixtures/...` 没有 `--write`，直接在真实工作树里跑。

修法（**只选 (b)**）：

1. 扩 `_needs_isolation`：当 argv 是 `[sys.executable, "-m", "codist.drawing", "<amend|close|reopen>", ...]`
   且带 `--root <path>`，且 `<path>`（`Path.resolve()` 后）落在 `tests/fixtures/` 下时返回 `True`，
   让 `closure` 在整仓临时副本里执行。
2. 不改 `_run_command` 的 argv/退出码/输出归一化口径；隔离只用现成的 `_isolated_root`。
3. `--root` 是相对/绝对、正/反斜杠、`..`、大小写都按**解析后的真实路径**判；解析失败按“不隔离”
   处理（fail-closed：宁可不隔离也不误隔离外部路径），解析逻辑要用测试锁住。
4. 不改变 `--write` 与 `ledger rotate` 的既有隔离行为。
5. 单测 `tests/test_closure_isolation.py`：正的 5 条（`close-cycle`/`amend-cycle`/`scope-change`
   的 amend/close/reopen 组合，覆盖相对路径与 `..`）与反的至少 3 条（`--root build/x`、
   `--root tests/other`、非 drawing 命令、无 `--root` 各至少 1 条）；直接断言 `_needs_isolation([...])`。
6. **端到端收据**（进 `dispatch/M4/A3/logs/`）：
   - 复位夹具：`git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change`
     + 删 `tests/fixtures/*/drawings/*.rev2.json`；
   - 记录三个夹具目录所有文件的 sha256（`Get-FileHash`）；
   - 连续跑两次 `py -3 -m codist.closure check --milestone M3 --json`；
   - 每次之后：`git status --porcelain -- tests/fixtures` 为空、`git diff --stat -- tests/fixtures` 为空、
     sha256 与跑前逐文件相同；
   - 记录两次的 `ok` / `gaps` / `event_digest_matches`，并与改动前的 M3 digest 对比
     （`dispatch/PRE-M4/closure-check-m3.txt` 或账本 seq165 的 `event_digest`）。
     **允许 digest 变化**，但必须解释变化的是哪些证据、是否只是路径/临时目录归一化；
     **不要**为了让 digest 不变而弱化隔离；
   - `closure check` 只读账本；两次跑完账本行数必须仍是 174。

## 2 `#39` 通用判据 + 存量枚举豁免

### 2.1 判据

只对 `expected[].kind == "machine"` 且其绑定的 `steps[].run.expect_exit == 0`（green）的 run 判：

- **允许**：`-m unittest` / `-m pytest`（断言在测试里）；或 `-m codist.<module> <subcommand>`
  且 `subcommand` 不是 `--help` / `-h` / `--version`（断言在检查器输出里）。
- **拒绝**：`--help` / `-h` / `--version`；`-m codist.<module>` **裸模块**（无 subcommand）；
  无法解析的 argv。
- `expect_exit != 0`（red）**不判**：负例本来就用退出码 + `assert` 文本证明拒绝行为。
- 新码 `E_MACHINE_RUN_NOT_ASSERTING`，进 `drawing_codes` 闭集，带可执行 fix；
  `docs/DRAWING-CODES.md` 同步（`tests/test_drawing_codes_have_fix.py` 会比对）。
- 测试 `tests/test_machine_run_assert.py`：green `--help`/裸模块/`--version` 各拒；green
  `unittest`/`codist.x check` 各过；red `--help` 不判；**变异测试**：monkeypatch 判据为恒真后该码消失。

### 2.2 存量豁免（本题唯一允许的放宽）

13 张图里恰好 3 条会命中，已由督导逐条枚举（`dispatch/M4/A3/enumerate_39.py` 的输出）：

| drawing | rev | task | expected | run | cmd | why |
|---|---|---|---|---|---|---|
| DRW-0005 | 5 | T05 | X-03 | C-03 | `{python} -m codist.closure --help` | help-flag |
| DRW-0005 | 5 | T05 | X-05 | C-05 | `{python} -m codist.doctor` | bare-module |
| DRW-0007 | 3 | T07 | X-02 | C-02 | `{python} -m codist.claims --help` | help-flag |

实现要求：

1. 新文件 `drawings/RUN-DEBT.json`，schema `codist/run-debt@1`，形状（字段名可微调，但必须
   机器可判、无通配符）：
   ```json
   {
     "schema": "codist/run-debt@1",
     "owner": "supervisor",
     "due": "2026-12-31",
     "items": [
       {"drawing": "DRW-0005", "rev": 5, "task": "T05", "run": "C-03", "expected": "X-03",
        "cmd": "{python} -m codist.closure --help", "reason": "...", "target_milestone": "M5"}
     ]
   }
   ```
2. 豁免**只**抑制 §2.1 的 `E_MACHINE_RUN_NOT_ASSERTING`，且必须 `(drawing, rev, task, run, cmd)`
   **逐字段全等**；`rev` 不匹配（图升版）→ 不豁免。
3. 到期强制：`today > due` 时对该条报新码 `E_RUN_DEBT_EXPIRED`（green 也红），并带 fix；
   日期取可注入参数（测试传固定日期，不读真实时钟不确定性）。
4. `drawing check --stage list/full` 对命中豁免的条目**打一行 advisory**（stdout，非 finding，
   不影响退出码），形如 `advisory: RUN-DEBT DRW-0005 rev5 T05/C-03: ...`；测试断言有/无。
5. `RUN-DEBT.json` 自身校验（fail-closed）：schema 不对、items 非数组、字段缺失、重复键、
   `rev` 非正整数、`due` 非 `YYYY-MM-DD`、`cmd` 与图内实际 run 不一致 → 新码
   `E_RUN_DEBT_MALFORMED`（写清单条 path 与原因）。
6. `run_debt` 逻辑单独成模块 `src/codist/run_debt.py`（加载/校验/查询/到期），
   由 `drawing_task` 调用；`check_task_contracts` 需要 `root` 时从 `drawing_checks.run_checks`
   透传（那里已有 `root` 参数），不要让 `drawing_task` 自己猜仓库根。
7. 测试 `tests/test_run_debt.py`：3 条正豁免（advisory 出现、无 error）、rev 不匹配 → 红、
   cmd 不匹配 → 红（`E_RUN_DEBT_MALFORMED`）、过期 → `E_RUN_DEBT_EXPIRED`、
   缺字段/重复键 → malformed、`due` 边界（当天不红、次日红）。

### 2.3 回归

- 13 张已注册图 `py -3 -m codist.drawing check --stage list drawings/DRW-*.md` 全部 exit 0；
  `--stage full` 对 DRW-0014 也 0；任何一张红即停并报 blocked（**不要**改图、不要扩豁免）。
- `py -3 -m unittest discover -s tests -t .` 全绿（含既有测试）。
- 账本仍 174。

## 3 codex 评审

1. `dispatch/M4/A3/codex-task.md`：自包含；重点判：
   - 隔离是否真的不写工作树（argv/root 解析、符号链接/`..` 边界、解析失败方向）；
   - `#39` 是否可绕过（`-m codist.x -h`、`python -m codist.x` 裸模块、非 sys.executable 的 argv、
     `--help` 换顺序、`-m codist.x -- --help`）；
   - 豁免是否可被滥用（通配、rev 漂移、cmd 漂移、改 debt 文件即放行）；
   - 回归是否真跑（13 图 + 两次 closure + 全量）；
   - 是否有测试“假绿”（断言太松、只测函数不测路径）。
2. 命令：
   ```text
   Get-Content dispatch/M4/A3/codex-task.md -Raw -Encoding UTF8 |
     codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A3/codex.md -
   ```
   每轮存档 `codex-round<N>.md`；配额 403 停；**codex 输出文件没出来前不得写 DONE.md**。
3. 到 `P0=0 / P1=0`；P2 逐条处置（修 / 记 owner+到期）。

## 4 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `src/codist/closure.py`、`drawing_task.py`、`drawing_checks.py`、`drawing_codes.py`、新增 `run_debt.py` | 单测 + 回归 |
| 2 | `drawings/RUN-DEBT.json`（3 条，due 2026-12-31） | 自身校验 + 到期码 |
| 3 | `docs/DRAWING-CODES.md` | 新码 + fix + 豁免说明；投影测试过 |
| 4 | `tests/test_closure_isolation.py`、`tests/test_machine_run_assert.py`、`tests/test_run_debt.py` | 正/反/变异 |
| 5 | `dispatch/M4/A3/logs/*.txt` | 两次 closure + 13 图 + 全量 + sha256 |
| 6 | `dispatch/M4/A3/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |
| 7 | `dispatch/M4/A3/report.md` / `DONE.md` | 督导可逐条复跑 |

## 5 汇报

`report.md`：结论；改动文件；夹具前后哈希对比；两次 closure 的 `ok/gaps/event_digest_matches`
与 digest 变化解释；13 图回归；`#39` 判据与两个新码；豁免 3 条与到期行为；全量测试数；
账本行数（必须仍为 174）；codex 轮次；风险/未完成；明确“未写账本、未提交、未改已注册产物”。

## 6 明确不做

- 不改图纸、不重收口任何里程碑、不写 `milestone.closed`。
- 不做 (a) 方案（不改图纸步骤）、不做 A5 收据补记、不做 B3 四档语义、不做评审机器化（均另轮）。
- 不放宽 `#39` 来迁就旧图；除 §2.2 的 3 条外不新增任何豁免。
