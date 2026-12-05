# A2-1r5：交付物推导必须与执行器同语义（只改一个函数 + 两个用例）

复评 r2（`dispatch/A2-DRW-0009/review-r2.md`）结论 **fail**、1 条，A2-R1-02 判已修好。剩下这条是对的：

`_deliverable_path` 用 `shlex.split` 解析命令，会**先吃掉反斜杠**：`{python} -m unittest tests\test_x`
得到模块 `teststest_x` → 产出 `tests/teststest_x.py`（不存在的路径），且**不报缺口**。而正式执行器
（`src/codist/closure.py:238` 的 `_argv`）用的是 `cmd.split()`，不做转义。

## 只改两处

1. `src/codist/scaffold_model.py` 的 `_deliverable_path`：
   - 解析改用 `command.split()`（与 `closure._argv` 同语义），不要 `shlex`，不要做任何转义/去引号；
   - 之后的模块名校验不变（`[A-Za-z_]\w*(\.[A-Za-z_]\w*)*`、四段命令、`tests.<name>` 取前两段）；
   - 含引号、含反斜杠、含 `\t` 之类的 token 一律落到 `deliverable_gaps`，**不许**产出路径。
2. `tests/test_scaffold_gate.py`：
   - 现有那条「带引号参数」的预期改成**缺口**（因为执行器会把引号一起当模块名，跑不起来）；
   - 新增反例：`{python} -m unittest tests\test_x` → 断言 `deliverables` 不存在、`deliverable_gaps` 是该 AC 的缺口。

## 收尾（同前几轮）

- 重跑 `run/dryrun/*.out`、`run/negatives/*.out`、两份 summary、`run/01-check-list.out`、`run/02-target-tests.out`、
  `run/facts.json`；更新 `dispatch/DRW-0009/dry-run.md` 的 rev3 段（新 `drawing_hash` 前缀；rev1/rev2 的 867 字节不许动）。
- `drawing check --stage list drawings/DRW-0009.md` 只剩 `E_PLACEHOLDER_MISSING`。
- 更新 `receipt.md`（加 A2-R1-01 复评第二轮的处置）与 `report.md`（`STATUS: done`、退出码、新 `drawing_hash`、
  新 md sha256 与字节数）。
- **不要签字**（我重签）；不要注册仓库、不要 Git、不要跑全量、不要起评审。
