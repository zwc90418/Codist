STATUS: done

# DRW-0057 / T04 施工回执：发布卫生、Q6 核对、存量红清零与教学交付（AC-224 / C-40 / C-41）

## 1. 交付与反例对照（改在哪 → 满足哪条 → 哪条反例杀死哪个变异）

| 条目 | 改动位置 | 满足契约 | 反例与杀死的变异 |
|---|---|---|---|
| **c1 发布文件（C-14）** | 新建 `LICENSE`、`CHANGELOG`、`docs/teaching/M10A.json`；修改 `README.md`、`docs/TODO.md` | AC-224/c1：MIT `LICENSE`、真实 `0.1.0`/`M9`/`M10A` `CHANGELOG`、`README.md` 补 Python ≥ 3.12 + `pip install -e .` + `doctor --preflight` 快速上手并保留原设计索引、`docs/TODO.md` 如实对账 M10A 缺口 | `Hygiene.test_release_files_present` 在临时目录构造缺失 `LICENSE`/`CHANGELOG`/`README.md`、缺 `doctor --preflight`、缺 `M10A` 版本段均变红，杀死「空壳/缺段放行」变异 |
| **c2 PROGRESS 认收口（C-15 / W-04）** | 修改 `src/codist/plan_model.py`（547 行，净增 0）、`src/codist/plan_render.py`（356 行，新增 `render_closed_milestone`）；用 `codist.plan --write` 刷新 `docs/PROGRESS.md` | AC-224/c2 & W-04：仅已验证且前序哈希链完整的 `milestone.closed`（11 键封套、`v==1`、`actor.role=="validator"`、合法 payload、`object` 一致、完整 `prev_hash`/`envelope_hash` 链）显示「已收口」；无事件、仅 `task.accepted`、或手工伪造 `status="已收口"` 均不误判 | `Hygiene.test_progress_recognizes_closed` 6 组反例：① 无 `milestone.closed` 不得出现「已收口」；② 全部任务 `task.accepted` 但无 `milestone.closed` 仍显示「已注册」而非「已收口」；③ 账本写侧 `Ledger.append` 拒 `worker` 越权（`E_CAPABILITY`）与坏负载（`PayloadSchemaError`）；④ `render_closed_milestone` 拒无事件伪造 `"已收口"`、`worker` 角色与篡改 `hash`（`E_FIELD_OUT_OF_RANGE`）；⑤ CLI 拒篡改 `milestone.closed` 与手写 `plan.milestones.json` `"status":"已收口"`（exit 2、`E_FIELD_OUT_OF_RANGE`）；⑥ CLI 拒 `seq=1` 前序缺 `hash` 或篡改 `hash`（即便 `milestone.closed` 自身哈希自洽，仍 exit 2、`E_FIELD_OUT_OF_RANGE`） |
| **c3 仓根卫生（C-16）** | 修改 `.gitignore`（新增 `run/`）；将仓根 590 项未跟踪且已忽略的 `.tmp-*`/`*.log` 残留移入 `run/legacy-root-tmp/` | AC-224/c3：正式仓根零 `.tmp-*` 与 `*.log` 残留；临时产物统一落入被 `.gitignore` 忽略的 `run/` | `Hygiene.test_root_clean` 校验真实仓根残余为 `[]` 与 `git check-ignore --no-index` 对 `run/probe.log`、`run/tmp/.tmp-probe`、`.tmp-probe`、`probe.log` 全部命中；在隔离临时根构造 `.tmp-leak.txt`、`.tmp-leak-dir`、`leak.log` 立即变红，移入 `run/` 后转绿（不动真实根） |
| **c4 Q6 四批提交与首图注册时序（C-17）** | 新建 `tests/test_m10_hygiene.py::Hygiene.test_q6_four_commits_precede_first_drawing_registration` | AC-224/c4：从真实 `git show` / `git merge-base --is-ancestor` 与提交快照账本事件核对 Q6 四批标题、路径、严格祖先序、带偏移时间戳（UTC-5 兼容）及精确账本序号 `1297 < 1308` | 7 组反例：① 合成序号 `1296 < 1307`（偏离真实 `1297`/`1308`）被拒；② 缺任一批被拒；③ 用 M10 注册批 `419b8a3c` 或前置批 `f2600845` 替换任一批被拒；④ 顺序颠倒被拒；⑤ 缺必需路径（如 `docs/closure/M9.json`）被拒；⑥ 用更晚 M10 图 `DRW-0057`（seq 1519）冒充首图注册被拒；⑦ 账本 seq ≥ 首图注册 seq 被拒 |
| **C-40 评审债基线** | 修改 `tests/support.py`（`EXPECTED_DEBT_TOTAL = 81`，`EXPECTED_DEBT_OUTSTANDING` 精确 51 项）；新增 `Hygiene.test_review_debt_count_matches` | C-40：精确等于语义（不改债表、不用 `>=`/子集/运行时自推导），失败信息同时打印真实值与常量值；只读消费者 `tests.test_review_debt` 全绿 | 任意增删/重排 `reviews/REVIEW-DEBT.json` 或改错常量均触发精确 `assertEqual` 失败并同时输出两数 |
| **C-41 账本段引用登记** | 修改 `tests/test_plan_segments.py`（逐文件、逐行分类登记 11 个文件 / 43 处存量引用，另登记并行 T18 新增的 `tests/test_closure_evidence_boundary.py:172` 单行展示引用） | C-41：5 个 `src/` 模块与 4 个仅做文案/正则/路径字面量引用的测试文件全部落最窄的逐行 `DISPLAY_REFERENCES`；仅 3 个临时根直读写测试文件（`test_supervisor_adhoc.py`、`test_supervisor_judge.py`、`test_supervisor_preview.py`）落 `DIRECT_ACCESS_ALLOWLIST`；无通配、未删保护断言、未改原文件 | 在任一 `DISPLAY_REFERENCES` 文件中新增未登记的 `current.jsonl` 直读行仍立即被 `test_current_segment_references_have_explicit_repository_allowlist` 拦截 |

## 2. Q6 四批提交与首图注册手工核对结论（`git show --stat` 实测）

| 批次 | 完整 SHA（短码） | 提交时间（带偏移） | 标题 | 触及顶层路径 | 关键核验路径 / 账本序号 |
|---|---|---|---|---|---|
| 1 | `511a7d1438ca0d30fa78f6488d0ea6019ebd1205` (`511a7d14`) | `2026-11-29T23:05:58+08:00` | `M9 收口：closure/teaching 账与 replay-basis、HANDOFF/WORKER/PROGRESS 更新、M9 出图产物（DRW-0045/0046/0047 及 archive）与各轮评审记录入档` | `.codist`、`docs`、`drawings`、`reviews`（80 文件） | `docs/closure/M9.json`、`docs/closure/replay-basis/M9.json`、`docs/teaching/M9.json` |
| 2 | `11ced7f9b1717b8d9f9386af358eb79e97f13d5c` (`11ced7f9`) | `2026-11-29T23:05:59+08:00` | `账本：M9 收口至 M10 首图前置的增量事件（含 PRD rev49/ARCH rev50/plan rev33 注册）` | `ledger`（1 文件） | `ledger/current.jsonl`（共 1297 条，最大 `seq=1297`，尚无 `DRW-0048` 注册事件） |
| 3 | `87e85b7cc02ced2676c8457673339e6a50b86b62` (`87e85b7c`) | `2026-11-29T23:07:00+08:00` | `src+tests：M9 收口轮的工具改动与配套用例（next 阶段路由、评审债务与镜头、supervisor 唤醒/预算/adhoc 权限）` | `src`、`tests`（25 文件） | `src/codist/closure.py`、`tests/test_closure_replay_basis.py` |
| 4 | `542d4bb365f6b0d7f97effa6e4c1b9385b810246` (`542d4bb3`) | `2026-11-29T23:07:01+08:00` | `dispatch 证据：M9 各轮派工书/收据/评审与 supervisor 运行时归档，含 DRW-0045..0048 与 M10 首图候选` | `dispatch`（839 文件） | `dispatch/DRW-0045/T01/report.md` |
| **对照：首图注册** | `419b8a3c5b97132e90034d3c088aeaa0ae658354` (`419b8a3c`) | `2026-11-29T23:57:42+08:00` | `DRW-0048 rev1 注册（seq 1308）：写权按模块唯一属主收敛、干跑重签、rev1 占位与债务条目` | `dispatch`、`drawings`（22 文件） | `drawings/DRW-0048.rev1.json`；账本 `drawing.validated` `DRW-0048 rev1` **`seq=1308`**（`2026-11-29T15:56:40.576Z` = `23:56:40.576+08:00`） |

结论：四批提交标题、路径、严格祖先序（`511a7d14 < 11ced7f9 < 87e85b7c < 542d4bb3 < 419b8a3c`）、时间戳（全早于 `23:56:40+08:00`）与账本序号（`1297 < 1308`）全部成立，未用 M10 后续注册代替。

## 3. 自证命令、退出码与关键输出（终版复跑，`PYTHONPATH=src`）

1. `py -X utf8 -m unittest tests.test_m10_hygiene.Hygiene.test_release_files_present -v` → **exit 0**（`Ran 1 test in 0.023s / OK`）
2. `py -X utf8 -m unittest tests.test_m10_hygiene.Hygiene.test_progress_recognizes_closed -v` → **exit 0**（`Ran 1 test in 0.476s / OK`）
3. `py -X utf8 -m unittest tests.test_m10_hygiene.Hygiene.test_root_clean -v` → **exit 0**（`Ran 1 test in 0.138s / OK`）
4. `py -X utf8 -m unittest tests.test_m10_hygiene.Hygiene.test_q6_four_commits_precede_first_drawing_registration -v` → **exit 0**（`Ran 1 test in 2.579s / OK`）
5. `py -X utf8 -m unittest tests.test_m10_hygiene.Hygiene.test_review_debt_count_matches -v` → **exit 0**（`Ran 1 test in 0.225s / OK`）
   手动复跑消费者 `py -X utf8 -m unittest tests.test_review_debt -v` → **exit 0**（原样输出）：
   ```text
   test_removing_the_coverage_check_removes_the_code (tests.test_review_debt.DebtMutationTest.test_removing_the_coverage_check_removes_the_code) ... ok
   test_drawing_must_be_covered (tests.test_review_debt.DebtShapeTest.test_drawing_must_be_covered) ... ok
   test_empty_list_claims_clean_books_without_evidence (tests.test_review_debt.DebtShapeTest.test_empty_list_claims_clean_books_without_evidence) ... ok
   test_missing_document_is_refused (tests.test_review_debt.DebtShapeTest.test_missing_document_is_refused) ... ok
   test_older_drawing_revision_stays_a_known_artifact (tests.test_review_debt.DebtShapeTest.test_older_drawing_revision_stays_a_known_artifact)
   图纸升版后，旧 revision 的债务条目仍然成立（只看当前正文会误判成未知）。 ... ok
   test_owner_and_due_are_required (tests.test_review_debt.DebtShapeTest.test_owner_and_due_are_required) ... ok
   test_prd_and_arch_are_required (tests.test_review_debt.DebtShapeTest.test_prd_and_arch_are_required) ... ok
   test_rows_are_enumerable_without_claiming_clean (tests.test_review_debt.DebtShapeTest.test_rows_are_enumerable_without_claiming_clean) ... ok
   test_unknown_artifact_is_refused (tests.test_review_debt.DebtShapeTest.test_unknown_artifact_is_refused) ... ok
   test_real_debt_document_is_valid (tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_document_is_valid) ... ok
   test_real_debt_enumerates_every_drawing (tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing) ... ok

   ----------------------------------------------------------------------
   Ran 11 tests in 0.693s

   OK
   ```
6. `py -X utf8 -m unittest tests.test_plan_segments -v` → **exit 0**（`Ran 11 tests in 2.197s / OK`，含 `test_current_segment_references_have_explicit_repository_allowlist ... ok`）
7. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → **exit 0**（`pass`）
8. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**（`arch.line_limit: 400`；仅存量 `W_ARCH_BUDGET_UNCALIBRATED`）
9. `py -X utf8 -m codist.arch headroom` → **exit 0**（写集无负剩余；`src/codist/plan_model.py: 547 (remaining: 0, default_remaining: 200)`；`src/codist/plan_render.py: 356`）
10. `py -X utf8 -m codist.plan --check` → **exit 0**（`docs\PROGRESS.md 与派生结果一致`）；另回归 `tests.test_plan` + `tests.test_plan_report` + `tests.test_m5_progress` 共 43/43 OK。

## 4. 独立评审记录（`gpt-6.2-astra` / high，只读）

- **r1**（`dispatch/DRW-0057/T04/review-task-r1.md` → `dispatch/DRW-0057/T04/astra-r1.md`）：`verdict: fail`，`P0=0 / P1=2 / P2=2 / P3=0`（P1-1 `ledger_core` 写侧码与 W-04 边界、P1-2 `closed_milestones` 未校验前序完整哈希链、P2-1 Q6 未锁定精确序号 `1297`/`1308`、P2-2 `docs/TODO.md` 缺显式时区偏移导致 UTC-5/UTC+8 日期观感不一致）。
- **r2**（`dispatch/DRW-0057/T04/review-task-r2.md` → `dispatch/DRW-0057/T04/astra-r2.md`）：全部四项修复/边界澄清复审通过，**`verdict: pass`**，**`P0=0 / P1=0 / P2=0 / P3=0`**，无新增 findings。

## 5. 许可证选择、教学复跑状态与未交付项

- **许可证选择说明**：检查 `README.md`、`AGENTS.md`、`pyproject.toml`、`prd/PRD-0001.md` 后确认仓库此前无任何正式许可证声明，因此 `LICENSE` 选用 **MIT**——**这是我按惯例选的，操作员可一句话更换**。
- **教学交付与未交付项（冷启动复跑）**：
  - `docs/teaching/M10A.json` 已按 `codist/teaching@1` 交付真实教学增量（`README.md:19-48`、`CHANGELOG:5-46`、`docs/TODO.md:1130-1148`），`teaching.closure_gaps(ROOT, "M10A")` 不再报 `E_TEACHING_MISSING`，且 `/increments` 零错误。
  - **未交付项 — M10A 冷启动复跑**：仓内尚无 M10A 真实冷启动复跑产物（最新为 M9 的 `dispatch/RUN12B/run.json`）。按合同停止线**未编造 `run_id`/`run.json`**，在 `docs/teaching/M10A.json` 如实记 `rerun.status="not_run"`、`rerun.review="not_run"` 并挂开放教学债 `M10A-COLDSTART-PENDING`（`owner=supervisor`, `due=2026-12-31`, `status=open`），待督导安排真实冷启动复跑（或操作员签署豁免）后补齐，使 `teaching.closure_gaps(ROOT, "M10A")` 清零。
- **写集外观察项（供督导跟进，本轮未越界触碰）**：
  1. `dispatch/M9/GATE-CONSISTENCY/README.md`（`:1-27`）仍存在 UTF-8/GBK 乱码，不在 T04 写集，已记入 `docs/TODO.md`。
  2. 仓库根存在未跟踪目录 `codist/claims.json`（57 B），在未设 `PYTHONPATH=src` 时 Python 会将其识别为命名空间包从而遮蔽可编辑安装的 `src/codist`，建议督导确认清理。
