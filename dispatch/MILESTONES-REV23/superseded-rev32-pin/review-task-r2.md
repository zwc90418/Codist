# 评审任务（第 2 轮）：`docs/MILESTONES.draft.md` rev23

你是**独立只读评审者**。只读：不写、不改任何文件、不跑测试套件、不做 Git 写操作。
允许的只读取证：读仓库文件、`py -c` 只读脚本（本机 `py` 可用；若你的沙箱里不可用，用
PowerShell 解析 JSON/markdown 也一样）、`Get-Content`/`Select-String`、读 `ledger/*.jsonl`。
不要相信本文的事实陈述——每条自己核。

上一轮（`dispatch/MILESTONES-REV23/codex-r1.md`，结论 FAIL）的 7 条 findings 已按下表处理，
本轮请先验证处理是否成立，再重新独立评一遍。

| id | 级别 | 上一轮要求 | 本轮的处理 |
|---|---|---|---|
| MS23-01 | P1 | M7 `to_state` 遗漏 REQ-144、145、149 | `to_state` 补了「只读干跑成功路径」（144）、「按类型 agent 通道与优先级探针及 `dispatch.deferred`」（145）、「worker 只申请不自裁」（149）；13 条 REQ 的逐条对照见下 |
| MS23-02 | P2 | `from_state` 把已有的 next 判阶段/收据约定说成不存在 | 改为「M6 已有全局评审通道与探针，`codist.next` 也能判阶段；缺的是派发合同的强制约束：没有类型映射、没有提交门、没有机器收据 schema」 |
| MS23-03 | P2 | 「codex 自评审」窄化了 REQ-151 | 改为「配置决定的自评审边界」 |
| MS23-04 | P2 | 「既有九个里程碑」应为十个 | 已改「既有十个」，并把该段里旧编号的 M7/M8 写成「原 M7 / 原 M8」以免和新编号混淆 |
| MS23-05 | P2 | 开头六行表格与现行 11 个矛盾 | 表格保留原样，表前加一句：它是 rev20 快照、作为历史保留，现行口径 11 个以「rev23」一节与机器块为准 |
| MS23-06 | P2 | 评审材料里四份门输出路径写错 | 本文材料表已改成实际路径 `run/01…04-*.out`；ARCH 确认门的独立证据另见 `dispatch/MILESTONES-REV23/run/05-arch-gate.txt` |
| MS23-07 | P2 | `check` exit 0 不能证明 ARCH 确认门通过，要独立只读证据 + `now` + 放行来源 | 见下文「ARCH 确认门证据」；`check` 与确认门是两条路径，本文不再用 `check` 冒充确认门 |

## ARCH 确认门证据（只读命令的捕获输出）

`dispatch/MILESTONES-REV23/run/05-arch-gate.txt` 是下面这段只读代码的真实输出（未改任何文件）：

```
py -c "import json,re; from codist import milestones; from codist.ledger_store import Ledger; \
b=json.loads(re.search(r'```codist-milestones\n(.*?)\n```', open('docs/MILESTONES.draft.md',encoding='utf-8').read(), re.S).group(1)); \
ev=list(Ledger('.').verified_events()); \
print(milestones.arch_gate_report(b,'.',ev)); \
print(milestones.arch_gate_report(b,'.',ev,now='2026-11-16T02:30:00+08:00'))"
```

它记录的事实（请自己从该文件核，不要只看这段转述）：

- 不注入 `now`：两条 `E_MS_ARCH_HOLD`（(PRD-0001 rev32, ARCH-0001 rev18) 影响面 major、未走完四条通道；operator 授权未命中）。
- 注入 `now=2026-11-16T02:30:00+08:00`：findings 为空，`gate={"kind":"grant","grant_id":"GRANT-M5C-M6-2026-11-12",…,"expires_at":"2026-11-30T23:59:59+08:00","milestones":["M5C","M6"]}`。

请判断：这份证据是否足以支撑「确认时钉 rev18 可放行」；`check` 的 exit 0 与它是否被混为一谈；
如果放行依赖注入时钟 + 一个 2026-11-30 到期的授权，是否应当写进评审记录或回执让督导知道
（这是 P 几）。

## 被评对象与材料（路径已核对）

| 材料 | 用途 |
|---|---|
| `docs/MILESTONES.draft.md` | 被评对象（`codist/milestones@2` + 正文） |
| `prd/PRD-0001.md` 的 `codist-prd` 块 | 权威需求集：应为 rev32 / 152 REQ / 178 AC |
| `ledger/*.jsonl` 的 `prd.registered` / `arch.registered` / `milestones.confirmed` | 上游 pin 与 plan 版本的唯一权威 |
| `arch/ARCH-0001.md` | ARCH 工作文件（应为 revision 18） |
| `docs/plan.milestones.json` | rev22 已确认计划的投影，用来核「既有里程碑没被改动」 |
| `src/codist/milestones.py` | 门规则（`validate` / `check_scale` / `upstream_pin_findings` / `arch_gate_report`） |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | REQ-140…152 的来源锚点（#01…#15） |
| `run/01-ms-check.out` `run/02-ms-propose.out` `run/03-arch-check.out` `run/04-doctor.out` | 本次四条验收命令的真实输出（仓库根 `run/`，不是 `dispatch/…/run/`） |
| `dispatch/MILESTONES-REV23/run/gates.log` | 上述命令的追加流水（含退出码） |
| `dispatch/MILESTONES-REV23/run/05-arch-gate.txt` | ARCH 确认门的独立只读证据 |

## 必须逐条回答的五个问题

每问先给结论（通过 / 有问题）再给证据（文件 + 行号或 REQ 清单）。发现问题按
`P0`（会导致注册或派工错）/ `P1`（结论不成立或覆盖错）/ `P2`（可复核的不一致）/
`P3`（措辞）分级，并给可执行修法。

1. **REQ 覆盖**：PRD 机器块的 152 条 `req_id` 全集 vs `milestones[].req_refs` 并集。
   是否一条不漏、一条不重、无 PRD 之外的 REQ？`sum(req_refs)` 与 PRD 条数是否相等？
   给出遗漏/重复的完整清单（没有就明说）。
2. **`after` 依赖**：11 个里程碑的 `after` 有无悬空、自指、环？M7→M8→M9 是否与正文边界一致？
   M1…M6、M5B、M5C 的 `after` 是否与 `docs/plan.milestones.json` 逐字一致（只允许原 M7/M8
   改名后引用同步）？
3. **M7 的 from/to_state**：REQ-140…REQ-152 逐条列出，与本轮新的 `from_state`/`to_state` 对表。
   `to_state` 是否**每一条**都有对应说法（点出仍缺的 REQ）？是否写了 13 条以外的东西
   （把 M8 的督导 tick 调度或 M9 的代码三遍评审写进 M7）？`from_state` 是否与 M6 的 `to_state`
   和真实仓库状态相符（不许把已存在的 `codist.next` 判阶段说成不存在）？
4. **上游 pin 逐字一致**：`prd{id,rev,hash}` 是否等于账本 `prd.registered` 中 PRD-0001 rev32 的
   `prd_hash`；`arch{id,rev,hash}` 是否等于 `arch.registered` 中 ARCH-0001 rev18 的 `arch_hash`；
   rev18 是否账本里 ARCH-0001 的**最新**已注册版本（不是 `arch/REGISTRY.json` 的 rev3/rev4）；
   ARCH rev18 事件里钉的 `prd` 是否同为 PRD-0001 rev32 / 同一 hash。
5. **`scale_hint` 自洽**：`target_count` / `target=11` / `derived_count=11` 与实际 11 个是否一致；
   `rationale` 是否与事实相符（152 REQ / 178 AC、操作员 3 个拆分决定、原 `percent=10` 推出 10
   与实际 11 不符）；有没有为迁就 percent 而合并里程碑；`rationale` 有没有夸大或虚构。

## 另外请顺手核（有则报，无则明说）

- 正文 `## rev23` 一节与机器块是否互相矛盾（里程碑个数、REQ 计数、谁归 M7/M8/M9）。
- 开头「十一个里程碑，152 条需求全部有归属」与表格前的「rev20 快照」说明是否自洽。
- `run/01-ms-check.out` 为空（exit 0）：与上面事实是否相容？若你认为空输出不可信，说明你会
  怎么独立复核（例如对 `src/codist/milestones.py` 的判据手算，或跑一次负向对照）。负向对照
  已做过一次：删掉 M7 的 REQ-147 后 `check` 报 `E_MS_REQ_ORPHAN`、exit 2（记录在 `gates.log`）。

## 输出格式（Markdown）

1. 五个问题的答案，逐条带证据；
2. 上一轮 7 条 findings 的复核结论（每条：已解决 / 未解决 / 部分解决）；
3. `## Findings` 表：`severity | id | path | message`（没有就写「无」）；
4. 最后一行 `VERDICT: PASS` / `VERDICT: PASS-WITH-NOTES` / `VERDICT: FAIL`，其上一行一句话说明
   依据（有 P0/P1 必须 FAIL）。
