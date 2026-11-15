# 评审任务（定稿 pin 的第 3 轮）：`docs/MILESTONES.draft.md` rev23（PRD rev33 / ARCH rev19）

你是**独立只读评审者**。只读：不写、不改任何文件、不跑测试套件、不做 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文的事实陈述——每条自己核。

## 上一轮 findings 的处理

上一轮（`codex-r2.md`）PASS-WITH-NOTES：五项核心通过、P0/P1=0，留 1 条 P2 + 1 条 P3。

| id | 级别 | 要求 | 本轮处理 |
|---|---|---|---|
| MS23-PIN-02 | P2 | `prompt.md` 补记与 `05-arch-gate.*` 仍宣称「major hold、依赖 M5C/M6 grant」，但 33/19 的影响面记录已是 `level=none`；要求重采两种 `now` 情形并更新补记 | 已重采 `run/05-arch-gate.json|.txt`：两个 case 均为 `findings=[]`、`gate={"kind":"none","impact":"none"}`；`prompt.md` 的「定稿补记」整段改写为最新事实，并明确它**取代**上文「更正」段里的 major/grant 描述（那段只作历史） |
| MS23-09 | P3 | probe 的「只读／未改任何仓库文件」措辞 | 按合同 P3 **只记录不改**，仍保留 |

请核：`run/05-arch-gate.json|.txt` 是否确实是当前 `(PRD rev33, ARCH rev19)` 与
`arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`（`level=none`）的一致结果；`prompt.md`
里是否还有**仍然生效**的旧表述会把读者带向「major hold / 需要 grant / pin 32/18」；
`superseded-rev32-pin/` 里的旧记录是否被清楚地标成历史。P3 的「只记录不改」是否可接受
（合同原文：「P0/P1/P2 改文本修完再复审，直到归零；P3 记录不改」）。

## 材料（路径已核对）

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` + 正文），pin 定稿，17833 字节，自 r1 后未改 |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | revision 33 / 152 REQ / 178 AC |
| `ledger/*.jsonl` | `prd.registered`(seq244)、`arch.registered`(seq245)、`milestones.confirmed`(最后 rev22) |
| `arch/ARCH-0001.md`、`arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json` | ARCH rev19 工作文件与影响面记录（`level=none`） |
| `docs/plan.milestones.json` | rev22 已确认投影（核「既有里程碑没被改动」） |
| `src/codist/milestones.py`、`src/codist/arch_impact.py`、`src/codist/review_store.py` | 门规则、「最新已注册版本」与影响面放行判定 |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…152 的来源锚点（#01…#15） |
| `run/01…04-*.out`、`dispatch/MILESTONES-REV23/run/gates.log` | 四条验收命令的真实输出与流水（含 exit 码） |
| `dispatch/MILESTONES-REV23/run/05-arch-gate.json|.txt`、`work/arch_gate_probe.py` | ARCH 确认门的最新证据（脚本 + 原始输出） |
| `dispatch/MILESTONES-REV23/prompt.md` | 派工合同 + 「更正」段（历史）+ 「定稿补记」（现行） |
| `dispatch/MILESTONES-REV23/superseded-rev32-pin/` | 作废的 rev32/rev18 三轮记录 |

## 需要重新确认的五项（结论 + 证据）

1. **REQ 覆盖**：PRD 152 条 `req_id` vs `req_refs` 并集：漏/重/越界清单，`sum` 是否 152。
2. **`after`**：11 个节点有无悬空/自指/环；M1…M6、M5B、M5C 的 `after`/`from_state`/`to_state`
   是否与 `docs/plan.milestones.json` 逐字一致。
3. **M7 的 from/to_state**：REQ-140…152 逐条对表；仍缺哪条、有无写超（M8 tick / M9 三遍评审）。
4. **上游 pin**：是否等于账本最新已注册（PRD 33 / ARCH 19）且三方一致；`arch.rev=18` 是否会被判
   `E_MS_ARCH_STALE`。
5. **`scale_hint`**：`target_count=11` 与实际情况、`rationale` 是否自洽。

## 输出格式（Markdown）

1. 五项结论（每条带证据）；
2. 上一轮 2 条 findings 的复核结论（已解决 / 未解决 / 部分解决）；
3. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
4. 最后一行 `VERDICT: PASS` / `VERDICT: PASS-WITH-NOTES` / `VERDICT: FAIL`，其上一行一句话依据
   （有 P0/P1 必须 FAIL）。
