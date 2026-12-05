# DRW-0023 rev4 / T05：第九轮独立复审

沿用 `review-task-r5.md` 的只读约束、JSON 格式、验收与范围；以两份督导裁定为准。不运行测试、不写工作区或 Git。

复核 `review-r8.json` 的 P2：图纸折叠只把已登记修订的激活记入 `valid_activations`，任务折叠消费同一序列，不再从原始激活建立另一套权威。新离线回归对未登记 rev3 激活、rev2/T01 正常完成断言任务状态、尝试轮次、阻塞码及真实 CLI 0 字节 L2。

最终证据 `r9-evidence.out`；原始 C-01 真红在 `C-01.out`。核对 C-02 至 C-04、真实 CLI、独立 UTF-8 字节复算及架构告警差集。按实际缺陷给 pass/fail。
