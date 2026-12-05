请独立复审 DRW-0057 rev9 / T13（操作员选定 A 方案：树快照复跑，身份 = 实际执行的树快照摘要，补齐 T12 复审 7 项残留）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请逐条核对 `dispatch/DRW-0057/T12/astra-final.md` 其余 7 条 P1 + 1 条 P2（#1、#2、#3、#4、#5、#6 保持、#8、#9）是否已被真实修补并被反例锁死；若发现新的可静态复核反例，请按 P0/P1/P2 写出具体反例与 `file:line` 并给 `verdict: fail`；若全部闭环且无阻断，请给 `verdict: pass`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T12/astra-final.md`（8 条 P1 + 1 条 P2）

| # | 原复审项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| 1 | **P1 · 路径扫不到（`joinpath`）** | `src/codist/waiver_snapshot.py:12-86`；`src/codist/waiver_manifest.py:1-46`（删除全部路径枚举/AST 扫描，120→46 行，净减 74 行）；`src/codist/ledger_store.py:63-92`；`src/codist/closure.py:1003-1065,1373` | 放弃声明枚举；单遍 `_waiver_tree(root, events, waiver=True, copy_to=staged)` 排除 `.git`/`run/`/`ledger/`/缓存/锁/`TEMP` 及已验证 `review.received` 原件路径与收口投影 `docs/closure/M*.json`，将全树精确复制到临时快照并计算 `waiver_snapshot.identity_digest`；锁内 `_approve_waiver`、`_verify_drawing_waiver`、`closure.confirm` 独立重走当前树比对 `snapshot_digest`，不信任调用方清单。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1452-1471`）：门脚本用 `Path('assets').joinpath('hold.json').exists()`；收集后落账前 / 收口锁前新增 `assets/hold.json` 均拒且零写；删除后通过。 |
| 2 | **P1 · 身份文件落在 workspace 子目录** | `src/codist/waiver_snapshot.py:51-57,71-74`；`src/codist/closure.py:625-638,681-693,1019-1021` | 全树 walk 将已存在的 `.waiver-tmp/cfg.json` 纳入 `staged_before` 与 `snapshot_digest`；`locked_in_writable(staged_before, ws)` 收集落在 workspace 内的既有身份文件并经 `CODIST_WAIVER_LOCKED` 传入 `_FIXED_PYTHON`，审计钩子在单命令执行期内阻断对锁定文件及其祖先目录的写/删/改名/链接（`os.mkdir` 仅放行父目录 `exist_ok`）；`waiver_snapshot.diff` 亦只放过 `path not in before and in_writable(path, ws)`，既有文件绝不可变。`TMP`/`HOME` 指向副本外独立 `scratch`。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1472-1485`）：预置 `.waiver-tmp/cfg.json="bad"`，`ws_mut.py` 在单命令内暂改 `"ok"`→断言→恢复 `"bad"` → 命中 `isolation_violation=True`、`green_gate_ok=False`，签发以 `E_FIELD_OUT_OF_RANGE` 零写拒绝；同时单测 `waiver_snapshot.diff`。 |
| 3 | **P1 · 非 `.py` 可执行断言源** | `src/codist/waiver_manifest.py:35-46`；`src/codist/closure.py:998-1002,1048`；`src/codist/waiver_receipt_model.py:170-172`；`src/codist/evidence_waiver.py:214-232` | `assertions_digest` 不再过滤 `.py`，直接对性质评审落账时的全树 `snapshot_digest` + `commands` + `file_checks` 求哈希；任何文件变化（含 `.txt`/`.json` 等）都令 `assertions_sha256` 失配、`assertions_intact=False` 并以 `E_LEDGER_SCHEMA` 拒绝。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1486-1501`）：`run_dt.py` 用 `doctest.testfile('examples.txt', module_relative=False)`；评审后、首张收据前清空 `examples.txt`（零示例、`green_gate_ok=True`），即便第二授权绑定新收据仍因 `assertions_intact=False` 被拒且零写。 |
| 4 | **P1 · 跨图继任义务漏 `depends_on`** | `src/codist/waiver_receipt_model.py:106,111-128` | 新增 `_norm_deps(task, drawing_id)` 按 `(drawing_id, task_id)` 归一 `depends_on`；`covers()` 同时校验 `old_deps <= new_deps` 与 `prerequisite`/`steps`/`expected`/`deliverables`/`must_not`/`traces`/`done_when`。 | `test_cross_drawing_successor_inherits_obligations`（`tests/test_m10_waiver.py:665-705`）：原任务含 `depends_on=["T00"]`，新增 `missing-depends-on`（空）与 `wrong-drawing-depends-on`（`["T00"]` 指错图）均 `successor_complete=False` 且零写拒绝；`["DRW-0094/T00"]` 通过。 |
| 5 | **P1 · 评审债行哈希错绑** | `src/codist/waiver_receipt_model.py:134-140`；`src/codist/closure.py:988` | `review_debt_hashes(raw, block, artifact_hash)` 校验 64-hex 哈希并要求 `row.get("artifact") == {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"], "hash": artifact_hash}`（含 `_unique_dict`）；`closure._host_finding_hashes` 传入 `drawing_schema.drawing_hash(block)`。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1502-1516`）：`REVIEW-DEBT.json` 行同 id/rev 但 `hash="1"*64` → `finding_verified=False` 且 `E_LEDGER_SCHEMA` 零写拒绝；改为真实 `art["hash"]` 后正控通过。 |
| 6 | **原项闭环 · 候选映射** | `src/codist/closure.py:995-997,1012-1017`；`src/codist/waiver_snapshot.py:60-68`；`src/codist/ledger_store.py:85-89`；`src/codist/drawing.py:1184-1186` | 保持 T12 闭环做法：候选映射 `source_map` 纳入 `identity_digest` 与收据；在快照副本内从已复制的 `staged/src` 覆写到 `staged/dst`（零 TOCTOU），锁内校验 `source_map` 与候选源存在。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1430-1435`：`RV-CAND`）与 `test_waiver_bound_to_finding_hash`（`tests/test_m10_waiver.py:968-1052`：`RV-REG`）。 |
| 7 | **P1 · 写边界同进程 `mint_host_run` 伪造** | **按操作员决定单列记债，不在本班范围** | 根治需独立进程 + 一次性密钥信任边界，已记入 backlog 与 REVIEW-DEBT（owner=supervisor、到期 2026-12-15）。保留 `HostRun` 空快照摘要与无 `_WITNESS` 拒绝（`waiver_receipt_model.py:18-33`、`ledger_store.py:81`、`tests/test_m10_waiver.py:1382-1391`）。 | 不在本班新增进程隔离/密钥。 |
| 8 | **P1 · `close_drawing` 最终授权时刻** | `src/codist/drawing.py:1173-1210` | `close_drawing` 准备阶段传 `utc_now_ms()`（不再用事件 `at`）；锁内 `_verify_drawing_waiver` 总是读取最终时钟 `final_at = utc_now_ms()` 核验（且当调用方传入不同 `check_at` 时同步核验，防早于生效或晚于到期），并锁内重读 `live_rev`。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1517-1529`）：`close_drawing` 传入 `at=11:59:59+08:00`、授权 `12:00:00` 到期、锁内核验时时钟推进到 `12:00:01` → `E_LEDGER_SCHEMA` 零写拒绝；`11:59:59` 正控关图成功。 |
| 9 | **P2 · 同一瞬间两个时区** | `src/codist/evidence_waiver.py:46-50`；`src/codist/closure.py:989-994,1041-1043` | `evidence_waiver._iso_moment` 统一将有效带时区瞬间归一到 `timezone.utc`，使 `eval_moment.date()` 与输入字符串时区及宿主机本地时区无关，同一瞬间恒得同一 UTC 日历日。 | `test_t13_snapshot_and_seven_counterexamples`（`tests/test_m10_waiver.py:1530-1542`）：`due=2026-12-01` 时 `2026-12-01T16:01:00Z` 与 `2026-12-02T00:01:00+08:00` 均通过；`2026-12-02T00:01:00Z` 与 `2026-12-02T08:01:00+08:00` 均拒。 |

## 施工方自证记录（非独立复核）

- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（68.7s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（60.4s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（91.0s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0（仅施工期 `W_ARCH_PLANNED_MATERIALIZED` 与既有 `W_ARCH_BUDGET_UNCALIBRATED`）。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件均无负剩余：

| 文件 | 实测 / 合同上限 | 变化 / 余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_snapshot.py` | 86 / 100 | 新建 (+14 余量) | 314（普通 400） |
| `src/codist/closure.py` | 1465 / 1554 | −28 (+89 合同 / 0 ARCH 剩余，无负) | 0 |
| `src/codist/waiver_manifest.py` | 46 / 120（净减 ≥ 40） | −74（满足净减 ≥ 40） | 354（普通 400） |
| `src/codist/waiver_receipt_model.py` | 190 / 190 | +2 (0 余量) | 210（普通 400） |
| `src/codist/evidence_waiver.py` | 294 / 310 | −2 (+16 余量) | 106（普通 400） |
| `src/codist/drawing.py` | 1670 / 1710 | +5 (+40 合同 / +10 ARCH) | +10 |
| `src/codist/ledger_store.py` | 418 / 425（净增 0） | −7 (+7 合同 / +127 ARCH) | +127 |
| `tests/test_m10_waiver.py` | 1548 / 1560 | +110 (+12 余量) | 不适用 |
