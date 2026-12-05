STATUS: done

# DRW-0026 草稿交付报告（M9b-1：账本四层投影与历史查询）

## 1. 产物清单与任务绑定

- 图纸草稿：`drawings/DRW-0026.md`（纯 LF，无 BOM，52603 字节，`schema: codist/drawing@7`，未写 `confirmation`，未注册）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0026.md`
- 任务总数：**3**（`T01` → `T02` → `T03`，`entry: T01`）

| 任务 | kind | 模块（层） | REQ 绑定 | AC 绑定 | 精确验收命令（与 PRD `AC-195` 逐字一致） |
|---|---|---|---|---|---|
| T01 | `build` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` | `AC-195`（证 `c1`） | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` |
| T02 | `build` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` | `AC-195`（证 `c2`） | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` |
| T03 | `integration` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` | `AC-195`（收口 `c3`，回归 `c1`/`c2` 与 `AC-190`） | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` |

## 2. 现状核实（已有 vs 缺口）

### 已有（本图复用，不重造）

1. **`src/codist/ledger_view.py`（400 行，满上限，未入棘轮，`service` 层）**：
   - 已实现 L1/L2 只读投影 `build_tier(root, tier, *, now, stage=None)`、`TIERS = (1, 2)`、`ViewInputError`、事件角色校验、`at <= now` 时钟过滤、`empty_skeleton` 冷启动处理、`deferred_resume.resume_hints`、`review_debt._read_p2` 豁免读取与 `canonical_bytes` 输出。
2. **`src/codist/ledger.py`（109 行，余量 291 行，`cli` 层）**：
   - 已有 `rotate`、`verify`（`--full`/`--schema`/`--payload-limit`）、`recover`、`view`（`--tier {1,2}`、`--root`）四条子命令与带码退出骨架。
3. **`src/codist/ledger_store.py`（499/499 行，满棘轮，`io` 层）与 `src/codist/ledger_shapes.py`（439/443 行，`domain` 层）**：
   - `Ledger.verified_events()`、`empty_skeleton()`、跨段归档扫描、`HEAD.json` 可删缓存与 45 类事件 `SHAPES` 均已完备，本图只读复用、不改其源码。
4. **受管债务表只读解析器与 M8 派发边界**：
   - `review_debt`（`P2-DEBT.json`、`REVIEW-DEBT.json`、`closure_gate`）、`debt_due` + `plan_inputs.load_debt_tables`（ARCH 双锚三表 `layers`/`clock`/`ratchet`）、`run_debt`（`drawings/RUN-DEBT.json`）、`teaching`（`docs/teaching/<M>.json`）、`deferred_resume` 均已有现成只读入口。
   - `src/codist/worker.py:219-224` 目前只调用 `ledger_view.build_tier(root, 1, now=stamp)` 与 `build_tier(root, 2, now=stamp)`，天然不注入 L3/L4。

### 缺口（本图 T01–T03 要交付的部分）

1. **无 `ledger query` 子命令**：`src/codist/ledger.py` 无 `query` 子解析器及 `--task`/`--object`/`--type`/`--since-seq` 显式参数；`docs/capability-baseline.json` 也尚未登记这些新能力（归属 `REQ-169`）。
2. **`ledger view --tier 3` 与 `--tier 4` 均未实现**：`ledger_view.TIERS` 仅含 `(1, 2)`，传 `3` 或 `4` 均直接报 `E_FIELD_OUT_OF_RANGE`（退出 3）。
3. **无 L3 历史摘要与归档收据路径提取**：缺按 `--task`/`--object`/`--type`/`--since-seq` 过滤并返回紧凑事件摘要 + 归档收据路径（绝不加载/整扫归档正文）的实现。
4. **无 L4 `stage=close` 七源清债台账**：缺 `stage=close` 门控与七类对象（P2 评审债、带期 P3、ARCH 双锚到期三表、REVIEW-DEBT、RUN-DEBT、教学债、未恢复 `deferred`）的只读确定性汇总。
5. **三条 AC-195 测试均不存在**：`tests/test_ledger_query.py` 尚不存在。
6. **既有测试兼容项**：`tests/test_ledger_view.py`（L247–250、L269–271、L279）在 M8 时期把 `--tier 3` 当越界输入断言报 `E_FIELD_OUT_OF_RANGE` 并断言 `--help` 含 `{1,2}`；T03 需将该越界探针改为真正越界值（如 `5`）并更新 `{1,2,3,4}`，同时保留全部 `AC-190` L1/L2 隔离与非 `close` 拒 `--tier 4` 断言。

## 3. `--stage list` 验收结果

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list drawings/DRW-0026.md --json
```

- **退出码**：`2`
- **finding 代码计数**：共 3 条（block 2 条、warn 1 条，图纸自身结构/引用/AC/接线/分层错误 **0 条**）：
  - `E_DRY_RUN_MISSING`（`block`）：`1` —— 首次注册干跑记录（`dispatch/DRW-0026/dry-run.md`），由督导随后补签，本轮禁止自造。
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 评审记录或占位（`reviews/DRW-0026.rev1.placeholder.json` / `.review.json`），由督导在注册前落盘，本轮禁止触碰 `reviews/`（`README.md` §6）。
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— T03 最终集成交付物 `not_consumed` 的合规豁免提示（同 `DRW-0025`）。

原始 JSON 输出：

```json
[
  {
    "code": "E_DRY_RUN_MISSING",
    "severity": "block",
    "path": "dispatch\\DRW-0026\\dry-run.md",
    "message": "没有干跑记录 dispatch\\DRW-0026\\dry-run.md；首次注册必须先干跑并逐条处置缺口"
  },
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

### 附注：ARCH pin 实况对齐

- `README.md` §1 编写时 ARCH 为 `rev40`，但工作区账本在 `2026-11-26T02:11:58+08:00`（seq 445）已由督导注册 `ARCH-0001` `rev41`（`hash = faddc8a8ceb15d7dd8498230c62e292a7dd53ee1566316e2c11b5dbf5bf910f4`）；若钉 `rev40`，`drawing check --stage list` 会报 `E_ARCH_PIN_HASH`（block）。
- 本图已按账本现行权威钉至 `ARCH-0001` `rev41`，`prd` 仍保持 `PRD-0001` `rev40`（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`），`confirmation` 按 README §1 留空待督导注册时代签。

## 4. `git status --porcelain` 中本轮改动的文件

本轮仅新建以下 2 个文件（未触碰 `prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`src/`、`tests/`、`.git` 及其他图纸）：

```text
?? dispatch/M9/DRAW-M9B/report-DRW-0026.md
?? drawings/DRW-0026.md
```

## 5. 待 ARCH 裁定

1. **建议新增 `ledger_query` 模块（`service` 层，`src/codist/ledger_query.py`，`component: "ledger"`，≤ 400 行）**：
   - **现状实测**：`src/codist/ledger_view.py` 已达 **400/400 行**（零余量，未入 `arch/ratchet.json`）；`src/codist/ledger_store.py` 已达 **499/499 行**（满棘轮）；`src/codist/ledger_shapes.py` 为 **439/443 行**（仅剩 4 行）。
   - **风险**：要在 `ledger_view.py` 既有 400 行 L1/L2 实现内再等量塞入 L3 历史查询过滤 + 归档收据路径摘要 + L4 `stage=close` 七类受管债务表聚合，空间极紧且易被迫过度压缩可读性。
   - **当前草稿处理**：遵循规则未自创模块 id，图内交付暂归既有 `ledger_view`（`src/codist/ledger_view.py`）并明确写死「等量替换/先腾再增 ≤ 400 行、严禁折叠语法绕 AST」。
   - **建议督导裁定**：在激活 `DRW-0026` 施工前评估是否通过一次轻量 ARCH 修订（rev42）登记 `ledger_query`（`service`，`planned`）承接 L3 查询与 L4 七源清债辅助实现，由 `ledger_view.build_tier` 统一薄转发。
