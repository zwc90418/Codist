# DRW-0030/T02 人工验收记录：AC-17 / AC-45 督导会话交接与前任判断摘要回读

> 对应需求：`REQ-180`（并兜住 `REQ-11` 下 `AC-17`、`AC-45` 两条人工判据）
> 对应任务：`DRW-0030/T02`（`supervisor_handover` 温交接 `--check`、冷接管 `--takeover` 与新旧读取视图兼容）
> 核验时间：`2026-11-28T07:50:00+08:00`（离线隔离仓外 `$CODIST_HOME/runtime/` 夹具实测）

## 1. 核验摘要（谁交给谁、为什么、循环是否中断）

| 交接场景 | 交出方 (`from_session`) | 接班方 (`to_session`) | 交接模式 (`mode`) | 租约代数 (`epoch`) | 交接理由 (`reason`) | 循环是否中断 (`loop.stopped`/`loop.started`) |
|---|---|---|---|---|---|---|
| 温交接（AC-17 / AC-45 / AC-206 c3） | `sup-sess-01` | `sup-sess-02` | `warm` | `1 → 2` | 值班督导温交接 | 否（账本中 `0` 条 `loop.stopped`，`0` 条 `loop.started`） |
| 授权冷接管（AC-206 c4） | `sup-sess-lost` | `sup-sess-new` | `takeover` | `1 → 2` | 旧督导崩溃失联授权冷接管（授权 `operator@2026-11-28:cold-takeover#1`） | 否（账本中 `0` 条 `loop.stopped`，`0` 条 `loop.started`） |

## 2. 温交接逐步核验记录（AC-17 / AC-45）

1. **悬空项未清时拒接（`--check` 与直调均拒）**：
   - 当账本/运行态存在未结在途派发（`D-handover-inflight-01`）、未决提案（`P-handover-01`）、未闭风险 note（`N-risk-01`）与未清 `run/supervisor/wake_packet.json` 时：
   - 执行 `python -m codist.supervisor handover --check --to-session sup-sess-02 --reason "值班督导温交接" --json` 返回退出码 `2`、错误码 `E_FIELD_MISSING`，列出全部 4 类悬空项清单；仓外 `lease.json` 逐字节不变，账本不写 `supervisor.handover`。
2. **补齐悬空项后交接成功且循环不停**：
   - 经账本结清在途派发（`dispatch.ended`）、裁决提案（`proposal.decided`：“边界策略已确认继续推进”）、关闭风险 note（`note.closed`：“风险已核查闭环”）并清理 `wake_packet.json` 后：
   - `--check` 返回退出码 `0`（`ok=true`，只读不改租约/账本）；
   - 执行 `python -m codist.supervisor handover --to-session sup-sess-02 --reason "值班督导温交接" --json` 返回退出码 `0`，仓外 `lease.json` 原子换绑至 `session_id="sup-sess-02"`、`epoch=2`（新 `lease_key` 与旧值不同且未泄漏至任何输出/日志/账本），经 `ledger_store` 以 `validator` 角色落账 `supervisor.handover`，并同步记入 `run/supervisor/ops.jsonl`（`supervisor.handover.completed`）。
   - 全程账本零 `loop.stopped`、零 `loop.started`；旧 `epoch=1` 会话后续调用 `queue add` / `handover` 立即被拒（`E_SCOPE_DRIFT`）并落 `capability.denied`。

## 3. 接班者读回前任判断记录与新旧视图逐项核对

对账本中写入的同一条 `supervisor.handover` 事件，分别调用新接口 `HandoverPolicy.read_view(ev, events=...)` 与旧接口 `HandoverPolicy.read_legacy_view(ev, events=...)`：

- **字段逐项一致**：
  - 旧视图 `from` = `"sup-sess-01"` == 写入的 `from_session`
  - 旧视图 `to` = `"sup-sess-02"` == 写入的 `to_session`
  - 旧视图 `reason` = `"值班督导温交接"` == 写入的 `reason`
- **接班者读回前任判断记录与工作上下文（AC-17 / AC-45 结论：完整可读）**：
  - `summary.active_drawing` = `"DRW-0001"`，`summary.current_task` = `"DRW-0001/T01"`，`summary.dangling_count` = `0`
  - `judgments[]` 完整回读前任按 `seq` 升序排列的判断记录，包含：
    - `operator.override`：“前任督导确认先完成 T01 再推进 T02”
    - `proposal.decided`：“边界策略已确认继续推进”
    - `note.closed`：“风险已核查闭环”
  - 即使离线仅持有该条 `supervisor.handover` 事件（不传全量 `events`），通过内嵌紧凑 `snapshot` 同样可读回 `judgments`、`active_drawing`、`current_task` 与确定性 `input_hash`。

## 4. 关联机器门禁证据

- `C-02`（`tests.test_supervisor_handover.Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat`）：通过（退出码 `0`）
- `C-03`（`tests.test_supervisor_handover.Handover.test_cold_takeover_requires_auth_then_succeeds`）：通过（退出码 `0`）
