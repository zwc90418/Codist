# M9-ARCH33：ARCH rev33（钉 PRD rev39 + 登记 supervisor 组件与 12 个 planned 模块 + `supervisor.handover` 事件）

你是本仓施工 worker。这一轮改 **`arch/ARCH-0001.md`** 与 **`src/codist/ledger_core.py` / `src/codist/ledger_shapes.py` + 一条测试**，
其余一律不碰，不 Git，不跑全量套件。

## 事实

- `arch/ARCH-0001.md`：散文变更说明在 line 1–~54000，机器块 ```codist-arch 在 line 54126–103429；
  当前 `"revision": 32`、`prd` pin = `{id: PRD-0001, rev: 38, hash: 5bf82bfa…}`、138 个模块 / 16 个组件 / 19 个 ADR。
- PRD 已注册 **rev39**（`prd_hash=35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`），
  新增 `REQ-172…REQ-181`；`py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md` 现在报
  `E_MS_PRD_MISMATCH`：ARCH 注册事件还钉着 rev38 —— 本轮就是解这条链。
- `layers` 闭集：`domain / service / io / cli / adapter / agent`；模块条目形状只有 `{id, component, layer, status}`，
  `status ∈ {planned, existing}`。参考 rev32 的 4 个模块条目与 `## rev32 变更说明` 的写法。
- `ledger_core.EVENT_TYPES` 已有 `capability.denied` 等；`ledger_shapes` 用 `Shape`/`_requires`/`_optional` 描述 payload。

## 要做的事

### 1. 机器块：升版

- `"revision": 32 → 33`。
- `"prd"`：`{"id": "PRD-0001", "rev": 39, "hash": "35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5"}`。
- `"confirmation"`：`{"by": "supervisor", "at": "<真实墙钟，带时区，取命令输出时刻>", "capability_ref": "operator@2026-11-25:supervisor-handover#ARCH33", "reason": "<一句话：钉 PRD rev39 + 登记 M9 supervisor 组件与 12 个 planned 模块 + supervisor.handover 事件；零删层/零删边/零 ADR 改动/零 technology 增删>"}`。
  **`at` 必须就是本次真实时间**，不许预写未来时刻（rev32 曾预写成 01:36 是瑕疵）。

### 2. 机器块：新增一个组件 `supervisor` + 12 个 `planned` 模块

`components` 追加（其余组件不动）：

```json
{
  "id": "supervisor",
  "req_refs": ["REQ-08", "REQ-11", "REQ-169", "REQ-172", "REQ-173", "REQ-174", "REQ-175",
               "REQ-176", "REQ-177", "REQ-178", "REQ-179", "REQ-180", "REQ-181"],
  "rejects": ["拒绝同一项目并发启动第二个机器督导；拒绝绕过 codist.supervisor CLI 直接改 queue.json / lease.json；拒绝无当期 epoch 租约的进程调用督导管理命令。"]
}
```

`modules` 追加 12 条（**全部 `"status": "planned"`**，文件尚不存在，别标 existing）：

| id | component | layer | 职责（写进散文小节，不进模块字段） |
|---|---|---|---|
| `supervisor` | supervisor | cli | 子命令入口：`queue/logs/wait/intervene/preview/handover/run/status`，参数与错误码 |
| `supervisor_loop` | supervisor | service | 2s tick 主循环、单实例文件锁、心跳节流、空转零落账、优雅停机 |
| `supervisor_reconcile` | supervisor | domain | 撕孤儿 `dispatch.started` 对账（有信封补 ended / 无终态补 interrupted 且不扣预算） |
| `supervisor_queue` | supervisor | domain | `queue.json` 原子读写、入队校验、弹队首、repair 压栈/弹回 |
| `supervisor_wake` | supervisor | service | `.done.json`/`note` 监听、`wake_packet.json`、`wait`(Pull)/Push 投递 |
| `supervisor_budget` | supervisor | domain | `task_budget_s` 软水位、`kill|extend` 指令校验、`max_duty_dispatches` 熔断 |
| `supervisor_brief` | supervisor | io | `dispatch/briefs/YYYY-MM-DD.md` 日期归档与 ≤30 行渲染 |
| `supervisor_lease` | supervisor | io | 仓外 `lease.json`、`epoch` 单调递增与防伪判定 |
| `supervisor_handover` | supervisor | domain | 温交接 `--check`、冷接管 `--takeover` 对账、写 `supervisor.handover` |
| `supervisor_preview` | supervisor | service | 整图任务提示词预派生 + `task_guidance` 增量拼装 |
| `supervisor_adhoc` | supervisor | service | `target=adhoc/<id>` 派发、只读并发与写类排空独占 |
| `supervisor_config` | supervisor | domain | `agents.json` `supervisor` 段读写与校验、缺省兼容 |

### 3. `target_state` 的 M9 行

只改 M9 那一行的 `statement` 文本（`modules` / `req_refs` 若有则一并补 `REQ-172…REQ-181` 与上面 12 个模块），
**M1–M8 的 target_state 行一个字都不许改**。statement 要写到「M9 收口时可核」的粒度（单实例守护、
队列、终态分流、双栈唤醒、软预算与熔断、简报、代决权四禁区、阶梯熔断、交接租约、临时任务）。

### 4. 散文：新增 `## rev33 变更说明（…）` 小节

放在文件最前面（rev32 之上），按 rev32 那节的格式写：变更范围逐项列全（revision/prd pin/confirmation/
新增组件/12 模块/target_state），并明确「**不动的部分**：层集合与层间边、ADR、`technology`、`build_buy` 零改动，
零删除 ⇒ 不命中四条 ARCH 禁区」。**不许改 rev32 及更早的历史小节。**

### 5. 事件闭集：登记 `supervisor.handover`

- `src/codist/ledger_core.py`：把 `"supervisor.handover"` 加进 `EVENT_TYPES` 闭集与角色映射（照 `grant.recorded`
  或 `milestone.closed` 的同位置写法；角色取 `validator`，理由写进代码注释一行）。
- `src/codist/ledger_shapes.py`：加 `Shape`：必填 `from_session, to_session, epoch, mode, reason`，
  可选 `snapshot`（现状快照摘要）与 `capability_ref`；`mode ∈ {"warm","takeover"}` 的约束写在注释里即可
  （现有 Shape 不表达枚举时不要硬造新机制）。
- 新增测试 `tests/test_ledger_handover_event.py`（离线）：① 合法 payload 可追加并通过 `ledger verify --full`；
  ② 缺 `to_session` / `mode` 非法值被 `LedgerError` 拒；③ `EVENT_TYPES` 与 `ledger_shapes.SHAPES` 两侧都含该事件
  （防止只改一边）。

## 不许碰

`prd/`、`reqdiscuss/`、`drawings/`、`reviews/`、`ledger/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、
`docs/capability-baseline.json`（**除非**有测试因此红，见下）、`arch/ratchet*.json`、`.git`。

## 关于能力基线与棘轮

- `arch/ratchet.json` 只管 `src/` 既有文件的行数上限：你若不给 `ledger_core.py`/`ledger_shapes.py` 净增行，
  就不需要动它；**净增行就同轮等量抵消**，或据实抬高该文件上限并写明理由。
- `docs/capability-baseline.json`：只有某个测试（如 `tests/test_code_capability_trace.py`）因此变红时才重冻，
  并在报告里贴出"哪个测试、哪个常量、改成什么"。**不许**为了好看顺手重冻。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.arch check arch/ARCH-0001.md                      # exit 0（warn 允许）
py -X utf8 -m codist.ledger verify --full                             # exit 0
py -X utf8 -m unittest tests.test_ledger_handover_event -v            # 3/3 OK
py -X utf8 -m unittest tests.test_ledger_shapes tests.test_ledger_core -v   # 存量不回归
py -X utf8 -m unittest tests.test_arch_ratchet tests.test_code_capability_trace -v
py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md        # 期望 exit 0（pin 链解开）
```

`arch check` 若报 `E_ARCH_MODULE_UNMAPPED`（因为 12 个 planned 模块还没有文件）→ **先看清楚是哪个 code**：
- 若它要求 planned 模块必须有同名文件，说明我这条指令与校验器冲突，**停下来写 `blocked.md` 贴原始 finding**，别自己改校验器。
- 若只是 `W_ARCH_BUDGET_UNCALIBRATED` 一类 warn，继续。

## 产物

`dispatch/M9/ARCH33/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
`report.md` 首行 `STATUS: done`，必须含：`arch check` 的 exit code 与 finding 计数、`ledger verify --full` 结果、
3 条新测试结果、`git status --porcelain` 全量输出、以及"是否动了 ratchet/能力基线"的明确答复。
