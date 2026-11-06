# A3 施工报告：夹具隔离 + `#39` 通用判据 + 存量豁免

## 结论

两项都落地，回归全绿，codex 复审 `P0=0 / P1=0 / P2=0`（ACCEPT）。

- `closure check --milestone M3 --json` 连跑两次：`ok=true`、`gaps=0`、
  `event_digest_matches=true`，三个夹具 **158 个文件哈希逐文件不变**，账本仍 **174 行**；
- `#39` 新判据命中存量恰好 3 条，全部由 `drawings/RUN-DEBT.json` 逐字段枚举豁免；
- 13 张已注册图 `--stage list` 全 0，DRW-0014 `--stage full` 0；
- 全量 `py -3 -m unittest discover -s tests -t .`：**Ran 2104 tests ... OK**。

**未写账本、未提交 Git、未改已注册产物**（`prd/**`、`drawings/DRW-*.md`、
`drawings/REGISTRY.json`、`arch/**`、`docs/plan.milestones.json` 无 diff）。

## 改动文件

| 文件 | 内容 |
|---|---|
| `src/codist/closure.py` | `_needs_isolation` 纳入 drawing mutator + fixtures；绝对/相对/`--root=`/`..`/大小写按真实路径判；隔离执行前把绝对路径重映射进副本 |
| `src/codist/drawing_task.py` | `machine_cmd_verdict` 判据；RUN-DEBT 加载/校验/到期/豁免/advisory 接入 |
| `src/codist/run_debt.py`（新） | `codist/run-debt@1` 加载、严格校验、查询、到期、advisory |
| `src/codist/drawing_checks.py` | 只透传 `root` 与 `advisories` |
| `src/codist/drawing_codes.py` | 三个新码进闭集（§8.20） |
| `src/codist/drawing.py` | `validate_machine/check_file` 收集 advisory，CLI 打印 |
| `drawings/RUN-DEBT.json`（新） | 3 条存量豁免，owner=supervisor，due=2026-12-31 |
| `docs/DRAWING-CODES.md` | §8.20 三行 + 判据/豁免说明 |
| `docs/capability-baseline.json` | REQ-63 库存同步 3 个新码（见“风险”） |
| `tests/test_closure_isolation.py`（新） | 正向/反向/执行层重映射，26 条 |
| `tests/test_machine_run_assert.py`（新） | 拒绝/允许/red 不判/变异，23 条 |
| `tests/test_run_debt.py`（新） | 豁免/rev/cmd/到期边界/malformed/CLI，20 条 |
| `tests/test_code_capability_trace.py` | 只改冻结摘要常量（`743fa4d4...`，320 条） |

`dispatch/M4/dispatch.md`（1 行）与 `dispatch/M4/session_status.py`（未跟踪）是督导在本轮开始后
写入的，**不是本轮改动**，未触碰。

## 夹具前后哈希

三个夹具目录共 **158 个文件**，`Get-FileHash SHA256` 逐文件清单：

- `logs/fixture-sha256-before.txt`
- `logs/fixture-sha256-after-run1.txt`
- `logs/fixture-sha256-after-run2.txt`

三份清单逐字节相同（清单文件本身 sha256 `66970e6d...`）；两次跑完
`git status --porcelain -- tests/fixtures` 与 `git diff --stat -- tests/fixtures` 均为空。
复位命令已执行：`git checkout -- tests/fixtures/{close-cycle,amend-cycle,scope-change}`
并删除残留 `*.rev2.json`（实际没有残留）。

## 两次 closure 与 digest

| 次 | exit | ok | gaps | event_digest_matches | digest | content_digest |
|---|---|---|---|---|---|---|
| run1 | 0 | true | 0 | true | `eb628d84...` | `3dcc480e...` |
| run2 | 0 | true | 0 | true | `eb628d84...` | `3dcc480e...` |

`eb628d84...` 与账本 seq165 的 `evidence_digest`、`dispatch/PRE-M4/closure-check-m3.txt`
完全一致；counts 仍 17 REQ / 19 AC / 64 任务证据，`self_skipped=[]`。

**digest 没有变化**，所以不需要解释“变化了哪些证据”：隔离只是把命令放到整仓临时副本，
`_strip_temp` 本来就把临时根归一为 `<root>`；本轮 7 条 drawing mutator 又都使用相对
`--root`，重映射绝对路径不影响它们的 argv。没有为了 digest 不变而弱化隔离——相反，
新增了“绝对 `--root`/绝对图纸路径映射进副本”的执行层修复与测试。

账本：两次前后均 **174 行**，`ledger/current.jsonl` sha256
`BC18258A93F40FD600DC45008DDE7C5075D7D16DBE4CC8B4986DCF2DD8C41617` 未变（与 HEAD 一致）。

## 13 图回归

- `logs/drawing-13-list.txt`：13 张全部 `exit=0`；DRW-0005 打 2 行 advisory、
  DRW-0007 打 1 行 advisory，退出码仍 0；
- `logs/drawing-0014-full.txt`：DRW-0014 `--stage full` exit 0；
- `logs/closure-isolation-verdicts.txt`：13 张图里实际有 **7** 条 drawing mutator run
  （派工文字写 5 条；去重后是 close/reopen/amend 的组合），逐条 `isolated=True`。

## `#39` 判据与三个新码

只判 `expected[].kind == "machine"` 且绑定 run `expect_exit == 0`：

- 允许 `-m unittest` / `-m pytest`（但 `--help`/`-h`/`--version` 仍拒，已补反例）、
  `-m codist.<module> <非 help 参数>`（`check`、`--check`、`--stdout` 都算）；
- 拒绝任何位置的 help/version（含 `check --help`、`-- --help`）、裸模块、无法解析 argv；
- red（`expect_exit != 0`）不判。

新码（`docs/DRAWING-CODES.md` §8.20 同步，闭集投影测试过）：

| 码 | 触发 |
|---|---|
| `E_MACHINE_RUN_NOT_ASSERTING` | green machine run 只跑 help/version、裸模块或解析不了 |
| `E_RUN_DEBT_EXPIRED` | `today > due`，命中的债务条目即使 green 也红 |
| `E_RUN_DEBT_MALFORMED` | schema/owner/due/items 形状坏、重复 JSON 成员、未知字段、重复身份、`rev` 非正整数、cmd 与图内 run 不一致 |

finding path：`/tasks/<n>/steps/<i>/run/cmd`（新判据）与
`drawings/RUN-DEBT.json#/items/<i>/...`（债务）。

## 豁免 3 条与到期行为

`drawings/RUN-DEBT.json` 只列 3 条（DRW-0005 C-03/C-05、DRW-0007 C-02），身份
`(drawing, rev, task, run, cmd)` 逐字段全等；无通配符，rev 或 cmd 漂移即不豁免。
豁免只在 `drawing check --stage list/full` 打一行
`advisory: RUN-DEBT DRW-0005 rev5 T05/C-03: ...`（stdout，非 finding，不改退出码；
`--json` 时走 stderr 以保持 stdout 是单个 JSON 数组，codex 已接受该取舍）。

到期当天（2026-12-31）仍可用；次日 `today > due` 报 `E_RUN_DEBT_EXPIRED`。测试用注入的
固定 `today` 验证“当天不红、次日红”；CLI 集成测试也把 `date.today()` 固定在到期当天，
不依赖墙钟。

## 测试与收据

- 全量：`logs/full-suite.txt`，**Ran 2104 tests ... OK**（基线 2035 + 新增 69）；
- 新增三组：`tests.test_closure_isolation`（26）、`tests.test_machine_run_assert`（23）、
  `tests.test_run_debt`（20），含反例、变异测试、CLI 路径与执行层子进程测试；
- codex：`codex-round1.md`（P0=0/P1=4/P2=1，CHANGES）→ 修复 P1-1..P1-3、P2-1，P1-4 以机器
  事实复核 → `codex-round2.md` / `codex.md`（P0=0/P1=0/P2=0，ACCEPT）。

## 风险 / 未完成

1. `docs/capability-baseline.json` 不在派工“允许改”清单里，但 REQ-63 的冻结库存测试要求
   新增码同步基线；本轮同步了 3 条并更新冻结摘要，`claimed_by=REQ-23/REQ-25` 均通过
   `capability_claim_issues`。codex 第 2 轮已接受并把“清单遗漏”记为督导知悉；**请督导在
   收口时确认这一处**。若督导不接受，唯一替代是让全量测试红或把新码挪出闭集，均不可取。
2. 隔离只识别 `sys.executable`（派工 §1 的明确形式）；图纸步骤都写 `{python}`，所以成立，
   但字面量 `python -m ...` 不会被隔离。未扩大识别范围，避免改变既有口径。
3. `--json` 的 advisory 走 stderr；普通 stdout 仍是 `advisory:` 行，符合“非 finding、不改退出码”。
4. 派工写 5 条夹具写命令，实测 7 条（含重复 close/reopen）；全部隔离，未新增豁免。
5. 两次 closure 的 JSON 完全相同是确定性输出，不代表只跑一次；两次运行有独立的时间与
   `git status`/哈希检查记录。

## 复跑

```text
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'
py -3 -m unittest discover -s tests -t .
py -3 -m codist.closure check --milestone M3 --json
py -3 -m codist.drawing check --stage list drawings/DRW-0001.md   # 13 张逐个
py -3 -m codist.drawing check --stage full drawings/DRW-0014.md
```

夹具复位后哈希见 `dispatch/M4/A3/logs/fixture-sha256-before.txt`；两次 closure 后应保持
同一清单，账本仍 174 行。
