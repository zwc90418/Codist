# M7B T3-FIX2：按 T3-P0 r3 关闭 4 P1 / 2 P2

仓库 `F:\codist`。只读评审原文：`dispatch/M7B/T3-P0/review/codex-r3.md`。先读完它，再改代码。

## 写集（只许这些）

- `src/codist/impact_cone.py`
- `src/codist/impact_cone_inputs.py`
- `src/codist/impact_points.py`
- `src/codist/arch_impact.py`
- `tests/test_impact_cone.py`
- `tests/fixtures/**`（只限 T3 新夹具）
- `dispatch/M7B/T3-FIX2/**`

**禁区**：T0/T1/T2 的源码（尤其 `slice_digest.py`、`review_checks.py`、`drawing_arch_pin.py`、`arch_evidence.py`、`ownership.py`、`drawing_codes.py`）、`ledger/**`、`prd/**`、`arch/**`（T3 唯一例外：`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json` 已由 T0 落盘，不要再改）、`drawings/**`、`reviews/**`、Git。

## 必须关掉的 P1

1. `impact_points.py:75` / `impact_cone_inputs.py:116`：`ledger_seq` 可省略，省略后回退到当前对注册时，漏掉注册后、写记录前的图。新 `@2` 必须写入记录时刻的账本序号；复算不得回退。
2. `impact_cone_inputs.py:66`：旧正文不可用时，不带 `scope` 的注册 JSON 仍被当成完整输入；必须按版本+哈希读取带 `scope` 的快照；取不到即 `degraded_unknown`，不得判 complete。
3. `impact_points.py:290`：同组件模块在闭包返回时才并入，其消费者不再被追踪；把同组件模块放进同一轮迭代，直到模块/图纸/任务集合都不再增长。用 `plan#main → DRW-0001/T06` 验证。
4. `impact_cone.py:325/333`：`record --write` 固定写空里程碑，无 ARCH `flags` 时无法生成合规记录；写前也没执行消费者 `verify_content`。允许显式填写受影响里程碑，落盘前复用消费者端记录与证据校验。

## P2

- `impact_cone.py:242/267`：任意对 `@1/revision=1` 仍可被 `@2` 原地覆盖；例外必须限定在获准的 T0 对（`PRD-0001.rev35__ARCH-0001.rev26` 与 `rev36__ARCH27`），新增拒绝用例。
- 报告单列 `423 != 402` 的 21 个 CLI 能力差异；不得混入 T0/T1/T2 的既有失败。

## 验收

```text
python -m unittest tests.test_impact_cone
python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27
```

行数：`impact_cone` ≤300、`impact_cone_inputs` ≤200、`impact_points` ≤350；`arch_impact.py` 净增 ≤0。不要跑全量套件。

## 回执

写 `dispatch/M7B/T3-FIX2/report.md`：改动文件、每条 P1/P2 的修法、测试命令与退出码、剩余问题。`STATUS: fixed` 或 `partial`，不得写 done。
