# M7B T3-FIX3：关闭 T3-FIX2 r2 的 1 P1 / 1 P2

仓库 `F:\codist`。只读评审原文：`dispatch/M7B/T3-FIX2/review/codex-r2.md`。先读完再改。

写集：`src/codist/impact_cone.py`、`impact_cone_inputs.py`、`impact_points.py`、`arch_impact.py`、`tests/test_impact_cone.py`、`dispatch/M7B/T3-FIX3/**`。禁区：T0/T2 源码、`arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、Git。

## P1

`impact_cone_inputs.py:118` 只校验序号落在 `[pair_seq,max_seq]`；`impact_cone.py:224` 选最高修订，但不与前一修订的序号比较。真实 r2 钉在 306，含 `DRW-0022.rev1`；构造同 pair 的 r3 显式填 304、补齐二阶答复、输入从 25 项降到 24 项（唯一漏项是 `DRW-0022.rev1`），写前校验和 pair 校验都返回 `[]`。修法：新写时绑定本次读取的账本头；同 pair 验收新修订时拒绝低于前一 `@2` 的序号；历史记录仍按自身序号回放；补 `r2@306 → r3@304` 拒绝用例。

## P2

`src/codist/impact_cone.py` 382 行，超派工硬上限 300；在写集内按职责重分配或消除重复逻辑，压到 ≤300，并按三模块 ≤300/200/350 一起计数。`arch_impact` 净增 ≤0 保持。

## 验收

`python -m unittest tests.test_impact_cone`；`python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 必须 0。不要跑全量。

回执 `dispatch/M7B/T3-FIX3/report.md`，`STATUS: fixed|partial`。
