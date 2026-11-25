# DRW-0025/T01 独立只读评审（r4：最终代码复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。

## 背景

r3 结论 `pass`（P0=0、P1=0、P2=0）。r3 之后只做了一处允许文件内的改动，用于消除全量套件里的
`tests.test_skills_inventory.SkillDrift.test_c18_every_cli_module_yields_a_parser`：

- `src/codist/supervisor.py` 增加模块级 `_parser()`（六个子命令的 argparse 骨架）；
  `SupervisorCli.run()` 在 `argv` 为空时调用 `parser.parse_args([])` 让 `doctor._capture_parser`
  能截获 parser，其余分支（未知子命令、`check-config`、已知未实现子命令）行为不变。
- 该单测已复跑通过（`test_c18...` OK）。

**本轮只评代码/测试**。全量套件当前仍有 8 条红，是冻结的治理基线（capability baseline / gate 分类 /
ARCH planned 模块）缺口，已由 `blocked.md` 上报督导，**不要把它们算作代码 finding**；
但如果你发现代码本身确有 P0/P1/P2，照报。

## 被评对象

- `src/codist/supervisor.py`（最终版，含 `_parser`）
- `src/codist/supervisor_config.py`
- `src/codist/agents_config.py`（400 行整、净增 0）
- `src/codist/config.py`
- `src/codist/codes.py` + `docs/DRAWING-CODES.md`
- `tests/test_supervisor_budget.py`
- `tests/test_gate_decoupling.py`（只加 `M9_SUPERVISOR_CODES`，`PRE_T1_*` 未改）

## 本轮重点

1. `_parser()` 新增后，空 `argv` / 未知子命令 / `check-config --json` / 已知未实现子命令的退出码、
   stdout/stderr、是否写工作区是否仍符合 T01 合同。
2. `_parser()` 是否是真实可用的骨架（不是只为测试返回一个空 parser），是否引入重复解析或假成功。
3. r3 已确认的合同是否仍成立：`agents_config.py` 400 行；`config.py` 只透传；5 码与文档逐字一致；
   `test_gate_decoupling` 只加增量集；C-01 红为 `AssertionError`。
4. 只报 P0/P1/P2；P3 可选。没有新问题就 `pass`。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/run/01-c01-red.out`
- `dispatch/DRW-0025/T01/run/02d-c02-green.out`
- `dispatch/DRW-0025/T01/run/03c-c03-green.out`
- `dispatch/DRW-0025/T01/run/04c-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05c-c05-green.out`
- `dispatch/DRW-0025/T01/run/06b-targeted.out`
- `dispatch/DRW-0025/T01/run/07b-arch-check.out`
- `dispatch/DRW-0025/T01/run/09-governance-blockers.out`（仅为背景，不评）
- `git diff -- src/codist/supervisor.py src/codist/supervisor_config.py src/codist/agents_config.py src/codist/config.py src/codist/codes.py tests/test_supervisor_budget.py tests/test_gate_decoupling.py docs/DRAWING-CODES.md`

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
