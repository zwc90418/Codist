STATUS: done

# DRW-0056/T02 · R49 实施报告（按 R48 PATCH_PLAN 补齐 F1–F10）

本轮严格按 `dispatch/DRW-0056/T02/investigation-r48.md` §PATCH_PLAN 落地 `astra-r47.md` 的 **#2–#10** 九项修复与 4 处职责归位腾行。
**明确确认**：本轮**没有**为 R47 #1 增加“ARCH 未变项继承记录”（已按 `dispatch/DRW-0056/T02/adjudication-r48.md` §1 裁定关闭，`src/codist/doc_facts.py` 与 `src/codist/doc_review.py` 均为 Δ0）。

## 1. 逐条修复明细（R47 #2–#10）

| R47 | F | 旧行为 | 修法（函数:行） | 新用例名 | 目标 finding 路径 | 红证据文件 |
|---:|:---:|---|---|---|---|---|
| #2 | F8 | 无版本跨图选版仅查投影 `revs`，忽略已验账本注册事件，导致声明 `rev1` 被改选成 `rev2` | `doc_receipt_binding.py:resolve_cross_drawing_pins:102-133` 先以 `ledger_hash_from_events(events, "drawing", drawing_id, 0)` 校事件完整性，显式与无版本两分支共用 `known = set(revs) \| event_revs`，仅在声明版本不在 `known` 时选 `max(known)` | `test_r49_r47_02_unversioned_cross_drawing_uses_events_union` (`tests/test_doc_review_run.py:7837-7869`) | `/input/pins`（未注册显式版本）；合法事件 `rev1` 无 finding 且显式/无版本一致 | `run/r49/10-red-02.out` |
| #3 | F10 | `read_prior_bytes` 对 `bytearray` 分别在 `sha256_hex(bytes(raw))` 与 `return bytes(raw)` 两次复制，哈希后等长改写会返回未验字节 | `review_checks.py:read_prior_bytes:869-884` 单次冻结 `frozen = raw if type(raw) is bytes else bytes(raw)`，长度、SHA 与返回值共用同一 `frozen`；仅 `FileNotFoundError \| KeyError` 返 `missing`，其余异常一律返 `error` | `test_r49_r47_03_read_prior_bytes_single_freeze_bytearray` (`tests/test_doc_review_run.py:7871-7904`) | `/input/prior/artifact`（字节失配与异常）；`bytearray` 改写后返回原冻结字节且 SHA 匹配 | `run/r49/11-red-03.out` |
| #4 | F4 | 历史 delta `prior_source` 的版本边界与摘要形状校验滞留在读 `.raw` 后的 `review_checks.py:1650`，自引用可先签发且缺 `.raw` 时退化为 `missing_snapshot` | `doc_receipt_binding.py:HostBinding:55-61` 增 `prev_revs`；新增 `doc_receipt_binding.py:_check_prior_source:229-240` 并在 `seal_prior_bytes:362-363` 签发前校验 `baseline` 禁带、`1 <= artifact_rev < rev`、`prev_revs` 成员与双 `hex64`；`review_checks.py:_verify_prior_node:1598` 传 `tuple(prev_revs)` 并删除读后冗余检查 | `test_r49_r47_04_prior_source_validated_before_seal` (`tests/test_doc_review_run.py:7906-7996`) | `/input/prior/prior_source/artifact_rev`、`/input/prior/prior_source/report_sha256`、`/input/prior/prior_source/receipt_sha256`、`/input/prior/prior_source`、`/input/doc_receipt/prior_source/artifact_rev` | `run/r49/12-red-04.out` |
| #5 | F6 | 单片 `[0, bytes_len)` 改 `sha256` 及 `start_line=7, end_line=1` 可先签发，非执行重建亦放行 | `doc_delta.py:check_content_shards:364-383` 归位并补 `1 <= last_line <= start_line <= end_line` 与单片整件 `sha256 == digest` 校验，由 `doc_receipt_binding.py:seal_prior_bytes:369-370` 与 `review_checks.py:_replay_document_receipt:1496-1497` 共用；`doc_delta.py:replay_shard_plan:385-399` 同步核对声明首末行等于 `lmaps` 实际行号 | `test_r49_r47_05_content_shards_single_sha_and_line_range` (`tests/test_doc_review_run.py:7998-8044`) | `/input/doc_receipt/content_shards/0/sha256`、`/input/doc_receipt/content_shards/0/start_line` | `run/r49/13-red-05.out` |
| #6 | F9 | `evidence_shards` 仅查路径/摘要/非负长度，未核 `shard_id/index/total/bytes_len>=2/计数和` 及 `summary` 与 `doc_receipt.{covered_count,missing_count}` 交叉一致（`index=9`、`covered_count=99` 甚至返回 `ok=True`） | `doc_receipt_binding.py:check_evidence_shards:141-170` 逐项核 `shard_id/index/total/path/sha256/bytes_len>=2` 及 `covered+missing==item_count`，并与 `summary` 和 `doc_receipt.{covered_count,missing_count}` 交叉对账；`review_checks.py:_replay_document_receipt:1516-1527` 传 `summary` 并在打开分片后复核 `s_obj` 元信息与实际计数 | `test_r49_r47_06_evidence_shards_fields_and_summary_cross_check` (`tests/test_doc_review_run.py:8046-8080`) | `/input/doc_receipt/evidence_shards/0`、`/input/doc_receipt/summary`、`/input/doc_receipt/covered_count`、`/input/doc_receipt/missing_count` | `run/r49/14-red-06.out` |
| #7 | F5+F7 | 答卷/事实路径仅核通用正则未绑本版 `evidence_root(identity)`；`exits[*].ok` 未强校验 `bool`；`exec/receipt` 及 `reviewer.channel` 用宽松 `!=` 允许 `1 == True` 穿透并 `ok=True` | `doc_receipt_binding.py:seal_prior_bytes:348-368` 将 `receipt/exec/facts_file` 路径绑定 `ev_root = evidence_root(identity)` 且 `facts.bytes_len >= 2`，并以单次 `canonical_bytes` 比对 `(exits, reviewers, prior_source, content_shards)`；`_answer_manifest:173-226` 强判 `isinstance(row.get("ok"), bool)`、答卷精确路径 `f"{ev_root}/answers/shard-{idx:03d}.{sha}.json"` 与 `bytes_len >= 2`，并以 `canonical_bytes` 比对 `reviewer.channel` 与 `reviewers[-1]` | `test_r49_r47_07_exact_evidence_root_and_strict_types` (`tests/test_doc_review_run.py:8082-8119`) | `/input/doc_receipt/answers/1`、`/input/doc_receipt/facts_file`、`/reviewer/channel`、`/input/doc_receipt/exec`、`/input/doc_receipt/exits/0` | `run/r49/15-red-07.out` |
| #8 | F1+F3 | 签发前未调 `review_schema.validate_report`（`coverage.req_refs=True` 可先签发）；`conclusion == verdict` 仅历史分支判；`input.rubric` 版本不核 | `doc_receipt_binding.py:seal_prior_bytes:376-397` 在双入口统一核 `input.rubric == rec.rubric == RUBRIC`、`conclusion == verdict`、`independence_declared is declared`，并于返回 `SealedBytes` 前调 `review_schema.validate_report(dict(report))`；`review_checks.py:_replay_document_receipt:1491-1494` 非执行分支同步补核 `rubric` 与 `conclusion == verdict` | `test_r49_r47_08_report_schema_conclusion_and_rubric_before_seal` (`tests/test_doc_review_run.py:8121-8174`) | `/coverage/req_refs`、`/conclusion`、`/input/rubric` | `run/r49/16-red-08.out` |
| #9 | F3 | 显式传 `prior_artifact_raw` 但 `receipt_machine` 返 `None` 时仍回退确认事件分支并可先签发；读回非 UTF-8 在 `:1615` 裸 `decode("utf-8")` 抛 `UnicodeDecodeError` | `review_checks.py:_history_materials:1358-1362` 在 `raw is not None and block is None` 时立即返回 `MaterialEvidence(None, {}, ..., "/input/prior/artifact")`；`review_checks.py:_verify_prior_node:1613-1630` 将 `verified_raw.decode("utf-8")` 下移至 `prior_block` 非空核验之后 | `test_r49_r47_09_explicit_unparseable_prior_raw_rejected_no_fallback` (`tests/test_doc_review_run.py:8176-8260`) | `/input/prior/artifact`（零签发、零 `.raw` 读取、`missing_snapshot=False`，且非 UTF-8 读回不抛异常） | `run/r49/17-red-09.out` |
| #10 | — | `review_checks.py:1648` 保留 `if prev_node is None: ...; return ...` 一行多语句；AST 用例未覆盖 `doc_receipt_binding` 与 `review_checks` 其他改动函数 | `review_checks.py:_verify_prior_node:1645-1647` 展开为标准三行块；`read_prior_bytes:869-884` 展开为标准多行块；`tests/test_doc_review_run.py:test_document_module_budgets_and_diagnostics:7003-7027` 纳入 `doc_receipt_binding` 400 行顶与全模块零分号/单行单语句/无嵌套三元门禁，并新增双模块 AST 扫描用例 | `test_r49_r47_10_ast_budget_modules_no_multi_statement` (`tests/test_doc_review_run.py:8262-8295`) | AST 静态排版门禁（零分号、单行单语句、无嵌套三元） | `run/r49/18-red-10.out` |

### 职责归位腾行清单（按 R48 PATCH_PLAN）

- `check_content_shards` & `index_pins`：`doc_receipt_binding.py` → `doc_delta.py:62-66, 364-383`
- `expected_upstream_excerpts`：`doc_receipt_binding.py` → `doc_materials.py:374-379`（`review_checks.py:_binding_materials:1355` 改调 `doc_materials.expected_upstream_excerpts`）
- `coverage_documents`：`review_checks.py` → `doc_snapshot.py:373-393`（`review_checks.py:572` 保留单行别名 `coverage_documents = doc_snapshot.coverage_documents`）

## 2. 八文件行数（C-6，`run/r49/06-budgets.out`）

| 文件 | 现状行数 | 预算硬顶 | 判定 |
|---|---:|---:|:---:|
| `src/codist/doc_receipt_binding.py` | 399 | 400 | PASS |
| `src/codist/review_checks.py` | 1810 | 1817 | PASS |
| `src/codist/doc_materials.py` | 398 | 400 | PASS |
| `src/codist/doc_review.py` | 400 | 400 | PASS (Δ0) |
| `src/codist/doc_delta.py` | 399 | 400 | PASS |
| `src/codist/doc_snapshot.py` | 393 | 400 | PASS |
| `src/codist/doc_facts.py` | 396 | 400 | PASS (Δ0) |
| `tests/test_doc_review_run.py` | 8299 | 无硬顶 | PASS |

## 3. F1–F10 逐条打勾表

| 编号 | 要求 | 状态 | 保证函数（file:line） |
|---|---|:---:|---|
| **F1** | 主报告 `codist/review@2` 契约合法（`validate_report`）且 `input.rubric == RUBRIC` | [x] | `doc_receipt_binding.py:seal_prior_bytes:376-377, 396-397`；`review_checks.py:_replay_document_receipt:1491-1492` |
| **F2** | 宿主 `exec_sha256`/作者通道与首读 `receipt/exec` 字节摘要·长度·schema 冻结绑定 | [x] | `doc_review.py:read_checked_json:370-379`；`doc_receipt_binding.py:seal_prior_bytes:315-332` |
| **F3** | 三方 `artifact` 六键、`type/mode/stage`、`rubric`、`conclusion == verdict`、`independence_declared is declared`、显式 `raw` 可解析且读后非 UTF-8 不裸抛 | [x] | `doc_receipt_binding.py:seal_prior_bytes:333-355, 376-384`；`review_checks.py:_history_materials:1358-1362`；`review_checks.py:_verify_prior_node:1613-1630` |
| **F4** | 协议常量、`(exits, reviewers, prior_source, content_shards)` `canonical_bytes` 严格相等、`prior_source` `1 <= artifact_rev < rev` + 成员资格 + 双 `hex64` | [x] | `doc_receipt_binding.py:seal_prior_bytes:356-363`；`doc_receipt_binding.py:_check_prior_source:229-240` |
| **F5** | `receipt/exec/facts_file/answer_files/evidence_shards/snapshot` 全部精确落本版 `evidence_root(identity)` 且 JSON `bytes_len >= 2` | [x] | `doc_receipt_binding.py:seal_prior_bytes:348-352, 364-368, 392-395`；`_answer_manifest:212-217`；`check_evidence_shards:153-159` |
| **F6** | `content_shards` 连续覆盖 `[0, bytes_len)`、`1 <= prev_end_line <= start_line <= end_line`、单片整件 `sha256 == artifact.sha256`、重放行首尾与 `lmaps` 一致 | [x] | `doc_delta.py:check_content_shards:364-383`；`doc_delta.py:replay_shard_plan:385-399` |
| **F7** | `attempt_count == len(exits)`、`exits[*].ok` 严格布尔、每片唯一真实只读成功尝试与独立证明、`reviewer.channel` 与末片 `canonical_bytes` 相等 | [x] | `doc_receipt_binding.py:_answer_manifest:173-226`；`doc_receipt_binding.py:seal_prior_bytes:374-375` |
| **F8** | 权威 `pins`（跨图显式/无版本共用投影 ∪ 已验账本事件）、`upstream_materials`、`materials`、`upstream_lines` 一致 | [x] | `doc_receipt_binding.py:resolve_cross_drawing_pins:102-133`；`_check_materials:267-303`；`check_upstream_lines:243-264` |
| **F9** | `evidence_shards` 每片 `shard_id/index/total/path/sha256/bytes_len>=2/计数和`、`shards_sha256`、`summary`、`doc_receipt.{covered_count,missing_count}` 交叉自洽，及打开分片正文复核 | [x] | `doc_receipt_binding.py:check_evidence_shards:141-170`；`review_checks.py:_replay_document_receipt:1516-1527` |
| **F10** | 唯一 `.raw` 读出口 `read_prior_bytes` 单次冻结 `bytearray` 为同一 `bytes` 实例，仅缺件返 `missing`，其余一律返 `error` | [x] | `review_checks.py:read_prior_bytes:869-884` |

## 4. 验收门禁与证据表（C-1…C-6 + 红证据 10–18）

| 门禁 | 态 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|:---:|---|---:|---|---|
| C-1 | green | `python -X utf8 -m unittest tests.test_doc_review_run` | 0 | `run/r49/01-doc.out` | `2fa1950327bfd4624f095652e28ba634463d64617aea5e4cc5c028afce1124e8` |
| C-2 | green | `python -X utf8 -m unittest tests.test_m6_review` | 0 | `run/r49/02-m6.out` | `979a8c3c6cef95d32380481957bab29d7d6df0f64bb074724e3268fb2fcdf49a` |
| C-3 | green | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0 | `run/r49/03-regression.out` | `204266d5b24b165016f8066003c0bd0aa73c85a4b0ec2d0e7cda01a829c05aaa` |
| C-4 | green | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 0 | `run/r49/04-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` |
| C-5 | green | `git diff --check -- src/codist tests` | 0 | `run/r49/05-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| C-6 | green | 八文件行数统计 | 0 | `run/r49/06-budgets.out` | `5a35297f0cc15a78ed4b089906be176a5745f2ca8f3336f5ec1aa2ee91f06866` |
| R47-#2 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_02_unversioned_cross_drawing_uses_events_union` | 1 | `run/r49/10-red-02.out` | `57f8a7d07472ddb0144ac5846fafdb7e0f9b124f18fcb7375dda2895d89529c1` |
| R47-#3 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_03_read_prior_bytes_single_freeze_bytearray` | 1 | `run/r49/11-red-03.out` | `8e945d030466c79b337c7216dc5328326d272eb976064b4b507cf26b4bb87c1b` |
| R47-#4 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_04_prior_source_validated_before_seal` | 1 | `run/r49/12-red-04.out` | `b763c25822502261442fecfc68f368e13c2afd8c2a0442b6de3b4cc3500e57e2` |
| R47-#5 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_05_content_shards_single_sha_and_line_range` | 1 | `run/r49/13-red-05.out` | `b0359d9056273901813ea24f28613330e9e90e57c8dd95e5ec964b18d7ff99ff` |
| R47-#6 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_06_evidence_shards_fields_and_summary_cross_check` | 1 | `run/r49/14-red-06.out` | `2f0453f9b27c5e6a2adc13be60860ac2c16a73a4f9229acbbb9977802e83550b` |
| R47-#7 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_07_exact_evidence_root_and_strict_types` | 1 | `run/r49/15-red-07.out` | `2b5354378ca5b7a777f6ccd89c7186161557acf09c3a52b66d8c7164ef9fc295` |
| R47-#8 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_08_report_schema_conclusion_and_rubric_before_seal` | 1 | `run/r49/16-red-08.out` | `7091afb8365b86106bbd070969452f4ddb5c4976f9df2735a5738570c8a0ff21` |
| R47-#9 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_09_explicit_unparseable_prior_raw_rejected_no_fallback` | 1 | `run/r49/17-red-09.out` | `7777c89cdd9b84e50466a24a5c9ef1cc0c4ab527b9e5c58ab1c9b818ef5cec38` |
| R47-#10 | red | `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_r49_r47_10_ast_budget_modules_no_multi_statement` | 1 | `run/r49/18-red-10.out` | `fe33a2e7362cce9a26e3ca88ca87ed07c45d0acb4fbeb2be69e9e5f20b826316` |

### C-1…C-6 尾部输出摘录

- **C-1 (`run/r49/01-doc.out`)**：`Ran 62 tests in 22.035s` → `OK`（53 原有 + 9 本轮新增）
- **C-2 (`run/r49/02-m6.out`)**：`Ran 66 tests in 2.598s` → `OK`
- **C-3 (`run/r49/03-regression.out`)**：`Ran 93 tests in 1.911s` → `OK`
- **C-4 (`run/r49/04-arch.out`)**：`arch.line_limit: 400`，exit 0，仅两条预期告警（`W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED`）
- **C-5 (`run/r49/05-diff-check.out`)**：空输出，exit 0
- **C-6 (`run/r49/06-budgets.out`)**：8 文件全部在预算内（见 §2）

## 5. 边界声明

- **改动文件**：`src/codist/doc_receipt_binding.py`、`src/codist/review_checks.py`、`src/codist/doc_delta.py`、`src/codist/doc_materials.py`、`src/codist/doc_snapshot.py`、`tests/test_doc_review_run.py`，及本轮证据 `run/r49/*.out` 与本报告 `dispatch/DRW-0056/T02/report-r49.md`。
- **明确未碰**：`ledger/**`、`drawings/**`、`arch/**`（含 `arch/REGISTRY.json`）、`reviews/**`、`src/codist/doc_review.py`、`src/codist/doc_facts.py`、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`。
- **没 Git / 无越权动作**：未执行任何 Git 写操作（无 commit/add/reset/checkout）、未跑 `arch register`、未跑评审、未开宿主 Goal。
