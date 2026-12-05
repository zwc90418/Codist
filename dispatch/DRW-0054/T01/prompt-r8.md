# T01 r8 施工合同（DRW-0054 / T01 / revision 1）

r7 评审（`astra-r7.md`）：**E 与 A 关闭，四处腾行合并经逐例核对语义等价**；剩 **2 条 P1 + 1 条 P2**。评审同时给出容量结论：两条 P1 都有**净增 0 行**的改法（judge 仍 706、wake 仍 400、`_tick` 54→54），**不必压缩无关分支、不必改 `supervisor_budget`**。r8 只做这三件事。

## 1. P1／B：`accepted` 之后不许再有任何中间事件把状态洗掉

`judge:384` 只拦"终态直接进 `blocked`"。反例：同一 activation、同一 X，已有 `task.accepted(code:X)`，再追加 `task.repairing → task.blocked → task.unblocked(to=reviewing)`，公开 `tick` 经真实 `_advance`、追加前复检，返回 `accept`，内存账本 `accepted_count("code:X")` **1→2**。

**要做**（评审给的等价改法）：已 `accepted` 的任务，**除新的 `task.activated` 外**，后续任何任务事件都不再改写它的 resident 状态。不要指望追加端形状校验兜底（`task.repairing` 的形状不拒这种排列）。

**断言**：
- 同一 activation 内 `accepted_count("code:X") == 1`，对三种后缀都成立：`unblocked{reviewing}`、`blocked → unblocked{reviewing}`、`repairing → blocked → unblocked{reviewing}`；
- 真正的 `reviewing → blocked → unblocked{reviewing}` 仍能验收；
- 删掉这条守卫必须变红。

## 2. P1／C：有活 worker 时也要对账"无人负责却在飞"的本地派工

`wake:120` 在遍历在飞集合之前就 `return`（活 worker 快路径）。反例：T01/X 在飞且被新 activation 淘汰、T02/Y 由 `self.active` 正常持有——连续两次公开 `tick` 都是 `in_flight`，`_consume=0`，但**没有暂停、没有拒绝日志**。

**要做**（评审给的等价改法）：先对账**其他**本地在飞 ID，再走活 worker 快路径；排除确由活句柄持有的 Y；预算恢复仍只在无活句柄时执行（不要让这条改动把预算语义也带跑）。

**断言**：
- 该构造下 `wake → paused`：发布 1 次、拒绝日志 1 条、对该 X 的 `_consume` 0 次；
- 第二 tick 幂等（不重复发包）；
- `service.active = None` 的既有用例（`:629`、`:712`）仍绿，且活句柄正常流程不被拦。

## 3. P2：`:581` 没证明它声称的前态

`:581` 走真实评审/阻塞/解封/验收，但收到 `review.requested` 后 resident 折叠读出的仍是 `completed`，不是 `reviewing`；只破坏"源状态为 reviewing 时允许 blocked"的判据，该正例仍绿。

**要做**：先用合法 `blocked → unblocked{to=reviewing}` 建立前态，**断言折叠结果为 `reviewing`**，再追加第二次阻塞、解封并验收。

## 4. 边界与预算

| 文件 | 现 | 上限 | 要求 |
|---|---:|---:|---|
| `src/codist/supervisor_judge.py` | 706 | **706** | B 的改法必须净增 0：改写既有守卫 |
| `src/codist/supervisor_wake.py` | 400 | **400** | C 的改法必须净增 0：移动既有快路径 |
| `tests/test_m10_dispatch_wiring.py` | 999 | 无新上限 | — |

**禁写**：`submit.py`、`supervisor_budget.py`、`supervisor_reconcile.py`、`supervisor_loop.py`、`supervisor.py`、`plan_model.py`、`supervisor_adhoc.py`、`ledger_*.py`、ARCH、图纸、账本、`dispatch/**`。
**出界**（已裁定，不要做）：D 计费所有权、重开边界淘汰旧候选、零消费断言的顺序性、`_stray` 告警归属、ratchet 额度。

门禁已知红（不许碰）：`E_ARCH_RATCHET_GROWTH` judge 506→706、worker 457→458。

## 5. 必须自跑的证据

- `py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_judge`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_wake`（只允许那两条既有失败）
- 两个源文件的行数必须仍是 **706 / 400**，`_tick` 必须仍是 54 行（若你用了别的等价改法，报告里逐条说明语义不变与行数）
- `arch check` 两条原文、实际命令与退出码

## 6. `report-r8.md`

路径 `dispatch/DRW-0054/T01/report-r8.md`。结论先行 → B/C/P2 逐条"改哪行 / 断言 / 删哪行变红" → 若挪动了既有分支，逐条说明语义不变 → 行数表（含 `_tick` 行数）→ 套件输出 → 出界项确认未动。禁止在评审落盘前写"已通过验收"。
