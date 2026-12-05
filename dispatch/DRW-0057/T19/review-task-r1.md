# DRW-0057 / T19 独立代码评审委托（R1，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

## 评审范围（T19 写集，共 2 个文件）

请逐一阅读并严格审查以下文件及本轮具体改动点（说明：工作区中可能带有前序 T18 等尚未提交的改动，本次评审仅核对 T19 改动与 T19 合同遵守情况）：

1. `src/codist/closure.py`（1500 行，净增 +1，合同上限 ≤ +5，棘轮上限 1500 余量 0）：
   - `_collect`（L1166-1167）：在 `ledger_store._waiver_tree(root, waiver=False, copy_to=staged)` 建好 staged 树之后，仅当源树 `root / "run"` 为真实目录（非 symlink、非 junction、`is_dir()` 为真）时，在 staged 树补建空目录 `(staged / "run").mkdir(parents=True, exist_ok=True)`，并附一行注释说明理由（staged 镜像源树 `run/` 空目录，不复制内容、不进输入身份，使“run/ 必须存在”的卫生判据在收口环境可判）。
   - L1190：将 `_collect` 与 `_collect_fixed` 间空行由 2 行收为 1 行，以保证总行数 ≤ 1500（不越过棘轮余量）。
2. `tests/test_closure_evidence_boundary.py`（227 行，净增 +40，合同上限 ≤ +40，仅新增用例、未修改既有 3 条用例）：
   - 新增 `ClosureEvidenceBoundary.test_staged_tree_mirrors_run_dir`（L185-223）：
     - 正例：源树 `root/run/` 存在且内含历史文件（`run/legacy.log`、`run/sub/old.txt`）时，实跑 `closure._collect(root, "M1", ...)`，在 staged 内实跑子进程 unittest 断言 `staged/run` 为真实空目录（非 symlink/junction、`iterdir()` 为空，未复制历史文件），向 `staged/run/ephemeral.log` 写入后 `_collect` 仍无漂移且不污染 `root/run/`；通过 `spy_fixed` 断言 `_waiver_tree(staged, waiver=False)` 执行前后均排除 `run/`、与 `base_tree` 完全一致、`waiver_snapshot.diff` 为空、执行前后 `identity_digest` 及 `with_run["input_snapshot"]` 均等于 `base_digest`。
     - 反例：删除源树 `root/run/` 后再实跑 `closure._collect`，子进程 unittest 断言 `staged/run` 不存在（不凭空伪造目录掩盖真实缺 `run/` 回归），且 `without_run["input_snapshot"]` 仍等于 `base_digest`。

对照基准：
- `dispatch/DRW-0057/T19/prompt.md`（T19 施工合同）
- `drawings/DRW-0057.md`（rev12，T19、EP-16、W-16）
- `tests/test_m10_hygiene.py`（未修改，供核对 C-16 / `test_root_clean`）
- `src/codist/waiver_snapshot.py` 与 `src/codist/ledger_store.py`（未修改，供核对 `EXCLUDED_TOP` 与 `_waiver_tree`）

## 重点追问清单（必须逐条正面回答）

1. **为什么不是改 `tests/test_m10_hygiene.py`，而是修 staged 树镜像 `run/`？**
   - 该修复是否在不削弱 C-16 断言的前提下解决了 `AC-224/c3` 在 staged 中的环境形状缺失？
2. **是否真的只镜像空目录且不掩盖缺失 `run/` 的真实回归？**
   - 当源树 `root/run` 不存在、为普通文件、或为 symlink/junction 时，`_collect` 是否拒绝在 staged 伪造 `run/`？
   - 当源树 `root/run` 为真实目录且含大量历史文件时，是否只建空目录、绝不复制任何历史内容？
3. **输入身份与漂移检测是否完全不受影响？**
   - `run/` 是否仍由 `waiver_snapshot.EXCLUDED_TOP` 排除，不进入 `before_files`、不改变 `input_snapshot`、不触发 `check_id()` 或 `_collect` 复扫漂移？
   - 是否存在任何 `OSError` / 大小写碰撞（Windows 下 `run` vs `RUN` 文件或目录）/ 临时目录清理问题？
4. **测试真实性与写集/行数遵守**：
   - `test_staged_tree_mirrors_run_dir` 是否真实走完 `closure._collect` 与子进程执行（而非 mock 跳过）、覆盖“空 `run/` / 历史文件不复制 / `_waiver_tree` 排除与摘要不变 / 源树缺 `run/` 时不伪造”四件事？
   - 是否严格遵守写集与禁区（仅改动 `src/codist/closure.py` 与 `tests/test_closure_evidence_boundary.py`，未碰 `tests/test_m10_hygiene.py`、`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/` 等；`closure.py` 净增 +1 ≤ 5 且总行数 1500 ≤ 1500；`test_closure_evidence_boundary.py` 净增 +40 ≤ 40 且仅新增用例）？

## 输出格式要求

请严格输出：
- 首段给出明确结论：`verdict: pass` 或 `verdict: fail`（仅在零 P0 且零 P1、且无阻断级 P2 时给 `pass`）。
- 逐条回答上述 4 个重点追问。
- 按 `P0` / `P1` / `P2` 列出所有发现（每条给精确 `file:line`、复现路径与修复建议；无则写 `无`）。
