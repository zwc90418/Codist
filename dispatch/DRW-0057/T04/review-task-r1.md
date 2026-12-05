# DRW-0057 / T04 独立只读评审任务（r1）

你是只读代码评审者（`gpt-6.2-astra` / high）。**只读检查，不得修改任何文件，不得运行测试套件**（所有命令结果已在下方给出；你只需读源码、测试、图纸与文档做静态核查与反例推演）。

## 1. 评审范围与合同

任务：`drawings/DRW-0057.rev10.json` 的 `T04`（AC-224 四条 c1–c4 + C-40 评审债基线 + C-41 `current.jsonl` 引用登记 + 教学交付 `docs/teaching/M10A.json`）。

允许写集（12 文件）：
- 新建：`LICENSE`、`CHANGELOG`、`docs/teaching/M10A.json`、`tests/test_m10_hygiene.py`
- 修改：`README.md`、`docs/PROGRESS.md`、`docs/TODO.md`、`.gitignore`、`src/codist/plan_model.py`（实测 547 行，净增 0）、`src/codist/plan_render.py`（实测 356 行 ≤ 400）、`tests/support.py`（C-40）、`tests/test_plan_segments.py`（C-41）
- 另：清理仓库根 590 项未跟踪且已被 `.gitignore` 忽略的 `.tmp-*`/`*.log` 残留至 `run/legacy-root-tmp/`。
- 保护区零触碰：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/closure/**`、`src/codist/closure*.py`、`tests/test_review_debt.py`。

## 2. 本轮实测结果（已执行，勿重跑套件）

- `tests.test_m10_hygiene`（5 条：C-14/C-15/C-16/C-17/C-40）：5/5 OK，exit 0
- `tests.test_review_debt`（C-40 消费者）：11/11 OK，exit 0
- `tests.test_plan_segments`（C-41）：11/11 OK，exit 0
- `tests.test_plan` + `tests.test_plan_report` + `tests.test_m5_progress`：43/43 OK，exit 0
- `codist.plan --check`：exit 0（`docs/PROGRESS.md` 与派生结果逐字节一致）
- `codist.drawing check drawings/DRW-0057.md --root . --stage list`：`pass`，exit 0
- `codist.arch check arch/ARCH-0001.md`：exit 0（仅存量 `W_ARCH_BUDGET_UNCALIBRATED`）
- `codist.arch headroom`：`plan_model.py` 547 行（`remaining: 0`）、`plan_render.py` 356 行（≤ 400）
- `teaching.closure_gaps(ROOT, "M10A")`：无 `E_TEACHING_MISSING`、无 `/increments` 问题；仅诚实暴露缺失的冷启动复跑三字段（`run_id`/`wall_hits`/`record`）与开放债 `M10A-COLDSTART-PENDING`（按合同停止线不编造 `rerun`）。

## 3. 请逐项重点核查（三透镜：biz / break / arch）

1. **c1 发布文件**：`LICENSE`（MIT，仓内无原许可声明）、`CHANGELOG`（0.1.0 边界、M10A、M9 均取自真实产物与 git log，无编造）、`README.md`（Python ≥ 3.12、`pip install -e .`、`doctor --preflight` 快速上手且保留原设计索引）、`docs/TODO.md`（M10A 收尾缺口如实）。
2. **c2 PROGRESS 认收口与 W-04**：
   - `src/codist/plan_model.py`（547 行，净增 0，无循环依赖、无墙钟）与 `src/codist/plan_render.py::render_closed_milestone`（356 行，与 `DRW-0057` W-04 符号一致）。
   - 仅已验证的 `milestone.closed`（11 键封套、`v==1`、`actor.role=="validator"`、合法 payload、`object` 一致、`prev_hash` 连续、`envelope_hash` 一致）可显示「已收口」。
   - 无事件、只有全部 `task.accepted`、或仅在 `plan.milestones.json` 手写 `"status":"已收口"` 均不得放行；无效 `milestone.closed` 在生产者侧与 `render_closed_milestone`/CLI 侧均以 `E_FIELD_OUT_OF_RANGE`（退出 2）拒绝。
   - 检查是否存在绕过、漏校验、对既有 fixture（`tests/fixtures/plan/clean`）破坏或引入循环导入/墙钟调用。
3. **c3 仓根卫生**：正式仓根无 `.tmp-*`/`*.log`，`.gitignore` 忽略 `run/`，`test_root_clean` 仅在临时目录构造残留变红、落 `run/` 变绿且不动真实根。
4. **c4 Q6 四批提交与时序**：`tests/test_m10_hygiene.py::Hygiene.test_q6_four_commits_precede_first_drawing_registration` 是否真的从 git 历史与账本事件验证了 `511a7d14` / `11ced7f9` / `87e85b7c` / `542d4bb3` 的标题、路径、严格祖先序、带时区偏移时间（UTC-5 兼容）与 `11ced7f9` 账本 seq（1297）< `DRW-0048 rev1` 注册 seq（1308），且反例真正杀死缺批、M10 批次替换、乱序、缺路径、用 `DRW-0057` 代替首图与 seq 倒置。
5. **C-40 / C-41**：
   - `tests/support.py` 是否精确对齐 81 / 51（未改债表、未改 `>=`/子集/运行时自推导），`test_review_debt_count_matches` 失败信息是否同时打印两个数。
   - `tests/test_plan_segments.py` 的 11 个文件 / 43 处分类是否合理且最窄（5 个 `src/` 文件与 3 个非直读测试文件全部走逐行 `DISPLAY_REFERENCES`，仅 3 个临时根直读写测试进 `DIRECT_ACCESS_ALLOWLIST`），未放通配、未删断言、未改原 11 个文件。
6. **教学交付 `docs/teaching/M10A.json`**：`increments[]` 行范围是否真实对齐 `README.md`、`CHANGELOG`、`docs/TODO.md`；在无真实冷启动复跑时诚实记 `not_run` 与开放债是否符合停止线。

## 4. 输出格式

请给出明确 `verdict: pass` 或 `verdict: fail`，并按 `P0 / P1 / P2 / P3` 列出所有 findings（附精确文件路径与行号、反例与修复建议）；若无缺陷请明确写 `P0=0 / P1=0 / P2=0 / P3=0` 与 `verdict: pass`。
