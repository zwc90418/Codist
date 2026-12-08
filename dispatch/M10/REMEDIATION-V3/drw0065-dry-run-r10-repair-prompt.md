# DRW-0065 第十轮官方干跑缺口修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：关闭本轮官方干跑的全部 2 项 P1，补离线测试并同步图纸/证据；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 先读

1. 完整阅读 `AGENTS.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md`。
2. 完整阅读 `dispatch/DRW-0065/dry-run-answer.json`、`dispatch/DRW-0065/dry-run.md`、`dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.md`。
3. 完整阅读当前 67 份批准材料与所有将修改的脚本、测试、图纸；不得只凭本提示词改文件。
4. 保留操作员最新两项停点/路由：修复 V3 合法化基线只创建 GitHub PR，创建后停止；本轮修复后的后续干跑改用 agy `gemini-4-neon-high`，但本班不运行官方干跑。

## 必须关闭的 2 项

### F1（P1）：作者链漏掉 F3 后续修复会话

现状：`drw0065-r9-followup` 会话实际修改了 bootstrap 包装器、离线夹具和上游证据生成器，但 `.tmp/register_drw0065.py` 的 `AUTHOR_LOGS` 未纳入其原始日志。

要求：

- 将 `dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.log` 纳入 `AUTHOR_LOGS`，保持顺序为路线 A → r1 修复 → r9 修复 → r9 后续修复。
- 候选图级 `forbidden` 纳入该日志路径，防止施工 worker 改写作者证据。
- 注册入口继续密封全部作者日志，复核每个 session 非空、workspace-write、作者之间及与 reviewer 均不同。
- 更新离线夹具的作者 session 数量与缺失/相同/非写策略负例，确保四份作者日志全部参与独立性判断。

### F2（P1）：官方 review check 与最终绑定之间未密封报告

现状：报告发布后释锁，官方 `codist.review check` 按实际路径读取；随后才取锁复核。文件在 CLI 读取期间被改写再恢复时，最终字节复核可能仍通过。

要求：

- 在账本锁外、官方 CLI 检查前进入现有 Windows `sealed_path(REPORT, readonly_ancestors={ROOT / "reviews"})` 封装，持续覆盖 CLI 读取、重新取锁、输入复核和 binding 发布。
- 封装期间报告及 reviews 父目录拒写拒删/替换；CLI 只能读取与已发布报告相同的实际字节。绑定发布后退出封装并再次核对身份。
- 检查失败或绑定失败的清理必须在封装释放后执行，避免自锁；保留现有报告/答卷身份和原字节复核。
- 离线正例验证 CLI 在封装内运行且 binding 在其后发布；负例验证封装期间报告改写/删除/替换均被拒绝，并覆盖检查失败清理。不得启动真实 Codex 或真实评审。

## 同步更新

- 更新 `drawings/DRW-0065.md` 正文与机器块，保持候选未签字；正文说明四份作者链与 CLI→绑定期间的实际报告封装。
- 更新 `.tmp/register_drw0065.py`、`.tmp/run_drw0065_review.py`、`.tmp/test_drw0065_registration_review.py` 及必要生成器。
- 更新 `dispatch/DRW-0065/dry-run-gap-closure.md`、`dispatch/M10/REMEDIATION-V3/status.md`、`docs/TODO.md`。
- 最终重建 `dispatch/DRW-0065/upstream-evidence.json` 与 `dispatch/DRW-0065/dry-run-prompt.md`。

## 硬禁止

- 不修改 `src/**`、`scripts/**`、`tests/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`。
- 不修改 `.tmp/remediation_v3_bootstrap.py` 字节。
- 不运行官方干跑、首钉评审、注册、激活、派工、宿主全量扫描或 Git 写操作。
- 不得伪造评审报告、作者身份或原始日志。

## 验证

1. 两份离线测试脚本全量 `-v`，覆盖 F1/F2 正负例。
2. 所有修改 Python 文件 `ast.parse`。
3. 候选解析、forbidden 无重复、批准 bootstrap 哈希不变。
4. 最终材料清单、dry-run prompt、upstream evidence 文件事实逐项一致。
5. 静态检查：四份作者日志全部进入绑定/封装；报告封装覆盖官方 CLI 至 binding 发布；清理在封装外。

## 最终报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.md`，逐项列出处置、测试结果、候选哈希、材料数量与待执行项。不得声称官方干跑或首钉评审已通过。
