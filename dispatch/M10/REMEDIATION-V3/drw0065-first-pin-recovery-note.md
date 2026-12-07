# DRW-0065 首钉评审恢复说明

结论：首钉评审已正式通过并完成 rev1 注册；恢复只处理传输与证据格式，不改变模型判断或修复范围。

## 已发生的问题

1. 原首钉尝试的模型结论为 pass，但五处 rubric evidence 写成 `T01`，官方格式门要求 `DRW-0065/T01`。
2. 同一 Carbon 会话的纠正重发成功返回最终结构化答案，但 agy 传输流包含 8 次空 `{}` schema 重试、3 次与最终答案逐字节相同的重复响应，以及无内容的诊断事件。
3. 恢复脚本首次解析失败时未把内存中的 before 快照落盘；因此复用该次成功结果时，`execution.json` 明确记录 `resume_snapshot_verified=false`，不声称已完成历史零写比对。

## 恢复边界

- 保留原始尝试与恢复尝试的本地证据；成功尝试目录另存 `resume-stream.raw.jsonl` 与 `transport-normalization.json`。
- 规范化只删除空重试、完全相同的重复响应和无内容诊断，使官方流解析器能够消费唯一最终响应。
- 仅把五处 rubric evidence 的独立 `T01` 限定为 `DRW-0065/T01`；`tasks`、brief、requirements、acceptance、findings、conclusion 均不改。
- 原始终端 `response` 保留；权威 `structured_output` 与合并答案使用上述机械限定后的值。
- 官方 `review check` 通过：214 条需求、240 条验收、T01 全覆盖，`conclusion=pass`、`findings=[]`。

以上属于操作员已豁免的流程/证据问题，不涉及修复方案或修复效果。

## Git 提交边界

原始 Carbon CLI 日志、恢复临时流及部分执行记录含账号邮箱或本机绝对路径。按仓库“不写机器路径/凭据”的规则，这些原始运行材料保留在本机，不进入 GitHub PR；PR 收录官方报告、绑定回执、注册回执、图纸归档、impact r2、bootstrap 扫描与精确运行时脚本。

## 后续执行路线

- 图纸或代码变更直接派子代理，不再使用 Codex worker。
- 后续评审使用 agy Gemini Argon，effort high；下一次绘图前先用 `agy models` 核实精确模型 ID。
- 后续干跑同样使用 agy Argon/high，停止使用 neon。
