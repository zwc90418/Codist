# DRW-0065 第二十二轮 Carbon 行号补充视图与审计修复

F-01 至 F-04 已落实修复并通过离线验证。候选仍待正式 Carbon 评审、签字、注册和激活。

## 审计原件

r21 独立 Carbon 审计原件位于 `.tmp/drw0065-r21-carbon-audit-0de72ad0957a44a6a3f92f39d0afca19/`。执行记录为 686.375 秒、4 条消息。以原有 stdin 帧恢复 13 份审计材料，核对每份摘要及 r21 候选 SHA，再以原 input、stream、terminal 和 answer 离线重放，确认全程零工具。答卷结论为 **fail**，F-01、F-02、F-03 为 P1，F-04 为 P2。

- 该历史审计的 `input.ndjson` SHA-256 为 `3eb6af431bad580c21a4718514938b43573ab9050be6a31200560728f978f5e0`。
- `stream.jsonl` SHA-256 为 `21f465a24f993a5023c7f1f4d9f9c56b3908ca104171b4ddd1221a34a24c4000`，`terminal.jsonl` 为 `fe8bb2ccdeba1331f295920a933b892ed1c3f005419216685d99a9acec01d1af`，`answer.json` 为 `c0940148c09b7fe4f404fc2bf2c4faf0f7a19271f5823204f6e484ceb874e459`。该次独立审计目录保存七件原件，发现及结论在答卷中。

## 修复与范围

| 发现 | 落点 |
|---|---|
| F-01 行号漂移 | 两条 Carbon 路径在同一 stdin 附加 `host/material-line-counts.json` 和 `host/prd-definition-lines.json`。行数和定义号均按原字节 `raw.splitlines()` 计算。定义视图和 baseline 判据共用定义解析，核对唯一机器块、注册快照和值与顺序。最终指令要求直接引用对应的精确区间，并按总行数核对尾界。注册重放从密封批准原字节重新生成视图，逐字节核对。两份视图只计入 `supplemental_coverage`。首钉继续逐字节绑定三个干跑补充文件。 |
| F-02 干跑提示词 | 提示词使用当前 Carbon 1800 秒外层 Job、160,000 UTF-8 字节消息内容上限、唯一 init、逐消息唯一 SUCCESS result、零工具、`terminal.jsonl`、最终 `structured_output` 和行号视图。官方 neon 干跑为 3600 秒，并用 8192 原始字节 helper。作者数量从 `AUTHOR_LOGS` 派生。 |
| F-03 上游证据 | 生成器描述分块 stdin 和八件正式 attempt 原件的密封重放，包含逐消息及最终 request_hash、零工具、最终结构化答卷和补充视图绑定。Carbon 与首钉的源码摘录按函数完整 AST 行区间生成。保留作者独立性、官方报告检查、impact 和 bootstrap 事实。 |
| F-04 候选正文 | §2、§3、§5 同步当前协议和十四份日志。末位 r22 日志纳入 `AUTHOR_LOGS`、图级 forbidden、评审绑定与注册封装。移除末位 forbidden 可复得 r21 机器哈希，机器合同的改动仅为该禁写条目。 |

保留 baseline 的定义区间、非模板理由、六问真实引用及零发现判据，以及首钉四问、AC-238 判级、全量覆盖、证据尾界、作者独立性、报告密封与官方校验。三个干跑补充原件继续排除在 `materials_read` 之外。使用候选 §2 作为当前评审运行口径，提示词将 V3 执行基线 §3 的旧首钉预算标为历史。T01 的 F-02 机器派生边界、收据单次读取、Windows 失败清理与批准 bootstrap 沿用原合同。

## 离线验证

```powershell
$env:PYTHONPATH = "$PWD\.tmp;$env:PYTHONPATH"
python -B -X utf8 -m unittest -v test_drw0065_registration_review test_drw0065_bootstrap_snapshot test_drw0065_review_session test_prd_rev54_legalization test_agy_review_evidence
python -B -X utf8 -m codist.rules check
python -B -X utf8 -m codist.ledger verify --full
```

- 修前红测 `ReportTests.test_baseline_replay_requires_generated_line_views` 实跑退出 1。原接缝接受缺少视图的 baseline stdin，未触发预期拒绝。修后同测试通过。
- 五套全量 126 项，125 通过，1 项因 Windows symlink 权限不足（WinError 1314）跳过。原始日志为 `.tmp/drw0065-carbon-r22-tests.out`。覆盖 454 个定义的逐项字段和值、原字节/路径顺序/哈希、提示词重放、补充视图替换拒绝、三个干跑补充原件、多 result/text_delta/finish、零工具、最终 structured_output、1800 秒 Job、快照零写入与注册重放。十四份作者夹具逐份检查 Windows 封装和会话互异。
- 212 份 `.tmp` 顶层 Python 文件通过 AST 检查。候选解析、正文与机器哈希、forbidden 唯一性、十四份真实日志会话与禁写覆盖、材料路径、bootstrap 字节和 `codist.rules check` 均通过。只读验链到 seq 2023，末三条为 PRD rev54、ARCH rev76 和 plan rev43 的注册或确认。

## 候选与材料摘要

| 对象 | 核对值 |
|---|---|
| 候选全文 | 69,385 字节，SHA-256 `049d526881635c1323b5dbb3879347ad58509212738f3dfb9cbc88bd198ffe29`。 |
| 机器块 | `drawing_hash=f2ae6e8e020a95d1537efd3c5d1636d090e5474c7467c01d2856e61cbebc1616`，119 条 forbidden 唯一。 |
| 作者链 | 十四个真实 workspace-write 会话互异，末位为 `drw0065-carbon-line-map-r22.log`，会话 `01a24e87-c4b5-7f51-a4d9-45ca055d3dbc`。 |
| PRD baseline 批准材料 | 58 个唯一路径，2,653,337 原始字节。离线构造的 stdin 共 2,896,003 字节、18 条消息，单条内容最大 160,000 字节。 |
| PRD 定义视图 | 22,718 字节，214 REQ、240 AC，SHA-256 `52c2ba10f451f1d2b4a024db232c67b0162e8c0acf63152bcf2ddb7d80e6da59`。 |
| 首钉批准材料 | 77 个唯一路径。现存 75 份共 4,278,469 字节，待生成 `reviews/PRD-0001.rev54.legalization-baseline.json` 与 `dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json`。 |
| 批准 bootstrap | SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。 |

## 未执行项

本班只做离线实现、检查与原件重放。未调用任何真实模型，未登记 override、执行正式 PRD 合法化 baseline、重建正式上游证据或干跑提示词、执行官方干跑或首钉、验收、签字、注册、写 impact r2、运行正式宿主扫描或 bootstrap、激活、督导派工或写 Git。正式前置扫描和两个当前评审绑定仍待督导宿主按链执行。
