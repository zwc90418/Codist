# T05 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T05，不要顺手做 T03/T06/T07。

## 0. 开工前

1. `python -V` 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **334 条通过**、退出 0。
3. 合同以本提示为准；与 `drawings/DRW-0001.md` rev21 / `.rev21.json` 的 T05 段冲突时按第 9 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖。

## 1. 任务身份

- 图纸 `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`；PRD `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务 `T05`「越界判定与 import_only」，`kind = build`，`depends_on = [T01]`
- traces：REQ-51；AC-67
- 入口：`EP-05` `python -m codist.scope_drift check --diff PATH --drawing PATH --task TASK_ID [--root PATH]`，超时 30s
- 接线：`W-11` `EP-05 → scope_drift#check`：`import-only.diff` 退 0，`impl-line.diff` 退 2 且首行点名 `E_SCOPE_DRIFT` 与行号

## 2. 权限与边界

- `authority_of`：`scope_drift#check`。
- 可改/新增：`src/codist/scope_drift.py`（新建）、`tests/test_scope_drift.py`、`tests/fixtures/scope-drift/`。
- **不改**：`ledger*.py`、`plan*.py`、`prd*.py`、`drawing*.py`、`milestones.py`、`_ledger_recover.py`、`dsh_bridge.py`。
- 不改 `drawings/`、`prd/`、`docs/`、真实账本；不跑 `git`；不读工作区真实 git 状态；不写任何文件（除自己的交付物）。
- 不 import `codist.ledger`；不写账本/图纸/派生文件。

## 3. 交付物（rev21 原样）

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `codist.scope_drift check` | 参数 `--diff PATH --drawing PATH --task TASK_ID [--root PATH]`。按下面五条规则逐文件判一次、命中即止；其余报 `E_SCOPE_DRIFT` 并点名文件与行号；退出码 0/2/3 = 全绿 / drift / 参数错；按 `(path, 行号, code)` 排序；不读 git |
| `D-02` | `src/codist/scope_drift.py` | `parse_diff(text)` → 被改文件与变更行（支持多个 `diff --git` 段）；`judge(...)` → findings，纯函数；CLI 只做 argv 与退出码。两个拒绝码在模块内 `SCOPE_CODES` 闭集（`E_SCOPE_DRIFT` / `E_SCOPE_DECL_INVALID`），每个带 fix；`import_only` 形状非法（非数组/非字符串/空串/绝对路径/含 `..`）报 `E_SCOPE_DECL_INVALID`。图纸机器块用 `codist.drawing_parse.parse_document` 解析；不 import `codist.ledger`，不写文件 |
| `D-03` | `tests/fixtures/scope-drift/` | 三个 unified diff：`import-only.diff` 只改 `src/codist/drawing.py` 的一行 import；`impl-line.diff` 改同一文件的一行实现；`undeclared.diff` 改 `src/codist/prd_checks.py` 一行（该文件不属于任何模块，也不在 import_only 里） |
| `D-04` | `tests/test_scope_drift.py` | AC-67 的十条收据（见第 5 节） |

## 4. 越界判定五条规则（rev21 正文）

对 diff 里的每个被改文件，按顺序判一次，命中即止：

1. **forbidden**：文件命中图纸 `forbidden`（`.git/**`、`drawings/**`、`prd/**`）→ `E_SCOPE_DRIFT`。
2. **新增文件**：`--- /dev/null` 的新文件放行；但 `prd/**` 下的新增文件不放行（仍报）。
3. **模块路径**：文件等于某模块 `path_prefix`，且该模块是本任务 `authority_of` 里的模块，**或**与本任务某条 authority 符号直接相连那条边的另一端模块。rev21 明确按**符号**判，不按文件判；T01 的 `drawing.py`/`milestones.py` 不因 W-18/W-19 被整文件认领。
4. **测试文件**：`tests/test_<模块>_*.py` 按**最长模块名前缀**认；`tests/test_ledger.py` 归 `ledger`（T01 的 authority），不是 `ledger_store`。拿 T02 的声明判 `test_ledger.py` 必须报。
5. **import_only**：文件在 `declarations.import_only` 里，且**每一处变更行都是完整的单行 import 语句**（`from ... import ...` 或 `import ...`）。出现任何一行实现改动就报，文案写“已声明 import_only 却改了实现行”。**跨行（括号续行）一律视为不可证明**：报，不猜。

删除文件不算声明：`deleted file mode` 一律报 `E_SCOPE_DRIFT`（除非它同时命中 forbidden，仍报）。

`import_only` 自身形状非法（非数组 / 非字符串 / 空串 / 绝对路径 / 含 `..`）报 `E_SCOPE_DECL_INVALID`；`import_only` 里出现 forbidden 路径也报（用 `E_SCOPE_DECL_INVALID` 或 `E_SCOPE_DRIFT` 均可，但必须在测试里固定并点名）。

## 5. 十条测试（AC-67 收据）

`tests/test_scope_drift.py` 至少覆盖：

1. 只改 import 行放行（`import-only.diff`，T01，0）；
2. `import_only` 文件出现实现行 → 报并点名文件与行号（`impl-line.diff`）；
3. 未声明文件（`src/codist/prd_checks.py`）→ 报（`undeclared.diff`）；
4. `tests/test_ledger.py`（ledger 属 T01）放行；
5. 新增文件放行，但 `prd/**` 下的新增文件不放行；
6. 跨行 import（括号续行）→ 不可证明，报；
7. `import_only` 里出现 forbidden 路径 → 报；
8. 删除文件 → 报；
9. 拿 T02 的声明判 `tests/test_ledger.py` → 报（模块名精确/最长前缀，不是“前缀能沾上就放”）；
10. `SCOPE_CODES` 恰好 2 个且都有非空 `fix`。

另外：同一份 diff 跑两次，stdout 逐字相同（排序确定、无时间戳、无绝对路径）；`judge`/`parse_diff` 纯函数。

## 6. 步骤

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-01` | 写十条断言测试与三个夹具 diff（先红） | `python -m unittest tests.test_scope_drift` | 1 |
| 2 | `C-02` | 实现判定与 CLI，先拿 import-only 夹具验放行 | `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| 3 | `C-03` | 复跑测试（含 impl-line 拒绝） | `python -m unittest tests.test_scope_drift` | 0 |
| 4 | `C-04` | 拿未声明文件 diff 再验拒绝 | `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` | 2 |
| 5 | `C-05` | 全量回归 | `python -m unittest discover -s tests -t .` | 0 |

补充：
- `C-01` 红必须来自 `codist.scope_drift` 不存在/行为未实现，不是测试语法错。
- `C-02` 的 0 必须与 `C-04` 的 2 成对；`impl-line.diff` 的 2 必须首行含 `E_SCOPE_DRIFT` 且点名行号。
- 读图纸用 `drawing_parse`；不要调用 `codist.drawing check`（那是 T06 的入口）。
- `--task T01` 时从图纸 T01 的 `declarations` 取 `import_only`/`authority_of`；测试 T02 声明时直接构造 task 字典或临时图纸，不写仓库。

## 7. 收尾

1. 删除测试产生的 `.lock`/临时文件。
2. 跑并记录：
   - `python -m unittest discover -s tests -t .`（0，条数）
   - `python -m unittest tests.test_scope_drift`（0）
   - `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01`（0）
   - `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/impl-line.diff --drawing drawings/DRW-0001.md --task T01`（2，首行 `E_SCOPE_DRIFT` + 行号）
   - `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01`（2）
   - `python -m codist.scope_drift check --diff nope.diff --drawing drawings/DRW-0001.md --task T01`（3，参数/输入错）
3. 回执写到执行器 `-o` 文件：结论、步骤表、D-01..D-04、X-01..X-03、十条断言、改动清单、测试条数、风险；最后一行 `T05 回执结束。`

## 8. 确定性 / 禁止

- 输出按 `(path, 行号, code)` 排序；不取时间、不写绝对路径、不打印主机名。
- 不读 git，不写账本/图纸/任何文件；`--diff` 不存在 → 退出 3，不抛 traceback。
- 不用 `|| true` / `; echo` 伪造退出码。

## 9. 纪律

遇合同缺口/歧义：只写 `propose(repair | fix-only | continue)` + 证据，然后停；不要改图纸/PRD 绕过。完成后不要自评 accepted。
