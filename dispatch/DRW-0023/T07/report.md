STATUS: blocked

`propose(repair)`：请督导通过正式流程核验并补录 T01–T06 的验收，激活 `DRW-0023` rev9，再将 T07 推进为账本的 `current_task` 后重派。

- **阻塞证据**：已验证账本到 `seq=336`，rev9 已注册但未激活。`py -m codist.next --json` 仍指向 `DRW-0023/T01`，账本 L1 的 `current_task` 为 `null`。按 `docs/DISPATCH-TEMPLATE.md:27`，不能绕过激活和当前任务门禁施工或派发。
- **已取得证据**：C-01 退出 `1`，因 `tests.test_worker_entry` 尚不存在，符合图纸的红灯判据。
- **未交付**：未修改源码、账本或 Git，未发起真实派发。C-02 至 C-06 未运行，自评审未启动，未写 `report.md`；AC-186/187 尚未通过。