# C10-B1 只读评审（r1）

仓库根 `F:\codist`。评审 `drawing_relations`（2 处）+ `sources_model`（2 处）+
`drawing_arch_pin`（2 处）读盘迁移。**只读**：不改文件、不跑全量、不写 Git。

## 改动范围

- 新增 `src/codist/sources_inputs.py`（预期 spec-sources/io）。
- `drawing_relations.py`：`_is_repo_drawing` 与 `_check_dry_run` 改经
  `drawing_inputs.read_repo_drawing` / `dry_run_input`；`check_relations` 在最后统一判仓库图。
- `sources_model.py`：`project_dirs`/`document_paths`/`read_document_text`/`read_coverage_json`
  改经 `sources_inputs`；`anchors_from_text` 纯函数化，保留 `document_anchors` 兼容入口。
- `drawing_arch_pin.py`：`_read_arch_body` 改经 `arch_snapshot.read_working_block`；
  被签字节改经 `drawing_readers.read_review_bytes`（透传 `OSError`）。
- `drawing_inputs.py` / `drawing_readers.py` / `arch_snapshot.py` 增加对应 reader。
- 测试新增 6 项（114 项 OK），`arch check` 预期 6 条错误（3 unmapped + 3 import input）。

收据在 `dispatch/C10-B1/run/`。

## 要挑的问题（逐条给结论 + 证据）

1. **`drawing_relations` 行为**：`_is_repo_drawing` 的“先文本/parse/hash、跳过非仓库图”是否
   与改前逐字一致？`check_relations` 把 `_is_repo_drawing` 提前到末尾统一判，是否改变了
   前置检查的 finding 顺序或短路行为？干跑首次缺文件 `E_DRY_RUN_MISSING` 与已注册重验
   （跳过新鲜度、仍判未处置缺口）是否保持？
2. **`sources_model` 行为**：`project_dirs` 的 `iterdir` 过滤/排序、`document_paths` 的
   `*.md` 排序、`read_coverage_json` 的“不存在 → `{}`、`null` → 空、坏 JSON → SourcesError”、
   `anchors_from_text` 的围栏/标题/行号/序号是否与改前一致？`document_anchors` 兼容入口是否
   仍走同一实现？
3. **`drawing_arch_pin` 字节**：`read_review_bytes` 是否只读、透传 `OSError`、不重编码；
   `read_working_block` 是否与旧 `_read_arch_body` 等价（含 findings 非空 → None）；
   `snapshot=lambda` 的惰性是否保留？
4. **异常口径**：新 reader 吞/抛的异常集合是否与旧实现一致（尤其 `read_repo_drawing` 新增
   `TypeError`、`dry_run_input` 的 UnicodeError）？有没有把“坏文件”从报错变成静默跳过？
5. **新模块**：`sources_inputs` 的 component/layer 与 import 方向是否正确（io 不得反向依赖
   service）；`anchors_from_text` 是否纯函数、无 I/O。
6. **测试强度**：新增 6 项回归是否真的覆盖“不可解码 dry-run、coverage 缺失 vs `null`、坏 JSON、
   CRLF 字节、换 root/换文件”；有没有断言被弱化？`06-real-pre-fixed.out` 与
   `05-real-post.out` 是否逐字相等？
7. **ARCH**：是否恰好 6 条预期错误（3 `E_ARCH_MODULE_UNMAPPED` + 3
   `E_ARCH_LAYER_IMPORT_INPUT`）与既有 5+1 warn；有没有其它新增。
8. **行数/范围**：`drawing_relations.py` ≤403、`sources_model.py` ≤472、
   `drawing_arch_pin.py` ≤723、`drawing_inputs.py` ≤400；`git status` 是否只有 A1/B1 相关文件。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
