# DRW-0023 rev2 / T01 独立只读终轮复审

沿用 `dispatch/DRW-0023/T01/review-task-r1.md` 的合同和写入边界。只读，不运行测试、不修改文件。核对未跟踪的三个交付文件和 `review.py`、`review_channel.py`、`channel_probe.py` 的接缝；不审其它任务或未改旧语义。

复核 `dispatch/DRW-0023/T01/review-r4.json` 三条：两种点分凭据同样从公开收据与摘要固定遮蔽，普通公开标识仍保留；全局/项目完整目标解析后共址双向拒写；POSIX 发布前冲突不替换，发布后发现换位明确返回提交后冲突（退出 3），有移走原目录的字节断言，替换目录保持不变。身份字段在配置合同中是公开的 provider/model 名称，不是承载认证材料的任意槽；实际配置的 argv 和项目路径不进入收据。报告任何未关 P0/P1/P2，并保持 T02/T04/T07 的明确交接。

最终只输出 JSON：`{"verdict":"pass|fail","counts":{"p0":0,"p1":0,"p2":0,"p3":0},"findings":[]}`。
