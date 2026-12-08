# Claude Code 调查后备真实探针

角色：独立只读调查 worker。使用 Claude Code，模型 `claude-fable-5-2`，思考强度 high。不得修改生产代码、测试、账本、注册表、图纸、评审报告、运行状态或 Git；不得运行全量测试，不得启动嵌套 agent。唯一允许写入的文件是 `dispatch/M10/investigation-claude-code-fallback-probe.md`。

## 调查问题

核实 codist 当前对 Claude Code 作为“agy 额度耗尽时的只读调查后备”的支持面，并给出最小安全接入方案。必读：

- `AGENTS.md` §8/§9、`docs/roles/SUPERVISOR.md` §2.3/§3/§5.1。
- `.codist/agents.json`（不得输出任何凭据）。
- `src/codist/agents_config.py`、`src/codist/channel_probe.py`、`src/codist/channel_adapter.py`、`src/codist/supervisor_adhoc.py` 中与通道选择、`custom-cli`、只读执行和终态识别有关的部分。
- `dispatch/M10/operator-authorizations.md` 末尾的调查通道与 GitHub 同步规则。

## 必须回答

1. 配置层是否接受 `channel=claude`？执行层是否真正支持？若出现“配置接受但执行拒绝”，给出准确 file:line 与触发路径。
2. 给出 `custom-cli` 接入 Claude Code 的最小 argv 模板：模型固定 `claude-fable-5-2`、effort high、只读调查、仅允许写指定报告；说明应使用哪些 Claude Code 参数限制工具，哪些参数不可用。
3. 说明供应商 base URL 与 key 的边界：凭据继续只从 Claude Code 的用户配置/环境读取，不得进入仓库配置、提示词、日志、账本或报告。
4. 给出可复核的验收命令与失败分类：CLI 缺失、鉴权失败、模型不存在、瞬断、终态不可验证、越权写入分别怎么判。
5. 明确该后备只用于调查，不替换 codex `gpt-6.2-astra/high` 评审，也不替换 codex `gpt-6.2-sol/high` 施工主通道。

## 输出

直接写完整中文报告到 `dispatch/M10/investigation-claude-code-fallback-probe.md`，结构为：结论 → 证据（file:line）→ 根因/支持面 → 方案 A/B 与推荐 → 验证方法 → 风险与不做事项。结论先行，200 字内；不得只写“详见别处”。完成后结束，不要启动宿主 Goal 或自循环。
