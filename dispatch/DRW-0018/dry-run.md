# DRW-0018 注册干跑（rev3 / repair amend）

- 图纸：DRW-0018 rev3，drawing_hash 前 8 位 `48d897b7`
- 缺口 1（D-02/D-04/D-06 指向未声明的测试文件）→ 已处置：统一到 `tests/test_m5c_rules.py`，与 steps 的 C-01…C-15 一致。
- 缺口 2（REQ-124 的 tech 显式声明无处可写）→ 已处置：新增 `drawing_schema.py` 的 tech 字段交付（D-08）与 W-04 接线。
- 缺口 3（wiring e2e 指向不存在的模块）→ 已处置：W-01…W-03 改为 `tests.test_m5c_rules.<Class>`。
- 缺口 4（REQ-124/125 会让 M5B 的 TechSubset / CreatedCoverage 旧口径测试转红）
  → 已处置：T01/D-09、T02/D-10 声明迁移 `tests/test_m5b_checks.py`。
- 评审：注册前先落占位债。

## rev4 干跑

- 图纸：DRW-0018 rev4，`codist/drawing@7`；drawing_hash 前 8 位 `98fcdcac`。
- 干跑范围：T01/T02/T03 全部 20 个步骤命令；`--stage list` 在仓库内只读自检，`--stage full` 只在 `%TEMP%\codist-drw18-full` 隔离副本里执行（输出见 `dispatch/A1-DRW-0018/run/04-full-copy.out`，`EXIT=0 pass`）。
- 本记录绑定 rev4 与 `98fcdcac`：同一 drawing_hash 的复跑才有意义。
- 逐步骤原始输出：`dispatch/A1-DRW-0018/run/steps.json`；复跑脚本：`dispatch/A1-DRW-0018/run/run_steps.py`。

### rev4 缺口

1. 42 条 `E_STEP_INTENT`：每一步缺 `do`/`intent`/`expect`。
2. 13 条 `E_AC_CASE_UNPROVEN`：T01/T02/T03 认领的 AC-149/150/151 的每个 case 没有被某一步 `expect` 点名。
3. 10 条 `E_DELIVERABLE_INDEX`：每个交付物缺 `produces` 或 `infrastructure{owner,reason}`。
4. 4 条 `E_WIRING_NO_NEGATIVE_CODE`：每条 wiring 的 `negative` 缺 `error_code`。
5. 1 条 `W_WIRING_NEGATIVE_REUSED`：wiring[0] 与 wiring[3] 复用同一条 `negative.cmd`。
6. 1 条 `E_DRY_RUN_OPEN`：干跑记录不是 rev4 这一稿（缺 `rev4` 与 drawing_hash 前 8 位）。
7. 1 条 `E_PRD_HASH_MISMATCH`：本图仍钉 PRD rev30，rev4 必须重钉 rev33。
8. 1 条 `E_ARCH_STALE`：本图仍钉 ARCH rev16，rev4 必须重钉 rev19。
9. 1 条 `E_PLACEHOLDER_MISSING`：rev4 还没有评审记录。
10. 1 条 `E_RESOLUTION_ORDER`：W-03 迁到 EP-02 后，EP-01 的 `resolution_by` 仍多写 T03。
11. 2 条 `E_CREATED_COVERAGE`：`tests/test_skill_tutorial_matches_tool.py` 是既有文件，但未被本图声明。
12. 入口可解析性：若把隔离副本探针当作步骤命令，`dispatch/**` 命令无法被 `E_STEP_CMD_UNRESOLVED` 解析。
13. 补审 r1 P2：W-02 的 `e2e` 只直接调用判据函数，没有经过声明入口；断开 `run_checks` 的调用后测试仍通过。
14. 补审 r1 P2：`C-05` 在 `reviews/DRW-0018.rev4.review.json` 落盘前必然 `exit 2`（`E_PLACEHOLDER_MISSING` 是注册门前置，不是判据失败）。

| # | 处置 |
|---|---|
| 1 | 已处置：14 个原有步骤逐步补 `do`/`intent: green`/`expect`，并新增 C-10/C-16/C-17/C-18/C-19/C-20。 |
| 2 | 已处置：每个 case 的步骤 `expect` 点名 `AC-149/c1…`、`AC-150/c1…`、`AC-151/c1…c5`。 |
| 3 | 已处置：10 个交付物补 `infrastructure{owner,reason}`，owner 取 ARCH 模块或本任务 id。 |
| 4 | 已处置：W-01→`E_TECH_SUBSET`、W-02→`E_CREATED_COVERAGE`、W-03→`E_CHECK_MISSING`、W-04→`E_TYPE_MISMATCH`。 |
| 5 | 已处置：W-01 negative 改用 `TechSubset.test_c4`（双实现拒绝），W-04 保留 `test_c2`（结构拒绝）。 |
| 6 | 已处置：本节记录 `rev4` 与 drawing_hash 前 8 位，缺口逐条处置。 |
| 7 | 已处置：顶层 `prd` 与三条 `traces.prd` 同步重钉 rev33（`133accf1…`）。 |
| 8 | 已处置：`architecture.arch` 重钉 rev19（`9377c816…`）。 |
| 9 | 已处置：`reviews/DRW-0018.rev4.review.json` 落盘后该条消失（C-05 的复跑结果见下表）。 |
| 10 | 已处置：EP-01 `resolution_by` 改为 `["T02"]`，注册门入口迁到 EP-02（W-03 的 `from`）。 |
| 11 | 已处置：T03 增加 D-11 登记该既有测试的归宿（`infrastructure.owner=T03`，不修改其断言）。 |
| 12 | 已处置：真实入口证据改为 unittest 入口 EP-02（`SchemaPromotion`）与隔离副本探针，不引入 `dispatch/**` 步骤命令。 |
| 13 | 已处置：T02 新增 C-20 与 `dispatch/A1-DRW-0018/run/test_entry_w02.py`：在 `_clean_at7_root` 临时仓库上走真实 `drawing.check_file`，正例 0 finding、反例断言 `E_CREATED_COVERAGE`；在断开 `run_checks` 调用的副本里该反例转红（已验证）。W-02 的 `e2e` 同步改绑该探针。 |
| 14 | 已处置：`reviews/DRW-0018.rev4.review.json` 落盘后按同一命令复跑，仓库内 `exit 0`（`run/01-check-list.out`）；下表 C-05 记复跑结果。 |

### 逐步骤记录

| 任务 | 步 | run | cmd | exit | 输出摘要 |
|---:|---:|---|---|---:|---|
| T01 | 1 | C-01 | `{python} -m unittest tests.test_m5c_rules.TechSubset.test_c1` | 0 | Ran 1 test OK；AC-149/c1 |
| T01 | 2 | C-02 | `{python} -m unittest tests.test_m5c_rules.TechSubset.test_c2` | 0 | Ran 1 test OK；AC-149/c2 |
| T01 | 3 | C-03 | `{python} -m unittest tests.test_m5c_rules.TechSubset.test_c3` | 0 | Ran 1 test OK；AC-149/c3 |
| T01 | 4 | C-04 | `{python} -m unittest tests.test_m5c_rules.TechSubset.test_c4` | 0 | Ran 1 test OK；AC-149/c4 |
| T01 | 5 | C-05 | `{python} -m codist.drawing check drawings/DRW-0018.md --stage list` | 0 | `pass`：评审记录落盘后复跑；兼容性证据，不承担注册门或 wiring 接通证明 |
| T01 | 6 | C-10 | `{python} -m unittest tests.test_m5c_rules.TechSubset` | 0 | Ran 5 tests OK（c1…c4 + test_entry_wiring） |
| T02 | 1 | C-06 | `{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` | 0 | Ran 1 test OK；AC-150/c1 |
| T02 | 2 | C-07 | `{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2` | 0 | Ran 1 test OK；AC-150/c2 |
| T02 | 3 | C-08 | `{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3` | 0 | Ran 1 test OK；AC-150/c3 |
| T02 | 4 | C-09 | `{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4` | 0 | Ran 1 test OK；AC-150/c4 |
| T02 | 5 | C-16 | `{python} -m unittest tests.test_m5c_rules.CreatedCoverage` | 0 | Ran 7 tests OK |
| T02 | 6 | C-20 | `{python} -m unittest dispatch/A1-DRW-0018/run/test_entry_w02.py` | 0 | Ran 2 tests OK：隔离 @7 正例 0 finding、反例 `E_CREATED_COVERAGE` |
| T03 | 1 | C-11 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1` | 0 | Ran 1 test OK；AC-151/c1 |
| T03 | 2 | C-12 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c2` | 0 | Ran 1 test OK；AC-151/c2 |
| T03 | 3 | C-13 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3` | 0 | Ran 1 test OK；AC-151/c3（隔离夹具全链） |
| T03 | 4 | C-14 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c4` | 0 | Ran 1 test OK；AC-151/c4 |
| T03 | 5 | C-15 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c5` | 0 | Ran 1 test OK；AC-151/c5 |
| T03 | 6 | C-17 | `{python} -m unittest tests.test_m5c_rules.SchemaPromotion` | 0 | Ran 5 tests OK（注册门整类） |
| T03 | 7 | C-18 | `{python} -m unittest tests.test_skill_tutorial_matches_tool` | 0 | Ran 26 tests OK（skill 教学不漂移） |
| T03 | 8 | C-19 | `{python} -m unittest tests.test_m5b_checks.CreatedCoverage tests.test_m5b_checks.TechSubset` | 0 | Ran 13 tests OK（迁移后的 M5B 类） |

### 隔离副本 `--stage full`

| 命令 | 退出码 | 摘要 |
|---|---:|---|
| `py -m codist.drawing check --stage full drawings/DRW-0018.md`（cwd=`%TEMP%\codist-drw18-full`） | 0 | `pass`；不写真实仓库、不写真实账本，输出见 `dispatch/A1-DRW-0018/run/04-full-copy.out` |
