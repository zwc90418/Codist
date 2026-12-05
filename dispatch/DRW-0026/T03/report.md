STATUS: done

# DRW-0026 T03 施工交付报告：四层投影删缓存重算逐字节一致（集成收口）

## 1. 结论摘要

- **权威符号与四层统一重建落地**：在 `src/codist/ledger_view.py`（**396/400 行**）落地 T03 交付权威符号 `FourTierRebuild`（`build` / `rebuild_all`），将 `build_tier`（及 `codist.ledger view --tier 1..4` 生产路径）统一经 `FourTierRebuild.build` 调度四层只读投影；`rebuild_all` 先对入参 `tiers` 取不可变元组快照再校验并遍历，并在 `src/codist/ledger_close.py`（**397/400 行**）私有 `ContextVar` 请求级作用域 `_p2_snapshot_scope()` 内（按 `root.resolve()` 隔离、`try/finally` 复位）使 L2/L4 共享单次 `P2-DEBT.json` 快照，不向公共 L4 入口暴露任何缓存参数。
- **T03 点名测试与全套回归**：在 `tests/test_ledger_query.py` 补齐 `LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers`（`C-01` 先红后 `C-02` 绿）与 `LedgerQuery.test_tampered_ledger_rejected_across_all_tiers`（`C-03` / `W-04` 负例）。`tests.test_ledger_query`（7/7）、`tests.test_ledger_view`（27/27）、`tests.test_code_capability_trace`（18/18）及 13 门禁（`dispatch/M9/gates.py --milestone M8 --no-suite`）全部 `exit=0`。
- **独立只读自评审**：经 `scripts/review.py`（`gpt-6.2-astra`）三轮评审，由 Round 1（`P0=0, P1=1, P2=4, P3=1`）→ Round 2（`P0=0, P1=0, P2=2, P3=0`）收敛至 Round 3 终审 **`P0=0, P1=0, P2=0, P3=0`**；终审落盘后零代码改动，随后完成终验并编写本报告。

---

## 2. 逐条 `steps[]` 执行结果

| `run.id` | Step | 阶段 | 命令 | 期望退出码 | 实测退出码 | 证据路径 | 备注 |
|---|---|---|---|---:|---:|---|---|
| `C-01` | 1 | `red` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` | `1` | `1` | `dispatch/DRW-0026/T03/run/01-red.out` | 驱动真实 `ledger view --tier 1..4` 后因 `ledger_view#FourTierRebuild` 尚未接线报 `AssertionError`（非 `ImportError`） |
| `C-02` | 2 | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` | `0` | `0` | `dispatch/DRW-0026/T03/run/02-c02.out` | `Ran 1 test in 5.778s — OK`；证 `stage=close` 多段归档 + 七类欠账四层删 `HEAD.json`（含二次 rotate 后 0 字节 `current.jsonl`、UTC vs `+08:00` 同刻、冻结 `NOW` 子进程四层对比）与活跃多段夹具均逐字节一致且零写盘 |
| `C-03` | 3 | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_tampered_ledger_rejected_across_all_tiers` | `0` | `0` | `dispatch/DRW-0026/T03/run/03-c03.out` | `Ran 1 test in 3.557s — OK`；证 7 种篡改形态（含无 `HEAD.json` 归档篡改 + 5 入口子进程、归档中段删行、归档尾行截断、缺归档段、当前段篡改、当前段残缺 JSON、有 `HEAD.json` 当前段截尾）在 L1–L4、`query` 与 `FourTierRebuild.rebuild_all` 全部 fail-closed 报 `E_SEGMENT_TAMPERED`（exit=2）、stdout 为空、零写盘且验链前不读任何债务表或归档正文 |
| `C-04` | 4 | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` | `0` | `0` | `dispatch/DRW-0026/T03/run/04-c04.out` | `Ran 1 test in 1.573s — OK`（`AC-195/c1` 回归） |
| `C-05` | 5 | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | `0` | `0` | `dispatch/DRW-0026/T03/run/05-c05.out` | `Ran 1 test in 5.031s — OK`（`AC-195/c2` 回归） |
| `C-06` | 6 | `green` | `py -X utf8 -m unittest tests.test_ledger_view` | `0` | `0` | `dispatch/DRW-0026/T03/run/06-c06.out` | `Ran 27 tests — OK`（`AC-190` 既有 L1/L2 隔离与非 close 拒 `--tier 4` 零回归；越界探针已在前序升级为 `5`） |

---

## 3. 四个生产文件行数实测（红线 ≤ 400）与能力库存

| 文件 | ARCH 层级 | 物理行数（`splitlines()`） | 红线 | 本轮改动 |
|---|---|---:|---:|---|
| `src/codist/ledger.py` | `cli` | **143** | ≤ 400 | 未改动 |
| `src/codist/ledger_view.py` | `service` | **396** | ≤ 400 | 新增 `FourTierRebuild`（`build` / `rebuild_all`）与 `_project_tier`；`build_tier` 经 `FourTierRebuild.build` 调度；`rebuild_all` 固定不可变 `tiers` 快照并在 `_p2_snapshot_scope()` 内执行 |
| `src/codist/ledger_query.py` | `service` | **392** | ≤ 400 | 未改动 |
| `src/codist/ledger_close.py` | `service` | **397** | ≤ 400 | 新增模块私有请求级 `ContextVar` 作用域 `_p2_snapshot_scope()` 与 `_read_p2_cached()`（按 `root.resolve()` 隔离、不改变公共 L4 签名） |

### 能力库存实测

- `enumerate_inventory(Path("."))` = **486**，`docs/capability-baseline.json` `ratchet.total` = **486**，`items` = **486**（`match=True`）。
- `tests.test_code_capability_trace`：`Ran 18 tests — OK`（`exit=0`）。
- 本轮未新增 CLI 开关，`docs/capability-baseline.json` 零改动。

---

## 4. 验收测试与 13 门禁结果

以下三条验收命令已全部通过 `Tee-Object -Append` 追加落盘至 `dispatch/DRW-0026/T03/run/gates.log`（仅工具追加，未手工编辑）：

1. `py -X utf8 -m unittest tests.test_ledger_query`：**`Ran 7 tests in 35.280s — OK`**（`exit=0`）
2. `py -X utf8 -m unittest tests.test_ledger_view`：**`Ran 27 tests in 13.140s — OK`**（`exit=0`）
3. `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`：**`ALL GREEN`**（13/13 门禁全部 `exit=0`）：
   - `02-prd exit=0`、`03-sources exit=0`、`04-claims exit=0`、`05-arch exit=0`、`06-milestones exit=0`、`07-impact exit=0`、`07b-impact-cone exit=0`、`08-doctor exit=0`、`09-closure exit=0`、`10-plan exit=0`、`11-portability exit=0`、`11b-ledger exit=0`、`12-review-debt exit=0`。

---

## 5. 自评审记录与计数（模型：`gpt-6.2-astra`，只读）

全部评审均由 `scripts/review.py` 实际执行并落盘，计数与各评审文件末尾逐字一致：

| 轮次 | 提示词 | 落盘文件 | 计数（逐字摘录） | 处置结果 |
|---|---|---|---|---|
| Round 1 | `dispatch/DRW-0026/T03/review-task.md` | `dispatch/DRW-0026/T03/review-r1.md` | `P0=0, P1=1, P2=4, P3=1` | 修复 L2/L4 共享 P2 快照、不可变 `tiers` 快照、子进程四层对比、归档段尾行截断反例与 `rebuild_all` 禁读守卫；确认 2 项属既有合同/写集外督导遗留 |
| Round 2 | `dispatch/DRW-0026/T03/review-task-r2.md` | `dispatch/DRW-0026/T03/review-r2.md` | `P0=0, P1=0, P2=2, P3=0` | `P0/P1` 清零；修复子进程冻结时钟注入（`_run_cli_at`）并将共享 P2 快照改为私有 `ContextVar` 请求作用域（不暴露公共参数） |
| Round 3（终审） | `dispatch/DRW-0026/T03/review-task-r3.md` | `dispatch/DRW-0026/T03/review-r3.md` | **`P0=0, P1=0, P2=0, P3=0`** | **全零通过**；此后零代码改动 |

---

## 6. `git status --porcelain` 与写集核验

本轮严格仅修改派工写集内文件（未执行任何 Git 写操作，未触碰禁写集）：

```text
 M src/codist/ledger_close.py
 M src/codist/ledger_view.py
 M tests/test_ledger_query.py
?? dispatch/DRW-0026/T03/
```

- 写集内未改动：`src/codist/ledger_query.py`、`docs/capability-baseline.json`。
- 共享工作区既有未触碰文件：`M scripts/dispatch_session.py` 及既有历史 `dispatch/` 目录（全部原样保留，未触碰）。
- 禁写区确认：未改动 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、`docs/**`。

---

## 7. 遗留项（督导侧边界与写集外收尾，供督导裁定）

1. **无 `HEAD.json` 且无外部可信尾锚时的完整末行截断边界（`src/codist/ledger_query.py:73`、`ledger_store.py` 既有契约）**：
   - 保留 `HEAD.json` 时截断 `current.jsonl` 末条完整行会触发 `E_SEGMENT_TAMPERED`（Case 6）；删除 `HEAD.json` 时截断归档段末行（有后继段 `current.jsonl`）同样触发 `E_SEGMENT_TAMPERED`（Case 2b）。
   - 若**同时**删除 `HEAD.json` 且干净删除 `current.jsonl` 最后一条完整事件，剩余 `1..N-1` 是数学上完全合法的哈希链前缀，在无外部可信尾锚下与正常止于 `seq=N-1` 的账本不可区分（`codist.ledger verify --full` 亦按设计返回 0）。鉴于 DRW-0026 明确要求复用既有 `ledger_store`（499/499 棘轮不改）且严禁落盘第二套真值，此为既有架构契约边界，单列上报供督导知悉。
2. **写集外 1 行帮助文本断言对齐（`tests/test_ledger_view.py:279`）**：
   - `tests/test_ledger_view.py` 已满足判据 4 的全部核心要求（越界探针已升为 `5`、L1/L2 不读 L3/L4 隔离断言与非 close 拒 `--tier 4` 断言全部完整保留且 27/27 全绿），但第 279 行仍断言 `b"{1,2,3}"` 而非图纸 D-03 所述 `b"{1,2,3,4}"`（因 `ledger.py:97` help 文案同时含 `metavar="{1,2,3,4}"` 与 `常规投影 {1,2,3}`）。因 `tests/test_ledger_view.py` 不在本轮派工写集内，本轮遵守写集未修改该文件，并在 `tests/test_ledger_query.py:1842` 补充了 `b"{1,2,3,4}" in help_proc.stdout` 断言；建议督导在收口/注册 `DRW-0026` rev2 时顺手将 `tests/test_ledger_view.py:279` 升级为 `b"{1,2,3,4}"`。
3. **督导后置动作**：`DRW-0026` T03 两个测试方法（`test_view_tiers_3_and_4_and_rebuilds_all_tiers` 与 `test_tampered_ledger_rejected_across_all_tiers`）现已落盘，可按 `OPS-LOG §54.3` 顺序注册 `DRW-0026` rev2 并验收本任务。
