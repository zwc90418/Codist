## 结论

仍不可接受：r1 的历史守卫问题已修复，REQ-106 可按现有切分合同接受，但仍有检查漏报路径、收据数字错误及提前宣告复审通过的问题。

## r1 修复核对

- **P1-1：已修** —— [refresh.py:332](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:332) 对已有全文摘要的条目拒绝漂移；缺字段时，从固定历史提交重切同一条款，比较 `text/full_digest/section_digest`，heading 另比 `body_digest`。续行、未切成条款的正文及代码块变化均受覆盖。四份文档相对指定提交的 diff 均为空，未发现本轮输入可触发的新绕过路径。
- **P1-2：已修（补充依据后接受）** —— REQ-106 的来源节只有一个 heading fallback；整节确实写有“`claims init` 增量合并”。在不增加 clause、不改切分器的范围内，这是唯一现成载体。`proposal.md` 已明确区分来源能力与未展开的判据，足以作为本轮边界记录，不再阻塞。接受依据是正文与既有 fallback 规则；“strict 必须 0”本身不能证明语义覆盖。
- **P2-1：已修（原失败回退路径）** —— [refresh.py:241](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:241) 对 Git、文件、JSON、集合异常均终止，不再退回当前文件。但另有“有效 baseline 掩盖当前待修差异”的路径，见下。
- **P2-2：已修（撤回原降级建议）** —— 合同明确禁止降级任何 REQ 的来源锚点；这两条分别属于 REQ-114、REQ-111 的来源。保留 `prd` 符合合同，实际规范性依据由同节 c02 等条款承担。不要求为降级而违反合同明文。

## 新发现

### P0

无。

### P1

- **复审完成及零发现计数尚无依据。** [report.md:14](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/report.md:14) 已宣告 r1/r2 完成且最终全部为 0；读取时目录没有 `codex-r2.md`，r1 文件实际记录两个 P1、两个 P2。本次复审也有新发现，因此该“最终计数”不能作为验收证据。应待复审结果形成后据实更新。

### P2

- **有效 baseline 仍可能导致 `--check` 漏报待修差异。** [refresh.py:381](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:381) 用 `baseline → proposed` 计算 `changes`，[refresh.py:595](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:595) 又仅据此返回退出码。静态可推导：指定一份完整快照为 baseline，当前文件仅缺一个 `kind`；脚本内存补齐后恰好等于 baseline，于是报告无差异、strict `0 → 0`、退出 0，但当前文件仍缺字段，且 `--check` 没有修复它。应单独报告 `current → proposed`，存在待修差异时不能返回“无需修改”。

- **收据局部数字与数据不符。** [receipt.md:31](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/receipt.md:31) 写“48 条 prd、13 条 out_of_scope”，合计 61；实际修改的 51 条为 **34 条 prd、17 条 out_of_scope**。另第 50 行称顶层 `stats` 为“1129 条”，实际 `stats.clauses=1203`，只是历史 verdict 分项之和为 1129。应分别写清，不能称其为一致的历史计数。

### P3

无。

## 四问逐条回答

1. **judgments 有正文依据。** 两行均为 `review-reqs#09#c01/#c02` 删除 `target=REQ-122`；该节讲常量唯一权威，不在任何 REQ 的 `source_refs` 中，REQ-122 对应的是 `#11` wiring。TSV 与实际 target diff 完全一致，没有漏列本轮判定变化。

2. **没有把承载需求的条款降级。** 全部 verdict 原样保留；`#06/#09` 的 `out_of_scope` 是既有判定，proposal 已记录其候选需求边界。两个被质疑的背景条款保留 `prd` 符合本轮合同。

3. **固定输入下可复跑，`--check` 的业务写盘路径被提前返回挡住。** 即使同时指定 `--emit`，也不会进入保存或报告写入分支。脚本不改 verdict、不新增或重指 target；唯一例外是删除无来源归属的 `out_of_scope.target/targets`，且有 owners 守卫。默认检查与历史报告需区分；显式 baseline 的漏报问题见 P2。

4. **17 条认领逐一对应。** 全部为 `prd + 正确 target`，选中条款均位于对应 REQ 的 `source_refs`，17 个 clause ID 互不重复。摘录与原文相符；REQ-106 按 heading 加整节绑定接受，其他认领由条款及同段正文支撑。该结论不表示单条摘录逐字包含 PRD 的全部细化判据。

收据数字的只读复算结果：

| 项目 | 核对结果 |
| --- | --- |
| 总数、全量 verdict | 1303；prd 836、out_of_scope 467，其余 0，一致 |
| 修改范围 | 51 条修改、1252 条未动，一致 |
| 分类 | 回填 46、删除 target 2、heading 补绑 3，一致 |
| 字段变化 | text/kind/full_digest/section_digest 各 48，body_digest 8，target 删除 2 |
| finding 算术 | STALE 104、SHAPE 50、未认领 REQ 17，合计 171，与缺失字段及认领集合相符 |
| 局部 verdict、历史 stats | 不一致，见 P2 |

本轮仅做文件、Git 和内存数据核对；未运行测试套件或 Python 门禁，收据中的运行退出码与测试通过数未独立重跑。未修改文件、未提交。

## 计数

P0: 0 / P1: 1 / P2: 2 / P3: 0