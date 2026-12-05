# 评审任务：`docs/MILESTONES.draft.md` rev23（pin 定稿版：PRD rev33 / ARCH rev19）

你是**独立只读评审者**。只读：不写、不改任何文件、不跑测试套件、不做 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本（本机 `py` 可用；你若用不了就用 PowerShell
解析 JSON/markdown）、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文的事实陈述——每条自己核。

## 为什么有这一轮（不要把它当成第 1 轮）

被评对象此前已按 PRD rev32 / ARCH rev18 评审过三轮（r1 FAIL → r2 PASS-WITH-NOTES →
r3 P0/P1/P2=0）。之后现场变了两次，pin 必须重钉到**运行时最新已注册版本**：

- PRD-0001 已注册 **rev33**（账本 seq244）：内容与 rev32 逐字相同，只改 `revision` 与
  `confirmation`（operator 夜间授权代签）。所以 `prd` pin 从 rev32 换成 rev33。
- ARCH-0001 已注册 **rev19**（账本 seq245）：只把 PRD pin 从 rev32 换到 rev33，
  组件/模块/层/ADR 与 rev18 逐字相同。所以 `arch` pin 从 rev18 换成 rev19（rev18 现在是旧版，
  按门规则会报 `E_MS_ARCH_STALE`）。

两处 pin 改完，机器门的四条命令全绿。**旧的三轮记录（rev32/rev18 那版）已作废**，归档在
`dispatch/MILESTONES-REV23/superseded-rev32-pin/`（含旧 `report.md`、旧题面、旧 codex 记录）。
本轮按**最终字节**重评，评审记录也会绑最终字节。

## 被评对象与材料（路径已核对）

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` + 正文），pin 已定稿 |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | 权威需求集：应为 revision 33 / 152 REQ / 178 AC |
| `ledger/*.jsonl` 的 `prd.registered`(seq244) / `arch.registered`(seq245) / `milestones.confirmed` | 上游 pin 与 plan 版本的唯一权威 |
| `arch/ARCH-0001.md` | ARCH 工作文件：应为 revision 19、`prd` pin 为 PRD-0001 rev33 |
| `docs/plan.milestones.json` | rev22 已确认计划的投影，用来核「既有里程碑没被改动」 |
| `src/codist/milestones.py`、`src/codist/arch_impact.py`、`src/codist/review_store.py` | 门规则与「最新已注册版本」判定 |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…152 的来源锚点（#01…#15） |
| `run/01-ms-check.out` `run/02-ms-propose.out` `run/03-arch-check.out` `run/04-doctor.out` | 四条验收命令的真实输出（仓库根 `run/`，UTF-8） |
| `dispatch/MILESTONES-REV23/run/gates.log` | 上述命令与诊断命令的追加流水（含退出码） |
| `dispatch/MILESTONES-REV23/work/arch_gate_probe.py`、`run/05-arch-gate.json|.txt` | ARCH 确认门的独立只读证据（脚本 + 原始输出） |
| `dispatch/MILESTONES-REV23/prompt.md` | 派工合同，末尾有关于 `check` ≠ ARCH 确认门的更正补记 |

## 必须逐条回答的五个问题

每问先给结论（通过 / 有问题）再给证据（文件 + 行号或 REQ 清单）。发现问题按
`P0`（会导致注册或派工错）/ `P1`（结论不成立或覆盖错）/ `P2`（可复核的不一致）/
`P3`（措辞）分级，并给可执行修法。

1. **REQ 覆盖**：PRD 机器块的 152 条 `req_id` 全集 vs `milestones[].req_refs` 并集。
   是否一条不漏、一条不重（包括同一里程碑内部重复）、无 PRD 之外的 REQ？
   `sum(req_refs)` 与 PRD 条数是否相等？给出遗漏/重复的完整清单（没有就明说）。
2. **`after` 依赖**：11 个里程碑的 `after` 有无悬空、自指、环？M7→M8→M9 是否与正文边界一致？
   M1…M6、M5B、M5C 的 `after`、`from_state`/`to_state` 是否与 `docs/plan.milestones.json`
   逐字一致（只允许原 M7/M8 改名后 after 引用同步）？
3. **M7 的 from/to_state**：REQ-140…REQ-152 逐条列出，与 M7 的 `from_state`/`to_state` 对表。
   `to_state` 是否**每一条**都有对应说法（点出仍缺的 REQ）？是否写了 13 条以外的东西（把 M8
   的督导 tick 调度或 M9 的代码三遍评审写进 M7）？`from_state` 是否与 M6 的 `to_state` 和真实
   仓库状态相符（不许把已存在的 `codist.next` 判阶段说成不存在）？
4. **上游 pin：必须等于「运行时最新已注册版本」，且逐字一致**。
   - `prd{id,rev,hash}` 是否等于账本 `prd.registered` 里 PRD-0001 的**最大** revision（应为 33）
     及其 `prd_hash`；
   - `arch{id,rev,hash}` 是否等于 `arch.registered` 里 ARCH-0001 的**最大** revision（应为 19）
     及其 `arch_hash`；**钉 rev18 是否会报 `E_MS_ARCH_STALE`**（请按源码确认）；
   - ARCH rev19 注册事件里钉的 `prd` 是否同为 PRD-0001 rev33 / 同一 hash（三方 pin 一致）；
   - 用只读命令复核，以打印为准：
     `py -c "from codist import review_store; print(review_store.latest_revision('.','arch','ARCH-0001')); print(review_store.registered_content_hash('.','arch','ARCH-0001',19))"`
     与同样的 PRD rev33 调用。
5. **`scale_hint` 自洽**：`target_count` / `target=11` / `derived_count=11` 与实际 11 个是否一致；
   `rationale` 是否与事实相符（152 REQ / 178 AC、操作员 3 个拆分决定、原 `percent=10` 推出 10
   与实际 11 不符）；有没有为迁就 percent 而合并里程碑；`rationale` 有没有夸大或虚构。

## 另外请核

- 正文 `## rev23` 一节与机器块是否互相矛盾（里程碑个数、REQ 计数、谁归 M7/M8/M9）；
  开头「十一个里程碑，152 条需求全部有归属」与表前「rev20 快照」说明是否自洽。
- `run/01-ms-check.out` 为空（exit 0）与 `src/codist/milestones.py` 的判据是否相容；
  `arch check` 与 `doctor` 的退出码是否与 `gates.log` 一致。
- ARCH 确认门：`05-arch-gate.json|.txt` 的结论是否被误当成「major hold 已解除」；
  正式确认需要什么（`now`、授权范围 M5C/M6、到期 2026-11-30）请写清。
- 上一轮归档里的旧记录是否被正确地标注为「作废」，有没有哪条结论被本轮新文本推翻。

## 输出格式（Markdown）

1. 五个问题的答案，逐条带证据；
2. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
3. 最后一行 `VERDICT: PASS` / `VERDICT: PASS-WITH-NOTES` / `VERDICT: FAIL`，其上一行一句话
   说明依据（有 P0/P1 必须 FAIL）。
