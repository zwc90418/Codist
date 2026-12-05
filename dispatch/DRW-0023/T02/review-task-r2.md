# DRW-0023 rev4 / T02 独立代码评审（只读）

只读核查 REQ-168 / AC-194；不运行测试套件、不实调 native 通道、不修改文件。读取图纸 T02、PRD 的 AC-194 全句、派工 prompt 的 rev4 裁定，以及 src/codist/channel_adapter.py、tests/test_channel_adapter.py；必要时核对既有 scripts/dispatch_session.py。仅输出 JSON：{"conclusion":"pass|fail","findings":[]}，finding 给出 severity（P0/P1/P2/P3）、文件与可复核理由。

- c1：串行首个可用组、临时 agents.json 换 argv、六占位和 shell=False、精确 EOF、双流和父子回收。检查 Windows Job Object 竞态与 POSIX 进程组回收。
- c2：15m/1h/3h 复用既有阶梯，不耗业务轮次；恶意占位返回 E_FIELD_OUT_OF_RANGE，检查运行器调用为 0。
- c3：agy 只读 plan、根与模型/effort、结构化收据；codex 的退出码/本次收据/成功或失败终态三个要件；DSH 独立签名会话和显式 selectModel，现桥无终态必须 terminal_state_unverifiable，禁止把入队、文件出现当成功；W-03 负例在 c3 额外断言。默认用离线夹具；本地 CLI help 元数据核对不等于实调通道。
- 检查无图纸外既有生产文件修改、日志/凭据边界、异常和输入分类。C-01 已真实失败（ImportError，exit 1），C-02/C-03/C-04 分别 exit 0；最终类级套件三项通过；arch check exit 0，相对 T01 基线仅多一条 W_ARCH_PLANNED_MATERIALIZED。R1 只评审了 rev3 的旧阻塞情况，不是验收。
