# R32 阻塞说明（`blocked-r32.md`）

## 卡点

- 对象：`arch/ARCH-0001.md`（当前注册 rev69）。
- 判据：验收命令 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 必须“无新增 block finding”（退出 0；允许既有 `W_ARCH_PLANNED_MATERIALIZED` / `W_ARCH_BUDGET_UNCALIBRATED`）。
- 实测（本机无 `py` 启动器，用同版本解释器）：
  `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → **退出 2**。
  新增 block finding（节选）：
  - `E_ARCH_LAYER_IMPORT_INPUT doc_snapshot → arch_schema/canonical/…：模块未在 ARCH 归层：doc_snapshot`
  - `E_ARCH_LAYER_IMPORT_INPUT doc_delta → canonical/doc_snapshot/…：模块未在 ARCH 归层：doc_delta`
  - `doc_review → doc_delta/doc_snapshot`、`review_checks → doc_delta/doc_snapshot` 同源。
  完整输出：`dispatch/DRW-0056/T02/evidence-r32-arch.txt`。

## 为什么是合同卡住，而不是代码/行数

1. 本轮写集明确“不改图纸/账本/ARCH/`reviews/`”；新增两个 `service` 模块必须由 ARCH 登记才能过 `arch check`。
2. `arch check` 的归层判定只看 **ARCH 机器块里的 `modules`**：
   `src/codist/arch_layers.py:381-385` 用 `block["modules"]` 构造 known 集合，缺失即报 `E_ARCH_LAYER_IMPORT_INPUT`。
3. 账本里已有的 `arch.module.provisional`（seq 1664 `doc_snapshot`、1665 `doc_delta`）只用于写事件时的层级合法性校验（`ledger_store._approve_provisional`），**不会**让 `arch check` 的 import 扫描认识模块；实测 provisional 已存在仍报同样 block。
4. 当前 ARCH rev69 的 `modules` 只有 `review_checks`、`review_model`、`review_store`、`doc_review`，没有 `doc_snapshot`、`doc_delta`（`ARCH-0001.md:2505/2523/2553/2931` 附近）。这不是行数或依赖方向问题：新增边 `doc_delta → doc_snapshot → review_store` 是单向的，已无 `doc_delta → review_checks` 反向边。

## 可执行的下一步（督导，一次性）

1. 按既有 ARCH 流程升一版（rev70），在 `modules` 增加：

   ```json
   {"id": "doc_snapshot", "component": "review", "layer": "service", "status": "existing"},
   {"id": "doc_delta",    "component": "review", "layer": "service", "status": "existing"}
   ```

   并把两个 id 列入 `target_state`（否则会触发 `E_ARCH_MODULE_GHOST`）。组件 `review` 已存在，无需新增组件/层。
2. 完成 ARCH 注册与 `DRW-0056` 的 ARCH pin repin（图纸 rev2 机器块当前 pin `ARCH-0001 rev67`；以注册事实为准走既有 repin 流程）。
3. 重跑：
   `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`
   预期只剩 0058 的两类 W 告警，退出 0。
4. **不需要再改代码或测试**；本次源码/测试/证据已全部就绪。

## 已确证不受卡点影响

- `tests.test_doc_review_run`：29/29 OK（`evidence-r32-tests.txt`）。
- 6 组关联回归：159/159 OK（`evidence-r32-regression.txt`）。
- `git diff --check`：退出 0（`evidence-r32-diff-check.txt`）。
- 行数：`doc_snapshot 400`、`doc_delta 392`、`doc_review 364`、`review_checks 1549`、`review_store 1219`、`review_model 607`，全在硬顶/锚内，未压行。
- 未改 `arch/**`、`ledger/**`、`drawings/**`、`reviews/**`、`prd/**`；未 commit。
