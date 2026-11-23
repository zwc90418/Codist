# DRW-0023 rev4 / T02 独立复审（只读）

按 review-task-r2.md 的 REQ-168 / AC-194 范围复审；R2 的反馈在 review-r2.json。不要运行测试套件、实调 native 通道、改文件。仅输出 JSON：{"conclusion":"pass|fail","findings":[]}；有发现须给 severity（P0/P1/P2/P3）、文件和可复核理由。

复核 R2 的 6 项修复及可能回归：项目根与 PATH 解析有确定边界；Windows Job / Linux 专用 subreaper 回收离组子进程；legacy_probe 不参与当前组身份序列化；不存在的 project 不能抢占可用组；Codex 失败照常解析并追踪本次收据；无效请求在写文件与调用执行器前拒绝。其他平台不在本任务验收环境，无可靠进程树 owner 时拒绝本地启动，不降级为只杀父进程。

最终证据：C-01 创建交付前 exit 1（ModuleNotFoundError）；C-02、C-03、C-04 分别 exit 0；Windows 和 WSL Linux Python 3.12 类级套件各 3 项通过，Windows 邻接回归 69 项通过。arch check exit 0，400 行达标，只新增 channel_adapter 的 W_ARCH_PLANNED_MATERIALIZED。DSH 照 rev4 裁定独立签名并显式 selectModel，但不能把授权桥现有回执视为可区分成败的终态。
