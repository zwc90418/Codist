# DRW-0063 设计：恢复投影的通用上下文绑定

> 操作员 2026-12-05T10:09-05:00 选择 A。本设计不修改 REQ/AC、事件类型、队列 schema、层级或技术选型；ARCH rev73 暂不升版。

## 1. 目标与边界

根治 DRW-0062 正式累计 baseline @2 的三条 P1：

- F-01：裸目标任务在别图激活下成立；投影遗漏别图绑定，截断后误归目标图。
- F-02：请求前同图切换到另一任务；投影遗漏切换事件，截断后过期请求重新获得 proposal_id。
- F-03：裸 `task.unblocked` 在目标图激活下成立；投影只保存任务激活绑定，遗漏解除阻塞事件的成立激活。

只允许修改：

- `src/codist/supervisor_recovery_projection.py`
- `tests/test_supervisor_recovery_projection.py`
- `tests/test_supervisor_recovery_boundaries.py`

`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_loop.py`、`tests/test_supervisor_resume.py`、`supervisor.py`、`supervisor_authority.py` 保持冻结字节。新图累计评审继续绑定七文件累计面。

## 2. 通用规则

在 `_causal_scope_seqs` 的 seq 扫描中，把“事件本身的 seq”与“该事件成立时的图版/任务上下文 seq”分开保存。

1. **每事件绑定闭包**：对每个相关且授权的 `task.*` 事件，用当时的 `DrawingContext` 解析 `TaskRegistration`，保存：
   - 事件自身 seq；
   - `registration_seq`；
   - 若解析依赖激活，保存 `activation_seq` 及该激活修订的注册 seq；
   - 对无归属裸事件，保存 reproducing `active_registration()` 所需的最小关闭/重开锚点。
2. **目标任务历史绑定**：目标任务每次 `task.activated` 仍清空旧 history/binding；此后该目标任务的每个生命周期事件都把自身绑定闭包并入当前历史。不得只给 `task.activated` 保存 binding。
3. **请求前选择证据**：跟踪目标图上请求前最后一次 `task.activated`，无论其 task_id 是否为目标任务；请求时纳入该事件及其绑定，保证 `selected` 不会因时间截断改变。
4. **异图裸任务负向证据**：请求前若出现 task_id 等于目标任务、但图版归属未全限定的事件，即使完整上下文解析到别图，也纳入其绑定闭包。它是“该事件不属于目标图”的证明，不能在截断后消失。
5. **替换与清理**：目标任务再次激活时，清空旧目标 history/binding 与旧异图裸任务负向证据；请求前选择证据只保留最后一次激活，避免旧轮次污染。
6. **全限定快路径不变**：显式 drawing/revision 且不依赖激活的事件，不因本规则额外引入未来激活；无活动图的裸任务仍 fail-closed。
7. **时间闭包**：请求时纳入上述全部上下文 seq；`commit_time` 推进到它们的最大时间，投影后的 `terminal_attempt`、`selected` 与 `fold_terminal_disposition` 必须与完整序列一致。

## 3. 必须新增的精确回归

| 方法 | 必须证明 |
|---|---|
| `RecoveryProjection.test_foreign_bare_task_activation_remains_negative_evidence` | F-01：完整历史无目标 attempt；commit 到别图激活 t+3；投影仍无目标 attempt。 |
| `RecoveryProjection.test_pre_request_other_task_activation_remains_selection_evidence` | F-02：完整折叠无 proposal_id；commit 到 T02 激活 t+3；投影仍无 proposal_id。 |
| `RecoveryProjection.test_bare_unblocked_keeps_contextual_activation_binding` | F-03：完整历史 attempt 存在；commit 到中间 A 激活 t+3；投影仍恢复同一 attempt。 |

同时保留 DRW-0062 的五条绑定回归、T06 P1、原 P2、C-24、98 项聚焦与所有既有边界。

## 4. 待办对照

| 来源 | 处置 | 理由 |
|---|---|---|
| DRW-0062 F-01/F-02/F-03 / B41 | 覆盖 | 用每事件绑定闭包、选择证据与负向证据统一修复。 |
| DRW-0061 F-01 / B39 | 累计保持 | 原任务成立激活绑定不得回归。 |
| T06 P1、B34/B35/B36 | 累计保持 | 七文件冻结面继续纳入正式 @2。 |
| M10C 草稿 §05/§06 | 顺延 | 谱系计数与单一可见账本另走需求/架构，不混入本图。 |
| M10C 草稿 §07 | 明确不做 | 拒绝裸激活会收窄现行语义，须操作员另行决定。 |
| ARCH rev74 | 顺延 | DRW-0063 受理后再按事实转正 projection。 |

## 5. 门禁与停止线

门禁：C-32..C-37、新增 C-38..C-40、两组恢复测试、98 项聚焦、wake 三触发器、startup 11 项、ARCH rev73、DRW-0063 rev1、行数与 diff check。B25 `plan-segments` 既有 1 条失败如实记录。

DRW-0063 正式累计 @2 若出现任何新 P1，**停止再开同模块补丁图**，转操作员决定是否提前 M10C 收敛地基；不得继续堆特例。
