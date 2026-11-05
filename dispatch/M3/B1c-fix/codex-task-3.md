# B1c-fix 第三轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第二轮你给出 `P0=0 / P1=1 / P2=2`；施工会话按下面
3 条再改。请逐条核对，并重跑第二轮的内存变异（能重跑就重跑）。

## 第二轮 P1（1 条）

1. **原子性理由仍模板化，新增断言拦不住**（原 `reviews/PRD-0001.rev17.review.json` 的 86 条理由）
   声称：理由改成**按每个 REQ 自己的 AC 验证签名**生成：
   - 若该 REQ 有 ≥2 条 AC 且验证签名（`kind:cmd` / `kind:steps`）不同 → `split`，理由列出
     不同签名并带 owner/due；
   - 否则 `keep`，理由列出该 REQ 的 AC 与签名；
   - REQ-69 正文自己写“六条各自独立判定”，即使只挂 AC-88 也判 `split`；
   - 每条理由都含该 REQ 的**全部 AC id** 与至少一个 `kind:cmd`/`kind:steps` 签名。
   `tests/test_review_record.py` 现在：
   - 从 PRD 的 AC verify 独立复算“哪些 REQ 应 split”，逐条比对记录结论；
   - 断言每条理由含该 REQ 的所有 AC id 与 `:` 签名；
   - 断言 REQ-05（AC-08 doctor / AC-09 portability）为 split 且点名两者；
   - 断言 REQ-69 为 split、含“六条”、含 AC-88。
   请核：把 85 条理由替换成“REQ 编号 + 同一句话”（保留 REQ-69）后，测试是否真的红；
   REQ-05 的“AC-08/AC-09 可独立验收”是否有数据依据；是否仍有“同一后缀模板”占多数。

## 第二轮 P2（2 条）

2. **W-16 的 negative 仍不能证明该边接通**（原 `DRW-0013.candidate.md:545`）
   声称：W-16 的机器块 `negative` 已改成
   `{python} -m unittest tests.test_blind_extraction.ExtractionDiffReportTest.test_report_contains_the_wrapper_extraction_diff`
   （expect 0）；该测试断言 `report.review.extraction_diff` 等于包装层 `extraction_diff` 的结果，
   patch `codist.evaluate.extraction_diff` 后报告字段变化。
   请核：移除包装层 `extraction_diff(...)` 调用时，该 negative 是否真的红；机器块 negative 是否已不再
   依赖 `prd_consistency` 的另一处复算。

3. **注册操作步骤仍保留非 strict / 旧哈希**（原 `dispatch/M3/B1c/report.md:134/142`）
   声称：`dispatch/M3/B1c/report.md` 顶部加了 B1c-fix 注记，明确 §6 注册步骤已被
   `dispatch/M3/B1c-fix/report.md` 取代、正式命令一律 strict、旧 `81a2e28f…` 废止；
   §6 第 2 步的 `--no-strict` 已去掉，第 5/8 步的旧哈希改成“以 B1c-fix/report.md 当前值为准”。
   请核：是否还有“要求督导带 `--no-strict` 复核”或“签入旧哈希”的操作指令；历史叙述是否已明确废止。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；
  `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` → 0；
  `py -m codist.prd_revision scan --root F:\codist` → 0；
  `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → 0。
  当前 `drawing_hash` 前 8 位 `1c0887e6`，19 条 wiring 的 e2e/negative 实跑全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
