# B1c-fix 第九轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第八轮你给出 `P0=0 / P1=1 / P2=1`，指出 REQ-50/53/69
的理由只引用 AC 局部判据、遗漏正文义务，且“保留引用 + 换模板”的变异仍能过。

施工会话的处置：
1. 在 `src/codist/prd_duplicates.py` 新增确定性 `statement_obligations(statement)`：按 `；`/`。`
   切分 REQ 正文，去重保序、太短丢弃、最多 8 条；不做语义判断。
2. `reviews/PRD-0001.rev17.review.json` 的每条原子性候选新增 `obligations[]`（完整正文义务），
   并把每条义务前 48 字写进 `reason`；`拆成 N 条` 的 N 取 `max(AC 数, 正文义务数, 2)`。
   REQ-50 现在包含“不改 HEAD”与“缺失账本/current → 退出 2 / E_LEDGER_MISSING”；REQ-53 包含
   “不可达只 warning、不拒注册、评审必须处置”；REQ-69 包含六条检查（created_by/task_accepted/
   prd_registered/步骤命令/wiring 入口/e2e 签名）与“任一不过即拒”。
3. `tests/test_review_record.py` 现在：
   - 对每条候选重算 `statement_obligations` 并断言 `row["obligations"]` 逐字相等；
   - 断言每条正文义务前 24 字出现在 `reason` 里；
   - 仍断言 AC id、完整 `kind:cmd`/`kind:steps` 签名、判据前 24 字；
   - 86 条全部 split、全部 owner/due；REQ-05/69/89/88 有独立断言。
   因此“保留引用 + 把业务解释换成模板”的变异会红（模板不会含逐条正文义务）。

请核：
1. 当前 86 split / 0 keep；`obligations[]` 是否与 REQ 正文逐条对应；REQ-50/53/69 是否已覆盖你指出
   的遗漏义务；“拆成 N 条”是否与义务数一致。
2. 把任一 `reason` 的业务解释换成模板（保留 REQ/AC/签名/判据）时测试是否红；
3. 是否还有 P0/P1；P2 可留但请逐条列出。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；strict check / scan / evaluate 均 0；
  19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
