# DRW-0025/T01 独立只读评审（r5：r4 两条 P2 复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。

## 背景

r4 结论 `fail`：P0=0、P1=0、P2=2、P3=0。已修：

1. `supervisor.py` 现在用**同一个顶层 parser** 解析完整 argv（`run()` 里 `parser = _parser()` →
   `parser.parse_args(self.argv)` → 分发），不再在 `_check_config` 里另建子 parser。
   `doctor._capture_parser("codist.supervisor", ["check-config", "--json"])` 截获顶层 parser 后，
   用完整 argv `parse_known_args` 不再产生 extras。
2. `_Parser` 子类把 argparse 的 `error()` 转成 `_ParserError`；`run()` 捕获后输出
   `E_FIELD_OUT_OF_RANGE: /args: ...` 并退 2，不再只有 usage。缺 `--root` 值的用例已加入
   `test_unknown_subcommand_rejected`：stdout 空、stderr 以 `E_FIELD_OUT_OF_RANGE:` 开头、工作区不变。
   同时新增 `doctor._capture_parser` + `parse_known_args` 的零 extras 断言。

## 本轮重点

1. 上述两条是否真修；特别是：
   - 顶层 parser 是否仍能区分 `check-config` / 未知子命令 / 已知未实现子命令 / 空 argv；
   - `check-config --json` 经 doctor 的 parser 截获后是否零 extras；
   - 缺 `--root` 值是否结构化 `E_FIELD_OUT_OF_RANGE`、stdout 空、退 2。
2. 是否引入新回归：`_parser` 的 `--root` / `--project` / `--json` 选项；未知子命令错误码；
   已实现 `check-config` 的成功 JSON；对工作区只读。
3. r3 已确认的合同仍成立：`agents_config.py` 400 行整、净增 0；`config.py` 只透传；
   5 码与文档逐字一致；`test_gate_decoupling` 只加增量集；C-01 红为 `AssertionError`。
4. **不要**把冻结治理基线（capability baseline / gate 分类 / ARCH planned）的 8 条红算作代码
   finding；它们已由 `blocked.md` 上报督导。
5. 只报 P0/P1/P2；P3 可选。没有新问题就 `pass`。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/run/01-c01-red.out`
- `dispatch/DRW-0025/T01/run/02e-c02-green.out`
- `dispatch/DRW-0025/T01/run/03d-c03-green.out`
- `dispatch/DRW-0025/T01/run/04d-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05d-c05-green.out`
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
