# DRW-0056/T02 R34 · 只搬运（行数进合同）报告

- 图纸：`DRW-0056` rev4（`drawing_hash=309720e6…`）。
- 本轮只做搬运：不修行为、不改判据/断言/错误码，未改图纸/账本/ARCH/`reviews/`，未 commit，未自发评审。
- 结论：**行数全部进合同，失败集合与基线逐字相同（同一 13 个方法，diff=0）。**

## 1. 行数前后（`splitlines()`）

| 文件 | 上限 | 搬运前 | 搬运后 | 结论 |
|---|---:|---:|---:|---|
| `src/codist/doc_materials.py`（新建） | 400 | 0（不存在） | **399** | ≤400；0 语句分号 |
| `src/codist/doc_snapshot.py` | 400 | 642 | **372** | ≤400 |
| `src/codist/doc_delta.py` | 400 | 378 | **336** | ≤400；0 语句分号 |
| `src/codist/doc_facts.py` | 400 | 389 | **389** | 未动 |
| `src/codist/doc_review.py` | 400 | 367 | **367** | 仅 import 改指向，行数不变 |
| `src/codist/review_checks.py` | 1817 | 1672 | **1750** | ≤1817 |
| `src/codist/review_store.py` | 1202 | 1148 | **1148** | 未动 |
| `src/codist/review_model.py` | 616 | 613 | **613** | 未动 |
| `src/codist/milestones.py` | 948 | 874 | **874** | 未动 |

补充核查（按 `test_document_module_budgets_and_diagnostics` 的口径手工复跑）：

- `doc_facts` / `doc_snapshot` / `doc_delta` / `doc_materials`：**0 个 `;` token**；
- 四个模块的每个函数：**无多语句同行**、**无嵌套条件表达式（ifexp depth ≤ 1）**。

## 2. 失败集合对比

命令：

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run 2>&1 | Select-String '^(FAIL|ERROR):'
```

结果：`Ran 38 tests ... FAILED (failures=13)`，失败清单与
`dispatch/DRW-0056/T02/baseline-r33b-failures.txt` 逐行相同：

```
Compare-Object (Get-Content baseline-r33b-failures.txt) (Get-Content evidence-r34-failures.txt)
diff-count=0
```

本轮实测清单存于 `dispatch/DRW-0056/T02/evidence-r34-failures.txt`。两个“结构/预算”红灯仍在，
但状态已推进：

- `test_document_module_budgets_and_diagnostics`：不再卡在 `doc_snapshot` 642 / `doc_delta` 分号，
  现在只剩 `review_checks.py` 行数 1750 > 测试口径 1460（合同上限是 1817，测试口径未动，按本轮规则允许继续红）。
- `test_document_fact_boundaries`：仍卡在搬运前就存在的
  `review_checks.document_receipt_inputs → operation.registered_revisions`（AST 口径未收窄），
  没有新增违规；`coverage_documents` 的目录枚举已留在会话里，未把 `glob/is_dir` 带进 `review_checks`。

`git diff --check`：**exit 0**（只有 `review_store.py`、`tests/test_doc_review_run.py` 两条
“CRLF will be replaced by LF”的既有 warning，这两个文件本轮未改）。

## 3. 每个搬动的函数去了哪里

| 原位置 | 函数 / 值 | 新位置 |
|---|---|---|
| `doc_delta` | `_json_ws` / `_json_obj_pairs` / `_json_arr_elems` / `_has_dup_json_keys` / `_slice_spans` / `_text_info`（压缩式 112 行，展开后写入） | `doc_materials`（`_text_info` 公开别名 `text_info`） |
| `doc_delta` | `_FENCE_OPEN` | `doc_materials` |
| `doc_snapshot` | `VerifiedSnapshot` | `doc_materials`（`doc_snapshot` 仍 re-export，兼容 `review_checks` 的旧 import） |
| `doc_snapshot` | `material_source_kind` | `doc_materials` |
| `doc_snapshot.SnapshotSession` | `_load_drawing` + 内层 `_candidate` | `doc_materials.load_drawing(session, …)`（会话鸭子类型；不 import `doc_snapshot`）；`SnapshotSession._load` 转调 |
| `doc_snapshot.SnapshotSession` | `upstream_material_excerpts` | `doc_materials.upstream_material_excerpts(session, …)` |
| `doc_snapshot.SnapshotSession` | `resolve_cross_drawing_pins` | `doc_materials.resolve_cross_drawing_pins(session, …)` |
| `doc_snapshot.SnapshotSession` | `latest_drawings` | `review_checks.latest_drawings(operation)`（5 个调用点改函数式） |
| `doc_snapshot.SnapshotSession` | `coverage_documents` | `review_checks.coverage_documents(operation)`；目录枚举抽成 `SnapshotSession.coverage_paths()` 留在会话（理由见 §4） |
| `doc_snapshot` | `shard_text` / `assign_pending_buckets` / `shard_line_maps` | `doc_delta` |
| `doc_snapshot` | `verify_milestone_confirmed` | **留在 `doc_snapshot`**（理由见 §4） |
| `doc_review` | 从 `doc_snapshot` 取 `shard_*` | 改从 `doc_delta` 取（import 适配，行数 367→367） |
| `review_checks` | `_text_info` 别名 | `doc_materials.text_info` |
| `review_checks` | `assign_pending_buckets` / `shard_line_maps` 别名 | `doc_delta.*` |

## 4. 两处必要偏差（都是“不产生环 / 不加新违规”的最小适配）

1. **`verify_milestone_confirmed` 没有搬去 `review_checks`。**
   `doc_snapshot.SnapshotSession._load_milestones` 在 `require_digest` 时直接调用它；
   若按 §2.3 搬进 `review_checks`，`doc_snapshot` 就必须 import `review_checks`，
   与 `review_checks → doc_snapshot` 构成环。它属于 §2.3 自己列出的“注册核验”，故留在
   `doc_snapshot`；`review_checks` 继续按 `doc_snapshot.verify_milestone_confirmed(operation, …)` 调用。
   这也是 `doc_snapshot` 落在 372 而非 ~339 的主要原因（其余为 `coverage_paths` 与保留的会话骨架）。
2. **`coverage_paths` 留在会话。**
   原 `coverage_documents` 里的 `root.glob("*/coverage.json")` / `root.is_dir()` 是直接读盘点；
   整体搬进 `review_checks` 会让 `test_document_fact_boundaries` §2 新增两条
   “绕过会话直接读盘”违规。因此把目录枚举抽成 `SnapshotSession.coverage_paths()`（4 行），
   `review_checks.coverage_documents(operation)` 只消费路径清单并走 `operation.read_once`。

## 5. 依赖方向自查

实测（AST 解析 `from .x import …` 与 `from . import x` 两种写法，范围含新增的 `doc_materials`）：

```
review_checks -> {doc_delta, doc_facts, doc_materials, doc_review, doc_snapshot, review_model, review_store}
doc_snapshot  -> {doc_delta, doc_facts, doc_materials, review_model, review_store}
doc_materials -> {doc_delta, doc_facts, review_store}
doc_delta     -> {doc_facts}
doc_facts     -> {}
doc_review    -> {doc_delta}
```

- `doc_snapshot → doc_materials`：成立；`doc_materials` 不 import `doc_snapshot`。✔
- `doc_delta` 不 import `doc_snapshot` / `doc_materials` / 其它快照模块（也不再持有 `json`/`Path`）。✔
- `review_checks → {doc_facts, doc_delta, doc_snapshot, doc_materials, doc_review}`：成立。✔
- 对 `review_checks, doc_review, doc_delta, doc_snapshot, doc_facts, doc_materials, milestones,
  review_model, review_store, review_record_gate` 做强连通分量检查：**cycles = []**。✔

（测试的 `_module_imports` 只识别 `from .x import …`，因此它的图会比上表少若干条
`from . import x` 边；两种口径下都没有环，且上述四条方向约束均成立。）

## 6. 验收命令与结果

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run 2>&1 | Select-String '^(FAIL|ERROR):'
# Ran 38 tests ... FAILED (failures=13)；与 baseline-r33b-failures.txt diff-count=0

git diff --check
# exit 0
```

本轮未改：图纸、账本、ARCH、`reviews/`、`doc_facts.py`、`review_store.py`、`review_model.py`、
`milestones.py`；未碰 0058/0059 的在途改动；未 commit。
