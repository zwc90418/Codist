root agent idle; waiting up to 1h0m0s for 1 background task(s)
正在运行 `py -X utf8 -m unittest tests.test_supervisor_wake` 并落盘 `run/42-supervisor-wake.out` 与 `gates.log`，等待完成。
已完成裁定 R7（T05）：新增同输出路径、异命令（`C-02`）、`exit=0` 的 `gates.log` 反例测试，`py -X utf8 -m unittest tests.test_supervisor_wake` 全部 24 项通过（`exit=0`），证据与回执已落盘；未改现有用例、未碰 `src/codist/supervisor_wake.py`、未发起自评审、未写 Git。

### 改动与证据

| 项 | 位置 | 说明 |
|---|---|---|
| 新增用例 | [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L349-L369) | 在 `DirectDispatch` 新增 `test_red_evidence_same_path_other_command_rejected`：保留合法 `.out`、`report.md` 行与收据，将 `gates.log` 置为同路径 `out=run/01-C-01.out`、命令列 `C-02`、`exit=0` 的单行，断言 tick 返回 `action="wake"`、`trigger="red_evidence_missing"`，唤醒包目标为 `TARGET`，且不产生 `task.completed` / `task.accepted`。未修改既有测试与夹具。 |
| 验证证据 | [42-supervisor-wake.out](file:///F:/codist/dispatch/DRW-0025/T05/run/42-supervisor-wake.out) | `py -X utf8 -m unittest tests.test_supervisor_wake`，`exit=0`（24 项通过），SHA-256 `6294812676c6c54c5f67af2309fceaa4a7b633be2b26cbdb291aa9568a6bac47`；已由工具追加至 [gates.log](file:///F:/codist/dispatch/DRW-0025/T05/run/gates.log#L20)（前缀 `t05-r7`）。 |
| 回执更新 | [report.md](file:///F:/codist/dispatch/DRW-0025/T05/report.md#L105) | 已追加「评审 R5 处置：补同路径异命令反例」及证据哈希。 |

### 风险提示（供督导决策，本轮未越权修改）

- [review-r6.md](file:///F:/codist/dispatch/DRW-0025/T05/review-r6.md#L3) 实际给出的静态反例是**同路径、第三列改为 `other-command`、但退出码仍为 `exit=1`**（与 `expect_exit` 相同）。当前 [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L79) 用 `id_pat.search(out_rel) or out_rel in report_outs or (...)` 收录日志行，未校验 `parts[2] == gate["cmd"]`，因此 `exit=0` 会因退出码不符被拒，但 `exit=1` 仍会被放行。
- 因 `src/codist/supervisor_wake.py` 不在本轮 `write=tests/test_supervisor_wake.py` 白名单内且 R7 明确指定「只做一件事、退出码写 0」，本轮未改实现；若下一轮复审仍卡在 `review-r6.md:3` 的 `exit=1` 反例，建议单开一行实现修补（要求 `gates.log` 命令列匹配 `gate["cmd"]`）并补 `exit=1` 反例。
