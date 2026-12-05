# DRW-0023 rev4 / T04 独立只读复审 R2

以 review-task-r1.md 中的范围与权威为准，只读核对最终 src/codist/worker_notifier.py 和 tests/test_worker_notifier.py；不修改文件、不跑测试、不启动真实 worker 通道、不写 Git。请复核 review-r1.json 的三条发现，并复审 AC-189 c1/c2 和 W-05，检查回归。

- 落盘后才同步调用配置的回调，同一 run_id 只能完成一次发布；任何后续尝试均明确报冲突，不以文件存在确认回调收件。覆盖未配置后尝试重配、回调抛错后尝试重放，以及并发竞争。任意本地回调没有跨进程崩溃的事务握手；本次 M8 只交付通知接缝，不加入自动恢复或重新派工。
- 文件名直接采用 run_id，接缝接受小写 ASCII 文件名 token，拒绝大小写别名、目录分隔符和 Windows 设备名；不偷偷改写 run_id 或覆盖旧信封。
- 回调抛错时必须可观察到原错误，已发布信封保持完整；之后重复投递不能假报成功或再次调用。没有 callback 时不启动命令、线程或等待督导；W-05 仍在 C-03 中用真实拒绝码与信箱不变核验。

仅输出 JSON：{"conclusion":"pass|fail","findings":[]}。每个 finding 提供 severity（P0/P1/P2/P3）、文件与可复核理由。
