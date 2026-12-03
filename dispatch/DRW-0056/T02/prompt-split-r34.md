# DRW-0056/T02 R34：只做搬运（按 blocked-r33b §2 的精确切法）

这一轮**不修行为**，只把行数搬进合同。行为红灯留到下一轮。

## 先读

1. `dispatch/DRW-0056/T02/blocked-r33b.md` §2（**逐函数实测的切法，照做，别重新设计**）与 §1 行数表。
2. `drawings/DRW-0056.md` rev4 机器块（`drawing_hash=309720e6…`；`doc_materials.py` 已在写集）。
3. `dispatch/DRW-0056/T02/baseline-r33b-failures.txt`（当前 13 项失败，本轮基线）。

## 目标（唯一验收）

把下面这张表搬进合同，**且测试失败集合与基线逐字相同**（同一 13 个方法，不多不少）：

| 文件 | 上限 | 现在 | 目标 |
|---|---:|---:|---:|
| `src/codist/doc_materials.py`（新建） | 400 | 0 | ≤400，0 语句分号 |
| `src/codist/doc_snapshot.py` | 400 | 642 | ≤400 |
| `src/codist/doc_delta.py` | 400 | 378 | ≤400，**0 语句分号** |
| `src/codist/doc_facts.py` | 400 | 389 | 不动 |
| `src/codist/doc_review.py` | 400 | 367 | 不动 |
| `src/codist/review_checks.py` | 1817 | 1672 | ≤1817 |
| `src/codist/review_store.py` | 1202 | 1148 | 不动 |
| `src/codist/review_model.py` | 616 | 613 | 不动 |
| `src/codist/milestones.py` | 948 | 874 | 不动 |

## 切法（blocked-r33b §2，按顺序）

1. `doc_delta` 移出索引器（`_json_ws`/`_json_obj_pairs`/`_json_arr_elems`/`_has_dup_json_keys`/`_slice_spans`/`_text_info`，压缩式 112 行、展开约 274 行）到 `doc_materials`；把 `shard_text`/`assign_pending_buckets`/`shard_line_maps`（73 行）从 `doc_snapshot` 移入 `doc_delta`。目标 `doc_delta ≈ 339`、0 分号。
2. `doc_materials` 收：索引器（展开）、`material_source_kind`、`VerifiedSnapshot`、`_load_drawing`+`_candidate`（参数用会话鸭子类型，**不许 import `doc_snapshot`**）、`upstream_material_excerpts`、`resolve_cross_drawing_pins`。目标 ≤400（`_load_drawing` 的重复错误分支并成一个 helper）。
3. `doc_snapshot` 只留：会话、三态读、注册核验、`SealedBytes`/`seal_prior_bytes`；把会话方法 `latest_drawings`/`coverage_documents`/`verify_milestone_confirmed` 移入 `review_checks`（接收会话）。目标 `doc_snapshot ≈ 339`、`review_checks ≈ 1779 ≤ 1817`。
4. 依赖方向：`doc_snapshot → doc_materials`；`doc_delta` 不 import 任一快照模块；`review_checks → {doc_facts, doc_delta, doc_snapshot, doc_materials, doc_review}`。禁止环。

## 硬规矩

- **纯搬运**：不改判据、不改断言、不改错误码、不改测试期望。唯一允许的代码改动是 import、函数位置、必要的前向引用与签名适配。
- 不许压行：`doc_materials` / `doc_delta` 零语句分号；`doc_snapshot` 保持现有风格即可。
- 测试失败集合必须仍是基线那 13 个（含 `test_document_fact_boundaries` 与 `test_document_module_budgets_and_diagnostics`——它们本来就是红灯，行数达标后才可能转绿，本轮允许它们继续红，但**不许新增失败**）。
- 不改图纸/账本/ARCH/`reviews/`；不 commit；不自发评审；不碰 0058/0059 的在途改动。

## 验收与产物

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run 2>&1 | Select-String '^(FAIL|ERROR):'
git diff --check
```

- 失败清单与 `baseline-r33b-failures.txt` 做 diff（相同则通过）。
- 写 `report-split-r34.md`：行数前后表、失败集合对比、每个搬动的函数去了哪里、依赖方向自查。
- 被卡写 `blocked-split-r34.md`，点名「文件 / 上限 / 还差多少行」。
