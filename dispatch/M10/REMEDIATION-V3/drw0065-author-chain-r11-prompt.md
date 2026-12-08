# DRW-0065 第十一轮作者链修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：补齐候选作者链中的第十轮修复会话并同步证据；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 已证实问题

第十轮 worker 会话 `01a24cdf-0b45-7d73-92bf-ad42d7533258` 修改了候选全文、注册/评审脚本和离线测试，其原始日志为 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log`。当前 `AUTHOR_LOGS` 和图级 `forbidden` 只纳入前四份作者日志，遗漏该第五个候选作者。督导已在首次 agy neon 官方干跑接受结果前停止该次运行；不得把该次未完成运行当作放行依据。

## 必做

1. 将 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log` 按时间顺序加入 `.tmp/register_drw0065.py` 的 `AUTHOR_LOGS`，置于 `drw0065-r9-followup.log` 之后。
2. 将同一路径加入 `drawings/DRW-0065.md` 图级 `forbidden`，保持路径唯一、排序稳定；把正文中所有把候选作者链表述为“四份/四个”的地方改为“五份/五个”，并明确顺序为路线 A、首钉 r1、第九轮、第九轮 F3 后续、第十轮。
3. 更新 `.tmp/test_drw0065_registration_review.py` 的作者夹具，增加第五个互异 workspace-write 会话；保持缺失、空会话、非写策略、作者重复、与评审重合、评审绑定和注册封装测试覆盖第五份日志。
4. 同步 `dispatch/M10/REMEDIATION-V3/status.md` 的当前作者链事实；不要改写历史 worker 报告来伪造当时事实。
5. 重建 `.tmp/build_drw0065_upstream_evidence.py` 生成的 `dispatch/DRW-0065/upstream-evidence.json`，再重建 `.tmp/build_drw0065_dry_run_prompt.py` 生成的 `dispatch/DRW-0065/dry-run-prompt.md`。提示词应明确五份作者日志和本次补门。
6. 运行两份离线测试全量 `-v`、所有本轮修改 Python 的 AST、候选解析、forbidden 数量/唯一性、67 份材料清单、69 项上游文件事实、13 段源码摘录、提示词清单和批准 bootstrap 哈希不变检查。

## 硬边界

- 不修改 `.tmp/remediation_v3_bootstrap.py` 的 15,490 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行官方干跑、真实首钉评审、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、图纸机器块以外的权威生成物或评审报告；候选机器块只能按既有校验器格式更新且保持未签字。
- 只做上述作者链修复，不扩大 scope。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r11.md`，列出逐项改动、测试结果、候选字节数/SHA-256/drawing_hash、forbidden 数量、材料清单摘要、上游证据与提示词哈希，以及未执行项。
