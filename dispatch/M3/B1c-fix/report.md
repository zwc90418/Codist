# B1c-fix 报告：DRW-0013 的 8 条 P1 + 1 条 P2 处置

- 起点：`dispatch/M3/B1c/codex.md`（P0=0 / **P1=8** / P2=1）。
- 施工会话：只改 `src/codist/**`、`tests/**`、`docs/capability-baseline.json`、`reviews/**`、
  `dispatch/M3/B1c/**`、`dispatch/DRW-0013/**`、`dispatch/M3/B1c-fix/**`；**未新增 Git 提交**。
  最终工作区没有对 `drawings/**`、`ledger/**` 的改动；一次默认 `full` 的意外注册已按 §6.1 清理并恢复。
- 候选：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1）；
  当前 `drawing_hash = 1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef`
  （前 8 位 `1c0887e6`）。
- 最终评审：见 §4；本轮结束时的 codex 输出在 `dispatch/M3/B1c/codex-fix*.md`。

## 1 结论（先行）

- **P0=0 / P1=0 / P2=0**（第 10 轮 codex 复审，`dispatch/M3/B1c/codex-fix-10.md`）。
- 9 条原始 finding 逐条处置见 §2；10 轮复审轨迹见 §4。
- `py -m unittest discover -s tests` → **1629 tests OK**（入轮 1594；本轮新增 35 条）。
- `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist`
  → **exit 0 / pass（strict）**。
- `py -m codist.prd_revision scan --root F:\codist` → **exit 0 / pass**。
- `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json`
  → **exit 0**，machine **8/8**、`review.pending` 空、`architecture_warnings` 空。
- 候选 19 条 wiring 的 `e2e`/`negative` 全部按 `expect_exit` 实跑通过。

## 2 九条 finding 的逐条处置

| # | 原 finding | 处置 | 可复核证据 |
|---|---|---|---|
| 1 | 评审门对已注册 PRD 直接 return，新版本可绕过 | `review_gate` 改为：候选自己精确注册 → 跳过；任一**已注册图**的 `prd{id,rev}` 等于候选钉的版本（当前块 exact hit + 账本 `drawing.validated` 的 `payload.prd`）→ 历史覆盖，跳过；否则（含“PRD 已注册、首图”）必须有 `reviews/<PRD>.rev<n>.review.json`，缺失 `E_DECISION_MISSING` | `tests/test_review_record.py::RegistrationGateReachabilityTest`：临时根写 PRD registry、无已注册图、首图无记录 → 拒；补记录 → 放行；另图精确 pin → 跳过 |
| 2 | 盲抽取“晚于注册”从不执行 | `prd_registration_at` 从 `prd/REGISTRY.json` 或账本**事件顶层** `at` 取时刻；`prd_is_registered` 区分“未注册/已注册但时刻不可读”；`parse_iso_time` 解析带时区时间后比较，记录 `at` 不早于注册即拒 | `tests/test_blind_extraction.py::LedgerRegistrationTimeTest`（仅账本、2999 年记录 → 拒；早于 → 放行；`at` 不可解析 → 拒）与 `GateAndReportTest` |
| 3 | 差异处置只判非空 | 闭集 `EXTRACTION_DISPOSITIONS = fixed / merged / added / out_of_scope / kept`；注册门与 `evaluate.review.pending[]` 共用；`pending`/`todo`/`open`/空串一律拒 | `tests/test_blind_extraction.py::test_pending_disposition_is_rejected_by_the_closed_set`、`test_blind_extraction_direction_matches_the_two_runs` |
| 4 | 能力基线可“同步追加”洗白 | 基线每条加 `claimed_by`；`capability_claim_issues` 真实解析 REQ/AC（PRD rev17 acceptance 覆盖）或 `infrastructure:DRW-xxxx/Txx`（已注册图纸 produces/infrastructure）；`repo_capability_claims` 从真实 PRD/图纸建索引，带 `#` 的 CLI 只认具体 token；`FROZEN_BASELINE_DIGEST` 冻结整份基线 | `tests/test_code_capability_trace.py::BaselineMatchesEnumerationTest`、`test_new_flag_is_not_claimed_by_module_name_only`、`test_unrelated_real_req_does_not_claim_a_new_code` |
| 5 | 声明的三个 evaluate 符号不存在；`fit_findings`/`extraction_diff` 无生产调用方；W-12/W-16/W-20 对不上 | 实现 `review_gate_atomicity` / `review_gate_architecture` / `review_gate_capabilities`，由 `run_chain` 与 `prd_revision.review_gate` 调用；`fit_findings` 进 `report.review.architecture_warnings`；`extraction_diff` 进 `report.review.extraction_diff`；W-09…W-19 改指真实符号，W-20 删除 | 三组 `ProductionCallTest` + `ExtractionDiffReportTest`；候选 19 条 wiring 实跑；`dry-run.md` 已同步 |
| 6 | 三个 `bad/` 根缺基线，负例在读到记录前退 2 | 三个 `bad/` 根补 `docs/capability-baseline.json`；坏记录按目标缺陷拆成单缺陷；测试断言唯一 `(code,path)`，并抽掉**目标判据函数**（不是整个包装函数）做对照 | `tests/test_review_gate_roots.py`（11 个案例，每例只一个 finding；抽掉目标函数后该码消失） |
| 7 | 正式记录只评 90 条中的 8 条；能力清单自证 | 记录覆盖全部 90 条 REQ、86 条原子性候选、90 条架构 verdict；原子性逐条按**完整 REQ 正文义务**（`statement_obligations` 切分）与 AC 判据/验证签名复核，86 条全部判 **split**，带 owner/due 与 `obligations[]`；能力清单从已注册图纸 produces[] 派生（3 条）；盲抽取带两次抽取复算且方向一致 | `tests/test_review_record.py`：真实根 + 真实记录 0 finding、machine 8/8、pending 空；理由逐条核对正文义务/签名/判据/AC id；split 集合 = 全部候选，每条 owner/due 非空 |
| 8 | `evaluate` 静默丢弃坏图 | `_read_drawings` 任何一份解析失败 → `InputError` 退 2 并点名文件；新增 `drawing.tasks` 机器项，空 `tasks` 进 fail | `tests/test_evaluate.py::test_unparseable_drawing_exits_two_and_names_the_file`、`test_empty_tasks_cannot_report_one_hundred_percent` |
| 9 | P2 `minimal` 允许省略 `concurrency`/`deployments` | 两字段必填；无并发闭集 `false/0/single/none`，单部署 `1/single`；类型校验 | `tests/test_arch_novice.py::MinimalModeTest`（缺字段、类型、合法字符串） |

## 3 命令与退出码（本机实跑）

| 命令 | exit | 结果 |
|---|---|---|
| `py -m unittest tests.test_code_capability_trace tests.test_prd_revision_impact tests.test_evaluate tests.test_req_atomicity tests.test_req_architecture_fit tests.test_hidden_requirements tests.test_blind_extraction tests.test_arch_novice tests.test_review_record tests.test_review_gate_roots` | 0 | 约 158 条 OK |
| `py -m unittest discover -s tests` | 0 | **1629 tests OK** |
| `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` | 0 | `pass`（strict） |
| `py -m codist.prd_revision scan --root F:\codist` | 0 | `pass` |
| `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` | 0 | machine 8/8，pending 空 |
| 候选 19 条 wiring 的 e2e/negative | 全部符合 `expect_exit` | 见 `dispatch/DRW-0013/dry-run.md` §4 |

## 4 codex 复审轮次

| 轮次 | 输出 | 结论 | 本轮处置（摘要） |
|---|---|---|---|
| 原始 | `codex.md` | P0=0 / P1=8 / P2=1 | 见 §2 |
| 1 | `codex-fix.md` | P0=0 / P1=4 / P2=3 | 账本 `at` 改顶层、`prd_is_registered` 分开；基线冻结摘要 + 具体 token；W-10/W-12/W-16 逐边测试；记录理由/盲抽取方向；单缺陷夹具；去 `--no-strict`；hash 同步 |
| 2 | `codex-fix-2.md` | P0=0 / P1=1 / P2=2 | 原子性理由按 AC 判据+完整签名；W-16 negative 改报告消费测试；B1c 报告旧注册步骤废止 |
| 3 | `codex-fix-3.md` | P0=0 / P1=1 / P2=1 | 补 `dispatch/M3/B1c-fix/report.md`；理由逐条带 AC 判据/签名；B1c 报告 hash 同步 |
| 4 | `codex-fix-4.md` | P0=0 / P1=1 / P2=0 | REQ-89 判 split；理由引用真实判据/签名 |
| 5 | `codex-fix-5.md` | P0=0 / P1=1 / P2=0 | 规则改看 AC 判据 marker；REQ-88 判 split |
| 6 | `codex-fix-6.md` | P0=0 / P1=1 / P2=0 | 15 条 keyword-keep 人工复核：11 条 split、4 条 keep |
| 7 | `codex-fix-7.md` | P0=0 / P1=1 / P2=0 | 4 条 keep 按完整 REQ 正文重判为 split；82/4 → 86/0 |
| 8 | `codex-fix-8.md` | P0=0 / P1=1 / P2=1 | 新增 `statement_obligations`，每条理由带正文义务；REQ-50/53/69 补齐 |
| 9 | `codex-fix-9.md` | P0=0 / P1=0 / P2=2 | REQ-69 六项摘要修正；补“拆成 N 条”公式断言 |
| 10 | `codex-fix-10.md` | **P0=0 / P1=0 / P2=0** | 两条 P2 复核通过，无新 finding |

## 5 全量测试与新增

- 入轮全量：1594 条。
- 本轮全量：**1629 条**，全部通过；新增 35 条，分布在：
  `test_code_capability_trace`（+5）、`test_blind_extraction`（+6）、`test_review_record`（+4）、
  `test_review_gate_roots`（+5）、`test_evaluate`（+2）、`test_arch_novice`（+4）、
  `test_req_atomicity`（+2）、`test_req_architecture_fit`（+3）、`test_hidden_requirements`（+1）
  以及夹具/报告调整。

## 6 遗留与边界

- 未注册、未复制到 `drawings/`、未写账本；督导复核后自行注册。
- 未新增 `E_REVIEW_*` 码；所有判定复用既有图纸码，message 点名判据。
- `--no-strict` 不再用于任何正式验收命令（候选/报告/dry-run 已同步）；只在诊断时可用。
- 评审记录是 M3 临时形态（`reviews/*.review.json`），M4 迁 `review.jsonl` 时字段名不变。
- 最终第 10 轮 codex 复审 **P0=0 / P1=0 / P2=0**，无遗留 P2；本轮没有以“评审者看错了”关闭任何 finding。
- 候选当前 `drawing_hash = 1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef`（前 8 位 `1c0887e6`），与 `dispatch/DRW-0013/dry-run.md` 一致。
- **工作区状态**：施工期间一次默认 `full` 的 `drawing check` 用真实根意外把 DRW-0013 写进工作区；已恢复 `drawings/REGISTRY.json`、`ledger/current.jsonl`、`docs/PROGRESS.md` 到 HEAD，删除未跟踪的 `drawings/DRW-0013.md` / `DRW-0013.rev1.json`，并重建 `ledger/HEAD.json`。当前 `drawings/` 与账本**没有** DRW-0013 的注册痕迹；`git status` 只剩 `dispatch/DRW-0013/dry-run.md` 与本报告两处未提交改动。本会话**未新增任何 Git 提交**；上述清理只恢复工作区文件，不改历史与分支。
