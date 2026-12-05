---
name: codist-router
description: codist 施工链的路由片。开工第一步跑 codist next，按它给出的阶段只加载一片 skill（记需求 / 出 PRD / 出图 / 评审 / 督导）；不猜阶段、不一次加载多片。
---

# codist 路由（先看这一片）

**一次只加载一片 skill。** 本片只回答“现在该加载哪一片”；加载两片以上视为阶段判断错误。

## 第一步永远是工具判

```bat
{python} -m codist.next
```

它只读账本与注册事实，输出当前阶段、唯一建议动作、该加载哪片 skill、被什么挡住。
不要凭记忆选片，也不要因为上一轮是某片就继续加载它。

## 片与阶段

| 阶段 | 加载哪片 | 那一片负责什么 |
|---|---|---|
| `prd`（还没有已注册 PRD） | `codist-requirements` | 把讨论判成锚点并过来源覆盖门 |
| `prd` / `arch` / `milestones` | `codist-prd` | 写 PRD、架构与里程碑并逐个注册 |
| `drawing` | `codist-drawing` | 写图纸并 `drawing check` 到 0 |
| 评审结论与 P0–P3 债 | `codist-review` | 只读评审、债务清单与核销 |
| `dispatch` / `close` | `codist-supervisor` | 派工、验收、收口与交接 |

## 走错片的三个信号

- `{python} -m codist.next` 说 A 片，你手上是 B 片：换 A 片，别自己解释。
- 你想同时用两片：停下来重跑 `codist next`，阶段只有一档。
- 你准备绕过门禁（手改账本、手写注册表、删掉失败证据）：停下问人。

契约不在这里：码表在 `docs/DRAWING-CODES.md`，字段表以校验器报错与 `fix` 行为准；
本片与四片 skill 都不复制它们。
