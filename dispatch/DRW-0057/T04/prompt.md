# DRW-0057 / T04 施工合同：发布卫生、Q6 核对与教学交付（AC-224）

你是本仓施工 worker。本轮只做 **AC-224 四条**（C-14…C-17），不碰 PRD/图纸/ARCH/账本，不 Git 提交（只允许读 `git log`）。

## 0. 先读

1. `drawings/DRW-0057.rev9.json` 里 `T04` 的 `deliverables` 与 `steps`（C-14…C-17 的命令与断言原文）。
2. PRD 的 **AC-224** 四段原文（`prd/PRD-0001.md`，先把 c1–c4 逐字抄进你的笔记）。
3. 模板与现状：`docs/teaching/M9.json`（教学增量 schema 的样板）、`docs/PROGRESS.md`、`docs/TODO.md`、`README.md`（现在还是 2026-10-21 的开发者口径）、`.gitignore`、`src/codist/plan_render.py`（PROGRESS 生成器）、`src/codist/plan_model.py`。
4. 收口侧消费者：`src/codist/teaching.py` 的 `closure_gaps`（教学债的判据）——你写的 `docs/teaching/M10A.json` 必须能被它判过。

## 1. 写集与行数

| 文件 | 现状 | 约束 |
|---|---:|---|
| `LICENSE` | 不存在 | 新建 |
| `CHANGELOG` | 不存在 | 新建 |
| `docs/teaching/M10A.json` | 不存在 | 新建，schema `codist/teaching@1` |
| `tests/test_m10_hygiene.py` | 不存在 | 新建，类名 `Hygiene`，四条方法名逐字见 §3 |
| `README.md` | 现有 | 改，加安装 + `doctor --preflight` 快速上手 |
| `docs/PROGRESS.md` | 现有 | 改（由生成器产出，别手写编造） |
| `docs/TODO.md` | 现有 | 改（M10A 收尾缺口如实） |
| `.gitignore` | 现有 | 改（`run/` 产物忽略口径） |
| `src/codist/plan_model.py` | 547 行（剩余 0） | **净增 0** |
| `src/codist/plan_render.py` | 290 行 | 可增，≤ 400 |
| `tests/support.py` | 见实测 | 只同步 `EXPECTED_DEBT_TOTAL` / `EXPECTED_DEBT_OUTSTANDING`（C-40） |
| `tests/test_plan_segments.py` | 255 行 | 只加 allowlist/显示登记（C-41） |

**不许动**：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/closure/**`、`src/codist/closure*.py`、`tests/test_plan_segments.py`（那条 allowlist 存量红不在本轮写集，别去改它、也别绕它）。

## 2. 要做的事

### 2.1 c1 发布文件（D 系列）

- `LICENSE`：先看 `README.md`/`AGENTS.md`/`prd/` 里有没有已声明的许可；**没有任何声明就用 MIT**，并在回执里写明"这是我按惯例选的，操作员可一句话更换"。
- `CHANGELOG`：给出版本段（`M9`、`M10A`）与要点，来源只能是 `docs/closure/M9.json`、`dispatch/M10/status.md`、`git log` 的真实内容，不许编。
- `README.md`：加"安装/依赖（Python ≥ 3.12，不假定裸 `python`）"与"`py -X utf8 -m codist.doctor --preflight` 快速上手"，保留原有设计文档索引。

### 2.2 c2 PROGRESS 认收口

`docs/PROGRESS.md` 必须由 `plan_render` 生成，且**只把已验证的 `milestone.closed` 显示为已收口**：没有事件、或只有任务受理（`task.accepted`）都不算已收口。生成器若把"有受理"当收口，就地修（`plan_model.py` 净增 0）。

### 2.3 c3 根目录卫生

正式树根不允许 `.tmp-*`、`*.log` 等临时产物；所有运行产物统一落已被忽略的 `run/`。写一条能构造残留并变红的用例（在临时根里构造，不动真实根）。

### 2.4 c4 Q6 四批提交与首图注册时序

- 用 `git log` 找 M9 收口那四批提交（账本增量 / src+tests / dispatch 证据 / 收口文档+产物），核**标题、实际路径、相对顺序**三样都对得上。
- 时序判据按 AC-224/c4 原文：四批必须在"首图注册"之前，**且不能用 M10 的注册事件代替**（M10 的 `drawing.validated` 不是首图）。
- 手工核对结论写进回执（四批的 SHA + 标题 + 各自触及的顶层路径），用例只断言可机器复核的部分（`git log --format` 输出 + 账本事件 seq 的比较），别把结论写成常量。

### 2.5 两处存量红（图纸 rev10 新增的 C-40 / C-41）

这两条是**发布卫生的一部分：树必须是绿的**。别绕过、别改判据：

- **C-40 评审债计数基线**：`tests/support.py` 的 `EXPECTED_DEBT_TOTAL` 现为 76，而 `reviews/REVIEW-DEBT.json` 真实 81 条 → `tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` 红（`AssertionError: 81 != 76`）。
  - 把 `EXPECTED_DEBT_TOTAL`（以及 `EXPECTED_DEBT_OUTSTANDING`，若它与真实未清列表不一致）同步为真实值；
  - **不许**改成 `>=`、子集、运行时自推导，不许删债表条目；
  - 在 `tests/test_m10_hygiene.py` 里加一条 `test_review_debt_count_matches`（C-40 的机器判据）：用 `review_debt.rows(ROOT)` 的真实枚举与常量对照，失败信息写清两个数；
  - 手动复跑 `{python} -m unittest tests.test_review_debt`，把变绿的原样输出贴进回执（这条命令不进 steps，因为该文件只作为只读消费者登记）。
- **C-41 账本段引用登记**：`tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist` 红，43 处 `current.jsonl` 引用分布在 11 个文件（`tests/test_supervisor_preview.py` 20、`src/codist/supervisor_authority.py` 4、`tests/test_m10_provisional.py` 4、`tests/test_supervisor_authority.py` 4、`tests/test_supervisor_judge.py` 3、`src/codist/supervisor_preview.py` 2、`tests/test_supervisor_adhoc.py` 2、`src/codist/supervisor.py` 1、`src/codist/supervisor_adhoc.py` 1、`src/codist/supervisor_converge.py` 1、`tests/test_m10_runtime.py` 1）。
  - 逐条分类后登记进 `DIRECT_ACCESS_ALLOWLIST`（直接访问段的合法消费者）或 `DISPLAY_REFERENCES`（只按完整行放行的展示文案）；
  - **不许**通配放行、不许删保护断言、不许改这 11 个文件里的引用本身。

### 2.6 教学交付

`docs/teaching/M10A.json`：按 `M9.json` 的 schema 写，`milestone=milestone`、`increments[]` 逐条给 `doc`/`lines`/`changed_lines`/`note`，`rerun` 绑定一次真实冷启动复跑（`dispatch/RUN.../run.json` + 两份证据 + 恰好一份 `gates.log`，格式见 `AGENTS.md`「里程碑收口」）。**没有真实复跑就不要编 run_id**：宁可把 `rerun.review` 记 `not_run` 并把冷启动复跑列为未做的事，等督导安排。

## 3. 用例（类 `Hygiene`，方法名逐字）

1. `test_release_files_present`（C-14）：`LICENSE`、`CHANGELOG` 齐全，README 有安装与 `doctor --preflight` 快速上手。
2. `test_progress_recognizes_closed`（C-15）：对隔离账本用真实 PROGRESS 生成器；已验证 `milestone.closed` 才显示已收口，无事件或只有任务受理不误判。反例 `E_FIELD_OUT_OF_RANGE`。
3. `test_root_clean`（C-16）：正式树根无 `.tmp-*`/`.log`，构造残留则红，产物落 `run/`。
4. `test_q6_four_commits_precede_first_drawing_registration`（C-17）：四批标题/实际路径/时序均匹配，缺一或用 M10 注册代替则拒。
5. `test_review_debt_count_matches`（C-40）：`EXPECTED_DEBT_TOTAL` 与 `review_debt.rows(ROOT)` 的真实条数一致（当前 81），`EXPECTED_DEBT_OUTSTANDING` 与真实未清列表一致；失败信息同时打印两个数。
6. C-41 不加新方法：直接让 `tests.test_plan_segments` 整类变绿即可（登记在 `tests/test_plan_segments.py` 的 allowlist 里）。

夹具纪律：真实写入只落临时根（`tempfile`），不读真实 `ledger/current.jsonl` 做写入夹具；日期断言显式带偏移；本机 UTC-5 下也要成立。

## 4. 必须自证（命令 + 退出码 + 关键输出）

1. `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_release_files_present` → 0（C-14）
2. `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_progress_recognizes_closed` → 0（C-15）
3. `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_root_clean` → 0（C-16）
4. `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_q6_four_commits_precede_first_drawing_registration` → 0（C-17）
5. `{python} -m unittest tests.test_m10_hygiene.Hygiene.test_review_debt_count_matches` → 0（C-40），并附手动复跑 `{python} -m unittest tests.test_review_debt` 的全绿输出
6. `{python} -m unittest tests.test_plan_segments` → 0（C-41）
5. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
6. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
7. `py -X utf8 -m codist.arch headroom` → 写集内文件不得负剩余；`plan_model.py` 必须仍是 547 行

## 5. 停止线

- 需要改 PRD/AC 判据、`tests/test_plan_segments.py`、账本或 `docs/closure/**` → 停手上呈。
- 冷启动复跑没有真实证据 → 不许编 `rerun`；写 `not_run` 并在回执单列"未交付项"。
- 其余不许停：四条用例红了就修实现或夹具，直到全绿再写回执。

## 6. 评审与回执

- `dispatch/DRW-0057/T04/review-task-r1.md`（只读、不跑测试套件），自己发起：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T04/review-task-r1.md --out dispatch/DRW-0057/T04/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `blocked.md`；P0/P1 修完再来一轮。
- 回执 `dispatch/DRW-0057/T04/report.md`：首行 `STATUS: done`；四条逐条"改在哪 → 满足哪条 cN → 哪条反例杀死哪个变异"；贴七条命令；给许可证选择与教学复跑状态的明确说明。
