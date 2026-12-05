STATUS: done

# DRW-0056/T02 · R50 修复轮回执

本班完成 `dispatch/DRW-0056/T02/astra-r49.md` 的全部 4 条 P1 修复，R47 #2–#9 既有 8 组反例与 F1–F10 已过项保持全通过，`F4` 与 `F8` 闭环，7 个预算文件净减或持平且均未触碰红线；**未执行 Git 提交**。

## 1. 四条 P1 修复对照

| R49 编号 | F 编号 | 旧行为 | 修法（函数:行） | 新用例名 | 目标 finding 路径 | 红证据 |
|---|---|---|---|---|---|---|
| P1-1 | F4 | 当前执行重放 `verify_document_receipt` 构造 `HostBinding` 未传 `prev_revs`（默认 `()`），`_check_prior_source` 因 `prev_revs and srev not in prev_revs` 短路跳过成员资格校验；rev3（已注册前版仅 `{1}`）声明来源 rev2 会签发 1 次、读 `.raw` 1 次并在 `/input/doc_receipt/snapshot` 才失败 | `review_checks.verify_document_receipt:1434-1444` 从 `store.registered_revisions(ekind, eaid)` 取已核版本集合传入 `HostBinding(..., prev_revs=prev_revs)`（`StoreError` 走 fail-closed）；`doc_receipt_binding._check_prior_source:233` 去掉 `prev_revs and` 短路，改为无条件检查 `srev not in prev_revs` | `test_r50_p11_f4_current_prior_source_membership_rejected_before_seal` | `/input/doc_receipt/prior_source/artifact_rev`（0 签发、0 `.raw` 读） | `run/r50/10-red-p11.out` |
| P1-2 | F8 | `_history_materials` 在历史里程碑缺显式 `prior_artifact_raw`（或历史 ARCH 缺前驱块）时把 `derive_lines=False` 传给 `_binding_materials`，`check_upstream_lines` 在 `expected_excerpts is None` 时只验范围和递增不比对精确行集；把 PRD 行号从权威行集篡改为 `[1..11]` 并删 `.raw` 会签发 1 次、读 `.raw` 1 次并返回 `missing_snapshot` 且 findings 为空 | 删除 `review_checks._binding_materials:1316-1338` 的 `derive_lines` 参数与捷径；`review_checks._history_materials:1367-1382` 历史里程碑在无显式 `raw` 时按 `operation.plan()` 匹配 `plan_digest` 或已验 PRD 快照 + `requirement_count` 推导受信 `hist_scope`，无法确证即报 `/input/prior/upstream_lines`（历史 ARCH 缺前驱块在 `review_checks._history_materials:1401-1402` 报 `/input/prior`）；`doc_receipt_binding.check_upstream_lines:241-259` 删掉 `snapshots`/`max_line` 弱兜底，`expected_paths` 非空且缺 `expected_excerpts` 直接拒 `missing_base`（历史落 `/input/prior/upstream_lines`），精确比对 `rows == sorted(auth)` | `test_r50_p12_f8_historical_milestones_upstream_lines_exact_before_seal` | `/input/doc_receipt/upstream_lines/<prd_path>`（错行，0/0）与 `/input/prior/upstream_lines`（无法确证 scope，0/0） | `run/r50/11-red-p12.out` |
| P1-3 | 闭集外红线 | 篡改主报告 `brief`（`covered=0/4`）、收据 `independence.note`（“作者与评审相同”）、`summary.inherited_count`（`1` vs 实际 `0`）且保持宿主 exec 摘要不变，完整重放仍返回 `ok=True`、`findings=[]`，且 `gates(...)["registration"]` 仍返回 `pass` | 新增 `review_checks._expected_doc_brief:974-975` 与 `review_checks._check_derived_receipt:977-997`，在 `review_checks._replay_document_receipt:1561` 读后按已验通道证明与权威 scope 实际重建证据行复算并精确核对 `summary.inherited_count`、`independence.{declared,note,reviewer}` 与 `brief`；新增 `review_checks._check_doc_receipt_gate:999-1048` 并在 `review_checks.gates:1075` 注册门调用消费复核结果 | `test_r50_p13_derived_fields_tamper_rejected_in_verify_and_gates` | `/brief`、`/input/doc_receipt/independence/note`、`/input/doc_receipt/summary/inherited_count`（`E_REVIEW_RECORD_STALE`，重放 `ok=False` 且注册门 `verdict=fail`） | `run/r50/12-red-p13.out` |
| P1-4 | Q3 压行 | R49 在 `doc_receipt_binding.py:145/150`（及 `151/159`）把 `digests`/`use_exact`/计数器和 `path`/`digest`/`size` 合并进单行元组赋值，省去 3 个物理行 | `doc_receipt_binding.check_evidence_shards:137-168` 全部展开为独立单变量赋值（AST 零 `Tuple`/`List` 合并赋值目标）；通过删除单处调用的 `evidence_shard_key` 包装（-4 行，与 `facts`/`answers` 统一用 `ev_root` 拼路径）及 `check_upstream_lines` 被精确核验取代的 `snapshots`/`max_line` 弱兜底（-3 行）抵消，总行数降至 394（≤396 目标） | `test_r50_p14_check_evidence_shards_unpacked_assignments` | AST 检查 `check_evidence_shards` 合并元组赋值行集合为空 `[]` | `run/r50/13-red-p14.out` |

## 2. 注册判定现在消费复核结果的证据位置

- **入口签名与调用**：`src/codist/review_checks.py:1050`（`gates(...)` 新增可选参数 `doc_receipt_check`、`file_reader`、`trusted_exec_sha256`、`author_channel`、`policy`），在注册门 `src/codist/review_checks.py:1075` 调用 `_check_doc_receipt_gate(...)` 将复核失败项直接写入 `registration["findings"]`，并由 `src/codist/review_checks.py:1111` 决定 `registration["verdict"] = "fail"`。
- **消费与自动重放逻辑**：`src/codist/review_checks.py:999-1048`（`_check_doc_receipt_gate`）：
  1. 显式传入 `doc_receipt_check` 时，消费其 `ok`/`findings`，并核验 `doc_receipt_check["receipt"]` 字节哈希与长度绑定到当前报告 `input.doc_receipt`，同时以 `_check_derived_receipt`（`:1048`）复核 `brief`/`independence`/`summary.inherited_count` 防报告后改；
  2. 传入 `file_reader` / `trusted_exec_sha256` / `author_channel` / `policy`（经 `doc_review.requires_doc_receipt`）或盘上 `root / ref["path"]` 可读时，在注册门内直接调用 `verify_document_receipt(...)`（`:1036`）并消费失败 finding；
  3. 即便盘上无证据目录且未传额外参数（兼容 T02 既有 `milestones confirm` 夹具），在 `FileNotFoundError` 分支（`:1020-1024`）仍对 `doc_receipt` 报告复核 `brief` 覆盖数、分片数、结论与独立性前缀，拦住 `brief` 篡改。

## 3. 七文件行数与增删对照

| 文件 | 旧行数 | 现行数 | 上限 | 净变 | 加/删行数（`git diff --numstat`） | 删的是什么 |
|---|---:|---:|---:|---:|---|---|
| `doc_receipt_binding.py` | 399 | **394** | ≤399（目标 ≤396） | **-5** | `+26 / -31` | ① 删除仅单处调用的 `evidence_shard_key` 包装（4 行，改用与 `facts`/`answers` 一致的 `ev_root` 路径模板）；② 删除 `check_upstream_lines` 中被精确摘录核验取代的 `snapshots`/`max_line` 弱兜底分支（3 行）；③ 合并 `covered_count`/`missing_count` 重复判据循环（1 行）；并展开 `check_evidence_shards` 四处合并赋值为独立赋值 |
| `doc_delta.py` | 399 | **399** | ≤399 | 0 | 未改动 | — |
| `doc_materials.py` | 398 | **398** | ≤398 | 0 | 未改动 | — |
| `doc_snapshot.py` | 393 | **393** | ≤393 | 0 | 未改动 | — |
| `review_checks.py` | 1810 | **1807** | ≤1810 | **-3** | `+166 / -169` | ① 删未使用导入 `dataclass`/`closure_model`/`prd_hash`/`hop_objects_status`/`stale` 与死函数 `_candidate_reqs`、未使用别名 `assign_pending_buckets`/`_is_int`；② 删被 P1-2 取代的 `derive_lines` 分支及 `_replay_document_receipt` 中冗余的读后重算 `upstream_material_excerpts` 分支；③ 去重 `prd_delta_impact` 与 `doc_facts.prd_delta_impact:142` 重复的 arch pin 报错、合并三处重复 `drawing_cross_refs` 到 `_historical_cross_pins_for`；④ 内联无文档串单调用薄包装 `_rubric_result`/`_artifact_path`/`_milestone_inputs`/`_report_entries`/`_table_entries`/`_open`/`_ids`/`_debt_rows` 并精简 `latest_drawings` 事件过滤循环。新增代码 AST 复查：**0 行一行多语句、0 个分号、0 删文档串或注释**（文档串 53→55，注释 17→17） |
| `doc_review.py` | 400 | **400** | =400 | 0 | 未改动 | — |
| `doc_facts.py` | 396 | **396** | ≤396 | 0 | 未改动 | — |

## 4. 验收门禁证据（`run/r50/`）

| 编号 | 阶段 | 命令 | 退出码 | 证据文件 | SHA-256 | 关键尾部输出 |
|---|---|---|---|---|---|---|
| Red P1-1 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r50_p11_f4_current_prior_source_membership_rejected_before_seal` | 1 | `run/r50/10-red-p11.out` | `afc076867162ba3d9c956ba1dd8362eb7dbe0490a52c59a644a5ebb85745031e` | `AssertionError: (1, ['...raw']) != (0, [])`（旧实现签发 1 次、读 `.raw` 1 次） |
| Red P1-2 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r50_p12_f8_historical_milestones_upstream_lines_exact_before_seal` | 1 | `run/r50/11-red-p12.out` | `dd88d35b137b6452dd5fe789e7d72efcffa85ed186ccf6f156ca82b9a8c917b4` | `FAILED (failures=3)`: `[1..11]`、错短行及不可确证 scope 均返回 `prior_check["ok"] == True` |
| Red P1-3 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r50_p13_derived_fields_tamper_rejected_in_verify_and_gates` | 1 | `run/r50/12-red-p13.out` | `17287146988ee5fa3eaa92e2c2fa83b298cafc7c848afa48f6333a38a843f8a4` | `FAILED (failures=3, errors=1)`: 3 类派生篡改重放全返回 `ok=True` |
| Red P1-4 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r50_p14_check_evidence_shards_unpacked_assignments` | 1 | `run/r50/13-red-p14.out` | `61c02600ba54992d635cba293a0d0ba1745c7fb1e78eaf94d9b5df2d242d563c` | `AssertionError: Lists differ: [145, 150, 151, 159] != []` |
| C-1 | green | `python -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r50/01-doc.out` | `27d53a9e7090d93705fee476c97a6be0aa9601a635c273b57f776b2bf9e1e609` | `Ran 66 tests in 22.681s` / `OK`（62 既有 + 4 新增） |
| C-2 | green | `python -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r50/02-m6.out` | `2f42c548eff57f3b9c7ec4743a63bcf160d4b670bff60848168f47752e5c1554` | `Ran 66 tests in 2.430s` / `OK` |
| C-3 | green | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r50/03-regression.out` | `6a4671ac485d11fd0f1465bbe66bf772a2deb89189b7c21704c891373b6defce` | `Ran 93 tests in 1.868s` / `OK` |
| C-4 | green | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r50/04-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` | `arch.line_limit: 400` + 仅 2 条预期告警（`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED`） |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r50/05-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 空输出（无空白/冲突标记错误） |
| C-6 | green | 七文件行数检查 | 0 | `run/r50/06-budgets.out` | `2b4d15e18f24f79c1b60aff295a6b64f3c375b4c03b5bb09f17d992e25c07b46` | 7/7 `OK`（394 / 399 / 398 / 393 / 1807 / 400 / 396） |

## 5. F1–F10 打勾表（含 F4 / F8 反例复述）

| 判据 | 结果 | 位置与反例验证 |
|---|---|---|
| F1 | ✓ | `doc_receipt_binding.py:373-392`：签发前跑 `review_schema.validate_report` 且 `rubric` 常量一致（0/0，既有 R49 #8 回归通过） |
| F2 | ✓ | `review_checks.py:1265-1276`、`doc_receipt_binding.py:311-326`：宿主 `exec_sha256`、作者通道、首读 JSON 摘要/长度/schema 不匹配签发前拒（0/0） |
| F3 | ✓ | `doc_receipt_binding.py:332-380`、`review_checks.py:1342-1344`：三方 `artifact`、`mode/stage`、`conclusion==verdict`、`independence_declared` 及显式不可解析 `raw` 均签发前拒（0/0） |
| F4 | ✓ | `review_checks.py:1434-1444`、`doc_receipt_binding.py:227-238`：反例「当前 rev3、已注册前版仅 `{1}`，receipt 与 exec 一致声明来源 `rev2`（双合法 hex64），缺 `.raw`」（以及无 store `prev_revs=()`）在当前执行重放签发前即拒 `/input/doc_receipt/prior_source/artifact_rev`，实测 **0 签发、0 `.raw` 读**；合法对照 rev3 引 rev1 通过 |
| F5 | ✓ | `doc_receipt_binding.py:149,214,344,387`：收据/exec/facts/answers/shards/snapshot 路径严格落本版 `evidence_root` 且 `bytes_len >= 2`（0/0） |
| F6 | ✓ | `doc_delta.py:364-383`：正文分片连续覆盖 `[0, bytes_len)`、行号正整数单调、单片整件 `sha256 == artifact.sha256`（0/0） |
| F7 | ✓ | `doc_receipt_binding.py:180-224,371`：唯一真实只读成功退出、`exits[*].ok` 严格布尔、`attempt_count == len(exits)`、`reviewer.channel` 经 `canonical_bytes` 相等且独立于作者（0/0） |
| F8 | ✓ | `review_checks.py:1316-1409`、`doc_receipt_binding.py:241-298`：反例「历史里程碑 rev1 生产端选出权威 PRD 摘录行，收据改为 `[1..11]`（11 行递增合法）或短错行 `[1]`，重绑收据、不传 `prior_artifact_raw` 且删 `.raw`」在签发前按受信 scope + 上游快照精确推导并拒 `/input/doc_receipt/upstream_lines/<prd_path>`，实测 **0 签发、0 `.raw` 读、`missing_snapshot=False`**；反例「`plan.milestones.json` 不匹配且 `requirement_count` 不等导致无法确证历史里程碑 scope」同样 **0/0** 并拒 `/input/prior/upstream_lines`；`derive_lines` 捷径已彻底删除 |
| F9 | ✓ | `doc_receipt_binding.py:137-168`、`review_checks.py:977-997,1561`：分片清单元数据、计数求和、`summary` 与 `doc_receipt.{covered_count,missing_count}` 签发前自洽；读后复核 `summary.inherited_count` 与权威 scope 实际继承行数精确一致并由注册门消费 |
| F10 | ✓ | `review_checks.py:869-884`：`read_prior_bytes` 单次冻结字节，缺件返回 `missing`，损坏/异常返回 `error`（既有回归通过） |

## 6. 边界与红线核对

- **改动文件**：仅 `src/codist/doc_receipt_binding.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`（另写证据 `run/r50/*.out` 与本回执 `dispatch/DRW-0056/T02/report-r50.md`）。
- **明确未碰**：`ledger/**`、`drawings/**`、`arch/**`（含 `arch/REGISTRY.json`）、`reviews/**`、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`，未运行 `arch register`、未运行评审、未开宿主 Goal。
- **没 Git**：未执行任何 `git add`/`git commit`/`git reset` 写操作。
