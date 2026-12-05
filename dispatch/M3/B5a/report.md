# B5a 最小真实实现报告（DRW-0013 八条 AC 可达）

## 结论

- **`codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root .` 现在 exit 0（输出 `pass`）**，此前的 8 条 `E_AC_UNREACHABLE` 全部消失——不是靠 `--no-strict` 或改图纸，而是八个测试模块与 `src/codist/evaluate.py` 真实落盘。
- 八条 AC 的测试共 **108 条**，`py -m unittest tests.test_code_capability_trace …` **exit 0**；另加 T07 记录形状测试 10 条，九项合计 118 条。
- 全量 `discover` **1594 条全部通过**（exit 0）。入轮时的 2 条预置失败
  `tests/test_owner_handover.py::test_six_shared_modules_resolve_to_0002`（`drawing`、`ledger_core`）
  是已注册 `DRW-0012` 的 handover 覆盖了测试里写死的 `DRW-0002` 期望；督导已按注册产物更新该快照
  （`drawing`/`ledger_core` → `DRW-0012`/T04、T05），不是 B5a 引入的回归。
- `prd_revision scan --root F:\codist` → `pass` / **exit 0**；`drawing audit <候选路径> --json` → `findings: []` / **exit 0**。
- 全程只写允许路径；无 Git 写操作；未改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`ledger/**`、`OWNERS.json`，未动 `.tmp-*`。

## 改动文件清单（25 个路径）

| 类型 | 路径 | 作用 |
|---|---|---|
| 改 | `src/codist/checklist.py` | REQ-63 `capability_ratchet` / `check_capabilities` / `enumerate_inventory`；REQ-78/79/80/81 评审记录纯函数 |
| 改 | `src/codist/prd_revision.py` | `changed_refs` 扩七类、`impact_report`、`scan_impact`、`review_gate`、`scan --impact` |
| 改 | `src/codist/prd_duplicates.py` | `atomicity_candidates`（REQ-78）、`extraction_diff`（REQ-81） |
| 改 | `src/codist/arch_review.py` | `fit_findings`（REQ-79）、`novice_choice` / `minimal_mode`（REQ-89） |
| 改 | `src/codist/prd_consistency.py` | `independent_extraction_issues`（REQ-81 形状门） |
| 新 | `src/codist/evaluate.py` | REQ-68 评估器 CLI：只读、确定性 JSON、机器通过率、`review.pending[]` |
| 新 | `docs/capability-baseline.json` | 219 条冻结能力（码表 + 各 CLI 子命令/开关），每条 owner/due |
| 新 | `reviews/PRD-0001.rev17.review.json` | M3 临时评审记录（atomicity / architecture / capabilities / blind_extraction / novice） |
| 新 | `reviews/PRD-0001.rev17.review.md` | 同一条记录的人类可读投影 |
| 新 | `tests/test_code_capability_trace.py` | AC-82（11 条） |
| 新 | `tests/test_prd_revision_impact.py` | AC-85（13 条） |
| 新 | `tests/test_evaluate.py` | AC-87（18 条） |
| 新 | `tests/test_req_atomicity.py` | AC-97（8 条） |
| 新 | `tests/test_req_architecture_fit.py` | AC-98（10 条） |
| 新 | `tests/test_hidden_requirements.py` | AC-99（11 条） |
| 新 | `tests/test_blind_extraction.py` | AC-100（15 条） |
| 新 | `tests/test_arch_novice.py` | AC-108（22 条） |
| 新 | `tests/test_review_record.py` | T07 记录形状（10 条，额外） |
| 新 | `tests/fixtures/capability-trace/` | 基线/清单/认领三份夹具 + `bad/` 未认领能力图 |
| 新 | `tests/fixtures/prd-revision-impact/` | rev1/rev2/rev3 三版 PRD + 根图与 `bad/` 命中图 |
| 新 | `tests/fixtures/evaluate/` | 最小产物根（PRD/图/里程碑/基线）+ `bad/` 缺输入 |
| 新 | `tests/fixtures/prd-review/` | 合法评审记录 + 图；`bad/` 三处坏记录 |
| 新 | `tests/fixtures/hidden-review/` | 合法能力/盲抽取记录；`bad/` 无主能力 |
| 新 | `tests/fixtures/arch-novice/` | 合法问答记录；`bad/` 缺成本卡 |
| 新 | `tests/fixtures/blind-extraction/` | 两份抽取结果（漏抽/多抽/误读） |

## AC 逐条对照

| AC / REQ | 判据（逐字要点） | 测试与关键断言 | 正例 | 反例 | 结果 |
|---|---|---|---|---|---|
| AC-82 / REQ-63 | 未认领码/开关被拒；整批存量登记被拒；同一 owner 第 11 条被拒；基线内条目不影响注册 | `test_code_capability_trace`：`baseline == enumerate_inventory()`；`unclaimed_capabilities`；`capability_ratchet`；`check_capabilities`；CLI 坏图 | 基线 == 当前 219 条；补 REQ/AC 认领后放行；infrastructure 登记后放行；旧图只写 owner/reason 不触发 | `code:E_NEW_UNCLAIMED` / 未认领开关 / 未认领子命令 / 219 条整批再登记 / owner 第 11 条 / `bad/DRW-9001` 未认领能力 | exit 0，11/11 |
| AC-85 / REQ-66 | 改 source_refs、glossary、out_of_scope、acceptance 链接各一次，`changed_refs` 非空并点名 REQ；只改措辞不失效；scope 命中/不命中 | `test_prd_revision_impact`：`changed_refs` / `impact_report` 七类；`scan_impact`；根夹具 vs `bad/` | 四类各自点名 `REQ-41/42`；既有 statement/criterion/verify 语义不变；根夹具 exit 0 并打印 impact | 命中图 `DRW-9002` → `E_PRD_HASH_MISMATCH` exit 2；正文措辞改动 → `pass` | exit 0，13/13 |
| AC-87 / REQ-68 | 双跑逐字节相同；重复 REQ 时机器全绿但 `review.pending[]` 点名；跑完产物未变 | `test_evaluate`：`report_json` 双跑、排序/无时间戳/LF；`machine_pass_rate`；快照前后；EP-03/04/05/06 | 机器 7/7、`pass_rate=1.0`；`merge_decision` 点名 `REQ-921/922`；只读快照一致 | `evaluate/bad` 缺图 → 2；坏记录 → 2；`--bogus` → 3 | exit 0，18/18 |
| AC-97 / REQ-78 | 候选可复现；每条候选有拆分/合并结论；无结论注册被拒；写「不需要拆分/合并 + 理由」放行 | `test_req_atomicity`：`atomicity_candidates`；`review_record_atomicity`；`review_gate` | 候选按 REQ 排序可复现；`keep + reason` 放行；`split + owner/due` 放行 | 缺结论 / 缺候选 / `split` 缺 owner 或 due / 无记录 → `E_DECISION_*` | exit 0，8/8 |
| AC-98 / REQ-79 | 未知模块/层/码只 warning；缺 rule 或结论注册被拒；驳回无改动/欠账被拒 | `test_req_architecture_fit`：`fit_findings`；`review_record_arch_fit`；`review_gate` | 已知模块/层/码零 finding；`fit`/`rejected + debt`/`rejected + changed` 放行 | 未知三件套 → `E_REQ_REF_UNKNOWN`（warn）；空 rules / R99 / 空结论 / 驳回无 debt | exit 0，10/10 |
| AC-99 / REQ-80 | 能力清单随记录入库；无主且未登记 infrastructure 时收口被拒；评估器输出含条目 | `test_hidden_requirements`：`review_record_capabilities`；`review_gate`；`run_chain` | `cache` 由 `DRW-9301 produces` 登记 → 放行；报告含 `capabilities[]` | 无 disposition / infrastructure 缺 owner/reason / `new_req` 缺 ref / 无人生产 `queue` → 拒 | exit 0，11/11 |
| AC-100 / REQ-81 | 无记录、晚于注册、差异缺处置、未声明独立四种被拒；逐条处置后放行；差异可复现 | `test_blind_extraction`：`extraction_diff`；`review_record_blind_extraction`；`review_gate`；`run_chain` | 排序 + 无时间戳 + 双跑一致；`fixed` 处置放行 | 无记录 / 晚于注册 / 缺 disposition / `read_prd=true` / 未排序 / 差异带时间戳 | exit 0，15/15 |
| AC-108 / REQ-89 | >5 问、无成本卡、无 driver 上高档、minimal 无豁免各自拒；「全按推荐」落默认；双跑一致 | `test_arch_novice`：`novice_choice`；`minimal_mode`；`review_gate` | 5 问 + 推荐 + 备选 + 成本卡；`unknown_answer` + 假设/推翻条件；合法 minimal | 6 问 / 未知领域 / 无推荐 / 2 个备选 / 无成本卡 / 缺 easy-hard-revisit / 高档缺 driver / minimal 4 组件或并发或多部署或缺豁免 | exit 0，22/22 |

## 命令与退出码（本机实跑）

| # | 命令 | exit | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_code_capability_trace tests.test_prd_revision_impact tests.test_evaluate tests.test_req_atomicity tests.test_req_architecture_fit tests.test_hidden_requirements tests.test_blind_extraction tests.test_arch_novice` | **0** | `Ran 108 tests … OK` |
| 2 | `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` | **0** | `pass`（8 条 `E_AC_UNREACHABLE` 全消） |
| 3 | `py -m unittest discover -s tests` | **0** | `Ran 1594 tests … OK` |
| 4 | `py -m codist.prd_revision scan --root F:\codist` | **0** | `pass`（无 pending 新版本，不打印 impact） |
| 5 | `py -m codist.drawing audit dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist --json` | **0** | `"findings": []`（`audit` 不支持裸 `DRW-0013` id，因候选未注册；按现有 CLI 传路径） |
| 6 | `py -m unittest tests.test_prd_revision`（T02 C-03 回归） | **0** | `Ran 52 tests … OK` |
| 7 | `py -m codist.evaluate --root tests/fixtures/evaluate --json` 及 EP-04/05/06 三条 | **0** | 四条入口均出确定性 JSON |
| 8 | `py -m unittest tests.test_review_record`（T07 记录） | **0** | `Ran 10 tests … OK` |

## 全量测试数

- 全量：**1594** 条，**全部通过**（exit 0）。
- 本次新增：八条 AC **108** 条 + T07 记录 **10** 条 = **118** 条，全部通过。
- 入轮时既有套件 1476 条；本图新增 118 条，无新增失败。

## 遗留 / 偏差

1. **2 条预置失败已修**：`tests/test_owner_handover.py::test_six_shared_modules_resolve_to_0002`。
   `DRW-0012` 已注册，其 `handover[]` 把 `drawing` / `ledger_core` 移交给自己（T04/T05），
   测试仍写死 `("DRW-0002", …)`。督导按注册产物更新快照（不是放宽判据），全量 1594 全过。
2. **能力名落在交付物 `name` 上**：`drawing_task.py` 的 `infrastructure` 闭集只有 `{owner, reason}`，本图无权改图纸 schema，也没有新增字段。`check_capabilities` 因此把 `deliverables[].name` / `produces[].name` 里形如 `code:<CODE>` 或 `cli:<module>…` 的值当作能力名；旧图里的文件路径 / `D-nn` 名称按后向兼容跳过。这是 M3 的最小接法，M4 若给 `infrastructure` 加 `capability` 字段，应把这里改为优先读该字段。
3. **评审门是 fail-closed**：`prd_revision.review_gate` 对未注册的 `(prd_id, rev)` 一律要求
   `reviews/<PRD>.rev<n>.review.json`；`reviews/` 目录不存在同样按缺记录拒绝，不允许用
   “没有容器目录”关掉整扇门。为此给三个“PRD 已注册”的测试根补了 `prd/REGISTRY.json`
   （`tests/test_drawing_arch_pin.py`、`tests/fixtures/evaluate/`），并同步更新
   `tests/test_owner_handover.py` 的 DRW-0012 移交快照。
4. **独立抽取的「晚于注册」比较**：`review_gate` 对未注册版本没有可注入的「本次注册时刻」（不取墙钟），所以该判据由 `checklist.review_record_blind_extraction(record, registered=True, registration_at=…)` 直接判；`review_gate` 传 `registered=False`。这是 REQ-68「不取墙钟」的直接结果。
5. **T07 收据未写**：`dispatch/DRW-0013/T07/receipt.md` 与 `dispatch/DRW-0013/T07/codex-review.md` 是图纸 T07 的交付物，本 B5a 任务只要求把 `reviews/` 记录与形状测试落盘；codex 独立评审收据按任务说明可后补。T07 的 14 步 e2e 与逐条 AC 退出码记录尚未落成收据。
6. **`prd_revision scan` 的 impact 段**：默认只在「正文版本尚未注册」时打印，另加显式 `--impact`。这样既保留既有 `pass` 输出（`tests/test_prd_revision` 的逐字断言），又让七类影响面有真实出口；未改既有三段。
7. **全量测试的调用方式**：仓库既有习惯就是 `python -m unittest discover -s tests`（`tests/support.py` 以仓库根为 ROOT），本报告按它执行；没有 pytest 配置。

## 只读与写权核对

- 未写 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`ledger/**`、`OWNERS.json`；未执行任何 Git 写操作。
- `evaluate` 只读 PRD/图纸/里程碑表/显式基线；`tests/test_evaluate` 与 `test_prd_revision_impact` 各有跑前跑后文件快照断言。
- 未新增 `E_REVIEW_*` 码；新增判定全部复用既有图纸码（`E_DECISION_MISSING` / `E_DECISION_INCOMPLETE` / `E_DECISION_REOPENED` / `E_DELIVERABLE_NO_REQ` / `E_FIELD_OUT_OF_RANGE` / `E_FIELD_MISSING` / `E_FIELD_UNKNOWN` / `E_PRD_HASH_MISMATCH`），message 里点名判据。
