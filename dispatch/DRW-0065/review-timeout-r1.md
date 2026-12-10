# DRW-0065 首钉评审 r1 超时记录

- 开始：2026-12-06 18:32:44（America/New_York）。
- 结果：外层 900 秒硬截止，退出 1，`E_REVIEW_BINDING: review exceeded 900s budget`。
- 发布状态：正式报告、评审答卷和评审绑定收据均未生成。
- 会话证据：Codex session `01a24db3-d6e4-7803-b3a9-b599b68839e6` 持续进行只读工具调用，最后事件为 18:39:19 的 reasoning；无 `task_complete` 或最终答卷。
- 处置：不把超时当评审结论。首钉提示词增加“同一 shell 调用串联多个 ≤8192 字节 helper 段”的执行方式，宿主解析器本就支持一段命令中的多份回执；材料清单、候选和干跑绑定不变。按原 900 秒预算重跑。

## r2 超时

- 开始：2026-12-06 18:48:54（America/New_York）。
- 结果：同样 900 秒硬截止，退出 1，未发布报告、答卷或绑定。
- 会话证据：Codex session `01a24dc2-b216-7b73-99c6-8503f48cc879` 使用 JS `exec/load/store` 包装 helper，原始回执未直接进入可验证工具输出；无 `task_complete`。
- 处置：首钉提示词进一步禁止 JS 包装、额外分析调用和重复读取，只允许直接 PowerShell helper 命令。材料清单、候选和干跑绑定不变，按原 900 秒预算再试一次；若仍超时，向操作员申请一次性延长预算。

## r3 通道不匹配

- 开始：2026-12-06 19:05:01（America/New_York）。
- 结果：会话在 15 秒内返回 fail 阻塞答卷，宿主报 `E_REVIEW_BINDING: no read receipt for AGENTS.md`；未发布报告、答卷或绑定。
- 会话证据：Codex session `01a24dd1-6f89-7d12-944c-70a9edd76bc1` 明确报告当前只有 JavaScript `tools.exec_command` 包装层，无法提供旧宿主要求的直接 PowerShell 工具输出。
- 处置：新增仓外临时宿主适配器 `.tmp/run_drw0065_review_session.py`，从 Codex session JSONL 的 `custom_tool_call_output` 提取原始 helper stdout，重建旧校验器可消费的回执日志；不修改冻结材料、候选或干跑绑定。首钉提示词改为允许 JS 包装，但要求每个 helper 的 `.output` 直接返回，禁止 `load/store` 隐藏输出。适配器离线测试通过。
