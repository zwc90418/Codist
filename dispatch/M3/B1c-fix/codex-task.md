# B1c-fix 复审任务（只读）

你是独立复审者。工作区 `F:\codist`，只读：不写文件、不改仓库、不跑写命令。施工会话已完成
`dispatch/M3/B1c/codex.md` 里 8 条 P1 + 1 条 P2 的修复，请你逐条核对“是否真的修好”，并特别判断
**测试是否真的能失败**（不是只断言“基线 == 当前枚举”这种自证；抽掉对应检查后反例是否真的不再被该码拒绝）。

## 背景与必读

- 原始评审：`dispatch/M3/B1c/codex.md`（P0=0 / P1=8 / P2=1）。
- 候选图纸：`dispatch/M3/B1c/DRW-0013.candidate.md`；干跑：`dispatch/DRW-0013/dry-run.md`。
- 实现报告：`dispatch/M3/B5a/report.md`。
- 本轮修复涉及：`src/codist/prd_revision.py`、`prd_consistency.py`、`checklist.py`、`evaluate.py`、
  `arch_review.py`、`docs/capability-baseline.json`、`reviews/PRD-0001.rev17.review.json`、
  `tests/test_code_capability_trace.py`、`tests/test_review_record.py`、`tests/test_blind_extraction.py`、
  `tests/test_review_gate_roots.py`、`tests/test_evaluate.py`、`tests/test_arch_novice.py`、若干 fixtures。
- 已跑通（供你复核，不要只看声明）：
  - `$env:PYTHONPATH='F:\codist\src'; py -m unittest discover -s tests` → 1614 tests OK；
  - `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` → 0；
  - `py -m codist.prd_revision scan --root F:\codist` → 0；
  - `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → 0。

## 必须逐条核对的 9 条（原 finding → 本轮声称的处置）

1. **P1 评审门被注册态绕开**（原 `prd_revision.py:717`）
   声称：`review_gate` 不再“PRD 已注册就 return”，改为遍历 `drawings/DRW-*.md` 当前块 + 账本
   `drawing.validated` 的 `payload.prd{id,rev}`；候选自己精确命中 → 跳过；否则（含“PRD 已注册、
   还没有任何已注册图钉它”的首图场景）必须有 `reviews/<PRD>.rev<n>.review.json`，缺失
   `E_DECISION_MISSING`。
   请核：`tests/test_review_record.py::RegistrationGateReachabilityTest` 是否真的在临时根里
   先注册 PRD、没有已注册图、首图无记录 → 被拒；补记录 → 放行；以及“已注册图 pin 跳过”是否只认
   精确命中。反例是否可达（不是“未注册 PRD”那种不可达场景）。

2. **P1 盲抽取“晚于注册”永远不执行**（原 `prd_revision.py:782`）
   声称：`prd_registration_at` 从 `prd/REGISTRY.json`（或账本）取 `at`；`prd_consistency` 把两个
   带时区时间解析成 `datetime` 再比较；记录 `at` 不早于注册即拒。测试只改 `at`（2999 年）。
   请核：`tests/test_blind_extraction.py::GateAndReportTest::test_registration_gate_rejects_late_record`
   是否只改时间；`parse_iso_time` 是否真的解析（不是字符串比较）；早于注册正例是否存在。

3. **P1 差异处置只判非空**（原 `prd_consistency.py:266`）
   声称：闭集 `fixed / merged / added / out_of_scope / kept`；注册门与 `evaluate.review.pending[]`
   共用 `EXTRACTION_DISPOSITIONS`；`pending`/`todo`/`open`/空串一律拒。
   请核：`tests/test_blind_extraction.py::test_pending_disposition_is_rejected_by_the_closed_set`
   是否真的被拒；`evaluate._pending` 是否用同一常量；有没有仍把“非空字符串”当放行的地方。

4. **P1 能力基线可被“同步追加”洗白**（原 `tests/test_code_capability_trace.py:58`）
   声称：`docs/capability-baseline.json` 每条加 `claimed_by`；`capability_claim_issues` 把
   REQ/AC 真实解析到 `prd/PRD-0001.md` rev17 的 acceptance 链接、把
   `infrastructure:DRW-xxxx/Txx` 解析到已注册图纸的 produces[]/infrastructure；
   `repo_capability_claims` 从真实 PRD + 已注册图纸建认领索引，夹具只做反例；当前枚举出现基线
   没有的能力即失败。
   请核：测试是否还会对“新增能力 + 同步追加基线”放行；`claimed_by` 是否真的逐条解析（而不是只
   检查字符串形状）；`test_fixture_claims_are_not_a_repo_claim` 是否确实证明夹具不能冒充；
   AC-82 另外三组（整批存量登记被拒、同一 owner 第 11 条、基线内条目不阻塞）是否保留。

5. **P1 声明的符号不存在**（原 `DRW-0013.candidate.md:451`）
   声称：`evaluate.py` 实现 `review_gate_atomicity` / `review_gate_capabilities` /
   `review_gate_architecture` 并由 `run_chain` + `prd_revision.review_gate` 调用；
   `fit_findings` 由 `review_gate_architecture` 调用并进 `report.review.architecture_warnings`；
   `extraction_diff` 由 `review_gate_capabilities` 复算；W-09…W-19 改指真实符号；W-20 删除。
   请核：这三个符号是否真的存在且被生产路径调用（不是只在测试里）；W-09…W-19 的 `from/to` 是否
   与实际调用链一致；每条 wiring 的 `e2e` 命令是否真的走到该符号（不是只解析）；W-20 删除的理由
   是否成立（报告路径不再经过 `prd_revision.review_gate`，共用的是三个包装函数），以及候选机器块
   与 `dispatch/DRW-0013/dry-run.md` 是否同步。

6. **P1 三个 `bad/` 根缺 `docs/capability-baseline.json`**（原 `DRW-0013.candidate.md:458`）
   声称：`tests/fixtures/prd-review/bad/`、`hidden-review/bad/`、`arch-novice/bad/` 都补了基线；
   坏记录按目标缺陷拆成单一缺陷；`tests/test_review_gate_roots.py` 断言具体码/路径，并用
   monkeypatch 抽掉对应 validator 验证该码消失。
   请核：负例是否还会在读到评审记录前因“缺输入”退 2；每条坏记录是否只有一个目标缺陷；抽掉
   validator 后该码是否真的消失（对照是否有效）。

7. **P1 正式评审记录只评了 8 条 REQ / 自证**（原 `tests/test_review_record.py:70`）
   声称：`reviews/PRD-0001.rev17.review.json` 覆盖 PRD rev17 全部 90 条 REQ 与 86 条原子性候选；
   `architecture.verdicts[]` 90 条、每条 rules[] 非空；`capabilities[]` 从真实已注册图纸的
   produces[]/infrastructure 派生（3 条），不再拿记录自身当生产者；`blind_extraction` 用闭集
   处置并带两次抽取复算；`test_review_record.py` 对真实根 + 真实记录跑出 0 finding。
   请核：记录内容是否真的逐条可解释（不是模板空话）；能力 `id` 是否真的出现在图纸产物里；
   `test_capabilities_are_produced_by_real_drawings` 是否已经改成从图纸派生（而不是 `record`）；
   真实根 `run_chain` 是否 0 finding / machine 8/8 / pending 空。

8. **P1 `evaluate` 静默丢弃坏图**（原 `evaluate.py:75`）
   声称：任何 `drawings/DRW-*.md` 解析失败 → `InputError` 退 2 并点名文件；合法但 `tasks` 为空
   的图进 `machine.checks` 的 `drawing.tasks=fail`；新增“坏图 → 2”与“空 tasks → 非 100%”反例。
   请核：`_read_drawings` 是否真的拒绝坏图（不是静默 append）；`drawing.tasks` 是否真的进
   `machine.checks`；测试是否用的是真实解析失败/空 tasks，而不是别的输入坏。

9. **P2 `minimal` 允许省略 `concurrency` / `deployments`**（原 `arch_review.py:195`）
   声称：两字段必填并校验类型；无并发只能 `false`/`0`/`single`/`none`，单部署只能 `1`/`single`；
   缺字段反例已补。
   请核：`minimal_mode` 是否真的对缺字段报 `E_DECISION_MISSING`；类型是否严格；`tests/test_arch_novice.py`
   的缺字段/类型反例是否真的会失败。

## 额外要求

- 检查是否有**回归或放宽**：`--no-strict` 只用于诊断；没有新增 `E_REVIEW_*` 码；没有改
  `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`OWNERS.json`；没有伪造测试只求通过。
- 重点找“测试能不能失败”：对每条 P1，判断如果我们删掉对应实现/校验，现有测试是否真的会红；
  如果不会，请指出是哪条测试、哪一行、为什么。
- 用 `file:line` 给证据；不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings（`- [P1] file:line 说明`）。
  只报仍存在的问题；已确认修好的条目可以写一行“已核，证据在 …”。
