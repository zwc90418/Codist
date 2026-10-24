# DRW-0002 / T03 收据：裁决留痕（五段记录）

合同：`drawings/DRW-0002.md` rev14（`drawing_hash 953991a6…`，账本 seq 60，钉 PRD-0001 rev11）。
基线：开工时 `git rev-parse HEAD` = `aa9729b`；督导随后提交派工记录 `65859bb`（只含
`dispatch/DRW-0002/T03/`），自审因此改用 `65859bb` 作基线（派工时 HEAD），见「自审」一节。
环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。

| C | 命令 | 退出码 | 输出摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_decision_record` | 0 | `Ran 22 tests in 0.043s` / `OK` |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass`；本图 22 条记录逐条过 `decision#check`；账本事件 **60 → 60（+0）**，`DRW-0002` rev14 的 `drawing.validated` 仍为 1 条 |
| C-03 | `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 | `pass`；`git status --porcelain` 前后逐字相同（无新增/改动）；同一命令对缺 `owner` 夹具只报 `E_DECISION_INCOMPLETE`、**不报** `E_CHECK_MISSING`，证明 `register_check` 只在 full 跑 |
