# DRW-0065 第二十三轮 Carbon 多部分终审

PRD rev54 合法化 baseline 与 DRW-0065 首钉均已接入五部分终审和密封重放。五套离线测试完成，候选仍等待当前稿的正式干跑与首钉评审记录。

## 正式失败原件

正式 baseline attempt 有 18 条 stdin 消息。逐条比对原始 stdin、stream 和 terminal，17 个材料块各有一个匹配 `request_hash` 的 SUCCESS，工具调用为零。终审 `step_index=55` 用时 1,074.9528676 秒，input 8,053、output 65,536、thinking 63,857、cache_read 486,407 token。下一步为 `step_index=56` 的 `error_message`。执行记录为 1800 秒预算、实测 1,800,062 毫秒、退出码 124。终审无 SUCCESS result，未产生 `answer.json`、正式 baseline 报告或 binding。账本只读核验确认一次性 override seq 2024、hash `5faa64aada022843faf2b4d3853033acb829faee4850a07aabb8ccccde404304` 已存在且未消费。[失败 attempt](prd-rev54-legalization-13a6a9a0671a451fa1fd4af86a8017ba)

| 原件 | SHA-256 |
|---|---|
| `input.ndjson` | `21e480df78235130bae38eb6536f197059b7767b7f0866cb30f3e14ec0505f54` |
| `stream.jsonl` | `a1d3a0445116d594b2f2a89dcad37e7d6dc33366e99411173ca7757ceb0fb03c` |
| `terminal.jsonl` | `62d618a893bb0e14f57de87fc65ea2f96e4e3b6796e7d2e604f2082990bcbe19` |
| `execution.json` | `36d71a249c46473cf85b274c34b6d53594b2d5359ee5347de31393096d4addcf` |

## 五部分合同

- 宿主按已注册机器块的编号排序，分配 REQ-01–72、REQ-73–143、REQ-144–214、AC-01–120、AC-121–240。每个评审部分消息携带精确键集，`request_hash` 绑定该指令和全部前序消息摘要。材料轮仍只回对应的 `request_hash`，消息内容各至多 160,000 UTF-8 字节。原始 CLI 日志逐条证明同一会话的 stdin 发送，stream 仍要求唯一 init、每条消息一个 SUCCESS 和零工具。实录首个材料回执前出现了零时长 agy 原生续步。验证只接受已开始消息内、已完成响应后的单次同形续步，并要求后续响应与原消息的唯一终态。
- 宿主校验 `part_index`、精确字段与键集、路径清单一致性、跨部分重复、漏项、越界及元数据隔离。模型在第五部分给出最终元数据和六问或 drawing-four/AC-238 判级。宿主顺序合并原八字段答卷，采用第五部分的 `request_hash`。`review-parts.jsonl` 逐字节保留五个原始 result，`answer.json` 保存合并答卷。完整 attempt 包含 `input.ndjson`、`stream.jsonl`、`cli.log`、`stderr.log`、`execution.json`、`terminal.jsonl`、`review-parts.jsonl`、`answer.json`、`report.json`。[共享宿主](../../../.tmp/run_agy_review_evidence.py)
- 两份 binding 升为 `@5`，记录部分数、键集、逐部分消息和 `structured_output` 摘要、合并答卷摘要及九件原件清单。注册从密封 input、stream、terminal 和 review-parts 重建答卷、报告及 binding。Baseline 保留原 PRD 定义区间、六问实际引用和零发现。首钉保留全量 coverage、作者互异、报告路径与父目录 Windows 密封以及官方 `codist.review check`。两份行号补充视图和三个首钉干跑补充原件继续绑定，`materials_read` 只列批准材料。[Baseline 宿主](../../../.tmp/run_prd_rev54_baseline_legalization.py) · [首钉宿主](../../../.tmp/run_drw0065_review.py) · [注册包装器](../../../.tmp/register_drw0065.py)
- Baseline 外层 3600 秒，首钉外层 5400 秒。一个单调截止时点覆盖组装 stdin、材料轮、五个审查轮与重放。超时时 Windows Job 终止进程树，宿主保留已返回的部分原件。沙箱夹具曾在作者日志密封期间新建 baseline attempt 目录时观察到父目录 file ID 变化。宿主现在先预留唯一空目录，随后封装作者链。原件仍在确认进程退出和快照检查后以独占创建写入，Windows 密封不变。官方 neon 干跑仍为 3600 秒和 8192 原始字节 helper。`review.code`、`review.prd` 与 sol/neon worker 配置保持原值。

## 离线证据

```powershell
$env:PYTHONPATH = "$PWD\.tmp;$env:PYTHONPATH"
python -B -X utf8 -m unittest -v test_drw0065_registration_review test_drw0065_bootstrap_snapshot test_drw0065_review_session test_prd_rev54_legalization test_agy_review_evidence
python -B -X utf8 -m codist.rules check
python -B -X utf8 -m codist.ledger verify --full
python -B -X utf8 -m codist.drawing check drawings/DRW-0065.md --stage list --json
```

- 修前分别运行共享 Schema 的 `part_index` 断言，以及原生续步与逐消息终态的回放断言，均退出 1。修后通过。新增反例覆盖错序、缺段、重复 JSON 键、跨部分重复、越界键、`materials_read` 不一致、额外 stdin 发送、早段元数据、部分原件篡改、超时保留和重放预算。原有基线定义、六问、首钉四问、Windows 封装、零写入和行号视图测试一并复跑。
- 五套共 132 项，131 项通过。Windows 未授予 symlink 创建权限，`test_sealed_path_rejects_symlink` 因 WinError 1314 跳过。测试输出 SHA-256 为 `ca2d3a394ff67036c313f207420484adb763fcfe5765e0670d6bfd2212218c5b`。[测试日志](../../../.tmp/drw0065-carbon-r23-tests.out)
- 213 份 `.tmp` 顶层 Python 文件通过 AST 解析。候选机器块解析通过，正文摘要与机器块计算值一致。回退最后一条 forbidden 可重建 r22 机器哈希。规则块检查与完整账本校验均退出 0，物理头仍为 seq 2024。当前稿只读 `drawing check --stage list` 退出 1，列出 `E_DRY_RUN_OPEN` 与 `E_PLACEHOLDER_MISSING`。前者指向旧干跑记录的候选哈希，后者指向缺失的本版正式首钉评审记录。

## 候选与材料

| 对象 | 核对值 |
|---|---|
| 未签字候选 | 70,976 字节，全文 SHA-256 `a42318e879aec8024e1d3ada2770996ca2444ae08cb012392d35408aaecc66d8`，机器 `drawing_hash=a71e9c4d67f1d48d842a988d0ca0e4791cb5d335b682a4ced2b8d7af845088dd`。 |
| 作者链 | 120 条 forbidden 唯一，十五份真实 workspace-write 日志命中禁写集且会话互异。末位 `drw0065-carbon-multipart-r23.log` 会话为 `01a24eba-1fae-7081-978b-854e1f71c909`。 |
| PRD baseline | 58 个唯一批准路径，2,654,928 原始字节。离线 stdin 为 2,901,719 字节，17 个材料块加 5 个评审部分，单条上限实测 160,000 字节。定义视图有 214 REQ、240 AC，22,718 字节，SHA-256 `52c2ba10f451f1d2b4a024db232c67b0162e8c0acf63152bcf2ddb7d80e6da59`。 |
| 首钉 | 77 个唯一批准路径。现存 75 份共 4,303,393 原始字节，余下是待正式生成的 PRD rev54 合法化报告与 binding。 |
| 批准 bootstrap | 原 15,490 字节，SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。 |

## 正式步骤待执行

本班完成离线实现与核验。真实 Carbon 模型、正式 baseline 重跑、正式上游证据与干跑提示词生成、官方干跑、首钉、验收、签字、注册、impact r2、宿主扫描、bootstrap、激活、派工和 Git 写入均未执行。既有 override、失败 attempt、账本、注册表及历史评审原件保持原样。[当前状态](status.md)
