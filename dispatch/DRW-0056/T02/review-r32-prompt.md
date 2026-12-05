# 独立只读评审：DRW-0056/T02 R32（拆模块 + 单读会话 + 上游字节受信）

你是独立只读评审者。只读、不改文件、**不要运行测试套件**（会挂死）。用读码、AST、grep 与 `git diff` 判断。

## 输入

- 图纸：`drawings/DRW-0056.md` rev2（`drawing_hash=50811bae…`）；机器块是权威。
- 合同：`dispatch/DRW-0056/T02/prompt-repair-r32.md`。
- 施工报告：`dispatch/DRW-0056/T02/report-r32.md`。
- 上一轮失败清单：`dispatch/DRW-0056/T02/astra-r31.md`（4 P1 + 4 P2 + 1 P3）。
- 判据语义：`dispatch/M10/approval-s4.md`（S4 一条不许改）。
- 调查：`dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md` §4.2 五条不变量。

改动面：`git diff -- src/codist/doc_review.py src/codist/review_checks.py src/codist/review_store.py src/codist/review_model.py tests/test_doc_review_run.py`；新增 `src/codist/doc_snapshot.py`、`src/codist/doc_delta.py`。

## 逐条核（每条给 pass/fail + 证据 file:line）

1. **R31 P1-1 机器事实绕过快照**：`document_receipt_inputs` 内除 `SnapshotSession` 外还有没有 `Path.read_bytes/read_text/open`？`_latest_drawings` 是否强校账本 `json_hash` 与 `drawing_hash`？
2. **R31 P1-2 上游整件字节**：`doc-review-exec@1` 是否真有必填 `upstream_materials`（含 sha256/bytes_len/content_hash）？重放是否强制与 pin 集合、`report.input.materials` 一致？R31 的“同 `prd_hash` 等价转义换字节”反例现在是否必拒？
3. **R31 P1-3**：`_verify_prior_node` 是否在碰 `.raw` **之前**完成 `exec.artifact == receipt.artifact == p_art` 与摘要核对？`except (OSError, KeyError): return None, []` 这类降级是否已消失？`PermissionError` 是否阻断？
4. **R31 P1-4**：`prior_report` 与 `prior_chain[rev]` 冲突是否先归并再验？
5. **R31 P2-1**：`_plan_matches` 是否强制 `pair_shard` 存在且逐项相等？
6. **R31 P2-2**：`review_store` 是否只对原始字节算 sha、仅解析视图归一 `\r`、恢复 PRD 错误 `detail`？
7. **R31 P2-3**：`rev` 是否严格整数且 ≥1？`tinfo` 补建是否消除调用顺序依赖？
8. **R31 P3**：入口兜底码是否在 `review_schema.CODES` 内？
9. **潜伏 A/B**：`read_once` 三态是否真的被消费？`role="doc"` 的 prd/milestones 是否还会吞 `StoreError`/stale？
10. **单读不变量**：一次 `document_receipt_inputs` 调用里，同一路径是否可能被读两次？
11. **S4 语义**：`approval-s4.md` 的改判表逐条仍在？等价转义、代理对、数组重数、宽引文、`alpha"},`、任务 pin 2.0、无 `schema` 旧投影、预算无关继承是否仍被覆盖？
12. **测试是否被削弱**：只删了 `test_legacy_*` 与 `_build_legacy_93d35d70_bundle` 吗？有没有把 S4 正反例改宽？AC-235 四条门级用例是否仍在且断言真实？
13. **行数与排版**：`doc_snapshot` 400、`doc_delta` 392、`doc_review` 364、`review_checks` 1549、`review_store` 1219、`review_model` 607；有没有用分号/海象堆行兑付预算？
14. **依赖方向**：`doc_delta → doc_snapshot → review_store` 单向？有无 `doc_review → review_checks` 反向导入或环？

## 已知背景（不要当缺陷重复报）

- `arch check` 当前退出 2：`doc_snapshot`/`doc_delta` 尚未登记 ARCH（ARCH rev69），而 ARCH 升版被 `DRW-0058/T03` 的未提交改动（`dispatch.py`/`submit.py`/`cross_dispatch_prior.py` 棘轮增长）挡住。ARCH 登记按图纸约定在收口做，不计入本任务。
- 图纸 rev2 已注册（seq 1666），写集包含 `review_store.py`。

## 输出

`P0/P1/P2/P3` 分级；每条给 `file:line`、触发它的输入、为什么是缺陷、最小修法。没有问题的条目写 `pass` 并给一句证据。最后给一句总判：`pass` 或 `fail`。
