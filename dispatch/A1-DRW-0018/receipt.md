# 回执：DRW-0018 rev4（drawing@7）

## 0 身份与绑定

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0018.md`，rev4，`codist/drawing@7` |
| `drawing_hash` | `98fcdcaca8e9a0e5fd2d597b8c54ed368c9ab34e1df7a5dc16ea8c7346269662` |
| 文件字节 sha256 | `3a37fc9009ea0d2e2f509455ba7cdde4a9105cf0934925c9724d8892c41ba638` |
| 文件字节数 | 27949 |
| PRD pin | PRD-0001 rev33 `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | ARCH-0001 rev19 `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 评审记录 | `reviews/DRW-0018.rev4.review.json`（`codist/review@2`，mode=delta，stage=已完工，conclusion=pass，0 findings） |
| 评审记录绑定 | `input.artifact.sha256` 与上表文件字节 sha256 相同（已复核） |

## 1 三条 P2 的逐条处置

### F1：machine 断言超出所绑定命令的证明范围

| 断言 | rev3 绑定的命令 | rev4 绑定的命令 | 为什么能由命令推出 |
|---|---|---|---|
| X-01（`drawings/DRW-0018.md:390-393`） | C-05：本图 `--stage list` | C-10（`:314`）：`{python} -m unittest tests.test_m5c_rules.TechSubset` | 命令一次跑完整个 `TechSubset` 类（c1…c4 + `test_entry_wiring`），断言不再超出命令范围 |
| X-02（`:575`） | C-09：只跑 `CreatedCoverage.test_c4` | C-16（`:501`）：`{python} -m unittest tests.test_m5c_rules.CreatedCoverage` | 整类一次跑完 c1…c4；单条 c4 不再冒充四条 |
| X-03（`:807-811`） | C-15：只跑 `SchemaPromotion.test_c5` 且写「四条」 | C-17（`:702`）：`{python} -m unittest tests.test_m5c_rules.SchemaPromotion` | 整类一次跑完 c1…c5；`D-06`（`:769`）由「四条」改为「五条 case（c1…c5）」 |

未删断言、未改测试文件、未把 AC 降级。逐 case 的 `expect` 也点名 `AC-149/c1…c4`、`AC-150/c1…c4`、`AC-151/c1…c5`（修 `E_AC_CASE_UNPROVEN`）。

### F2：入口无法证明 wiring 实际接通

- C-05（`:303`）的 `do`/`expect` 改为明确「兼容性证据」：只证明本图块在 `--stage list` 可读、可过静态判据，不声称证明注册门或 wiring 接通。
- 新增 `EP-02`（`:164`）作为注册门真实入口：`{python} -m unittest tests.test_m5c_rules.SchemaPromotion`（本仓允许 `kind: api` 的 unittest 入口，DRW-0021 同例）；W-03（`:210-211`）从 `entrypoint:EP-02` 出发。
- 新增 X-04（`:813`）绑 C-17：@7 正例 c2 放行 0 finding；@6 反例 c1 断言 `E_CHECK_MISSING /schema`；c3 在 `_clean_at7_root` 隔离夹具上走真实 `drawing.check_file` 全链 0 finding。
- 新增 T02 的 C-20（`:512`）与 `dispatch/A1-DRW-0018/run/test_entry_w02.py`：在隔离临时仓库上走真实 `drawing.check_file(stage="full")`；正例 0 finding，反例（引用无 `created` 覆盖的测试文件）由入口返回的 finding 断言 `E_CREATED_COVERAGE`（路径 `/tasks/0/steps/2/run/cmd`）。把 `run_checks` 里的 `check_created_coverage` 断开后该探针转红（在 `%TEMP%` 副本实测，见 `run/`）。
- W-01（`:180`）的 `e2e` 改绑 `TechSubset.test_entry_wiring`，该测试真的走 `drawing.validate_machine` 的 @7 链。
- `%TEMP%\codist-drw18-full` 隔离副本的 `--stage full` 已通过：`run/04-full-copy.out` 为 `pass\n\nEXIT=0`。

### F3：T03 完成条件未绑定 REQ-126 的配套验收

- `T03.done_when.materials`（`:741`）逐条写入：
  1. `dispatch/DRW-0018/T03/receipt.md` 的夹具迁移表（`§2.3`，字面量 @6→@7 10 处 / 8 文件 + 静态夹具重建）；
  2. `skills/codist-flow/SKILL.md`（教学）+ `dispatch/DRW-0018/T03/receipt.md §2.2`（核对结果）；
  3. `dispatch/DRW-0018/T03/run6-check.log` + `dispatch/RUN6/receipt.md`（RUN6 收据）。
- 新增 C-18（`:713`，`tests.test_skill_tutorial_matches_tool`）与 C-19（`:724`，迁移后的 `tests.test_m5b_checks.CreatedCoverage/TechSubset`），并进入 `done_when.evidence`。
- 所有路径均 `ls`/读文件核对存在，未编造。

## 2 @7 迁移

- `schema: codist/drawing@7`、`revision: 4`、`prd` rev33、`architecture.arch` rev19、三条 `traces.prd` 同步 rev33。
- 14 个原有步骤逐步补 `do` / `intent: green` / `expect`；新增 C-10/C-16/C-17/C-18/C-19/C-20。
- 11 个交付物补 `infrastructure{owner,reason}`（owner 取 ARCH 模块或本任务 id）：
  `D-01 drawing_checks`、`D-02 T01`、`D-03 drawing_checks`、`D-04 T02`、`D-05 declarations`、`D-06 T03`、`D-07 T03`、`D-08 drawing_schema`、`D-09 T01`、`D-10 T02`、`D-11 T03`（D-11 是 F3 新增的既有 skill 测试归宿登记）。
- 4 条 wiring 的 `negative.error_code`：W-01 `E_TECH_SUBSET`、W-02 `E_CREATED_COVERAGE`、W-03 `E_CHECK_MISSING`、W-04 `E_TYPE_MISMATCH`；W-01/W-04 的 negative 命令已区分（`test_c4` vs `test_c2`）。
- `handover[]`：**未新增**。探针没有硬要求；本图 3 个模块没有跨图移交，新增空/自指 handover 只会制造无意义的所有权记录。
- `confirmation`：`by: supervisor`、`capability_ref: operator@2026-11-15T23:40+08:00:夜间这一轮授权；reason=重开修复 rev3 补审 3 条 P2 + 迁 @7`、`drawing_hash` 为上面重算值。`@7` 的 confirmation 键闭集没有独立 `reason`，理由按 DRW-0020/0021 先例并入 `capability_ref`。

## 3 干跑缺口与处置

`dispatch/DRW-0018/dry-run.md` 的 `## rev4 干跑` 记录 14 条缺口（编号唯一，逐条处置，无「待定/未决」）：

1. 42 条 `E_STEP_INTENT` → 14 个原步骤补 `do/intent/expect`；
2. 13 条 `E_AC_CASE_UNPROVEN` → 每个 case 由对应步骤 `expect` 点名；
3. 10 条 `E_DELIVERABLE_INDEX` → 11 个交付物补 `infrastructure`；
4. 4 条 `E_WIRING_NO_NEGATIVE_CODE` → 四条 wiring 绑码；
5. 1 条 `W_WIRING_NEGATIVE_REUSED` → W-01 换 `test_c4`；
6. 1 条 `E_DRY_RUN_OPEN` → 本节绑 rev4/`98fcdcac`；
7. 1 条 `E_PRD_HASH_MISMATCH` → PRD 与三条 traces 重钉 rev33；
8. 1 条 `E_ARCH_STALE` → ARCH 重钉 rev19；
9. 1 条 `E_PLACEHOLDER_MISSING` → 评审记录落盘后消失；
10. 1 条 `E_RESOLUTION_ORDER` → EP-01 `resolution_by` 收敛为 `["T02"]`；
11. 2 条 `E_CREATED_COVERAGE`（skill 测试文件）→ T03/D-11 登记既有文件归宿；
12. 入口可解析性 → 真实入口改为 EP-02 / 隔离副本探针，不引入 `dispatch/**` 步骤命令；
13. 补审 r1 P2（W-02 不经过入口）→ C-20 + `test_entry_w02.py`；
14. 补审 r1 P2（C-05 在评审记录落盘前 exit 2）→ 评审记录落盘后复跑，仓库内 `exit 0`（`run/01-check-list.out`）。

20 个步骤逐条命令/退出码/摘要见 dry-run 表；原始输出 `dispatch/A1-DRW-0018/run/steps.json`。

## 4 评审

| 轮 | 任务文件 | 结论 | P0 | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| r1 | `dispatch/A1-DRW-0018/review-task-r1.md` → `codex-r1.md` | changes-requested | 0 | 0 | 2 | 0 |
| r2 | `dispatch/A1-DRW-0018/review-task-r2.md` → `codex-r2.md` | pass | 0 | 0 | 0 | 0 |

r1 两条 P2（W-02 未走声明入口；干跑缺当前哈希的逐步骤收据）均已修并复审通过。

## 5 证据与测试

| 命令 | 退出码 | 文件 |
|---|---:|---|
| `py -m codist.drawing check --stage list drawings/DRW-0018.md` | 0 | `run/01-check-list.out` |
| `py -m codist.review check --type drawing --root .` | 0 | `run/02-review-check.out` |
| `py -m unittest discover -s tests -t .` | 1 | `run/03-unittest-all.out`：2991 tests，14 failures |
| 隔离副本 `py -m codist.drawing check --stage full drawings/DRW-0018.md`（cwd=`%TEMP%\codist-drw18-full`） | 0 | `run/04-full-copy.out`（`pass` + `EXIT=0`） |

14 条全量失败的归因（未在本轮修改任何测试）：

- 9 条是「工作树已有未注册的 rev4，`docs/PROGRESS.md`/plan/latest-registered 仍按 registry 的 rev3 派生」：
  `test_cli_exit::test_clean_copy_commands_succeed`、`test_contract_e2e::test_plan_check_is_green`、
  `test_install_clean_env::{test_editable_install_then_plan_write_and_check,test_plan_check_is_green}`、
  `test_m5_gates::test_plan_check`、`test_m5_progress::test_write_then_check_matches_real_progress`、
  `test_m5b_checks::test_latest_registered_drawings_are_not_backscanned`、`test_portability::test_all_is_clean_and_frozen_count_is_not_zero`、
  `test_t12fix2_write_isolation::test_m6_check_adds_no_prd_resigned_to_copy_ledger`。
  这些在督导注册 rev4 并按 `plan --write` 重新派生后应转绿（注册与 `docs/` 不在 worker 范围）。
- 3 条是 review-debt 历史补审记录绑「工作稿字节」造成的：
  `test_review_debt::test_real_debt_document_is_valid`、`test_review_debt::test_real_debt_enumerates_every_drawing`、
  `test_review_debt_retro::test_historical_records_are_consumed_under_the_reviewed_semantics`。
  其中 DRW-0020/0021 的 rev1 记录对 rev2 工作稿是本轮之前就存在的（`reviews/P2-DEBT.json` item 23/24）；
  DRW-0018 rev3 记录对 rev4 工作稿是本次升版新增的一例。`reviews/P2-DEBT.json` 在禁改范围，需督导在注册时把 item 20 指向 rev4 记录或按流程核销。
- 2 条未涉及 DRW-0018 的表象失败：`test_impact_prd_readonly::test_candidates_write_nothing_and_are_deterministic`
  与 `test_m5_integration::test_ep07_impact_prd_candidates`（输出为 `requirements=0 acceptance=0` / 空输出）；
  本轮未改 `prd/`，未单独归因，原始输出见 `run/03-unittest-all.out`。

## 6 边界

- **没有注册**：真仓库只跑 `--stage list`；`--stage full` 只在 `%TEMP%\codist-drw18-full` 副本里跑（`run/04-full-copy.out`）。未写 `drawings/REGISTRY.json`、未写 `ledger/`。
- **没有 Git**：未 `add`/`commit`/`checkout`/`reset`。
- **没碰账本**：`ledger/` 与 `reviews/P2-DEBT.json`、`prd/`、`arch/` 均未改。
- `gates.log` 未手工写入。
