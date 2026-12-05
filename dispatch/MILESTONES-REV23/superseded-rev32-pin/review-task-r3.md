# 评审任务（第 3 轮）：`docs/MILESTONES.draft.md` rev23

你是**独立只读评审者**。只读：不写、不改任何文件、不跑测试套件、不做 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本（本机 `py` 可用；你若用不了就用 PowerShell
解析 JSON/markdown）、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文的事实陈述——每条自己核。

本轮只针对上一轮（`codex-r2.md`，结论 PASS-WITH-NOTES、无 P0/P1、两条 P2）的修复做复核，
并重新独立评一遍五项核心问题。**被评制品 `docs/MILESTONES.draft.md` 自 r2 之后没有再改**；
本轮改的只有 `dispatch/MILESTONES-REV23/**` 里的证据与说明。

## 上一轮两条 P2 的处理

| id | 上一轮要求 | 本轮处理 |
|---|---|---|
| MS23-07 | 原派工合同仍把 `check` exit 0 说成 `E_MS_ARCH_*` 全清；要更正说明，并要求回执记录 `now`、grant ID、来源、M5C/M6 范围、到期、hold 未清、正式确认需重判 | `dispatch/MILESTONES-REV23/prompt.md` 末尾追加了「更正（worker 补记 / ANNOTATION）」一节，逐条写清 `check` 不调用 `arch_gate_report`、hold 未清、以及确认必须用真实时点重判；同样四项值会逐字进 `report.md`（按合同，`report.md` 只在评审落盘后写，本轮尚未存在） |
| MS23-08 | 「所列代码的真实输出」不准确、文件含 117 个 U+FFFD、要给出实际完整命令或标明摘要转换 | 证据改由一个**入库的只读脚本**生成：`dispatch/MILESTONES-REV23/work/arch_gate_probe.py`（源码可读）。它把 `arch_gate_report` 的**原始返回**（findings 原样、gate 原样）由 Python 以 UTF-8 直接写盘：`dispatch/MILESTONES-REV23/run/05-arch-gate.json`（结构化原文）与 `05-arch-gate.txt`（同一份数据的可读版）。两个文件的 U+FFFD 计数均为 0。命令是 `py dispatch/MILESTONES-REV23/work/arch_gate_probe.py`，记录在 `run/gates.log` |

请核：这两个文件是否与脚本输出一致、是否仍是「摘要转换」、是否还有替换字符；`prompt.md`
的补记是否说清了 check 与确认门的区别；「回执在评审落盘后才写」这个时序是否是合规的
处理方式（还是你仍要求先写回执）。

## 被评对象与材料（路径已核对）

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` + 正文） |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | 权威需求集：应为 rev32 / 152 REQ / 178 AC |
| `ledger/*.jsonl` 的 `prd.registered` / `arch.registered` / `milestones.confirmed` | 上游 pin 与 plan 版本的唯一权威 |
| `arch/ARCH-0001.md`、`arch/grants/GRANT-M5C-M6-2026-11-12.json` | ARCH 工作文件（应为 revision 18）与授权文件 |
| `docs/plan.milestones.json` | rev22 已确认计划的投影，用来核「既有里程碑没被改动」 |
| `src/codist/milestones.py`、`src/codist/arch_impact.py` | 门规则与影响面/授权判定 |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…152 的来源锚点（#01…#15） |
| `run/01-ms-check.out` `run/02-ms-propose.out` `run/03-arch-check.out` `run/04-doctor.out` | 四条验收命令的真实输出（仓库根 `run/`） |
| `dispatch/MILESTONES-REV23/run/gates.log` | 上述命令的追加流水（含退出码） |
| `dispatch/MILESTONES-REV23/work/arch_gate_probe.py`、`run/05-arch-gate.json|.txt` | ARCH 确认门的独立只读证据（脚本 + 原始输出） |
| `dispatch/MILESTONES-REV23/prompt.md` | 派工合同，末尾有本轮追加的更正补记 |

## 必须逐条回答的五个问题

每问先给结论（通过 / 有问题）再给证据（文件 + 行号或 REQ 清单）。发现问题按
`P0`（会导致注册或派工错）/ `P1`（结论不成立或覆盖错）/ `P2`（可复核的不一致）/
`P3`（措辞）分级，并给可执行修法。

1. **REQ 覆盖**：PRD 机器块的 152 条 `req_id` 全集 vs `milestones[].req_refs` 并集。
   是否一条不漏、一条不重、无 PRD 之外的 REQ？`sum(req_refs)` 与 PRD 条数是否相等？
   给出遗漏/重复的完整清单（没有就明说）。
2. **`after` 依赖**：11 个里程碑的 `after` 有无悬空、自指、环？M7→M8→M9 是否与正文边界一致？
   M1…M6、M5B、M5C 的 `after`、`from_state`/`to_state` 是否与 `docs/plan.milestones.json`
   逐字一致（只允许原 M7/M8 改名后 after 引用同步）？
3. **M7 的 from/to_state**：REQ-140…REQ-152 逐条列出，与 M7 的 `from_state`/`to_state` 对表。
   `to_state` 是否**每一条**都有对应说法（点出仍缺的 REQ）？是否写了 13 条以外的内容（把 M8
   的督导 tick 调度或 M9 的代码三遍评审写进 M7）？`from_state` 是否与 M6 的 `to_state` 和真实
   仓库状态相符？
4. **上游 pin 逐字一致**：`prd{id,rev,hash}` 是否等于 `prd.registered` 中 PRD-0001 rev32 的
   `prd_hash`；`arch{id,rev,hash}` 是否等于 `arch.registered` 中 ARCH-0001 rev18 的 `arch_hash`；
   rev18 是否账本里 ARCH-0001 的**最新**已注册版本（不是 `arch/REGISTRY.json` 的 rev3/rev4）；
   ARCH rev18 事件里钉的 `prd` 是否同为 PRD-0001 rev32 / 同一 hash。
5. **`scale_hint` 自洽**：`target_count` / `target=11` / `derived_count=11` 与实际 11 个是否一致；
   `rationale` 是否与事实相符（152 REQ / 178 AC、操作员 3 个拆分决定、原 `percent=10` 推出 10
   与实际 11 不符）；有没有为迁就 percent 而合并里程碑；`rationale` 有没有夸大或虚构。

## 另外请核

- 正文 `## rev23` 一节与机器块是否互相矛盾（里程碑个数、REQ 计数、谁归 M7/M8/M9）；
  开头「十一个里程碑，152 条需求全部有归属」与表前「rev20 快照」说明是否自洽。
- `run/01-ms-check.out` 为空（exit 0）与 `src/codist/milestones.py` 的判据是否相容。
- 若你认为 `check` 的空输出仍不足以证明需求归属 152 条全中，请说明你会怎么独立复核。

## 输出格式（Markdown）

1. 五个问题的答案，逐条带证据；
2. 上一轮 2 条 P2 的复核结论（每条：已解决 / 未解决 / 部分解决）；
3. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
4. 最后一行 `VERDICT: PASS` / `VERDICT: PASS-WITH-NOTES` / `VERDICT: FAIL`，其上一行一句话
   说明依据（有 P0/P1 必须 FAIL）。
