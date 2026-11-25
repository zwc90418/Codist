已将 `tests/support.py:25` 的评审债精确基线更新为 **38 条、未清 12 条**。按实测顺序追加末项 `("ARCH-0001", 38, "placeholder")`，并注明来源是 `supervisor_queue` 转正；精确相等断言不变。

- 指定的 52 项单元测试与债务校验均 `exit=0`。因 `py` 未找到已注册解释器，使用现有 Python 3.12.9 以相同参数运行。
- 验收输出：`dispatch/M9/DEBT-PIN/run/03-debt-pin-38.out:1`；报告：`dispatch/M9/DEBT-PIN-3/report.md:1`（`STATUS: done`）。
- 未跑全量测试，未改 `src/`、`reviews/` 或 `arch/`，未写 Git 或账本。