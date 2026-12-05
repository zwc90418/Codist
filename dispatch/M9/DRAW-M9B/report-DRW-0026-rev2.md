STATUS: done

# DRW-0026 rev2 amend 交付报告（声明 `ledger_close`，迁移 T02 L4 交付）

## 1. 产物与新 Hash（`drawing_info.py` 实测）

- 修订草稿：`dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（纯 LF，`crlf=0`，`62274` 字节）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0026-rev2.md`
- **rev1 `drawing_hash`**：`57f911f0e42ab19f1073617758a8b6719bd12c1f656e2e0458894ba8c2299c4e`
- **rev2 `drawing_hash`**：`cc82851aaaf1aacc88c31caf0b99100a78169729e5c921cb71a78f17dba37e7b`
- **`revision`**：`2`；**任务数**：`3`（`['T01', 'T02', 'T03']`）
- **PRD pin**：`PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`，未改）
- **ARCH pin**：`ARCH-0001` rev44（`8f859d3fc07a3002f3ecbfe8c626a26bc3f944b8aa061219e0dcf133ef1c9ce1`，`arch/REGISTRY.json` 最新条目 `seq=454`）
- **声明模块表**：`['ledger_view', 'ledger', 'ledger_query', 'ledger_close']`

## 2. 四处改动明细

1. **版本与变更说明**：
   - 机器块 `"revision": 1` → `"revision": 2`。
   - 正文新增 `## rev2 变更说明`（位于 `## 5. 机器块` 前，与 `DRW-0030` rev2 体例一致），写明「只改模块边界，任务数（3 个）、`task_id`、全部 `steps[].run.cmd` 与 `expect_exit`、`scope` 及禁写集不变」。
2. **ARCH pin 重钉至 rev44**：
   - 机器块 `architecture.arch` 按 `arch/REGISTRY.json` 最大 `revision` 条目重钉为 `ARCH-0001` rev44 / `8f859d3fc07a3002f3ecbfe8c626a26bc3f944b8aa061219e0dcf133ef1c9ce1`（`seq=454`）。
   - 正文前言与 `## 1. 范围` 表 ARCH 行同步更新（`ledger_view`/`ledger`/`ledger_query` 为 `existing`，`ledger_close` 为 `planned`）。
3. **新增模块 `ledger_close` 及其可达接线**：
   - `architecture.modules[]` 追加 `ledger_close`（`layer: "service"`、`path_prefix: "src/codist/ledger_close.py"`、`responsibility`: 「L4：`stage=close` 阶段推导、七类受管债务与未恢复 deferred 的聚合、结构化清债清单的确定性渲染；不加载归档正文、不写第二套状态」、`change_reason`: 「L4 实测约 228 行，`ledger_query` 392 行、`ledger_view` 384 行均放不下，`ledger.py` 属 cli 层不能承接投影计算」），并同步 `ledger_query` / `ledger_view` 职责描述。
   - 为满足 `E_MODULE_UNREACHABLE` / `E_WIRING_UNREACHABLE` 门禁，在 `architecture.wiring[]` 追加 `W-05`（`ledger_view#CloseDebtProjection -> ledger_close#CloseDebtLedger`），并在 `W-03`/`W-05` 的 `negative_case` 注明经由「同一条命令」覆盖转发到 `ledger_close` 的整条拒收链路，消除 `W_WIRING_NEGATIVE_REUSED`。
4. **迁移 `T02` 的 L4 交付至 `src/codist/ledger_close.py`**：
   - `T02.order_reason`、`T02.steps[1].do`、`T02.must_not`、`T02.deliverables[0]`（`D-01`：`src/codist/ledger_query.py` → `src/codist/ledger_close.py`，`owner: "ledger_close"`，产出 `ledger_close#CloseDebtLedger` 由下游 `T03` 消费）与 `T02.deliverables[1]`（`D-02`：`ledger_view` 转发目标改为 `ledger_close`）同步更新。
   - `T02.touches` 维持 schema 枚举值 `["contract"]`；`T02.declarations.created` 补入 `src/codist/ledger_close.py`、`T02.declarations.modified` 移除 `src/codist/ledger_query.py` 并更新 `ledger_view.py` 理由、`T02.declarations.authority_of` 补入 `ledger_close#CloseDebtLedger`（同步将 `src/codist/ledger_close.py` 纳入 `T03.declarations.modified` 与 `T03.deliverables[0].consumes` 供集成收口）。
   - `T01` 整块任务字典与 rev1 完全一致；`scope`、`forbidden`、`task_id`、任务数（3）及全图所有 `steps[].run.cmd` / `expect_exit` 一字未改。

## 3. `--stage list` 验收与计数

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0026.draft.md --json
py -X utf8 dispatch/M9/drawing_info.py dispatch/M9/DRAW-M9B/DRW-0026.draft.md
```

- **`--stage list` 退出码**：`2`
- **finding 代码计数**（与已注册 rev1 `drawings/DRW-0026.md` 逐项比对）：

| code | severity | rev1（当前工作树） | rev2 草稿 | 说明 |
|---|---:|---:|---:|---|
| `E_PLACEHOLDER_MISSING` | `block` | 0（已落 rev1） | **1** | 预期：`DRW-0026.rev2.placeholder.json` / `.review.json` 待督导注册前落盘 |
| `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | 1 | **1** | 预期：与 rev1 完全相同（T03 `D-01.not_consumed`） |
| `E_CREATED_COVERAGE` | `block` | **12** | **12** | **与 rev1 逐条完全一致**（见下方说明） |
| 其他所有规则（schema / ARCH pin / 模块 / wiring / 交付物 / 禁写集 / 任务图） | `block`/`warn` | 0 | **0** | 零新增错误、零新增警告 |

> **关于 12 条 `E_CREATED_COVERAGE` 的客观说明（供督导 amend 前核对）**：
> 本轮对已注册的 `drawings/DRW-0026.md`（rev1）与 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（rev2）分别执行 `--stage list`，两者产出**完全相同的 12 条 `E_CREATED_COVERAGE`**（路径与文案逐字一致）。
> 原因是：T01 已验收并在工作树落盘 `tests/test_ledger_query.py`（当前含 T01 的 3 个方法），因此 `drawing_checks.check_created_coverage` 见到文件已存在即执行 AST 方法存在性检查，而 T02/T03 尚未施工，其引用的 4 个测试方法（`test_close_projection_no_self_waiver`、`test_tier4_rejected_outside_close_stage`、`test_view_tiers_3_and_4_and_rebuilds_all_tiers`、`test_tampered_ledger_rejected_across_all_tiers`）尚未写入该文件。本轮严格遵守「不动 `tests/`、不改 `steps[].run.cmd`」，故原样如实上报。

`drawing_info.py` 实测输出：

```text
path dispatch/M9/DRAW-M9B/DRW-0026.draft.md
hash cc82851aaaf1aacc88c31caf0b99100a78169729e5c921cb71a78f17dba37e7b
revision 2 tasks ['T01', 'T02', 'T03']
prd {"id": "PRD-0001", "rev": 40, "hash": "54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd"}
arch {"arch_id": "ARCH-0001", "revision": 44, "hash": "8f859d3fc07a3002f3ecbfe8c626a26bc3f944b8aa061219e0dcf133ef1c9ce1"}
modules ['ledger_view', 'ledger', 'ledger_query', 'ledger_close']
crlf 0 bytes 62274
```

## 4. 三条 `run.cmd`（及全图 `steps[]`）与 rev1 逐字一致自证

已以 Python 脚本直接解析 `drawings/DRW-0026.md`（rev1）与 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（rev2）两份 `codist-drawing` 机器块，断言 `T01`（5 步）、`T02`（3 步）、`T03`（6 步）全部 `(n, run.id, run.cmd, run.expect_exit)`、`scope`、`forbidden`、`task_id`、任务数（3）及 `T01` 整块字典全部逐字相等（`assert` 零差异通过）。

其中三条核心 `AC-195`（及 `T02` 三步）`run.cmd` 逐字对照如下：

| 归属 | `run.id` / `expect_exit` | rev1 与 rev2 逐字相同的 `run.cmd` | 一致性 |
|---|---|---|---|
| `T01`（`AC-195/c1`） | `C-01` (`1`) / `C-02` (`0`) | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` | 逐字一致 |
| `T02`（`AC-195/c2`） | `C-01` (`1`) / `C-02` (`0`) | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | 逐字一致 |
| `T02`（`W-03` 负例） | `C-03` (`0`) | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_tier4_rejected_outside_close_stage` | 逐字一致 |
| `T03`（`AC-195/c3`） | `C-01` (`1`) / `C-02` (`0`) | `{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` | 逐字一致 |

## 5. 禁写边界核验

- 本轮仅修改 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md` 与新建 `dispatch/M9/DRAW-M9B/report-DRW-0026-rev2.md`。
- 未写 `drawings/`、未注册、未跑测试套件、未写 Git、未触碰 `prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`src/`、`tests/`。
