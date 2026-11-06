# A3 评审任务：closure 夹具隔离 + `#39` 通用判据 + 存量 RUN-DEBT 豁免

你是**只读评审**（`-s read-only`）。仓库 `F:\codist`，分支 `main`，开工 `HEAD=ac80ab8`。
本轮是 worker 施工会话，**未提交 Git、未写账本、未改已注册产物**（`prd/**`、
`drawings/DRW-*.md`、`drawings/REGISTRY.json`、`arch/**`、`docs/plan.milestones.json`）。
请只按下面的事实与判据审查，不要改文件、不要运行写盘命令。

## 1. 本轮两件事

### A. `closure check` 不再写脏夹具（PRE-M4 决策 (b)）

根因：`src/codist/closure.py::_needs_isolation` 只隔离 `ledger rotate`（无 `--root`）与含
`--write` 的命令；图纸步骤里的 `drawing amend|close|reopen --root tests/fixtures/...` 没有
`--write`，`closure check` 复跑时直接改真实夹具（账本/产物）。

修法：在 `_needs_isolation(argv, root=None)` 里追加：
`argv == [python, "-m", "codist.drawing", "amend|close|reopen", ...]` 且带 `--root <path>`，
`<path>` 用 `Path.resolve()` 解析后严格落在 `<root>/tests/fixtures/` 之下 → 返回 `True`，
由既有 `_isolated_root` 在整仓临时副本里执行。`--root=PATH` 也识别；多次出现取最后一次
（与 argparse 一致）。解析失败（`OSError/ValueError/RuntimeError`、跨盘）→ `False`（不隔离，
fail-closed）。既有 `--write` 与 `ledger rotate` 行为不变；`_run_command` 的 argv/退出码/
输出归一化口径未改，唯一变化是把 `root` 传给 `_needs_isolation`。

相关文件：`src/codist/closure.py`（`_root_argument` / `_under_fixtures` /
`_drawing_root_is_fixture` / `_needs_isolation`，以及 `_run_command` 一行调用）。

### B. `#39` 通用判据 + 3 条枚举豁免

判据（`src/codist/drawing_task.py::machine_cmd_verdict`）：
只对 `expected[].kind == "machine"` 且其绑定 run `expect_exit == 0` 的证据判。允许
`-m unittest` / `-m pytest`，或 `-m codist.<module> <任意非 help 参数>`（`--check`/`--stdout`
算参数）；拒绝任何位置出现 `--help` / `-h` / `--version`、裸 `-m codist.<module>`、无法解析的
argv。`expect_exit != 0` 不判。新码 `E_MACHINE_RUN_NOT_ASSERTING`，finding 的 path 指向
真实步骤 `/tasks/<n>/steps/<i>/run/cmd`。

存量恰好 3 条命中（由 `dispatch/M4/A3/enumerate_39.py` 与独立复核确认）：

| drawing | rev | task | expected | run | cmd |
|---|---|---|---|---|---|
| DRW-0005 | 5 | T05 | X-03 | C-03 | `{python} -m codist.closure --help` |
| DRW-0005 | 5 | T05 | X-05 | C-05 | `{python} -m codist.doctor` |
| DRW-0007 | 3 | T07 | X-02 | C-02 | `{python} -m codist.claims --help` |

不改图纸，用新文件 `drawings/RUN-DEBT.json`（schema `codist/run-debt@1`，owner supervisor，
due 2026-12-31）逐条枚举。逻辑在 `src/codist/run_debt.py`：

- 豁免身份 `(drawing, rev, task, run, cmd)` **逐字段全等**；没有通配符，rev 漂移即失效；
- `today > due` 时对匹配条目报 `E_RUN_DEBT_EXPIRED`（green 也红）；`today` 可注入，
  测试用固定日期；到期当天仍可用；
- 文件自身 fail-closed：schema 不对、items 非数组、字段缺失/未知、重复键、`rev` 非正整数、
  `due` 非 `YYYY-MM-DD`、`cmd` 与图内实际 run 不一致 → `E_RUN_DEBT_MALFORMED`；
- `drawing check --stage list/full` 命中豁免时打一行
  `advisory: RUN-DEBT DRW-0005 rev5 T05/C-03: ...`，stdout，非 finding，不改退出码；
  `--json` 时该行走 stderr，保证 stdout 仍是单个 JSON 数组；
- `drawing_checks.run_checks` 把 `root` 与 `advisories` 透传给 `check_task_contracts`；
  `drawing.py::validate_machine/check_file` 收集后由 CLI 打印；`drawing_task` 不猜仓库根。

新码进 `drawing_codes.DRAWING_CODES` 闭集（组 `8.20 运行断言与存量债务（M4.3）`），
`docs/DRAWING-CODES.md` 同步（投影测试逐行比对）。

## 2. 改动文件（全部）

- `src/codist/closure.py`
- `src/codist/drawing_task.py`
- `src/codist/drawing_checks.py`
- `src/codist/drawing_codes.py`
- `src/codist/run_debt.py`（新增）
- `src/codist/drawing.py`（只做 `advisories` 透传与 CLI 打印）
- `drawings/RUN-DEBT.json`（新增，3 条）
- `docs/DRAWING-CODES.md`
- `tests/test_closure_isolation.py`（新增，正向 7 条 + 反向 12 条）
- `tests/test_machine_run_assert.py`（新增，拒绝/允许/red 不判/变异）
- `tests/test_run_debt.py`（新增，豁免/rev/cmd/到期边界/malformed/CLI advisory）
- `tests/test_code_capability_trace.py`（只改冻结摘要常量）
- `docs/capability-baseline.json`（**请重点判**：新增 3 个码后 REQ-63 的仓库级能力棘轮要求
  同步基线；该文件不是已注册产物，但不在派工“允许改”清单里。选择是“保持现有测试真实”
  而不是把新码挪出闭集。冻结摘要同步改在测试常量里。是否接受？）

## 3. 已跑的收据（`dispatch/M4/A3/logs/`）

- `fixture-sha256-before.txt` / `after-run1.txt` / `after-run2.txt`：三个夹具 158 个文件，
  两次 `closure check` 前后逐文件 sha256 完全一致（`Compare-Object` 无差异）；
- `closure-check-m3-run1.json` / `run2.json`：两次均 `exit=0`，`ok=true`，`gaps=0`，
  `self_skipped=[]`，`event_digest_matches=true`，`digest=eb628d84...` 与账本 seq165
  一致；`content_digest=3dcc480e...`；counts 17 REQ / 19 AC / 64 任务证据；
- 两次跑完 `git status --porcelain -- tests/fixtures` 为空、`git diff --stat -- tests/fixtures`
  为空、账本仍 174 行（账本 sha256 未变）；
- `closure-isolation-verdicts.txt`：13 张图里实际有 **7** 条 `drawing amend|close|reopen
  --root tests/fixtures/...` run（派工文字写 5 条，实测 7 条，去重后 less），逐条
  `isolated=True`；
- `drawing-13-list.txt`：13 张已注册图 `--stage list` 全部 exit 0；
- `drawing-0014-full.txt`：`--stage full` exit 0；
- `full-suite.txt`：`py -3 -m unittest discover -s tests -t .` → `Ran 2094 tests ... OK`
  （基线 2035 + 新增 59）。

## 4. 请重点判（按 P0/P1/P2）

1. **隔离是否真的不写工作树**：`--root` 解析（相对/绝对/`--root=`/`..`/大小写/符号链接/
   解析失败方向）、`argv[0]` 是否必须 `sys.executable`、`_run_command` 是否仍用副本 root 执行；
   `tests/test_closure_isolation.py` 是否锁住了边界，还是只测 happy path。
2. **`#39` 是否可绕过**：`-m codist.x -h`、`-h`/`--version` 换位置、`-m codist.x -- --help`、
   `-m codist.x check --help`、`python -m codist.x`（非 `{python}`）、裸模块、`py -3 -m ...`、
   `-m codist.x --check` 是否按预期允许；finding 路径是否指向真实步骤。
3. **豁免是否可滥用**：无通配符、rev 漂移、cmd 漂移、改 debt 文件即放行、重复键、
   task/run 不存在、到期后仍绿、到期当天/次日边界；`today` 是否真的可注入。
4. **回归是否真跑**：两次 closure（夹具哈希 + 账本行数）、13 图 list、DRW-0014 full、
   全量 2094；日志与 JSON 是否对得上，有没有“跑一次然后复制输出”。
5. **测试是否假绿**：断言是否太松（只看 code 不看 path/message）、只测函数不测 CLI 路径、
   变异测试是否真的能让码消失、advisory 是否只在命中时出现。
6. **边界/风格**：新码是否都在闭集与文档投影里；`E_RUN_DEBT_MALFORMED` 的 path 是否可定位；
   `--json` 时 advisory 走 stderr 是否是合理取舍；`docs/capability-baseline.json` 的改动
   是否可接受。

## 5. 输出要求

只输出评审结论，不要写文件。按下面结构：

```text
P0: <数量>
P1: <数量>
P2: <数量>
结论: ACCEPT / CHANGES

[P0-1] 文件:行 — 问题 — 为什么是 P0 — 建议修法
...
[P1-1] ...
...
[P2-1] ...
```

P0/P1 必须给到具体文件与行为；不要用“建议加强测试”这类无法执行的结论。若你认为
某项是误报，请说明依据（引用文件/测试名）。
