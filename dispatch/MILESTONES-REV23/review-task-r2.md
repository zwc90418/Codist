# 评审任务（定稿 pin 的第 2 轮）：`docs/MILESTONES.draft.md` rev23（PRD rev33 / ARCH rev19）

你是**独立只读评审者**。只读：不写、不改任何文件、不跑测试套件、不做 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文的事实陈述——每条自己核。

上一轮（`codex-r1.md`，定稿 pin 的第一轮）结论 PASS-WITH-NOTES：五项核心通过，P0=0、P1=0，
留 1 条 P2 + 1 条 P3。本轮只复核 P2 的修复，并重新独立评一遍；**被评制品自上一轮后未改**
（改的只有 `dispatch/MILESTONES-REV23/prompt.md` 的补记）。

## 上一轮 findings 的处理

| id | 级别 | 要求 | 本轮处理 |
|---|---|---|---|
| MS23-PIN-01 | P2 | 活跃合同仍要求 pin 32/18，且「更正」段把当前证据描述成旧版本对 | `prompt.md` 末尾追加「定稿补记」：明确上文第 1 条的 32/18 已失效、现行是 `prd rev33 / arch rev19`（附账本 seq244/245 与完整哈希）、`arch.rev=18` 会报 `E_MS_ARCH_STALE`；并改写证据对应关系：`05-arch-gate.*` 已重采为 `PRD-0001.rev33__ARCH-0001.rev19`，判定结论（hold 未清、grant M5C/M6、到期 2026-11-30）不变；同时写明 rev32/rev18 的三轮记录作废并归档 |
| MS23-09 | P3 | probe 的「只读／未改任何仓库文件」措辞不准确 | 按合同 P3 **只记录不改**（本轮仍保留，仍未修）；如果你认为这条已升级成 P1/P2，请说明理由 |

请核：`prompt.md` 的补记是否让「活跃合同 ↔ 定稿 pin ↔ 证据文件」三者一致；有没有仍会误导读者的
旧 pin 表述（例如 `prompt.md` 第 14 行、第 40 行、`run/baseline.md`）；P3 的「只记录不改」是否是
可接受的收口方式（合同原文：「P0/P1/P2 改文本修完再复审，直到归零；P3 记录不改」）。

## 被评对象与材料（路径已核对）

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` + 正文），pin 定稿，17833 字节 |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | 权威需求集：revision 33 / 152 REQ / 178 AC |
| `ledger/*.jsonl` | `prd.registered`(seq244)、`arch.registered`(seq245)、`milestones.confirmed`(最后 rev22) |
| `arch/ARCH-0001.md` | ARCH 工作文件：revision 19、`prd` pin = PRD-0001 rev33 |
| `docs/plan.milestones.json` | rev22 已确认投影（核「既有里程碑没被改动」） |
| `src/codist/milestones.py`、`src/codist/arch_impact.py`、`src/codist/review_store.py` | 门规则与「最新已注册版本」判定 |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…152 的来源锚点（#01…#15） |
| `run/01…04-*.out`、`dispatch/MILESTONES-REV23/run/gates.log` | 四条验收命令的真实输出与追加流水（含 exit 码） |
| `dispatch/MILESTONES-REV23/run/05-arch-gate.json|.txt`、`work/arch_gate_probe.py` | ARCH 确认门证据（脚本 + 原始输出） |
| `dispatch/MILESTONES-REV23/prompt.md` | 派工合同 + 更正补记 + 本轮定稿补记 |
| `dispatch/MILESTONES-REV23/superseded-rev32-pin/` | 作废的 rev32/rev18 三轮记录（只作历史） |

## 需要重新确认的五项（结论 + 证据）

1. **REQ 覆盖**：PRD 152 条 `req_id` vs `req_refs` 并集：漏/重/越界清单，`sum` 是否 152。
2. **`after`**：11 个节点有无悬空/自指/环；M1…M6、M5B、M5C 的 `after`/`from_state`/`to_state`
   是否与 `docs/plan.milestones.json` 逐字一致。
3. **M7 的 from/to_state**：REQ-140…152 逐条对表；仍缺哪条、有无写超（M8 tick / M9 三遍评审）。
4. **上游 pin**：是否等于账本最新已注册（PRD 33 / ARCH 19）且三方一致；`arch.rev=18` 是否会被判
   `E_MS_ARCH_STALE`。
5. **`scale_hint`**：`target_count=11` 与实际情况、`rationale` 是否自洽，有无为迁就 percent 合并。

## 输出格式（Markdown）

1. 五项结论（每条带证据）；
2. 上一轮 2 条 findings 的复核结论（已解决 / 未解决 / 部分解决）；
3. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
4. 最后一行 `VERDICT: PASS` / `VERDICT: PASS-WITH-NOTES` / `VERDICT: FAIL`，其上一行一句话依据
   （有 P0/P1 必须 FAIL）。
