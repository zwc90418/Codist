# DRW-0065/T01 官方派工链修复：agy 长提示词改走 stdin

## 角色与边界

你是独立施工 worker。本班只修 `F:\codist\.tmp\agy-stdin-repair` 工作树中的 agy 通道长提示词传输缺陷；不是 DRW-0065/T01 的 claims 施工，不写主工作树 `F:\codist`。

允许写集（仅限本工作树）：

- `src/codist/channel_adapter.py`
- `tests/test_channel_adapter.py`
- `dispatch/M10/REMEDIATION-V3/agy-stdin-repair/report.md`

禁止写 Git、账本、注册表、图纸、评审报告、`run/**`、`.codist/**`、主工作树或其它文件。不要提交，不要切换/重置/清理分支。

## 已证实根因

官方督导续派 dispatch `D-bf23da5d16e84cbb9f9941ea1fcdb99e` / run `ebd8c37b3cac43739aeaab9e60a03da4` 在 11 秒内失败：

- `run/inbox/ebd8c37b3cac43739aeaab9e60a03da4.done.json`：`terminal_state=failed`、`suggested_action=E_FIELD_OUT_OF_RANGE`。
- `run/workers/ebd8c37b3cac43739aeaab9e60a03da4/prompt.txt`：30,786 字符、37,822 UTF-8 字节。
- `src/codist/channel_adapter.py` 的 `_AGY_MAX_PROMPT=30000`，超限在启动前返回 `E_FIELD_OUT_OF_RANGE`；同时 agy 提示词通过 `--print=<text>` 放进 Windows 命令行，受 32,767 字符限制。
- 真实探针已确认 agy 支持 stdin NDJSON：
  - argv 使用 `--input-format stream-json --output-format stream-json --print=`
  - stdin 每行一个 JSON：`{"event":"user","message":{"role":"user","content":"<完整提示词>"}}`
  - 该探针退出 0，终态 `event=result`、`result.status=SUCCESS`。

## 修复要求

1. agy 通道不再把提示词放进命令行；完整提示词（含 adapter 追加的 request_hash 收据要求）通过 stdin NDJSON 的 `event=user` 消息发送。
2. 保留现有 `--output-format stream-json`、`--json-schema`、`--effort`、plan/accept-edits、sandbox/permissions、timeout、`--add-dir` 与 receipt 校验语义。
3. 消除 30,000 字符及 Windows 命令行长度对 agy 提示词的错误限制；不要用截断、摘要或改小官方 Authority 提示词来绕过。
4. 其它通道行为不变。不得降低输出/收据/安全校验。
5. 补离线测试，至少覆盖：
   - 超过 30,000 字符的 agy 提示词可执行；
   - 提示词不出现在 argv，stdin NDJSON 含完整提示词与 request_hash；
   - 原有 agy readonly/write argv、schema、receipt 解析与 codex 回归保持。
6. 运行并留存：
   - `{python} -m unittest tests.test_channel_adapter`
   - 与改动相关的其它通道测试（若存在）
   - `git diff --check`
   - 真实 agy 小探针（可选，但必须零仓库写入）

## 交付

在允许的 report 路径写 `STATUS: done`，列出：根因、实际改动、测试命令与结果、真实探针结果（若跑）、未决事项。不要写 `report.md` 到 DRW-0065/T01，不要声称 T01 已验收。
