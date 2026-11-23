# DRW-0023 rev4 / T04 独立只读评审

只读审查 src/codist/worker_notifier.py 与 tests/test_worker_notifier.py；不修改文件、不跑测试套件、不启动真实通道、不写 Git。权威为 DRW-0023 rev4 的 T04、EP-05、W-05、§5，以及 PRD-0001 的 REQ-163 / AC-189 完整两条 case。T04 只交付通知接缝，不接督导 tick 或派工。

- c1：七种闭集终态，完整且确定性的信封先原子发布到 run/inbox，再按 run_id 调用配置的 SupervisorNotifier 一次，收下同一信封；核对重放、并发、失败与部分文件可见性。
- c2：未配置不调用回调、不启动命令或后台工作，也不等待督导；每个 run_id 仍有完整信封。CASE_ASSERT：X-02 重复 c1 文字，不能代替注册 AC-189/c2 的完整判据。
- W-05 / WIRING_NEG：检查 C-03 命令是否实际验证非法终态返回 E_FIELD_OUT_OF_RANGE、信箱不变且未调用回调，不把测试退出 0 当成拒绝证据。
- 对照 worker_receipt.py、worker_runtime.py 和 AGENTS.md 的适用条款：不重判业务状态，调用方给耗时和动作，缺失制品保留显式空字段；区分无回调、正常回调、回调失败和跨崩溃语义。

仅输出 JSON：{"conclusion":"pass|fail","findings":[]}。每个 finding 提供 severity（P0/P1/P2/P3）、文件与可复核理由。
