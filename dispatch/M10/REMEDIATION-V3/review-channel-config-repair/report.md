STATUS: done

# 宿主评审通道配置修复报告

> 本班只修复 `.codist/agents.json` 的评审通道配置并做验证；未改 T01 claims 实现，不接受任务，不写 Git，不合并 PR。

## 1. 根因

- DRW-0065/T01 累计包已通过 live `arch_check` 与绿门禁，但宿主自审 primary `review.code[0]` 被 `unsafe_channel_argv` 拒绝。
- 五类 `review.*` 的 priority=1 均配置为 `custom-cli`，手写 `codex ... -c ... --cd {project} ... -`；宿主评审安全门明确拒绝 `custom-cli` 的 `-c`、`--cd`、`{project}` 与受限参数。
- 原生 `channel=codex` 已由 `channel_adapter._native_argv` 生成同一只读调用，且不属于 `custom-cli` 的受限 argv 分支。
- fallback agy 从已提交 `HEAD` 的代码快照启动，看不到工作区未提交的 stdin NDJSON 修复，因此仍被旧 30,000 字符上限拒绝；本轮不依赖 fallback。

## 2. 实际改动

- 仅将 `.codist/agents.json` 中 `review.prd/arch/milestones/drawing/code` 的 priority=1 从 `custom-cli` 改为原生 `codex`，删除手写 `argv`。
- 保留 `provider=openai`、`model=gpt-6.2-sol`、`effort=high`、`timeout_s=7200`、`priority=1`、`read_only=true`。
- priority=2 agy 与 worker 梯子不变。
- 修复后配置 SHA-256 `734d4ecbe4ad18241f4dd4a4a194feb3caa9f64b929f0b3c7b62745cb8f3e066`。

## 3. 授权

- 操作员 2026-12-07T07:47:01-05:00 授权督导直接修复 worker 配置语法/适配器问题并确保能跑；本条属于评审通道配置修复，未扩张为产品代码修改权。

## 4. 验证

- `agents_config.resolve('.')`：五类 review primary 均为原生 `codex`，`_unsafe_cli_argv` 全部返回 `False`。
- `python -X utf8 -m unittest tests.test_agents_config tests.test_review_channel`：51 项全部通过。
- `python -X utf8 -m codist.supervisor check-config`：`ok=true`，config digest `4a0d87b82ddc1c71dc233bef13eb3580526f3c21b13ca9ffa344970a46d07536`。
- 真实原生 Codex 只读探针：`ok=true`、`terminal=succeeded`、`session_terminal=succeeded`、`has_receipt=true`、退出 0，输出 `{"probe":true}`。
- T01 `code-bundle.json` 与 `task.diff` 哈希保持不变。

## 5. 遗留边界

- 宿主评审从 `HEAD` 提取代码快照，导致未提交适配器修复不能进入 fallback；这是独立工具债，已记入 defect-log 与 TODO，不在本轮改快照语义。
- 未接受 DRW-0065/T01，未合并 PR #3，未恢复 DRW-0064/T01。
