# DRW-0062 设计：任务激活绑定与关闭事件角色修复

> 操作员 2026-12-05T09:02-05:00 选择 A。本设计不修改 REQ/AC、事件类型、队列 schema、层级或技术选型；ARCH rev73 暂不升版。

## 1. 目标与边界

修复 DRW-0061 累计 baseline @2 的 F-01（P1）与 F-02（P2）：

- F-01：裸 `T01` 的 `task.activated` 由当时的活动图纸解析；随后同图再次激活时，投影只保留最近激活，丢失任务成立时的激活 seq。完整账本可解析，裁决投影却丢失任务激活。
- F-02：生命周期测试从 `drawing.activated` 复制 actor 构造 `drawing.closed`，错误继承 `supervisor`；正式账本只允许 `validator` 写关闭。

只允许修改：

- `src/codist/supervisor_recovery_projection.py`
- `tests/test_supervisor_recovery_projection.py`
- `tests/test_supervisor_recovery_boundaries.py`

`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_loop.py`、`tests/test_supervisor_resume.py`、`supervisor.py`、`supervisor_authority.py` 保持冻结字节。新图累计评审仍绑定 DRW-0061 的七文件累计面。

## 2. 任务激活绑定规则

在 `_causal_scope_seqs` 按 seq 扫描时，除 `task_history` 外保存 `task_binding_seq`：

1. 遇到目标图、目标任务的合法 `task.activated` 时，先用当时的 `DrawingContext` 解析 `TaskRegistration`。
2. 若解析成功，记录该任务事件 seq；若 `TaskRegistration.activation_seq` 存在，同时记录为 `task_binding_seq`。
3. 同任务再次 `task.activated` 时，清空旧 task history 与旧绑定，重新记录本次成立时的绑定。
4. 处理派工请求时：
   - 仍纳入目标图在请求时的最近激活（决定请求 pin）；
   - 额外纳入 `task_binding_seq`（决定裸任务归属）；
   - 两个 seq 都进入因果集合，`commit_time` 必须推进到两者时间的较大者。
5. 裸任务在没有活动图纸时无法解析，不写 task history/binding，保持 fail-closed。
6. 全限定任务标识的既有行为不变；显式 drawing/revision 不依赖裸任务解析。

该规则只新增一个纯域绑定值，不新增事件字段、不改写历史事件、不引入 I/O 或墙钟。

## 3. 必须成立的回归

| 用例 | 要求 |
|---|---|
| 首次激活 A(t+3) → 裸 T01 激活(t) → A 再激活(t) → 请求/启动/结束(t) | 首次激活与再激活均进入因果；commit 到 t+3；投影可恢复原 terminal attempt |
| 全限定 A/T01 激活 → A 再激活 → 请求 | 全限定路径保持原行为，不因绑定规则重复派工或改变 pin |
| 裸 T01 激活时无活动图 | 不得解析出任务归属；因果/attempt 保持 fail-closed |
| 同任务两次激活 | 只保留请求前最后一次激活及其成立绑定，旧任务轮次不得污染 |
| 关闭/重开夹具 | `drawing.closed` actor 必须为 validator，`drawing.reopened` 为 supervisor；用 `ledger_core.allowed_roles` 断言 |
| 既有 T06 P1、原 P2、C-24、98 项聚焦 | 全部保持通过 |

## 4. 待办对照

| 来源 | 处置 | 理由 |
|---|---|---|
| DRW-0061 F-01 / B39 / `DRW0061-FINAL-P1-TASK-ACTIVATION-BINDING` | 覆盖 | 新图显式保存任务成立时的 activation 绑定。 |
| DRW-0061 F-02 | 覆盖 | 修正测试 actor，保证回归使用正式账本可产生的事实。 |
| T06 P1、B34/B35/B36 | 累计保持 | 七文件冻结面继续纳入 DRW-0062 累计 @2。 |
| B32 P2、B33、T02/T05 P2/P3、其它 M10C 债务 | 明确不做 | 本图只修任务激活绑定与夹具角色，后续按既有到期日清债。 |
| ARCH rev74 | 顺延 | DRW-0062 受理后按事实将 projection 转 existing，不提前转正。 |

## 5. 门禁与停止线

门禁：C-32..C-37、98 项聚焦、wake 三触发器、startup 11 项、ARCH rev73、DRW-0062 rev1、行数与 diff check。B25 `plan-segments` 既有 1 条失败如实记录。

DRW-0062 正式累计 @2 若出现新 P1，再次停止同模块补丁链并呈交操作员；不得用拒绝裸短标识、删除激活事件或放宽时间过滤求绿。
