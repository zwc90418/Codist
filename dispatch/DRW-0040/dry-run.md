drawing_hash: 1757d3aeebabbdc4391991f6fbcd4218a045d026a0480702fabe23aa24770dcf
at: 2026-11-28T07:16:00+08:00
# 干跑结论：rev1 首次注册，单 fix-only 任务、4 个写集文件

## 为什么出这张图

`DRW-0030/T01` 的评审 P1：`run` 在无租约身份时跳过鉴权。收紧会打红 18 处无租约调用，因为它们的夹具把运行时目录设在
项目工作树内、而租约硬要求落在仓外。本图把 `run` 改成无条件判定，并把夹具运行时目录挪出工作树，一处断言都不删。

## 缺口清单

1. [P2] **`supervisor.py` 属主是既有 cli 模块**：本图在 `handover` 里接手 T01 写权。
2. [P2] **不许用「跳过判定」换绿灯**：运行时目录落入工作树时必须仍然拒绝或走引导，不能放行。
3. [P2] **双实例用例只许对齐错误码**：断言「第二个实例被拒」这个事实必须保留。
4. [P3] **不动 `supervisor_wake.py` 与 `supervisor_queue.py`**：它们在禁改清单里。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 第 2 条与 `must_not` 第 1 条。 |
| 3 | 已闭环：写进 `must_not` 第 2 条与 expected `X-04`。 |
| 4 | 已闭环：禁改清单。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、4 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `supervisor_wake.py`、`supervisor_queue.py`、`channel_adapter.py`、`.codist/agents.json` 都在禁改清单里。
