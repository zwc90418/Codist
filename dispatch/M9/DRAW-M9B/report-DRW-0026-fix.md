STATUS: done

# DRW-0026 修订轮交付报告（重钉 ARCH rev42 + 落入 `ledger_query`）

## 1. 改动清单

本轮仅就地修订 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（UTF-8 纯 LF 无 BOM，57932 字节），未触碰 `drawings/`、`arch/`、`prd/`、`ledger/`、`reviews/`、`src/`、`tests/` 及 Git：

1. **重钉 ARCH 至 rev42**：
   - 机器块 `architecture.arch`：`revision` 由 `41` 更新为 `42`，`hash` 由 `faddc8a8…` 更新为从 `arch/REGISTRY.json` 现行最大 revision 实取的新值。
   - 正文顶部导语、§1 范围表 ARCH 行及 §4 已知风险 `LEDGER_VIEW_400` 同步更新为 `ARCH-0001 rev42`（seq 446，`ledger_view`/`ledger` 为 `existing`，`ledger_query` 为 `planned`）。
2. **`architecture.modules[]` 追加 `ledger_query` 并收敛 `ledger_view` 职责**：
   - 追加 `ledger_query`（`layer: "service"`、`path_prefix: "src/codist/ledger_query.py"`），明确职责为「`ledger query` 的四项过滤（`--task`/`--object`/`--type`/`--since-seq`）、紧凑事件摘要与归档收据路径、L3 历史投影、L4 收口清债投影；不加载/整扫归档正文」，`change_reason` 明确为「`ledger_view.py` 已 400/400，`REQ-169` 的查询与两级投影需要独立域边界」。
   - 收敛 `ledger_view` 职责：只保留既有 L1/L2 与 `--tier 3|4` 投影入口及 canonical 渲染转发，不承载 L3 过滤/摘要与 L4 七源清债计算。
   - `ledger`（`cli`）保持 `query` 子命令（走 `ledger_query`）与 `view --tier {1,2,3,4}` 路由（走 `ledger_view`）。
3. **T01 / T02 / T03 交付、声明与接线重分配（任务语义与 AC 绑定不变）**：
   - **T01**：新增 `D-01`（`src/codist/ledger_query.py`，`owner=ledger_query`，`produces: ledger_query#LedgerQuery`）承接 L3 四项过滤、紧凑摘要与归档收据路径及 L3 投影计算，并在 `declarations.created` 登记新建 `src/codist/ledger_query.py`；`D-02`（`src/codist/ledger_view.py`）仅保留 `--tier 3` 投影入口与渲染转发；`D-03`（`src/codist/ledger.py`）保留 `query` 与 `view --tier 3` CLI 路由；`W-02` 目标更新为 `ledger_query#LedgerQuery`。
   - **T02**：新增 `D-01`（`src/codist/ledger_query.py`，`owner=ledger_query`）承接 L4 `stage=close` 门控与七类受管债务表清债投影计算（消费上游 `ledger_query#LedgerQuery`）；`D-02`（`src/codist/ledger_view.py`，`produces: ledger_view#CloseDebtProjection`）仅保留 `--tier 4` 投影入口与渲染转发；`D-03`（`src/codist/ledger.py`）保留 `view --tier 4` 路由；`declarations.modified` 同步补入 `src/codist/ledger_query.py`。
   - **T03**：保留为集成任务，`D-01`（`src/codist/ledger_view.py`，`produces: ledger_view#FourTierRebuild`）消费 `ledger_query#LedgerQuery` 与 `ledger_view#CloseDebtProjection`，收口四层经 `ledger_view` 统一入口与 `ledger_query` 投影计算的删缓存逐字节重建；`declarations.modified` 同步补入 `src/codist/ledger_query.py`。
   - **不变项核对**：任务数仍为 3（`T01`/`T02`/`T03`）、`steps[].run.cmd` 全部逐字未改（三条 `AC-195` case 命令与 PRD 一致）、`scope.req_refs` 仍仅 `["REQ-169"]`、`scope.ac_refs` 仍仅 `["AC-195"]`、`forbidden` 14 项未改、`touches` 保持闭集词 `["contract"]`。

## 2. 新的 ARCH Pin 值

实时读取自 `arch/REGISTRY.json`（`max(archs, key=revision)`）：

- `arch_id`：`ARCH-0001`
- `revision`：`42`
- `hash`：`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`
- 对应账本 `seq`：`446`（`prd` 仍为 `PRD-0001` rev40，`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）

## 3. `--stage list` 验收与 finding 代码计数

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0026.draft.md --json
```

- **退出码**：`2`
- **finding 代码计数**：
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 督导侧注册前需落盘的评审占位/记录（本轮不写 `reviews/`）
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— T03 最终集成交付物 `not_consumed` 豁免提示
  - `E_DRY_RUN_MISSING`：`0`（草稿路径下本次未报；督导侧正式注册前仍需按流程补 `dispatch/DRW-0026/dry-run.md`）
  - `E_ARCH_PIN_HASH`、`E_ARCH_MODULE_UNMAPPED`、`E_AC_NOT_EXECUTED`、`E_LINE_BUDGET`、`E_OWNER_DUPLICATE`、`E_ORPHAN_AUTHORITY`、`E_STEP_CONSUMES_BEFORE_PRODUCE` 等其余所有检查码：**全 0**

原始 JSON 输出：

```json
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0026 rev1 既没有占位（DRW-0026.rev1.placeholder.json）也没有评审记录（DRW-0026.rev1.review.json）：注册前必须落一条"
  },
  {
    "code": "W_ARTIFACT_UNUSED_EXEMPT",
    "severity": "warn",
    "path": "/tasks/2/deliverables/0/not_consumed",
    "message": "交付物 D-01 的产物无人消费已豁免：owner=ledger_view，reason=T03 为本图最终集成任务，四层删缓存逐字节重建不变量直接由 EP-03 与下游督导收口轮消费，本图内无更下游任务"
  }
]
```

## 4. `ledger_view` 剩余交付如何做到不增行

`src/codist/ledger_view.py` 现状为 **400/400 行**（零余量，未入 `arch/ratchet.json`）。将 L3 过滤/摘要/归档路径提取与 L4 七源清债投影计算全部挪至 `src/codist/ledger_query.py` 后，`ledger_view.py` 的剩余交付已收缩为极薄的 `--tier` 入口与渲染转发，并在 T01/T02/T03 的 `order_reason` 中明确要求按「**等量替换或先腾再增**」施工，具体落地路径如下：

1. **增量需求极小（仅 2–3 行）**：
   - 导入 `ledger_query`：并入既有第 11 行 `from . import ledger_core, ledger_query, ledger_store, plan_model, review_debt`（**+0 行**）。
   - 放开 `TIERS` 与报错文案：原地改第 15 行 `TIERS = (1, 2, 3, 4)` 与第 330 行提示语（**+0 行**）。
   - `build_tier` 内转发 `tier in (3, 4)`：仅需 2–3 行将 `(base, tier, events, now, stage, hints, milestone)` 转发给 `ledger_query` 并经 `canonical_bytes` 返回。
2. **先腾再增 / 等量替换（可净腾出 ≥8 行，确保最终 ≤400 行）**：
   - **优先（消除跨模块重复，符合 R3/R4）**：`ledger_view.py` 的 `_moment`（L28–L33，含空行共 8 行）以及已验证只读事件流加载（L334–L337，4 行）同时为 `ledger_view` 与 `ledger_query` 所需，施工时先将其迁入 `ledger_query.py` 由 `ledger_view.py` 复用，即可净腾出 ~10 行余量，再接入 2–3 行 `tier in (3, 4)` 转发后文件反而回落至 ~392 行。
   - **保底（纯局部等量替换）**：即便保留 `_moment` 原位不动，合并 `build_tier` 的 3 行函数签名（L325–L327 → 1 行）与 5 行 `pins` 组装（L350–L354 → 2 行）即可原地腾出 5 行，同样足以在严格 ≤400 行、零净增行且不触碰 `arch/ratchet.json` 的前提下完成全部剩余交付。
