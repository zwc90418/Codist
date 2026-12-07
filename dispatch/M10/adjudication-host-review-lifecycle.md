# HostReview 生命周期督导裁决

## 结论

采纳独立调查 `dispatch/M10/investigation-host-review-lifecycle.md`（SHA-256 `d76063b6574ab442a187281b2a358f63e6d31e8ca0ab267c3e3b2934205b8ac9`）的根因与一次有界规避方案：

1. `host review session closed` 是 worker 通道进程先退出，`with bridge` 触发 `HostReview.close()` 终止评审；不是额度、app-server 或 ACL 故障。
2. 立即修派工书：所有修复轮与正式收尾轮写完 review-request 后，必须等待绑定本次 dispatch/run/request_sha256 的回执或 rejected 回执，**≥1020 秒**，每 10 秒检查；回执出现前不得写 report/terminal，不得取消或 kill worker。
3. 本次允许按当前 r3 五文件累计包再派一次正式收尾；若修正 guidance 后仍 aborted，或 worker 存活期间出现 aborted/timed_out，停止重派并另开生命周期修复任务。
4. 生产代码不在 T05 修改。诊断日志、回执原因与等待契约冲突登记 B33 P2/P3，due=M10C 开工前。

## 安全判断

aborted 回执 `ok=false`，无报告、无完成 claim，不存在误放行；请求按 dispatch/run/request_sha256 三重绑定，被取消进程整棵退出。批准仅派一次修正后的正式收尾，不接受修复轮 aborted 作为评审证据。
