drawing_hash: af7e926098b2b9aba070e89f63012e43fcfb43343675319732cd6cfc150ba7aa
at: 2026-11-28T01:50:00+08:00
# 干跑结论：rev1 首次注册，单 fix-only 任务、3 个写集文件

## 为什么出这张图

`DRW-0028/T01` 验收后督导在 T02 处硬停：T02 依赖 `DRW-0025/T05`（早已 accepted），但 `next_model._dep_done`
只认本图任务号与 `<当前图>/` 前缀，外图坐标一律 False。全仓还有 5 处同类边（`DRW-0028/T03`、`DRW-0029/T03`、`T04`、
`DRW-0030/T03`、`T04`）。根因两层：facts 只生产当前图状态；判定侧重写了依赖语义并把 skipped 当完成（REQ-40）。

## 缺口清单

1. [P1] **跨图依赖永远判未满足**：不修则接下来 5 次派工都要人工补 `task.activated`，督导的自动推进是假的。
2. [P1] **skipped 被当成完成**：deferred 跳过会放行下游，违反 REQ-40；出图门虽有 `E_DEPEND_SKIPPED`，调度侧没有纵深防御。
3. [P2] **事实缺角色过滤**：`_task_states` 不校验 `actor.role`，与 `_latest_drawing_for`/`_current_task` 的既有写法不一致。
4. [P2] **R4 重复实现**：`next._SKILLS`/`next._render` 与 `next_model.SKILLS`/`render_text` 两份，行数又都在棘轮上限。
5. [P3] **版次坐标不做**：重开升版的「未动过的受理跨版有效」由 `E_REOPEN_ACCEPTED_CHANGED` 保证，再叠 revision 过滤会判丢合法受理。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`collect_facts` 补 `accepted_tasks`，判定改调 `plan_model.dependency_met`；用例 ① 与 X-01 锁住。 |
| 2 | 已闭环：候选排除仍用 `_task_done`，依赖满足只看 accepted；`resolve_dependency` 处理改指与成环；用例 ②③ 与 X-02 锁住。 |
| 3 | 已闭环：`_task_states` 按 `allowed_roles` 过滤；用例 ④ 与 X-03 锁住。 |
| 4 | 已闭环：删 `_SKILLS`/`_render`，改用 `skill_for`/`render_text`，CLI 输出逐字不变。 |
| 5 | 已闭环：写进图头与 must_not，明确不做并给出证据用例。 |

## 我确认没问题的点

- 单任务、3 个写集文件；不新增 build 任务、不改 scope/milestone、不动 ADR/层/边/technology。
- `plan_model.py`、`supervisor_wake.py`、`supervisor_queue.py`、`drawing_graph.py`、review 系列与 `.codist/agents.json` 都在禁改清单里。
- 行数只减不增：next.py 641 → ≤630；next_model.py 409 → ≤409；plan_model 547 不动。
