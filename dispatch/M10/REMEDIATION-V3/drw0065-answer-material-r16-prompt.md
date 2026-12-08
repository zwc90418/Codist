# DRW-0065 第十六轮答卷材料清单诊断修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：补齐答卷材料清单失败的原始流保留和明细诊断；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 已证实问题

第三次完整 agy neon 官方干跑退出 1，宿主报 `E_DRY_RUN_BINDING: answer materials differ from the current approved materials`。当前代码在 `reg.checked_dry_run_answer(raw, manifest)` 失败时直接返回，未调用 `preserve_failed_stream`，因此原始 stream-json 被临时目录清理，无法知道模型答卷缺失、额外或重复了哪些路径。该次未形成放行记录。

## 必做

1. 修改 `.tmp/run_drw0065_dry_run.py`，确保模型返回后的任何答卷或实读验证失败都先调用 `preserve_failed_stream(log)` 再抛出，包括 `checked_dry_run_answer` 失败。成功路径仍不保留。
2. 改进 `.tmp/register_drw0065.py` 的 `checked_path_answer`：当 `materials_read` 与清单不一致时，错误信息列出缺失路径、额外路径和重复路径（限制长度但足够定位）；保持原有严格相等拒绝。
3. 补离线测试：答卷材料缺失、额外、重复均被拒绝且错误包含对应路径；这些失败在干跑 runner 中均保留原始流且不发布答案/绑定；成功路径不保留。
4. 同步 `dispatch/M10/REMEDIATION-V3/status.md`，记录本次失败和诊断补门。重建上游证据与干跑提示词；提示词继续要求 `materials_read` 与清单逐路径精确一致。
5. 运行两份离线测试全量 `-v`、AST、候选解析、候选正文与机器块哈希一致、forbidden 数量/唯一性、67 份材料、69 项上游文件事实、13 段源码摘录、提示词清单和批准 bootstrap 哈希检查。

## 硬边界

- 不修改 `drawings/DRW-0065.md`，不修改 `AUTHOR_LOGS` 或作者夹具数量。本班没有修改候选，不新增候选作者。
- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行官方干跑、真实首钉评审、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、评审报告或历史报告；候选保持未签字。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-answer-material-r16.md`，列出改动、测试结果、材料清单摘要、上游证据与提示词哈希及未执行项。
