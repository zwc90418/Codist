# agy Carbon 调查超时分析

## 结论

**不是连通性故障，也不是模型不可用。** 本次 agy 调查在 30 分钟硬超时前已正常完成大量取证，并进入最终报告生成；`--print-timeout 1800s` 到点后取消了尚未结束的最终响应。`--output-format text` 只在正常结束时输出最终正文，因此超时日志没有保留报告。

## 证据

1. `agy --version` = 1.5.25；`agy models` 列出的精确模型 ID 为 `gemini-4-carbon-high`。
2. 使用与失败作业相同的代理、`plan + sandbox`、`--dangerously-skip-permissions` 和仓库目录，分别运行两个 90 秒小探针：
   - `gemini-4-carbon-high`（不带 `--effort`）立即返回 `OK`；
   - `gemini-4-carbon --effort high` 也立即返回 `OK`。
3. 失败作业对应的已保存会话为 `040ec82a-1fa7-4db3-b6dc-8e398a731b3f`，约 5.3 MB，共 199 个 step（0–198），模型记录为 `gemini-4-carbon-high`。
4. 会话 step 198 的时间为 2026-12-06 01:44:51-05:00，状态 `CANCELED`，`output_tokens=8651`；其 thinking 明确正在整理最终审计报告、核对交付结构。
5. 超时日志时间为 01:46:54，内容为 `print timeout after 30m0s with turn in progress`，`status=DEADLINE_EXCEEDED`、`reason=print_timeout`。

## 根因链

- 直接原因：启动器把 `--print-timeout` 设为 `1800s`，而题面要求同时完成 C-06 契约核对、完整写入口矩阵审计、生产代码审计和 GO/NO-GO，实际运行到第 198 步仍在生成最终响应。
- 放大因素：`--output-format text` 不保存中间报告；超时后只留下 354 B 错误输出，容易误判为“没有产出”。
- 非原因：网络、代理、 sandbox 权限、模型鉴权和仓库可读性；小探针与完整会话记录均证明通道正常。

## 后续口径

1. 广泛调查使用精确模型 `gemini-4-carbon-high`，不再依赖 `gemini-4-carbon + --effort high` 的别名解析。
2. 广泛审计把 `--print-timeout` 提高到至少 3600s；若题面仍覆盖多个独立问题，拆成 2–3 个窄调查串行运行。
3. 使用 `--output-format json` 或 `stream-json`，并显式设置 `--log-file`，保留会话元数据与部分输出，避免再次只剩超时错误。
4. 接近时限时先看实际进展：检查 transcript、step 增长、最后活动时间与是否已在生成最终正文；有进展就延长或继续等待，只有确认停滞/故障/资源上限才终止并留证。不得仅因计时到点草率截断。
5. 本次 T01 不重跑该调查：r2 裁决已基于直接实测证据落账，方案 A 补齐修复正在运行。
