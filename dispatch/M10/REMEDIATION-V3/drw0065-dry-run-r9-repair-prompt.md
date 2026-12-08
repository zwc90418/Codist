# DRW-0065 第九轮官方干跑缺口修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：关闭本次官方干跑的全部 3 项缺口，补离线测试并同步图纸/证据；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 先读

1. 完整阅读 `AGENTS.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md`。
2. 完整阅读 `dispatch/DRW-0065/dry-run-answer.json`、`dispatch/DRW-0065/dry-run.md` 与 `dispatch/DRW-0065/dry-run-gap-closure.md`。
3. 完整阅读当前 67 份批准材料及所有将修改的脚本、测试、图纸；不得只凭本提示词改文件。
4. 保留操作员最新停点：本次修复 V3 合法化基线只创建 GitHub PR，创建后停止，不合并、不继续 T01。

## 必须关闭的 3 项

### F1（P1）：首钉评审提示词路径重读竞态

现状：`.tmp/run_drw0065_review.py` 先读取并验证 `prompt_raw`，随后 `scripts/review.py` 按仓库路径重新读取提示词；结束后才复读路径。子进程实际读取的字节无法证明等于收据绑定字节。

要求：

- 在 OS TEMP 创建由宿主从已校验 `prompt_raw` 写入的提示词副本，并把该副本路径交给 `scripts/review.py`；不得让执行器再读仓库中的可变 prompt 路径。
- 在 Windows 上用只读共享/拒写拒删封装证据密封该 TEMP 副本，保证子进程只能读取宿主已校验字节；可扩展现有 `sealed_path` 支持显式安全根，但默认行为与现有注册封装测试不得回归。
- 子进程返回后复核 TEMP 副本字节仍等于 `prompt_raw`。临时目录清理不得影响已发布答卷/日志的读取。
- 增加正例和负例：执行器收到 TEMP 副本而非仓库 prompt；副本被替换/改写时拒绝；仓库 prompt 在模型运行期间变化仍由现有输入漂移门拒绝。

### F2（P1）：900 秒预算缺少外层强制停止

现状：`subprocess.run` 没有超时；`scripts/review.py` 在启动 Codex 并同步写完 stdin 后才设定期限，超时后还会无期限等待子进程退出。

要求：

- 评审宿主用 `Popen` 或等价方式设置覆盖整个执行过程的 900 秒外层 deadline；不得只在子进程返回后检查实测耗时。
- 超时后在 Windows 强停整棵进程树（至少包含 `scripts/review.py` 与 Codex 子孙进程），有界等待并释放资源，然后返回明确的 `E_REVIEW_BINDING`/预算失败；不得留下孤儿进程或绑定残留。
- 保留现有 `--timeout 900 --retries 1`、实测耗时记录和 900 秒上限。不得延长 reviewer 预算，也不得把 code worker 的 3600 秒授权扩展给 reviewer。
- 离线夹具覆盖：未超时成功；外层超时触发进程树终止；终止失败也有界收尾；超时后无 report/binding 残留。测试不得启动真实 Codex 或真实长驻进程。

### F3（P1）：bootstrap 重试缺少原始字节前缀证明

现状：重试排除 `ledger/current.jsonl` 与 `ledger/HEAD.json` 指纹，只回放已解析事件哈希；等价 JSON 的不同字节表示可能绕过原始前缀证明。

要求：

- 使用账本存储层现有权威能力证明物理追加，优先检查并复用 `codist._ledger_recover.matches_append_bytes`；不得由包装器自行打开/拼接账本段字节，也不得修改 `src/**`。
- 首次宿主扫描必须保留 `ledger/current.jsonl` 的原始 `file:<sha256>` 指纹。窄窗口重试时，以该指纹、精确 override 的规范单行字节和存储层追加证明验证“原前缀 + 唯一授权 override 后缀”。
- 若一次 append 触发轮转，证明须覆盖新归档段与原 current 的物理顺序；除 current/HEAD 外，所有既有保护路径指纹仍严格相等。最多允许轮转产生一个新归档段（及必要的 archive 目录），出现其它新增/删除/修改路径即拒绝。
- 官方 HEAD 的 `segment/last_seq/last_hash` 仍须与实际物理尾一致；不固定 `first_seq=1`。HEAD 的解析元数据证明与原始段前缀证明是两项不同检查，都要保留。
- 增加非 1 首序号、无轮转追加、轮转追加正例，以及前缀字节改写、额外后缀、额外新段、既有归档漂移和错误 override 负例。优先使用真实临时账本夹具验证原始字节，不只 mock 解析事件。

## 同步更新

- 更新 `drawings/DRW-0065.md` 正文与机器块，保持候选未签字；机器块只按官方校验器可接受形状更新，不得手工伪造签字。
- 更新 `.tmp/run_drw0065_review.py`、`.tmp/register_drw0065.py`、`.tmp/run_drw0065_bootstrap_with_snapshot.py`、`.tmp/test_drw0065_registration_review.py`、`.tmp/test_drw0065_bootstrap_snapshot.py` 及必要的生成器。
- 更新 `dispatch/DRW-0065/dry-run-gap-closure.md`、`dispatch/M10/REMEDIATION-V3/status.md`、`docs/TODO.md`。
- 最终重建 `dispatch/DRW-0065/upstream-evidence.json` 与 `dispatch/DRW-0065/dry-run-prompt.md`。

## 硬禁止

- 不修改 `src/**`、`scripts/**`、`tests/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`。
- 不修改 `.tmp/remediation_v3_bootstrap.py` 字节。
- 不运行官方干跑、首钉评审、注册、激活、派工或宿主全量扫描自测。
- 不写 Git。
- 不得伪造评审报告、原始账本字节或独立性事实。

## 验证

1. 两份离线测试脚本全量 `-v`，覆盖 F1–F3 正负例。
2. 所有修改 Python 文件 `ast.parse`。
3. 候选解析、forbidden 无重复、批准 bootstrap 哈希不变。
4. 最终材料清单、dry-run prompt、upstream evidence 文件事实逐项一致。
5. 静态检查：评审执行器使用 TEMP 密封 prompt；外层 deadline=900；重试使用存储层 `matches_append_bytes`；包装器无直接打开账本段；无固定 `first_seq=1`。

## 最终报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r9-repair.md`，逐项列出处置、测试结果、候选哈希、材料数量与待执行项。不得声称官方干跑或首钉评审已通过。
