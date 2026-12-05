# DRAW-M9A-FIX 报告

## 结论

- `drawings/DRW-0025.md` 机器块已按 PRD rev40 的 AC-198/199/200/202 `verify.cases` 对齐。
- `--stage list` 中 `E_AC_CASE_UNPROVEN` 11 → 0，`E_AC_NOT_EXECUTED` 17 → 0。
- E 级只剩督导侧的 `E_DRY_RUN_MISSING` 与 `E_PLACEHOLDER_MISSING`（按任务约定未写）；另有 4 条改动前就存在的 `W_ARTIFACT_UNUSED_EXEMPT` 警告（非错误，未动 `not_consumed`）。
- 未注册、未跑 `--stage full`、未写干跑记录、未建占位、未跑全量套件、未 `codex exec`、未做任何 Git 操作。
- 无 `PROPOSE: repair`：19 个 case 均有真实、可执行的 test 命令落点，没有为过门禁写假步骤。

## AC 归属表

| AC | case 数 | 主责（证全 case） | 上游/次要认领 | 证据落点 |
|---|---:|---|---|---|
| AC-198 | 6 | **T03**（`supervisor_reconcile`） | T02（`supervisor_loop`） | T03：C-02 c2、C-03 c3、C-04 c1、C-06 c4、C-07 c6、C-08 c5；T02 只跑 c1/c5，expect 明确把 c2/c3/c4/c6 交给 T03 |
| AC-199 | 5 | **T04**（`supervisor_queue`） | 无 | T04：C-02 c1、C-03 c2、C-04 c3、C-05 c4、C-06 c5 |
| AC-200 | 4 | **T05**（`supervisor_wake`） | 无 | T05：C-06 c1、C-03 c2、C-05 c3、C-04 c4；C-02 保留 EP-06 旧目标回归 |
| AC-202 | 4 | **T06**（`supervisor_budget`） | T01（`supervisor`/`supervisor_config`） | T06：C-04 c1、C-02 c2、C-06 c3、C-03 c4；T01 的 C-02 expect 明确把全量证明交给 T06 |

### 为什么 AC-198 主责是 T03 而不是 T02

rev40 的 AC-198 已从 rev39 的 3 案扩成 6 案：c1 守护锁、c5 遥测/轮转属 `supervisor_loop`（T02），而 c2/c3/c4/c6（有信封对账、死进程 `dispatch.reconciled`、存活孤儿不结算、混合账本回放）属 `supervisor_reconcile`（T03）。T03 `depends_on: [T02]`，是唯一能在实现后真跑全部六个 case 的任务；让 T02 当主责就必须在 T03 尚未实现时跑对账测试，那是假步骤。因此主责落 T03，T02 只保留边界点名。

### 为什么 AC-202 主责是 T06

c1 是配置/`worker_type` 轴（T01），c2/c3/c4 是软预算、失联安全垫与值班熔断（T06）。T06 `depends_on: [T01]`，可以回归 c1 并跑完 c2/c3/c4；T01 只负责配置段本身，不冒充软预算/熔断的运行期证明。

### 为什么没有做到“严格一 AC 一 task”

`drawing_graph.check_traces` 对每个 task 强制 `traces` 至少 1 个 `req_ref` + 1 个 `ac_ref`（`E_TRACE_EMPTY`）。本图 6 个任务、scope 只有 4 条 AC；按鸽笼原理至少 2 条 AC 必须被两个任务同时认领，否则必有任务触发 `E_TRACE_EMPTY`。本图保留 **T02/T03 双认 AC-198、T01/T06 双认 AC-202** 这两组上下游边界认领（已是最小双认领数），但把“证全每个 case”的责任唯一落到 T03/T06；上游任务的 expect 只写“由下游收口”，不写假执行。这个约束与“每个 AC 只由一个 task 认领”字面冲突，故在此显式说明，未用假步骤绕门禁。

## 改了什么（按任务 before → after）

### T01（AC-202，上游配置面）

| 位置 | before | after |
|---|---|---|
| C-02 `expect` | 称本步证明 AC-202/c1；c2/c3 由 T06 收口 | 只称本步证明 supervisor 段往返与旧配置零改动；**AC-202/c1 的 `worker_type` 轴全量证明、c2 软预算、c3 安全垫、c4 熔断全部明确由 T06 收口** |
| 其余步骤 | — | 未动（C-01/C-03/C-04/C-05） |

> C-02 的 `run.cmd` 保持 EP-02 冻结的旧目标名 `Config.test_supervisor_section_roundtrip`；rev40 的新 `..._and_worker_type_axis` 由主责 T06 的 C-04 执行。

### T02（AC-198，上游循环面）

| 位置 | before | after |
|---|---|---|
| C-02 `expect` | c2/c3 由 T03 收口 | c2 有信封、c3 死进程、c4 存活孤儿、c6 混合账本回放**全部明确由 T03 收口** |
| C-03 `run.cmd` | `tests.test_supervisor_loop.LoopAndLogs.test_idle_tick_heartbeat_and_ops_rotation` | `tests.test_supervisor_loop.Telemetry.test_idle_zero_ledger_heartbeat_throttle_rotation_and_logs_filter`（rev40 c5） |
| C-03 `expect` | 只写行为，不点名 case | 点名 **AC-198/c5**，逐项覆盖零账本写入/≥5s 心跳节流/2MB 轮转/logs 过滤 |
| 其余步骤 | — | 未动（C-01、C-04 负例） |

### T03（AC-198，主责收口）

| 位置 | before | after |
|---|---|---|
| C-03 `run.cmd` | `Reconcile.test_orphan_without_envelope` | `Reconcile.test_orphan_dead_process_reconciled_without_ended_or_backoff`（rev40 c3） |
| C-03 `do`/`expect` | 补 `error_class=supervisor_interrupted` 系统中断终态 | 改为 rev40 口径：补 `dispatch.reconciled{dispatch_id, reason:"supervisor_interrupted"}`，不写 `dispatch.ended`、不改 `DISPATCH_OUTCOMES`，fold 仅关闭在途派生，attempts/退避档位不变并封存差异补丁 |
| C-04 `expect` | “全部三案（c1/c2/c3）收口” | “全部六案（c1/c2/c3/c4/c5/c6）收口” |
| 新增 C-06 | — | c4：`test_orphan_alive_process_not_settled_or_redispatched`，expect 点名 **AC-198/c4** |
| 新增 C-07 | — | c6：`test_reconciled_event_preserves_attempts_backoff_and_history_replay`，expect 点名 **AC-198/c6**（`ledger verify --full` + L1/L2 重建、无 `dispatch.ended`、attempts/退避不变） |
| 新增 C-08 | — | c5 回归：telemetry 用例，expect 点名 **AC-198/c5** |
| 其余步骤 | — | C-01 红探针、C-02 c2、C-05 损坏信封负例未动 |

### T04（AC-199，主责）

| 位置 | before | after |
|---|---|---|
| C-04 `do`/`expect` | 同时讲 repair 压栈与“有/无阶段委派”两件事 | 收窄为只讲 **AC-199/c3** repair 压栈弹回 |
| 新增 C-05 | — | c4：`Delegation.test_stage_delegation_advances_and_missing_blocks_confirm`，expect 点名 **AC-199/c4** |
| 新增 C-06 | — | c5：`QueueExhausted.test_milestone_coverage_gates_stage_close`，expect 点名 **AC-199/c5**（覆全进 `stage=close` 生成 L4；未覆全仅停机待命） |
| 其余步骤 | — | C-01/C-02/C-03 未动 |

### T05（AC-200，主责）

| 位置 | before | after |
|---|---|---|
| C-02 `expect` | 称本步证明 AC-200/c1 | 改为 **EP-06 既有入口 e2e（旧名）回归**；rev40 c1 的新口径由 C-06 收口 |
| C-03 `run.cmd` | `WakePacket.test_three_triggers` | `WakePacket.test_three_triggers_and_risk_note_with_unrelated_control`（rev40 c2） |
| C-03 `expect` | 三类异常 + Push 降级混在一起 | 改为 rev40 c2：三类异常 + `affects_current=true` 风险 note + 无关 note 对照，点名 **AC-200/c2** |
| C-04 `expect` | 写“AC-200/c3 与 W-06” | 改为 **AC-200/c4 与 W-06**（stall 假死自愈） |
| 新增 C-05 | — | c3：`PushDelivery.test_dsh_push_success_fallback_and_non_dsh_skip`，expect 点名 **AC-200/c3** |
| 新增 C-06 | — | rev40 c1：`DirectDispatch.test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor`，expect 点名 **AC-200/c1** |
| 其余步骤 | — | C-01 红探针保留 EP-06 旧目标（架构 e2e 冻结） |

### T06（AC-202，主责收口）

| 位置 | before | after |
|---|---|---|
| C-03 `expect` | 写“AC-202/c3”但内容是熔断 | 改为 **AC-202/c4**（rev40 把值班熔断编号为 c4） |
| C-04 `run.cmd` | `Config.test_supervisor_section_roundtrip` | `Config.test_supervisor_section_roundtrip_and_worker_type_axis`（rev40 c1） |
| C-04 `do`/`expect` | “回归往返，三案收口” | “往返 + `worker_type` 四轴解析，四案收口”，expect 点名 **AC-202/c1** 并明确 c1/c2/c3/c4 在本任务闭环 |
| 新增 C-06 | — | c3：`SoftBudget.test_unreachable_safety_net_three_states`，expect 点名 **AC-202/c3**（宽限/timeout_s 三态，仅两者均满足且无人响应才兜底回收） |
| 其余步骤 | — | C-01 红探针、C-02 c2、C-05 非法 intervene 负例未动 |

## `--stage list` 真实输出

命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md
```

输出（2026-11-25 本机实跑，`EXIT=2`；退出码非 0 由督导侧两条缺口导致）：

```text
E_DRY_RUN_MISSING dispatch\DRW-0025\dry-run.md: 没有干跑记录 dispatch\DRW-0025\dry-run.md；首次注册必须先干跑并逐条处置缺口
  fix: 先写 dispatch/<图纸>/dry-run.md 再首次注册
E_PLACEHOLDER_MISSING /: DRW-0025 rev1 既没有占位（DRW-0025.rev1.placeholder.json）也没有评审记录（DRW-0025.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
W_ARTIFACT_UNUSED_EXEMPT /tasks/2/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=supervisor，reason=supervisor_reconcile 纯域对账逻辑由同任务接线的 supervisor_loop 冷启动首轮单向调用，M9a 图内无第二个消费模块
  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
W_ARTIFACT_UNUSED_EXEMPT /tasks/3/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=supervisor，reason=supervisor_queue 由同任务接线的 supervisor.py（queue add|drop|list）与 M9b 全链调度直接调用，M9a 图内无下游任务消费
  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
W_ARTIFACT_UNUSED_EXEMPT /tasks/4/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=supervisor，reason=supervisor_wake 由同任务接线的 supervisor.py（wait 子命令）与 supervisor_loop tick 直接消费，M9a 图内无下游任务消费
  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
W_ARTIFACT_UNUSED_EXEMPT /tasks/5/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=supervisor，reason=supervisor_budget 纯域判定由同任务接线的 supervisor.py（intervene 子命令）与 M9b 简报/循环调用，M9a 图内无下游任务消费
  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
```

计数核对：`E_AC_CASE_UNPROVEN=0`、`E_AC_NOT_EXECUTED=0`、`E_STEP_CASE_UNKNOWN=0`、`E_DRY_RUN_MISSING=1`、`E_PLACEHOLDER_MISSING=1`；`W_ARTIFACT_UNUSED_EXEMPT=4` 为改动前既有警告。

## 行尾自查

```powershell
$bytes = [System.IO.File]::ReadAllBytes("F:\codist\drawings\DRW-0025.md")
# 逐字节统计
CR=0 LF=1846 bytes=92121 BOM=False endsWithLF=True
```

- `CR=0`，纯 LF；`BOM=False`；文件以 LF 结尾。
- 写盘使用 `open(..., "w", encoding="utf-8", newline="\n")`。
- 机器块由 `json.loads` → `json.dumps(ensure_ascii=False, indent=2)` 往返；已先验证原块往返逐字节一致，键顺序保持原顺序。

## 边界与未动项

- 未动：`schema/drawing_id/revision/title/milestone/prd/architecture/scope.req_refs/entry/forbidden`，task 的 `task_id/title/kind/depends_on`，以及 AC-198/199/200/202 之外的任何步骤语义。
- 未动：`expected`、`done_when.evidence`、`deliverables`、`traces.req_refs` 等字段；新增步骤作为补充证据由 `expect` 点名，既有 `expected.run` 绑定全部保持原 `run.id`。
- 未重写机器块外正文（§1 表格仍沿用 rev39 的“12 个 case”旧计数，§2/T02/T03 仍有旧分工描述）——任务限定只改机器块，故未越界。
- 未写 `dispatch/DRW-0025/dry-run.md`、未建 `reviews/DRW-0025.rev1.placeholder.json`，这两条留给督导。
