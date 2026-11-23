STATUS: blocked

# T01 阻塞申请

- 结论：`blocked(propose: repair)`。停在 C-01 红灯之后，未开始 C-02。
- 改动文件：仅本阻塞申请；未改源码、测试、图纸、账本或既有空 `report.md`。

## 卡点与申请

- **C-04 / AC-193/c3（CASE_ASSERT）**：完整判据不只要求第 N+1 次调用在通道前被拒，还要求落 `max_rounds_reached` 并把封存材料交给督导。按 DRW-0023 §3 和 REQ-163，该终态走 `run/inbox/<run_id>.done.json` 与 `SupervisorNotifier`。图纸把交付接口 `worker_notifier#deliver` 归 T04，而 T04 经 T03、T02 依赖 T01；现有 `review run` 也没有标识本次派发的 `run_id` 参数，T01 没有规定从哪份权威状态读取该标识与自审轮次。按制品路径全局累加、另写一份终态、或只用假通知宣称实际交接完成，均不能证明原判据。
- **W-01 / W-02（WIRING_NEG）**：两条 `negative.cmd` 都指向 AC-193/c6（C-07），原文只要求旧布局可读及写入后三类旧文件字节不变。该命令的预期退出 0 不证明 `E_FIELD_OUT_OF_RANGE`，两条负接线均未验证。
- **请督导裁决**：明确 `review run` 如何绑定单次派发，以及轮次、封存材料与终态信封的权威来源；指定 T01 可先消费的真实通知接缝，或把 c3 整句验收明确安排到接线完成后。请同时为 W-01 / W-02 指定真实无效配置探针，分别断言 resolver 与 `config validate` 返回 `E_FIELD_OUT_OF_RANGE`，后者还须断言未写文件。worker 不改图纸或判据。

## 实测证据

- C-01：`py -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home`，退出 `1`；`ModuleNotFoundError: No module named 'tests.test_agents_config'`，`FAILED (errors=1)`。执行时测试文件与两个新模块均不存在；这是图纸允许的未实现红灯。
- C-02～C-07、六例汇总、配置校验与架构检查未执行；未发起自评审，无 `pass` 结论，不填写正式回执。
