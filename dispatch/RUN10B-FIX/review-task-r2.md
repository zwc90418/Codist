你是 RUN10B-FIX 的独立只读复审（r2）。只读、不改文件、不写账本、不跑测试套件、
不执行会写盘的 codist 命令。输出由 `codex -o` 保存到指定原文。

## 本轮只复审 r1 的两条 P2 修复

r1 结论：P0=0 / P1=0 / P2=2 / P3=2；S-02 可关；drawing 片有两条 P2：

- **P2-1**：红灯的 `expect_exit=0` 被错误归到 `E_STEP_RED_NOT_TEST`；实际是
  `E_STEP_INTENT`，另报 `E_RED_EXPECT_ZERO`。
- **P2-2**：同任务**显式交付物级 `consumes`** 没有消费步号，但仍须有任一有效
  `produces[].step`；`step` 填生产步的 `run.id`，不是数字 `n`。

## 评审对象

`git diff HEAD -- skills/codist-drawing/SKILL.md tests/test_skills_inventory.py`
（review 片与 C12 不应再有变化），以及：

- `dispatch/RUN10B-FIX/report-r2.md`、`receipt-r2.md`
- `dispatch/RUN10B-FIX/run/07-skills-inventory-r2.out`、`08`、`09`（只读证据，不重跑）
- r1 原文：`dispatch/RUN10B-FIX/codex-r1.md`

权威实现（只读）：

- `src/codist/drawing_checks.py:500`（red + expect_exit=0 → `E_STEP_INTENT`）、
  `:1781`（`E_RED_EXPECT_ZERO`）、`:1840`（`E_STEP_RED_NOT_TEST` 的触发条件）；
- `src/codist/drawing_artifact.py:157`、`:201`、`:375`（同任务交付物级消费与
  `produces[].step` 的 `run.id` 形状）。

## 必须回答

1. P2-1 是否已准确修正：新文案是否把“非真测试 / 未点名断言”与“`expect_exit=0`”
   分到正确的码；有没有引入新的错误归因。
2. P2-2 是否已准确修正：是否写清“同任务交付物级消费仍须任一有效 `produces[].step`”、
   “`step` 填 `run.id`”、“步骤消费按 `n` 严格早于”；是否与 `drawing_artifact.py` 一致。
3. 回归：C11 新增的四个词项是否只是锁定教学词、没有放宽原有断言；C12 与 review 片是否
   未被改动；两片是否仍 ≤200 行、`_contract_offenders` 是否为空。
4. 是否还有 P0/P1/P2；P3 可只记录。
5. 明确说明没有跑测试套件、没有把 `records=ok` 或关键词命中当语义放行。

## 输出

- 先给 `pass` / `fail` 与 P0/P1/P2/P3 计数；
- 再按 1–5 逐条写，带路径/行号；
- 最后一句：是否建议督导提交。
