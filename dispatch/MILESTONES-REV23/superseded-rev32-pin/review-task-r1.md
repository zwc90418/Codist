# 评审任务：`docs/MILESTONES.draft.md` rev23（M7 worker / M8 督导 / M9 代码评审）

你是**独立只读评审者**。只读：不写任何文件、不改任何文件、不跑测试套件、不做任何 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文件里的事实陈述——每条都要自己从盘上核。

## 被评对象与材料

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` 机器块 + 正文） |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | 权威需求集：`revision`、`requirements[]`、`acceptance[]`；当前应为 rev32 / 152 REQ / 178 AC |
| `ledger/` 的 `prd.registered` / `arch.registered` / `milestones.confirmed` 事件 | 上游 pin 与 plan 版本的唯一权威 |
| `arch/ARCH-0001.md` + 账本 `arch.registered`（ARCH-0001 rev18） | ARCH pin 的事实来源（注意：`arch/REGISTRY.json` 是旧投影，**不是**权威） |
| `docs/plan.milestones.json` | rev22 已确认计划的投影：用来核对「既有里程碑没被改动」 |
| `src/codist/milestones.py` | 门规则：`validate` / `check_scale` / `upstream_pin_findings` / `arch_gate` |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…REQ-152 的需求来源锚点（#01…#15） |
| `dispatch/MILESTONES-REV23/run/01-ms-check.out` … `04-doctor.out` | 本次跑过的机器门输出（可复核，不作为结论） |

## 背景（需自行核实，不要照抄）

PRD rev32 新增 REQ-140…REQ-152（13 条 worker 运行时需求）。操作员决定：新增 M7（worker 运行时），
原 M7（督导运行时）顺延为 M8，原 M8（代码三遍评审）顺延为 M9；`scale_hint` 从
`percent=10` 改成 `target_count=11`。

## 必须逐条回答的五个问题

对每一问，**先给结论（通过 / 有问题），再给证据**（文件 + 行号或 REQ 清单）。发现问题时按
`P0`（会导致注册或派工错）/ `P1`（结论不成立或覆盖错）/ `P2`（可复核的不一致、说清但没写对）/
`P3`（措辞）/ 分级，并给出可执行的修法。

1. **REQ 覆盖**：把 `prd/PRD-0001.md` 机器块里的 152 条 `req_id` 取全集，与
   `docs/MILESTONES.draft.md` 机器块里 `milestones[].req_refs` 的并集逐条比对。是否**一条不漏、
   一条不重**（同一 REQ 不得出现在两个里程碑）？是否出现 PRD 里不存在的 REQ？给出遗漏与重复的
   完整清单（没有就明说没有）。同时核 `sum(req_refs)` 与 PRD 条数是否相等。
2. **`after` 依赖**：11 个里程碑的 `after` 是否只指向已声明的 id（无悬空）、是否指向自己、是否成环？
   M7 → M8 → M9 的先后是否与正文「三个里程碑的边界」一节一致？M1…M6、M5B、M5C 的 `after` 是否
   与 `docs/plan.milestones.json`（rev22 投影）逐字一致（只允许原 M7/M8 改名后引用同步）？
3. **M7 的 from/to_state**：把 REQ-140…REQ-152 逐条列出，与 M7 的 `from_state` / `to_state`
   对表。`to_state` 是否覆盖这 13 条（点出**哪条 REQ 在 to_state 里没有任何对应说法**）？
   `to_state` 是否写了 13 条以外的东西（写超范围，即把 M8 的督导 tick 调度或 M9 的代码三遍评审
   写进 M7）？`from_state` 是否准确描述了「插入 M7 之前」的真实状态（对照 M6 的 `to_state`）？
4. **上游 pin 逐字一致**：`prd{id,rev,hash}` 是否等于账本 `prd.registered` 里 PRD-0001 rev32 的
   `prd_hash`；`arch{id,rev,hash}` 是否等于账本 `arch.registered` 里 ARCH-0001 rev18 的 `arch_hash`；
   ARCH rev18 是否就是账本里 ARCH-0001 的**最新**已注册版本（不是 `arch/REGISTRY.json` 里的
   rev3/rev4）；ARCH rev18 注册事件里钉的 `prd` 是否也是 PRD-0001 rev32 / 同一 hash。
   用只读命令复核，例如：
   `set PYTHONPATH=src` 后 `py -c "from codist import review_store; print(review_store.registered_content_hash('.','prd','PRD-0001',32)); print(review_store.registered_content_hash('.','arch','ARCH-0001',18))"`。
5. **`scale_hint` 自洽**：`mode=target_count`、`target=11`、`derived_count=11` 是否与实际里程碑
   个数（11）一致；`rationale` 是否与事实相符（152 REQ / 178 AC 的规模、操作员的 3 个拆分决定、
   原 `percent=10` 推导出 10 与实际 11 不符）；有没有出现「为迁就 percent 口径而合并里程碑」
   的痕迹（例如 M7 同时收督导 tick 或代码评审）；`rationale` 有没有夸大或虚构。

## 另外请顺手核（有则报，无则明说）

- 正文新增的 `## rev23` 一节与机器块是否互相矛盾（里程碑个数、REQ 计数、谁归 M7/M8/M9）。
- 文档开头「十一个里程碑，152 条需求全部有归属」是否与机器块一致。
- `01-ms-check.out` 为空（exit 0）是否与上面的事实一致：即机器门真的跑不出
  `E_MS_REQ_ORPHAN` / `E_MS_PRD_MISMATCH` / `E_MS_ARCH_*` / `E_MS_SCALE_MISMATCH`；
  若你认为空输出不可信，说明你会怎么独立复核（例如对 `src/codist/milestones.py` 的判据手算）。

## 输出格式（Markdown）

1. 五个问题的答案，逐条带证据；
2. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
3. 最后一行为 `VERDICT: PASS` 或 `VERDICT: PASS-WITH-NOTES` 或 `VERDICT: FAIL`，
   并在其上面一行用一句话说明依据（有 P0/P1 必须 FAIL）。
