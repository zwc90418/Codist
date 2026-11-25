**T04 修订完成，待督导独立复审。CP-1 已修；AC-199/c5 的 L4 缺口仍未关闭。**

- 授权用途改为从最后一个冒号后提取。带时刻的 `design confirmation` 推进至 `milestones`，同对象同版本的 `ratchet` 仍停在 `BLOCK_CONFIRM_REQUIRED`。证据：`dispatch/DRW-0025/T04/run/19-cp1-timestamped-grant.out:1`、`dispatch/DRW-0025/T04/run/20-cp1-ratchet-rejected.out:1`。
- `R2-L4` 已登记在 `dispatch/DRW-0025/T04/known-risks.md:10`：M9 收口评审必须正面回答，或由 operator 显式接受缺口。未伪造 L4，未改无 `l4` 断言或 c5 判据。
- 定向测试 **20 项通过，退出码 0**，见 `dispatch/DRW-0025/T04/run/21-targeted.out:1`。`py` 未找到解释器，已用 Python 3.12.9 执行相同参数。已追加 `dispatch/DRW-0025/T04/report.md:31`，未跑自评审。