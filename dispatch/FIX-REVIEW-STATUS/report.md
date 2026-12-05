STATUS: done

- `review.status` 缺省 `completed`（评审完成）；`attempted` 表示尝试过但没有有效报告，`not_run` 表示未运行，后两者都不等于零缺陷。`p0/p1=0` 的约束不变。
- 五条断言通过：缺省、`attempted/2`、`not_run/0` 接受；`completed/0`、未知状态拒绝。
- Teaching、worker contract、M7 只读收口检查退出码依次为 `0 / 0 / 0`。两套单测仅跳过同一项不可用的符号链接子用例。
- 真实 M7 仍绿：`ok:true`、缺口 `0`。当前证据摘要与历史事件不一致，未改写历史。未发起评审，等 astra 复审。
