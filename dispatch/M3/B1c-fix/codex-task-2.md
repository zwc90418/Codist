# B1c-fix 第二轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读：不写文件、不改仓库、不跑写命令。第一轮你给出
`P0=0 / P1=4 / P2=3`；施工会话已按下面 7 条再改。请逐条核对，并**重跑你第一轮的内存变异**
（能重跑就重跑；不能重跑就给静态证据），确认它们现在会红。

## 第一轮 P1（4 条）

1. **账本回退读错时间字段**（原 `prd_revision.py:670` / `evaluate.py:154`）
   声称：`prd.registered` 的注册时刻在**事件顶层** `event["at"]`；两个 `prd_registration_at`
   都先读 registry，再读账本顶层 `at`。新增 `prd_is_registered` / `_prd_is_registered`，把
   “未注册”和“已注册但时刻读不到”分开；后者在 `review_record_blind_extraction` 里报
   `E_DECISION_MISSING`，不伪装成未注册。
   请核：`tests/test_blind_extraction.py::LedgerRegistrationTimeTest` 是否用**只有账本、
   没有 registry** 的临时根证明 2999 年记录被拒；是否覆盖“事件顶层 at 被读到”和
   “at 不可解析”两类；把 `prd_registration_at` 改回 `payload["at"]` 时测试是否红。

2. **claimed_by 仍可同步追加洗白**（原 `checklist.py:702`）
   声称：`tests/test_code_capability_trace.py::FROZEN_BASELINE_DIGEST` 冻结整份基线条目；
   `repo_capability_claims` 对带 `#` 的 CLI 能力只认具体子命令/开关 token，不再用模块名兜底。
   请核：内存里“新增公开码 + 同步追加基线 + claimed_by: REQ-01”是否会让
   `test_baseline_is_frozen_snapshot` / `test_baseline_is_exactly_the_current_inventory` 红；
   `cli:codist.drawing#opt:--unapproved-b1c-probe` 是否不再因模块名被认领。

3. **W-10/W-12/W-16 接线证据不能检出断线**（原 `DRW-0013.candidate.md:488`）
   声称：新增三组逐边生产调用测试：
   - `tests/test_req_atomicity.py::ProductionCallTest`：抽掉 `evaluate.atomicity_candidates`
     后，“缺 REQ-42 结论”的 finding 消失；
   - `tests/test_req_architecture_fit.py::ProductionCallTest`：`fit_findings` 的 warning 必须
     进 `report.review.architecture_warnings`，patch `arch_review.fit_findings` 后为空；
   - `tests/test_hidden_requirements.py::ProductionCallTest`：patch
     `evaluate.review_record_capabilities` / `review_record_blind_extraction` 后对应码消失；
   - `tests/test_blind_extraction.py::ExtractionDiffReportTest`：`report.review.extraction_diff`
     必须等于包装层 `extraction_diff` 的结果，patch 后报告字段变化。
   请核：删掉对应生产调用（不是删整个包装函数）时，哪条测试会红；W-10/W-12 的 negative
   是否已改成这些逐边测试；W-16 的报告字段是否真的被消费。

4. **正式记录理由模板化 / 盲抽取方向矛盾**（原 `reviews/...review.json:1289`）
   声称：86 条原子性理由逐条带该 REQ 的 id、验收列表或源锚点，且长度/内容各不相同；
   REQ-69“六条各自独立判定”判 `split`（owner/due）；盲抽取 `extractions` 与 `diff` 方向一致
   （`missed` 是第二次漏抽，note 已改）；`test_review_record.py` 新增方向一致性与理由非模板断言。
   请核：是否仍有 80+ 条同一后缀模板；REQ-69 是否 split；`missed` 条目是否确实“first 有、
   second 无”；抽掉 `review_record_blind_extraction` 的复算后相关测试是否红。

## 第一轮 P2（3 条）

5. **bad 记录不是单缺陷**（原 `tests/fixtures/prd-review/bad/record.json:59`）
   声称：原子性结论/理由拆成两份、minimal 并发/部署拆成两份；
   `test_review_gate_roots.py` 现在断言每条坏记录**只有一个** `(code,path)`，并抽掉**目标
   判据函数**（如 `review_record_atomicity` / `novice_choice` / `minimal_mode`）做对照。
   请核：是否还有同码互相兜底；抽掉目标函数后目标码是否真的消失。

6. **`--no-strict` 用于正式验收**（原 `DRW-0013.candidate.md:1760`）
   声称：候选机器块里所有 EP/W/T07 的正式命令已去掉 `--no-strict`；干跑记录也写明正式命令
   一律 strict。请核：`grep --no-strict` 是否只剩历史叙述，不再出现在正式 invoke/e2e/step。

7. **干跑 hash 未绑定当前候选**（原 `dry-run.md:107`）
   声称：当前 `drawing_hash` 前 8 位已同步为 `a470f768`。请核：`drawing_hash` 重算是否等于
   该前缀；`drawing check --stage list`（strict）是否 exit 0。

## 额外要求

- 已跑通（供复核，不要只看声明）：`py -m unittest discover -s tests` → 1629 tests OK；
  `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` → 0；
  `py -m codist.prd_revision scan --root F:\codist` → 0；
  `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → 0。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
