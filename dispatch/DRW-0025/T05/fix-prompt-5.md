<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=tests/test_supervisor_wake.py -->

# 裁定 R7（T05）：补一个测试变体（同路径、不同命令的 gates.log 行）

复审 r6（`dispatch/DRW-0025/T05/review-r6.md`）已逐行确认实现正确：
`_out_actual_exit` 重名即 `None`、`err or not report_recs or not log_recs` 拒、`actual is None/0/!=expect` 拒。
唯一剩下的一条是**测试覆盖**：现有的 `no_gates_log_line` 用例保留的是**另一输出路径、退出码 0** 的行，
没有覆盖「**同一输出路径、命令 id 不同**」这种"看起来有 log 行、其实没有本门禁调用记录"的反例。

## 只做一件事

在 `tests/test_supervisor_wake.py` 里新增一个用例（不要改现有八个用例）：

- 构造 red 证据：`.out` 与 `report.md` 行、收据都正确；
- `gates.log` 里保留一行**同输出路径**、但**命令 id 是别的门禁**（例如 `C-02`），退出码写 0；
- 断言：tick 结果为唤醒，且触发原因是 `red_evidence_missing`；不产生 `task.completed` / `task.accepted`。

命名建议 `test_red_evidence_same_path_other_command_rejected`。
跑：
```
py -X utf8 -m unittest tests.test_supervisor_wake
```
`exit=0`；证据落 `run/42-*.out`；`report.md` 追加一行「评审 R5 处置：补同路径异命令反例」。
