# A2-1r4：把交付物推导规则收紧一格（只改规则与一个用例）

上一轮方向对：生成器现在按 AC 派生交付物，23/24 个任务有交付物、1 个 `deliverable_gaps`，路径全是 `tests/*.py`。
但 `_deliverable_path` 有一处**会静默产出错路径**：它接受任意点号模块名，`module.replace(".", "/")` 对
`tests.test_x.TestClass.test_method` 会给出 `tests/test_x/TestClass/test_method.py`（不存在的路径）。

## 只改两处

1. `src/codist/scaffold_model.py` 的 `_deliverable_path`：模块名只取**模块级**——
   - 若以 `tests.` 开头：取前两段 `tests.<name>` → `tests/<name>.py`（后面的类/方法段忽略）；
   - 若只有一段：前缀 `tests.` 后同上；
   - 其它形态（`discover`、少于一段、含非法字符、非 `python -m unittest` 四段命令）仍然返回 `None`（进 `deliverable_gaps`）。
2. `tests/test_scaffold_gate.py` 新增一个用例：给 `propose` 一份 AC 的 `verify.cmd` 为
   `{python} -m unittest tests.test_x.TestClass.test_method`，断言交付物是 `tests/test_x.py`（不是带类/方法的路径）；
   再给一份 `{python} -m unittest discover -s tests` 的 AC，断言它进 `deliverable_gaps`。

## 收尾（同上一轮）

- 重跑 `run/dryrun/*.out`、`run/negatives/*.out`、两份 summary、`run/01-check-list.out`、`run/02-target-tests.out`、
  `run/facts.json`；更新 `dispatch/DRW-0009/dry-run.md` 的 rev3 段（新 `drawing_hash` 前缀，rev1/rev2 字节不动）。
- `drawing check --stage list drawings/DRW-0009.md` 只剩 `E_PLACEHOLDER_MISSING`。
- 更新 `receipt.md`（加这一行）与 `report.md`（`STATUS: done`、退出码、新 `drawing_hash`、md sha256 与字节数）。
- **不要签字**（我重签）；不要注册仓库、不要 Git、不要跑全量、不要起评审。
