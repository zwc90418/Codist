# DRW-0065 第十三轮干跑宿主修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复 agy 实读段长上限、失败日志保留和候选正文旧哈希，并将本班日志纳入作者链；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 已证实事实

- 首次完整 agy neon 官方干跑退出 1，宿主报 `E_DRY_RUN_BINDING: bad material read receipt: missing or truncated tool output for dispatch/M10/operator-authorizations.md`。该次未形成放行记录。
- 8 KiB 真实探针成功：agy 完整返回 `operator-authorizations.md` 的 0–8192 字节，工具输出 8,430 字节，回执本身通过；只是探针未覆盖全文，所以宿主正确报 8192/45132 未完成。
- helper 当前允许 `--limit` 最大 32768，提示词只“建议”8192。模型可能使用更大段长导致工具输出截断；须把 8192 变成 helper 硬上限，并在提示词中明确。
- 候选正文第 24 行仍写旧 `drawing_hash=0020f0a862cb71256d93c911eb122bd63604e36040c3a195bfae2eeaca0a290c`，与当前机器块不一致。
- 本班会修改候选，因此本班原始日志 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log` 必须作为第八份作者日志纳入候选、评审绑定、注册封装和图级禁写集。

## 必做

1. 修改 `.tmp/read_drw0065_material.py`，把 `--limit` 硬上限固定为 `OUTPUT_BUDGET`（8192），拒绝更大值并给出可操作错误；保持回执格式和字节切片逻辑不变。
2. 修改 `.tmp/register_drw0065.py` 的 `READ_INSTRUCTIONS`，明确 8192 是硬上限而非建议；batch 总原始字节仍不得超过 8192。
3. 修改 `.tmp/run_drw0065_dry_run.py`：当 agy 终态、CLI 模式或实读回执校验失败时，在仓外 OS TEMP 保存当次原始 stream-json 日志，文件名唯一且不写仓；stderr 输出保存路径和字节数。不得把失败日志写进 `dispatch/**` 或其它仓内路径。补离线测试覆盖失败日志保留和成功不保留。
4. 将 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log` 加入 `AUTHOR_LOGS` 末尾和图级 `forbidden`；候选正文作者链改为八份，明确本班自纳入。
5. 更新候选正文第 24 行的 `drawing_hash`，使它与最终机器块计算的 `drawing.drawing_hash(block)` 完全一致。先定稿机器块，再计算并写正文；正文变化不进入机器哈希。
6. 更新测试作者夹具为八个互异 workspace-write 会话，注册封装测试继续覆盖全部 `AUTHOR_LOGS`。
7. 同步 `dispatch/M10/REMEDIATION-V3/status.md`，记录本次失败、8 KiB 探针结论和八份作者链闭包；不要改历史报告。
8. 重建上游证据和干跑提示词，确保提示词列出八份作者日志、8192 硬上限和失败日志仓外保留规则。
9. 运行两份离线测试全量 `-v`、AST、八份真实日志会话互异、候选解析、正文 drawing_hash 与机器块一致、forbidden 数量/唯一性、67 份材料、69 项上游文件事实、13 段源码摘录、提示词清单和批准 bootstrap 哈希检查。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行官方干跑、真实首钉评审、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、评审报告或历史报告；候选保持未签字。
- 除上述修复和本班作者日志自纳入外，不扩大 scope。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.md`，列出八份日志路径/会话、逐项改动、测试结果、候选字节数/SHA-256/drawing_hash、forbidden 数量、材料清单摘要、上游证据与提示词哈希及未执行项。
