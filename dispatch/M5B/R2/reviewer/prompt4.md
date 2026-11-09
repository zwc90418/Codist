# 评审任务：DRW-0017 / M5B R2（第 4 轮，只验 RV-05 / RV-06）

独立评审（codex `gpt-6-astra`, reasoning high）。只读，只写
`reviews/DRW-0017.rev1.review.r4.json` 与 `.md`。不要改代码/测试/图纸/账本/文档。

前情：r3 结论 fail，仅剩 RV-05、RV-06 两条 p0（RV-14 由督导处置）。修复指令
`dispatch/M5B/R2/T01/decision4.md`；收据 `dispatch/M5B/R2/T01/receipt.md` 的“第 3 轮评审处置”。

## 只验这两条（给 fixed / not_fixed / partially_fixed + 复现）

**RV-05**
1. red 步骤 `run.expect_exit = 0` → 必须报 `E_STEP_INTENT`（path 指到 run/expect_exit）；
   `E_RED_EXPECT_ZERO` 若仍存在只能作附加，不能替代。
2. green 的 `expect` 反引号内容为 `` `ok` `` 这类无路径/扩展名/断言/退出码形状的单词 → 必须拒。
3. 两者都要在**真实** `drawing.check_file(stage='full')` 下成立（不是只调 `check_steps`）。

**RV-06**
1. created 覆盖尚不存在的 `tests/` 文件 → 通过。
2. 文件存在但被引用方法不存在 → 拒。
3. `produces kind=test` 指向 `src/` 路径（created 只覆盖另一个 tests 文件）→ 必须拒。
4. 既无 created 又无文件 → 拒。

## 顺带确认（不重开旧账）

- `py -m unittest` 2467 OK；`drawing check --stage full drawings/DRW-0017.md` 0 block；
  `arch check arch/ARCH-0001.md` 0 block。
- 本轮只新增了 `tests/test_drawing_codes_have_fix.py` 的一条 RV-13 断言；确认不是放宽。
- 没有别的 p0/p1 回归；若发现新 p0/p1，照常开新 finding。

## 输出

`r4.json` 形状同 r3（`previous` = r3，`dispositions` 含 RV-05/06/14），
`artifact.hash` 仍 `fb9ca244…`。`conclusion`：p0/p1 为 0 才 pass；p2 给 owner/到期。
`r4.md` 结论先行。若通过，请在 md 末尾写一句“可进入 M5B 收口”。
