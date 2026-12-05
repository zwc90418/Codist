# DRW-0025/T01 独立只读评审（r6：r5 两条 P2 复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。

## 背景

r5 结论 `fail`：P0=0、P1=0、P2=2、P3=0。已修：

1. `check-config --help` 走 `parser.parse_args`，捕获 `SystemExit` 时保留 argparse 退出码：
   `return int(exc.code or 0)`；`check-config --help` 现在退 0、stdout 有帮助文本、stderr 空。
2. 顶层 `-h` / `--help` 不再在 `parse_args` 前直接返回，而是走同一个顶层 parser；
   `doctor._capture_parser("codist.supervisor", ["--help"])` 能截获 parser。
   新增断言：`supervisor --help` 与 `check-config --help` 均退 0、stdout 非空、stderr 空。

## 本轮重点

1. 两条是否真修；`--help` 路径是否仍能让 doctor 截获 parser、零 SKILL_DRIFT。
2. 是否引入新回归：空 argv（退 2）、未知子命令（`E_FIELD_OUT_OF_RANGE`）、
   已知未实现子命令（`not implemented`）、`check-config --json`（退 0 + JSON）、
   缺 `--root` 值（`E_FIELD_OUT_OF_RANGE` + stdout 空）、工作区只读。
3. r3 已确认合同仍成立：`agents_config.py` 400 行整、净增 0；`config.py` 只透传；
   5 码与文档逐字一致；`test_gate_decoupling` 只加增量集；C-01 红为 `AssertionError`。
4. **不要**把冻结治理基线（capability baseline / gate 分类 / ARCH planned）的 8 条红算作代码
   finding；它们已由 `blocked.md` 上报督导。
5. 只报 P0/P1/P2；P3 可选。没有新问题就 `pass`。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/run/01-c01-red.out`
- `dispatch/DRW-0025/T01/run/02e-c02-green.out`
- `dispatch/DRW-0025/T01/run/03d-c03-green.out`
- `dispatch/DRW-0025/T01/run/04d-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05d-c05-green.out`（r6 前版；r6 只改测试断言，不改变生产路径）
- `dispatch/DRW-0025/T01/run/06b-targeted.out`
- `dispatch/DRW-0025/T01/run/07b-arch-check.out`
- `dispatch/DRW-0025/T01/run/09-governance-blockers.out`（背景，不评）
- `git diff -- src/codist/supervisor.py src/codist/supervisor_config.py src/codist/agents_config.py src/codist/config.py src/codist/codes.py tests/test_supervisor_budget.py tests/test_gate_decoupling.py docs/DRAWING-CODES.md`

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
