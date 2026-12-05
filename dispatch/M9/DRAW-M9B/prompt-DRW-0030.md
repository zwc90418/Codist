# DRW-0030 草稿：仓外租约与会话交接 + 临时单独任务（REQ-180 / REQ-181，AC-206 / AC-207）

> 共用规则见 `dispatch/M9/DRAW-M9B/README.md`，**先读它**。本文件只给这张图的专属范围。

## 范围

- 需求：`REQ-180`（→ `AC-206` c1–c4，另按 PRD 原文由 `AC-17`/`AC-45` 两条人工判据兜住交接语义）、
  `REQ-181`（→ `AC-207` c1–c4）
- 模块：`supervisor_lease`（`planned`，io）、`supervisor_handover`（`planned`，domain）、
  `supervisor_adhoc`（`planned`，service）、`supervisor`（cli）。**这三个模块声明为 `planned` 即可**（投产后由收口批转 `existing`）。
- AC 命令逐字照 PRD：

```
tests/test_supervisor_handover.py::Lease.test_denied_for_worker_and_stale_epoch          AC-206 c1
tests/test_supervisor_handover.py::Lease.test_same_session_second_project_rejected       AC-206 c2
tests/test_supervisor_handover.py::Handover.test_warm_check_refuses_then_succeeds_with_legacy_view_compat  AC-206 c3
tests/test_supervisor_handover.py::Handover.test_cold_takeover_requires_auth_then_succeeds                 AC-206 c4
tests/test_supervisor_adhoc.py::Adhoc.test_reuses_best_channel_and_events                AC-207 c1
tests/test_supervisor_adhoc.py::Adhoc.test_readonly_concurrent                           AC-207 c2
tests/test_supervisor_adhoc.py::Adhoc.test_write_drain_exec_and_confirmed_resume_once    AC-207 c3
tests/test_supervisor_adhoc.py::Adhoc.test_drained_without_write_authority_rejected     AC-207 c4
```

## 建议任务分解（4 个）

| 任务 | kind | 模块 | 交付 | 证哪些 case |
|---|---|---|---|---|
| T01 | build | `supervisor_lease` | `$CODIST_HOME/runtime/<项目>/lease.json` 存 `{supervisor_pid,session_id,epoch,lease_key}`：单会话限单项目、`epoch` 单调递增与防伪；Worker/Reviewer 或旧 `epoch` 一律 `capability.denied` 并留痕 | AC-206 c1, c2 |
| T02 | build | `supervisor_handover` | 温交接 `--check` 在有悬空项时拒接、补齐后成；冷 `--takeover` 须授权；写 `supervisor.handover{from_session,to_session,epoch,mode,reason}`，**循环不停**（无 `loop.stopped`/`loop.started` 成对），旧读取视图 from/to/reason 逐项相等 | AC-206 c3, c4 |
| T03 | build | `supervisor_adhoc` | `target="adhoc/<标识>"`：复用 `agents.json` 探针选出的最高优先通道组，完整写 `dispatch.requested/started/ended` 三事件；只读类可与主施工轮并发；写类须先排空取独占**且**具备 `REQ-140`/`REQ-149` 合法写权 | AC-207 c1, c2, c3 |
| T04 | integration | `supervisor_adhoc` + 队列 | 未排空即拒、排空但无写权仍拒（独占不授权）；临时任务完成后**确认前主队列不动**，确认后只恢复原图与下一合法任务**一次**；不误报主任务禁写集 | AC-207 c3, c4 |

## `must_not` 必须包含

1. `lease.json` 必须落在 `$CODIST_HOME` 下的**仓外**运行时目录，不得写进工作树。
2. 交接**不得**停机重启循环；不得出现成对的 `loop.stopped`/`loop.started`。
3. 交接事件必须走账本 CLI 落账，禁手改 JSON/JSONL。
4. `adhoc` **不得**账外私派，禁督导亲自写；写类必须先排空 + 有写权，两条缺一即拒。
5. 临时任务确认前主队列一步不动；确认后恢复**一次**，不得连推。

## 产物

`drawings/DRW-0030.md` + `dispatch/M9/DRAW-M9B/report-DRW-0030.md`。
