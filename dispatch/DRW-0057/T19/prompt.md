# DRW-0057 / T19 施工合同：收口 staged 树保留空 run/（AC-224/c3 的环境形状修复）

你是本仓施工 worker。这是收口前最后一条修复，**只做一件事**；写集见 §1，不碰 PRD/图纸/ARCH/账本，不 Git。

## 0. 事实

`closure check M10A` 从 63 缺口收敛到 **2 条**，都是 `AC-224/c3`（`tests.test_m10_hygiene.Hygiene.test_root_clean`）：

- 收口把工作树复制成 staged 副本时，`waiver_snapshot.EXCLUDED_TOP` 排除了 `run/`；
- 而该用例断言"临时产物统一目录 run/ 应存在"——于是在 staged 里必红（`AssertionError: False is not true : 临时产物统一目录 run/ 应存在`）。
- 这是**环境形状缺失**，不是仓根脏（真实仓根无 `.tmp-*`/`*.log`，`run/legacy-root-tmp/` 已收纳 590 项历史残留）。

## 1. 写集与行数

| 文件 | 现状 | 上限 |
|---|---:|---:|
| `src/codist/closure.py` | 1499 | 净增 ≤ 5 |
| `tests/test_closure_evidence_boundary.py` | 187 | 只许新增用例，≤ +40 |

**不许动**：`tests/test_m10_hygiene.py`（禁止改 C-16 断言将就环境）、`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/`、其它源码与测试。

## 2. 要做的事

1. 在 `closure._collect` 建好 staged 之后，补一个空目录 `staged/run/`（`mkdir(parents=True, exist_ok=True)`）。
   - **不复制** `run/` 里的任何内容；
   - `run/` 仍被 `_waiver_tree` 排除，**不进** `before_files`／输入身份／漂移比对；
   - 写一行注释说明理由（staged 要镜像源树形状，否则"run/ 必须存在"的卫生判据在收口环境不可判）。
2. 在 `tests/test_closure_evidence_boundary.py` 的 `ClosureEvidenceBoundary` 类里新增
   `test_staged_tree_mirrors_run_dir`：
   - 断言 staged 树里存在空 `run/`；
   - 断言 `_waiver_tree` 对 staged 的遍历仍然排除 `run/`（身份摘要与 `before/after` 摘要不因它变化）；
   - 断言不会把 `run/` 里的历史文件复制进 staged。

## 3. 必须自证（命令 + 退出码 + 输出贴进 report）

1. C-51 `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_release_files_present` → 0
2. C-52 `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_progress_recognizes_closed` → 0
3. C-53 `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_root_clean` → 0
4. C-54 `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_q6_four_commits_precede_first_drawing_registration` → 0
5. C-55 `{python} -m unittest tests.test_closure_evidence_boundary.ClosureEvidenceBoundary` → 0
6. 回归 `{python} -m unittest tests.test_m10_debt tests.test_gate_decoupling` → 0
7. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
8. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 0
9. `py -X utf8 -m codist.arch headroom` → 写集内无负剩余

## 4. 停止线

- 需要改 `tests/test_m10_hygiene.py`、把 `run/` 计入身份、或复制 `run/` 内容 → 停手。
- 写集外文件 → 停手。
- 其余不许停，直到 9 条命令全绿再写回执。

## 5. 评审与回执

- `dispatch/DRW-0057/T19/review-task-r1.md`（只读、不跑测试套件），自己发起：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T19/review-task-r1.md --out dispatch/DRW-0057/T19/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `blocked.md`。
- 回执 `dispatch/DRW-0057/T19/report.md`：首行 `STATUS: done`；写清"为什么不是改测试"；贴 9 条命令与行数。
