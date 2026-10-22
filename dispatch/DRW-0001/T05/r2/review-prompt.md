# 独立评审：DRW-0001 rev21 / T05

你是独立评审者。仓库根。只读审查，不要修改文件、不要 git 写操作、不要 commit、不要安装依赖。

## 输入

- `drawings/DRW-0001.md` rev21 T05 段 / `dispatch/DRW-0001/T05/r1/prompt.md`、`r2/prompt.md`
- worker 回执：`dispatch/DRW-0001/T05/r2/worker.md`（不要相信，自己跑）
- 改动：`src/codist/scope_drift.py`、`tests/test_scope_drift.py`、`tests/fixtures/scope-drift/*.diff`

## 合同

- D-01 `codist.scope_drift check --diff --drawing --task [--root]`；退出 0/2/3；按 `(path,行号,code)` 排序；不读 git。
- D-02 `parse_diff` 支持多 `diff --git` 段；`judge` 纯函数；`SCOPE_CODES` 恰好 `E_SCOPE_DRIFT` / `E_SCOPE_DECL_INVALID`，都有 fix；import_only 形状非法报 DECL_INVALID；不 import `codist.ledger`，不写文件。
- D-03 三个夹具 diff；D-04 十条 AC-67 收据。
- 越界五条：forbidden 先判；新增文件放行但 `prd/**` 不放；模块路径按 authority 符号**出边**（W-18/W-19 入边不得认领 `drawing.py`/`milestones.py`）；测试文件按最长模块前缀；import_only 逐行单行 import，跨行不可证明；删除文件一律报。
- 关键：`impl-line.diff`（改 `src/codist/drawing.py` 实现行）必须 2；`import-only.diff` 必须 0；`undeclared.diff` 必须 2。

## 自跑（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，364 条左右）
- `python -m unittest tests.test_scope_drift`（0，30 条左右）
- `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01`（0）
- `... impl-line.diff ...`（2，首行 `E_SCOPE_DRIFT src/codist/drawing.py:80`）
- `... undeclared.diff ...`（2）
- `... nope.diff ...`（3，无 Traceback）
- 同一 `impl-line.diff` 跑两次，stdout 逐字相同；无绝对路径/主机名。

## 重点判断

1. 规则③是否**只沿 authority 符号出边**；W-18/W-19 入边**没有**认领 `drawing`/`milestones`；`impl-line.diff` 不能变 0。
2. import_only 是否逐行判完整单行 import；跨行（括号续行）是否报；`import_only` 优先级是否高于模块/测试规则。
3. forbidden 是否先于一切；新增文件是否放行但 `prd/**` 不放；删除文件是否一律报；重命名是否源/目标都查。
4. 测试文件最长模块前缀是否正确；T02 声明判 `tests/test_ledger.py` 是否报。
5. `parse_diff` 是否支持多文件/多 hunk/带上下文/带行号；畸形 diff 是否 3 而不是静默放行。
6. `SCOPE_CODES` 是否恰好 2 个且 fix 非空；`scope_drift` 是否 import `codist.ledger`/读 git/写文件。
7. 测试是否空断言、只断退出码、或把 `impl-line` 的 0 当通过；夹具是否真能成对（0/2）。
8. 已知 T01/T02/T04 债务不重复当阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别；每条指到具体文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行，表格优先。
