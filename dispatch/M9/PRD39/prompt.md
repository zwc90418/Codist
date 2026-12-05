# M9-D3：PRD rev39（M9 需求进权威）——只在机器块里加 10 条 REQ + 10 条 AC + 升版记录

你是本仓施工 worker。这一轮**只改 `prd/PRD-0001.md`**，把 M9 的 10 条需求与验收写进机器块，
**不动任何 M1–M8 已收口 REQ 的语义**、**不 Git**、**不跑全量套件**、**不碰 `src/`**。

## 事实

- `prd/PRD-0001.md`：散文正文在 line 1–96，机器块 ```codist-prd 在 line 97–5696；当前 `"revision": 38`，
  最后一条 REQ 是 `REQ-171`、最后一条 AC 是 `AC-197`。
- M9 讨论稿已由督导移回 `reqdiscuss/codist/2026-11-24-m9-supervisor.md`（13 个锚点）。
  10 个需求锚 = `#02`–`#11`；`#01`/`#12`/`#13` 不是需求（督导已在 `coverage.json` 判成 `out_of_scope`）。
- 本轮的 REQ 正文与 AC 内容**由督导给出**（见下），你负责：写进机器块、过 `prd check`、不改语义、不自行发挥。
- `REQ-170/171` 已属 M9（`plan.milestones.json` 实测），本轮不碰它们。

## 要做的事

### 1. 升版记录

在最上面的版本记录区（`> 版本记录：**rev37**…` 那一段）**追加一行**在**最前**：

```
> 版本记录：**rev39**（2026-11-25）按 `reqdiscuss/codist/2026-11-24-m9-supervisor.md`（10 个需求锚 `#02`–`#11`）
新增 REQ-172…REQ-181（10 条）与 AC-198…AC-207（10 条），细化 REQ-08/11/169 的衔接指回（不改既有语义）；M1–M8 已收口条款零改动。
```

### 2. 机器块：`revision` 38 → 39，追加 10 条 REQ

每条 `origin` 一律 `"user"`，`source_refs` 指向对应锚点（原样抄，别改 id），`acceptance` 指向对应 AC。
**`statement` 不得超过 300 个字符**（`E_FIELD_OUT_OF_RANGE`）：若超了，只能删修饰词压到 ≤300，
**不许删掉判据**；压过就把最终长度写进报告。下面文本已按 ≤300 写，可直接用：

| REQ | source_refs | statement |
|---|---|---|
| REQ-172 | `codist/2026-11-24-m9-supervisor#02` | 机器督导单项目单实例：`run/supervisor/supervisor.lock` 排他，重复启动报 `E_SUPERVISOR_ALREADY_RUNNING` 退出且不破在途；2 秒 tick、心跳 ≥5 秒节流原子写、空转 tick 零账本写入；冷启动对账悬空 `dispatch.started`（信封完整补 `dispatch.ended`，无终态补 `supervisor_interrupted` 且不扣尝试预算并封存差异）；运行日志 `run/supervisor/ops.jsonl` ≤2MB 轮转不入 Git，`codist.supervisor logs` 可按 tail/since/level 过滤。 |
| REQ-173 | `…#03` | 图纸调度以账本 `drawing.activated`/`drawing.closed` 为唯一权威：1 张激活 + 有序 pending 队列落 `run/supervisor/queue.json`（`codist/supervisor-queue@1`，不入账本），只经 `codist.supervisor queue add\|drop\|list` 原子写，入队校验图纸已注册与跨图 `depends_on` 不倒置；前图 closed 后下一 tick 弹队首；独立 `repair` 图压栈、closed 后弹回主图；有阶段代签委派时可从已注册 PRD 推到施工，无委派停在 `BLOCK_CONFIRM_REQUIRED`。 |
| REQ-174 | `…#04` | 完工零等待分流：`run/inbox/*.done.json` 与 `note(affects_current=true)` 触发；本地门禁、提交门、禁写集与 `@2` 报告全绿时直接落 `task.completed→task.accepted` 并派下一任务且不唤督导；`argue`/`propose`/`max_rounds`/软预算/反复返工/风险 note/`stage=close` 时生成 `run/supervisor/wake_packet.json` 并暂停该分支；唤醒双栈（Pull `supervisor wait` 按 mtime/size 零 Token、Push 仅 DSH 且失败退回 Pull 记 `ops.jsonl`）；`stall_timeout_s`（默认 300 秒）静默即回收进程树并切通道组。 |
| REQ-175 | `…#05` | 开工前一次性预检：`codist.supervisor preview --drawing <ID>` 预派生整图任务提示词，督导通览后只以 `task_guidance` 增量补充、不改已注册契约字段与禁写集，其后常规首派 `attempt=1` 由机器零等待直发；重试 `attempt≥2`、修轮、插 `repair`、临时任务不设二次复核门，督导依权威切片与现场摘要直接编写提示词，机器只记路径与 `sha256` 入 `dispatch.requested` 并核禁写集与三轴。 |
| REQ-176 | `…#06` | `agents.json` 增持久化 `supervisor` 段（默认 `~/.codist/agents.json`，`CODIST_HOME` 与项目级覆盖，经 `codist config` 校验，缺省零改动兼容）：`task_budget_s` 为四类 stage 可覆盖的督导介入软水位，达限**严禁 kill**，须生成介入唤醒包（`status.json` + `stream.log` 尾部）由督导下 `kill` 或 `extend --extra-seconds`；`max_duty_dispatches` 计单次值班自动派发上限，达限按 `on_breaker=pause\|continue` 写简报后停或续；失联安全垫只在超宽限且触 `timeout_s` 时物理回收。 |
| REQ-177 | `…#07` | 停机与阶段简报按日期归档：触发熔断、`BLOCK_*` 停机、图纸队列跑空、里程碑 `stage=close` 时写 `dispatch/briefs/YYYY-MM-DD.md`（同日 `-NN` 递增、天然按日期有序、单次 ≤30 行），只在在途轮收尾后写并纳入 worker 禁写集；正文只含当期完成图纸与任务统计、队列进度、代裁决与代签列表（附 `seq` 与一句理由）、运行状态、需人工拍板的唯一下一步或 A/B。 |
| REQ-178 | `…#08` | 当班 Agent 督导无人值守期拥有除四条硬禁区外的最高现场决策与代签权：一切裁决、代签、插 `repair`、记债、交接须经机器 CLI 落权威账本（`REQ-11`：摘要 + 当时快照 + 证据哈希）并入 `ops.jsonl`，禁手改 JSON/JSONL；四条禁区由校验器硬拦（无当次授权串的 PRD 注册/重签、ARCH 四类根基变更、缩减已确认范围/免 P2 债/调高 `REQ-39` 硬上限、二次 `argue` 强行自裁 → `BLOCK_VERDICT_CONFLICT`）；督导不得自写业务代码、测试或制品正文，不得冒充独立评审。 |
| REQ-179 | `…#09` | 同一任务累计未收敛达 `K`（默认 2，对齐 `REQ-39`）即暂停并封锁无改动重派；督导须经 CLI 择一：插 `repair`（原图 `amend --reason repair` 或压栈独立图）、改图/里程碑/架构微调、记债或 `task.skipped{kind:"deferred",resume_after}`、换更强通道组重派、升级人类；修复介入后再次连续不收敛或撞 `BLOCK_AMEND_BUDGET` 时强制转 `task.blocked` 停机，防无人值守自我循环改图。 |
| REQ-180 | `…#10` | 督导租约在仓外 `$CODIST_HOME/runtime/<项目>/lease.json` 维护 `{supervisor_pid,session_id,epoch,lease_key}`：一个 Agent 会话不得混绑多个项目、一个项目可跨会话交接而机器常驻；Worker/Reviewer 与过期 `epoch` 会话调用督导管理命令一律拒并落 `capability.denied`；交接写 `supervisor.handover{from_session,to_session,epoch,mode,reason,快照摘要}`、`epoch` 严格 +1、不产生 `loop.stopped/started`；温交接缺项必须拒接，冷接管 `--takeover` 出对账清单后吊销旧租约。 |
| REQ-181 | `…#11` | 临时单独任务经 `agents.json` 探针选通道组并以 `target="adhoc/<标识>"` 记 `dispatch.requested/started/ended`，禁账外私派、禁督导亲自写；只读类可与主施工轮并发；含写操作时须先排空取得工作区独占（`pause --drain` 或按用户显式指令中断当前轮）再派，完成后恢复主图纸队列推进。 |

### 3. 机器块：追加 10 条 AC（`AC-198`…`AC-207`）

每条 `verify.kind = "cases"`，3 个 case（`c1`/`c2`/`c3`），`cmd` 指向 M9 施工将落地的测试模块，
`expect_exit: 0`。**`prd check` 会报 `E_AC_UNREACHABLE`（warn）——那是预期的，不要为了让警告消失去改命令或删 case。**

| AC | criterion（一句） | cases |
|---|---|---|
| AC-198 | c1 并发启第二个机器督导被排他锁拒绝且不破坏在途状态；c2 断电遗留孤儿 `dispatch.started` 重启后按有无信封两种情形准确对账且不误扣尝试次数；c3 空转 tick 不增账本事件、`ops.jsonl` 超限轮转且 `logs` 过滤准确。 | `tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected` / `.Reconcile.test_orphan_with_envelope` / `.Reconcile.test_orphan_without_envelope` |
| AC-199 | c1 1 激活 + 2 张 pending 按序自动激活至全部 `drawing.closed`；c2 跨图依赖倒置入队被当场拒收；c3 压栈独立 `repair` 图 closed 后弹回主图未完任务；c4 有委派时从已注册 PRD 推到施工、无委派时准确停机。 | `tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order` / `.QueueOrder.test_dependency_inversion_rejected` / `.RepairStack.test_pop_back_to_main` |
| AC-200 | c1 `ready_to_accept` 落盘后一个 tick 内完成验收并派下一任务，全程 0 次督导调用；c2 三类异常均生成合法 `wake_packet.json` 且 `supervisor wait` 立即返回；c3 假通道静默超 `stall_timeout_s` 被回收并切次优组，连续异常达阈值唤醒督导改配置。 | `tests.test_supervisor_wake.DirectDispatch.test_ready_to_accept_without_supervisor` / `.WakePacket.test_three_triggers` / `.Stall.test_channel_switch` |
| AC-201 | c1 `preview` 离线渲染整图任务提示词且 `task_guidance` 增量拼入但不改图纸哈希；c2 常规首派全程不阻塞等待督导复核；c3 非常规派工接受督导直写提示词并完整记录 `prompt_sha256` 与禁写集核查。 | `tests.test_supervisor_preview.Preview.test_guidance_appended_without_hash_change` / `.Preview.test_first_attempt_not_blocked` / `.Preview.test_custom_prompt_recorded` |
| AC-202 | c1 全局与项目级 `supervisor` 段经 `config` 读写校验生效、缺省时旧 `agents.json` 零改动兼容；c2 达 `task_budget_s` 时进程存活并唤醒，`kill` 即刻回收、`extend` 后继续跑完；c3 达 `max_duty_dispatches` 时按 `on_breaker` 两种配置分别停机待命或写报续跑。 | `tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip` / `.SoftBudget.test_kill_and_extend` / `.Breaker.test_pause_and_continue` |
| AC-203 | c1 熔断、`BLOCK_*`、队列跑空三类场景均按注入时钟生成 `dispatch/briefs/YYYY-MM-DD.md` 且 ≤30 行；c2 同日二次触发不覆盖前次且简报不含凭据或本机绝对路径。 | `tests.test_supervisor_briefs.Brief.test_three_triggers_write_dated_file` / `.Brief.test_second_trigger_appends` / `.Brief.test_no_credentials_or_abs_path` |
| AC-204 | c1 无授权串代签、ARCH 四类变更、自签 P2 豁免、二次 `argue` 强行自裁均被硬拒并留 `capability.denied` 或转 `BLOCK_*`；带有效 `capability_ref` 的单次 PRD 授权必须放行并落账（正反两例）；c2 授权范围内裁决完整落账且 L1–L4 派生一致；c3 无独立 `@2` 报告或督导越权改业务文件验收被拦。 | `tests.test_supervisor_authority.Denied.test_four_zones_blocked` / `.Denied.test_authorized_prd_sign_allowed` / `.Denied.test_no_self_signed_review` |
| AC-205 | c1 连续 `K` 次未收敛后拒绝无改动重派并唤醒督导；c2 压栈 `repair` 与 `deferred + resume_after` 两条路径离线跑通并在指定窗口恢复或提示清债；c3 修复介入后二次不收敛自动转 `task.blocked`。 | `tests.test_supervisor_converge.Ladder.test_k_unconverged_blocks_resend` / `.Ladder.test_repair_and_deferred_paths` / `.Ladder.test_second_nonconvergence_blocks` |
| AC-206 | c1 Worker/Reviewer 或持旧 `epoch` 会话调换图、交接、裁决命令 100% 被拒并留 `capability.denied`；c2 温交接在悬空项未清时拒接、补齐后交接成功且账本新增 `supervisor.handover` 而循环零中断；c3 旧督导失联时经显式 `--takeover` 完成对账接管不死锁。 | `tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch` / `.Handover.test_warm_check_refuses_then_succeeds` / `.Handover.test_cold_takeover` |
| AC-207 | c1 单独任务自动复用探针选出的最高优先组并完整写 `dispatch.*` 三事件；c2 主施工轮在途时只读单独任务即时放行，写类在未排空前被排他门拦住、排空后安全执行且不误报主任务禁写集。 | `tests.test_supervisor_adhoc.Adhoc.test_reuses_best_channel_and_events` / `.Adhoc.test_readonly_concurrent` / `.Adhoc.test_write_requires_drain` |

### 4. 原地细化 `REQ-08`/`REQ-11`/`REQ-169`（**可选、只许加指回句**）

- 只许在这三条 `statement` **末尾**追加一句 ≤40 字的指回（例：`…；单实例守护与静默自愈见 REQ-172。`），
  且追加后总长必须 ≤300 字符；**超长就不加**，在报告里写"未加，因超长"。
- **不得删改既有语义、不得改 `source_refs`/`acceptance`**。
- `REQ-08` 指回 `REQ-172`（单实例守护/静默自愈）与 `REQ-174`（双栈唤醒）；
  `REQ-11` 指回 `REQ-178` 与 `REQ-180`；`REQ-169` 指回 `REQ-177`（收口简报）。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.prd check prd/PRD-0001.md                     # 必须 exit 0（warn 允许，block 不许）
py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'```codist-prd\n(.*?)\n```',t,re.S).group(1));print('rev',b['revision'],'reqs',len(b['requirements']),'acs',len(b['acceptance']));print([r['req_id'] for r in b['requirements'][-10:]])"
py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'```codist-prd\n(.*?)\n```',t,re.S).group(1));print(max(len(r['statement']) for r in b['requirements']))"
```

期望：`prd check` exit 0；`rev 39 reqs 181 acs 207`；最后 10 条 REQ 是 `REQ-172…REQ-181`；最长 statement ≤300。

**不要**跑 `codist.prd confirm` / `register` / `milestones confirm`（那是督导的签名动作），
**不要**改 `reqdiscuss/codist/coverage.json`、`claims.json`、`docs/plan.milestones.json`、`arch/`、`reviews/`、`src/`、`tests/`。

## 硬规矩

- 只改 `prd/PRD-0001.md`；`git status --porcelain` 应只有它 + 你的 dispatch 产物。
- 机器块 JSON 必须仍可 `json.loads`；**缩进/键序沿用现状**（`indent=2`、键按现有顺序），
  **不许整块重排**（重排会让 rev39 与 rev38 的 diff 变成全文件重写，评审无从审）。
- 追加 REQ 在 `requirements` 数组末尾、AC 在 `acceptance` 数组末尾。
- 不许改 `goal`、`out_of_scope`、`undecided`、`schema`、`prd_id`、`title` 与任何既有条目。
- 卡住写 `blocked.md`（`STATUS: blocked` + 卡点），不要写 `report.md`。

## 产物

`dispatch/M9/PRD39/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
`report.md` 必须含：10 条 REQ 的最终 statement 长度、`prd check` 的 exit code 与 warn 计数、
`REQ-08/11/169` 是否追加了指回句（及追加后长度）、`git status --porcelain` 输出。
