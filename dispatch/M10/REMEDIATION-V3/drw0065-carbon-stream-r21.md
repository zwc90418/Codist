# DRW-0065 第二十一轮 Carbon 分块 stdin

PRD rev54 合法化 baseline 与 DRW-0065 首钉已迁移到同一个共享 Carbon 宿主。每次评审使用一个 agy 进程和一个 conversation，按序接收全部材料与最终指令。本轮完成离线实现和验证。

## 已有探针依据

| 探针 | 已记录结果 |
|---|---|
| r20 审计 | 900 秒内按序读取 39 段、261,069 原始字节，超时前仍在进展，未取得终态。原始记录在 `.tmp/drw0065-r20-carbon-audit-1080d217e4764ff2863ca310dccd4598/`。 |
| 单次工具输出与 stdin | 单条工具输出约 6.5 KiB 后会从中截断。2,664,326 字节的单次 stdin 在约 187,649 字节处截断，探针返回 `PROMPT_TRUNCATED`。 |
| 分块 stdin | 58 份文件共 2,651,646 原始字节，17 个材料块加最终指令，外部实测 634.672 秒。原始 stream 有 18 个 SUCCESS result、一个 conversation、零工具，最终返回 `{"ok":true,"materials":58,"bytes":2651646}`。日志确认 `promptLength=0`，并有一个 DONE checkpoint。证据在 `.tmp/carbon-stdin-chunked-prd/`。 |
| 终态格式 | 并行探针含 ACTIVE `text_delta`、DONE `finish` 和重复破损的 `result.response`。`structured_output` 保留 schema 声明的字段。证据在 `.tmp/carbon-parallel-probe-530f915c22874e70962af9d1bfdfdf55/`。 |

## 实现与边界

- `.tmp/run_agy_review_evidence.py` 将材料路径、长度、SHA-256 和原字节编码成可按长度复原的帧。每条 NDJSON 消息的 UTF-8 内容最多 160,000 字节，包含块确认指令和该块的 request_hash。最终 request_hash 绑定所有材料消息的内容摘要与完整审查指令。首钉的三个干跑补充文件保留原始字节和各自摘要。
- 共享 schema 声明正式答卷的八个顶层字段。宿主逐轮核对一个用户消息和一个 SUCCESS result，材料轮只接收该轮的 request_hash，最终轮核对完整字段和最终 request_hash。回放检查模型、cwd、plan、sandbox、always-proceed、conversation 一致性及零工具。原始 response 留在 `terminal.jsonl` 中供诊断，答卷取最终 `structured_output`。
- Windows Job 在恢复挂起 CLI 前接管进程树。两个正式 Carbon 评审预算各 1800 秒，覆盖全部输入和终答。前后快照涵盖真实仓、`dispatch/DRW-0065`、ledger 与仓外工作区。有退出证据后才写仓内 attempt。若进程退出无法确认，原始文件继续保留在仓外暂存区。
- attempt 保存 `input.ndjson`、`stream.jsonl`、`cli.log`、`stderr.log`、`execution.json`、`terminal.jsonl`、可取得的 `answer.json` 和可装配的 `report.json`。执行记录与 @4 binding 绑定 stdin 摘要、长度、消息数与逐消息内容 SHA-256。binding 还绑定终态原件摘要、最终 request_hash、零工具、材料覆盖和运行时源码。注册密封原件后重放输入、终态和答卷，并重新装配报告及 binding。
- PRD 路径保留 214 REQ、240 AC 的原始定义区间、模板理由拒绝、六问真实引用、零发现、官方校验及一次性 override。首钉保留 drawing-four、AC-238、全量覆盖、作者独立性、Windows 报告密封及官方 `codist.review check`。评审构建器进入首钉的密封源码闭包。旧 Codex 会话适配器仅由历史回归测试读取。
- `.codist/agents.json` 中 review.code 和 review.prd 均为 agy/google/gemini-4-carbon-high/high，施工为 sol/neon。官方干跑仍为 agy neon、3600 秒和 8192 原始字节 helper 上限。候选的 T01、F-02、注册收据单次读取及批准 bootstrap 字节保持原样。

## 离线验证

```powershell
$env:PYTHONPATH = "$PWD\.tmp;$env:PYTHONPATH"
python -B -X utf8 -m unittest -v test_drw0065_registration_review test_drw0065_bootstrap_snapshot test_drw0065_review_session test_prd_rev54_legalization test_agy_review_evidence
python -B -X utf8 -m codist.rules check
```

五套全量共 123 项，122 通过，1 项 Windows symlink 用例因 WinError 1314 跳过。完整输出 `.tmp/drw0065-carbon-r21-tests.out`，SHA-256 `912d145ace2bd0aa1a7c4c8129f8892a637487e32e419ca143b832a1ecfcd3ab`。回归覆盖 UTF-8 边界、逐消息绑定、破损 response、流事件及身份拒绝、零工具、零写入、1800 秒 Job、失败证据留存、报告密封和注册重放。离线首钉容量夹具以测试字节代替尚未发布的两份文件。211 份 `.tmp` 顶层 Python 文件 AST 校验通过，`codist.rules check` 通过。只读验链到 seq 2023，DRW-0065 尚未注册。

| 项目 | 结果 |
|---|---|
| 候选全文 | 68,428 字节，SHA-256 `9dfd8550899c404c0864798d8421edb1494e04323a11f1736e81ce5820d9c615`。 |
| 机器块 | `drawing_hash=b33f3cedb248250356b71954020f956f7586ec3b9e09a5567804d1067dd991f8`，与正文一致。仅移除新增作者日志路径即可复得 r20 机器哈希。 |
| 作者与 forbidden | 118 条禁写路径唯一。13 个真实 workspace-write 会话互异，日志逐份命中禁写路径。末份 `drw0065-carbon-stream-r21.log`，会话 `01a24e6c-b8b9-74c1-99ac-9c74d9106497`。 |
| PRD 合法化材料 | 58 个唯一路径，2,652,380 原始字节。离线构造为 18 条消息，整体 stdin 2,858,190 字节，单条内容最大 160,000 字节。 |
| 首钉批准材料 | 77 个唯一路径，75 份现存文件共 4,262,416 字节。待正式生成合法化报告及 binding。 |
| 批准 bootstrap | SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。 |

## 未执行项

未调用真实模型，未登记 override、运行合法化 baseline、生成上游证据或干跑提示词、执行官方干跑或首钉、签字、注册、写 impact r2、运行正式宿主扫描、bootstrap、激活、验收、督导派工或写 Git。

当前 worker 令牌读取已有目录 `tmp_jng3m4h` 仍报 WinError 5。早期退出夹具还留下一个同样报 WinError 5 的临时子目录 `.tmp/drw0065-test-6bd649b9c6c34a478159d521364841b6/codist-carbon-review-m8ctck47`，当前令牌无法删除。最终测试用继承工作区权限的夹具复跑通过。正式启动前，由督导宿主用正式令牌通过完整前置快照，并在 worker 结束后读取封存的第十三份作者日志。
