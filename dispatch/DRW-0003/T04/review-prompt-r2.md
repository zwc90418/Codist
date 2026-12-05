# 独立只读评审（第二轮）：DRW-0003 / T04

第一轮只剩 P2：`scope.revision` 用 `==` 比较，`2.0`/`True` 可冒充整数绕过冻结。

已修：`drawing._milestone_frozen` 改成 `type(scope["revision"]) is int` 再比较；
`tests/test_milestone_frozen.py` 新增 `test_override_revision_must_be_a_real_int`（2.0、True 各被拒，
真整数 2 放行）。`drawing.py` 仍 **400** 行。

请核对：类型检查是否真的挡住 2.0/True；行数是否仍 400；有没有新 P0/P1。
输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
