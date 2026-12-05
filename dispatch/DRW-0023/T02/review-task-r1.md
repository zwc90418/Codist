# T02 阻塞申请独立评审（只读）

只读核对下面的事实和 blocked / propose(repair) 是否成立。不要运行测试、启动真实通道或修改文件。仅输出 JSON：{"conclusion":"pass|fail","findings":[],"scope":"T02 阻塞证据，非 AC-194 验收"}。如有发现，给出 P0/P1/P2/P3 及证据。pass 只代表阻塞报告可信，不代表 T02 或 AC-194 通过。

- 派工提示要求 4 个 case；PRD-0001 rev37 的 AC-194 verify.cases 只有 c1/c2/c3，退出码与收据是 c3 的组成部分。DRW-0023 rev3 的 T02 只给出 C-01 红灯和 C-02～C-04 三个绿灯。核对是否应由督导确认 c4 是补充测试还是独立机检，而非由 worker 改判据。
- §5 WIRING_NEG：W-03 要证明 {input} 被拒、E_FIELD_OUT_OF_RANGE 且不下发命令，negative.cmd 却指向 c3 三通道测试；AC-194 把非法占位归于 c2。不能凭退出 0 假定负例覆盖；可由督导确认另补 W-03 子断言或改绑定。
- §5 CASE_ASSERT：X-02 和 X-03 复制了 c1 的断言，注册 PRD 有完整语义。DSH 的 wait（scripts/dispatch_session.py 的 cmd_wait）发现目标文件即退出 0，未读取会话终态，也不验证收据；session/list 的 running 只反映在途。核对是否需要督导明确可用桥接进程退出码与验证后的收据，还是须指定可区分成功与失败的真实会话终态来源。不猜测未登记的 API。
- 已实跑 C-01：py -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree，退出 1、ModuleNotFoundError: No module named 'tests.test_channel_adapter'，两个声明的交付物均不存在；这是图纸允许的未实现红灯。C-02～C-04 与套件未跑，未做实现。设置 PYTHONPATH=src 时，py -m codist.arch check arch/ARCH-0001.md 基线退出 0，6 条既有告警（2 条 planned、3 条 ratchet、1 条 budget），不作为绿灯证据。
