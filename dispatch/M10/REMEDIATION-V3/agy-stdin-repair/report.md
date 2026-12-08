STATUS: done

# agy 通道长提示词改走 stdin NDJSON 修复报告

> 本班只修复 agy 通道传输与直接测试；未触碰 DRW-0065/T01 的 claims 施工与验收，不声称 T01 已受理。

## 1. 根因

- 官方 DRW-0065/T01 续派提示词为 30,786 字符 / 37,822 UTF-8 字节，超过 `channel_adapter._AGY_MAX_PROMPT=30000`，在启动前返回 `E_FIELD_OUT_OF_RANGE`；worker 11 秒内失败且零流输出。
- 原实现通过 `--print=<text>` 把完整提示词放进 Windows 命令行，同时受 32,767 UTF-16 码元上限约束。
- 真实探针确认 agy 支持 `--input-format stream-json --output-format stream-json --print=`，并从 stdin 读取单行 NDJSON：`{"event":"user","message":{"role":"user","content":"<完整提示词>"}}`。

## 2. 实际改动

- `src/codist/channel_adapter.py`
  - 移除 30,000 字符提示词上限；提示词改为单行 UTF-8 NDJSON，经现有 `prompt_file` → 子进程 stdin 通道发送。
  - 保留 `_AGY_MAX_CMD_BYTES=65534` 与 `_AGY_WIN32`，对生成的 agy argv 保留启动前 Windows 命令行长度守卫。
  - 保留 model/effort、plan/accept-edits、sandbox/permissions、`--add-dir`、timeout、JSON schema、request_hash、终态与拒绝校验；其它通道不变。
- `tests/test_channel_adapter.py`
  - 覆盖 35,000 ASCII、中文、20,000 双引号、17,000 非 BMP emoji、CR/LF/NUL/反斜杠/U+2028/U+2029 的精确往返。
  - 证明提示词不出现在 argv、stdin 恰有一条物理 LF、超长 model 参数仍被残余 argv 守卫启动前拒绝。
- `tests/test_review_channel.py`、`tests/test_supervisor_budget.py`、`tests/test_doc_review_run.py`
  - mock runner 同步解析 agy NDJSON；文档评审统一 `_read_prompt_text` 兼容 NDJSON 与 codex 纯文本。

## 3. 契约偏差与授权

- 已注册 PRD-0001 REQ-170/AC-196 与 DRW-0027 仍规定单个 `--print=<prompt>` 和 30,000 字符上限。本修复必然取代该传输方式，因此不声称满足旧 AC-196 文本。
- 操作员 2026-12-07T07:47:01-05:00 明确授权 worker 配置/适配器问题由督导直接最小修复并确保能跑。本条在该具体授权范围内执行，未修改 PRD/ARCH/图纸机器块。
- 后续须走正常注册流程修订 REQ-170/AC-196 与 DRW-0027，明确 stdin NDJSON、输入字节上限和残余 argv 守卫；已列入 `docs/TODO.md`，登记前保留为已授权契约偏差。

## 4. 验证结果

- 真实 agy 零仓库写入探针：38,512 字符 / 57,836 UTF-8 字节，退出 0，`ok=True`、`terminal=succeeded`、`session_terminal=succeeded`、`has_receipt=True`、stderr 为空。
- 修复相关定向套件：165 tests，全部通过。
  - `tests.test_channel_adapter`
  - `tests.test_channel_probe`
  - `tests.test_review_channel`
  - `tests.test_doc_review_run`
  - `tests.test_supervisor_budget.DaemonClosedLoop.test_executor_supervised_no_deadline_and_negative_cases`
- 完整 `tests.test_supervisor_budget` 仅余 3 个 `E_REVIEW_RECORD_STALE` 失败；相同 3 个测试在未修改主工作树基线同样失败，非本修复引入。
- `git diff --check` 通过。

## 5. 边界

- 未写 Git、账本、注册表、图纸、评审报告或督导运行时状态。
- 未接受 DRW-0065/T01，未合并 PR #3，未恢复 DRW-0064/T01。

## 6. 2026-12-07T08:57-05:00 棘轮漂移补正

- T01 累计包宿主自审发现 live `arch check` 与包内 `arch_check.exit=0` 不一致；根因是本修复使 `channel_adapter.py` 从 475 增至 478 行，触发 `E_ARCH_RATCHET_GROWTH`。
- 按同一操作员授权仅合并三处等价换行，文件回到 475 行，SHA-256 `199af031410b3ae9ab74d8c43b39a60464fd0eb31391efa2e0a4313596ac6d7c`；stdin NDJSON 与所有守卫行为不变。
- `arch check` 退出 0；`tests.test_channel_adapter + tests.test_review_channel + tests.test_doc_review_run` 共 150 项通过。含 `tests.test_supervisor_budget` 的 165 项仍有 3 个 B14 stale 与 1 个 ResourceWarning 前缀污染，未冒充全绿。
