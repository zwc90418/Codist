STATUS: ready

# DRW-0057 rev9 / T13 施工回执（A 方案：树快照复跑）

**结论：** 按操作员选定 A 方案完成全树快照复跑重构，删除路径枚举旧实现，闭环 T12 复审 7 项残留（#1、#2、#3、#4、#5、#8、#9）并保持 #6 闭环；#7 按操作员裁定单列记债不在本班范围。六项离线/门禁自证全部通过，`gpt-6.2-astra` 独立复审（6 轮收敛至 [astra-final.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-final.md)）结论 **`verdict: pass`**（P0=0 / P1=0 / P2=0）。

## 1. 逐条对照（§2.3：改在哪 → 为什么满足 → 哪条反例杀死变异）

| 项 | 改在哪（`file:line`） | 为什么满足 | 哪条反例杀死变异（`tests/test_m10_waiver.py`） |
|---|---|---|---|
| **#1 路径扫不到（`joinpath` 等）** | `src/codist/waiver_snapshot.py:1-98`（新建纯函数权威：`identity_digest`/`diff`/`same_snapshot`/`is_excluded`/`normalize_rel`）；`src/codist/waiver_manifest.py:1-46`（删全部 AST/枚举代码，120→46 行，净减 74 行）；`src/codist/ledger_store.py:63-92`（单遍 `_waiver_tree` + `on_error` 拒截断 + 锁内全树重算）；`src/codist/closure.py:1003-1088,1383-1388`（副本复制、全树比对、收口锁内重扫） | 不再按声明枚举路径，门实际执行环境即完整工作树副本（仅排除 `.git`/顶层 `run/`/`ledger/`/缓存目录/`.lock` 文件/有效 `TEMP` 目录/已登记 `review.received` 原件路径/收口投影 `docs/closure/M*.json`，区分文件与目录，保留 `~` 前缀文件名，遍历遇 `OSError` 直接 fail-closed）。副本内一切即输入，任何拼接路径新增/修改必改 `snapshot_digest`，锁内重扫即时拒写。 | `test_t13_snapshot_and_seven_counterexamples`（`:1393-1440`）：`join_gate.py` 检查 `Path('assets').joinpath('hold.json')`、`~hold.json` 与普通文件 `assets/__pycache__`；落账前新增任一文件均报 `E_LEDGER_SCHEMA` 零写；收口锁前新增 `assets/hold.json` 退 2 零写；`Path.walk` 触发 `PermissionError` 在取证期（`E_FIELD_OUT_OF_RANGE`）、锁内（`E_LEDGER_SCHEMA`）及 `_collect` 复扫（`InputError: E_HEAD_MISMATCH`）均受控拒绝零写。 |
| **#2 身份文件落在 workspace 子目录** | `src/codist/waiver_snapshot.py:20-31,59-85`（`normalize_rel` 折叠中间 `.` 与 `//`；`locked_in_writable` 大小写折合并同时展开 `w.rstrip("/")` 与 `w.rstrip("/") + "/"`；`diff` 仅放过 `before` 中不存在且在 `writable` 内的新建文件）；`src/codist/closure.py:622-646,1001-1012,1036,1085`（`_resolve_workspace` 在副本上以 `Path.resolve()` 统一消解 8.3 短名/大小写/`.` 段，已有普通文件不进可写集且直接入 `locked`；`_FIXED_PYTHON` 区分 `ws_dirs`/`ws_files` 并在单命令内阻断对锁定文件及其祖先目录的写/删/改名/链接） | 既有文件即使位于 `.waiver-tmp/`、`order`、`order/./cfg.json`、`order/cfg.json/`、Windows 大小写异形 `.WAIVER-TMP/` 或 8.3 短名 `order/CFG~1.JSO/` 下，也被副本真实路径解析后移出可写集并锁死，单命令内暂改→断言→恢复即刻触发 `E_TEST_ISOLATION`（exit 42）。 | `test_t13_snapshot_and_seven_counterexamples`（`:1438-1474`）：`waiver_snapshot.diff`/`locked_in_writable` 单测 + 8.3 短名 `CFG~1.JSO/` 映射单测；跨平台同拼写 `.waiver-tmp/cfg.json`、卷不敏感 `.WAIVER-TMP/cfg.json`、以及独立端到端 `workspace: ["order"]`（`DRW-ORD1`）与单独 `workspace: ["order/cfg.json/"]`（`DRW-ORD2`）单命令暂改恢复均命中 `isolation_violation=True`、`green_gate_ok=False`、`E_FIELD_OUT_OF_RANGE` 零写。 |
| **#3 非 `.py` 断言源** | `src/codist/waiver_manifest.py:35-46`；`src/codist/closure.py:1013-1017,1060`；`src/codist/waiver_receipt_model.py:170-173`；`src/codist/evidence_waiver.py:214-232` | `assertions_digest` 不再过滤 `.py`，改为绑定性质评审落账时的全树 `snapshot_digest` + `commands` + `file_checks`；任何非 `.py` 文件（含 `~examples.txt` 与目录 `assets/.lock/examples.txt`）变化都令 `assertions_sha256` 失配、`assertions_intact=False` 并拒绝。 | `test_t13_snapshot_and_seven_counterexamples`（`:1475-1491`）：`run_dt.py` 以 `rglob('*.txt')` 跑 `doctest.testfile`；评审后、首张收据前分别清空 `~examples.txt` 与 `assets/.lock/examples.txt`（零示例、`green_gate_ok=True`），即使第二授权绑定新收据仍因 `assertions_intact=False` 被拒且零写。 |
| **#4 `depends_on` 继任义务** | `src/codist/waiver_receipt_model.py:106,111-128` | `_norm_deps` 将 `depends_on` 规范为 `(drawing_id, task_id)` 集合，`covers()` 同时要求 `old_deps <= new_deps` 与 `prerequisite`/`steps`/`expected`/`deliverables`/`must_not`/`traces`/`done_when` 全覆写。 | `test_cross_drawing_successor_inherits_obligations`（`:640-680`）：原任务含 `depends_on=["T00"]`，新增 `missing-depends-on`（空）与 `wrong-drawing-depends-on`（`["T00"]` 指错图）均 `successor_complete=False` 且零写拒绝；`["DRW-0094/T00"]` 正控通过。 |
| **#5 评审债行哈希错绑** | `src/codist/waiver_receipt_model.py:134-140`；`src/codist/closure.py:988` | `review_debt_hashes(raw, block, artifact_hash)` 校验 64-hex 哈希并要求 `row.get("artifact") == {"kind": "drawing", "id": ..., "rev": ..., "hash": artifact_hash}`（含 `_unique_dict`），`closure._host_finding_hashes` 传入 `drawing_schema.drawing_hash(block)`。 | `test_t13_snapshot_and_seven_counterexamples`（`:1492-1506`）：`REVIEW-DEBT.json` 同 id/rev 但 `hash="1"*64` → `finding_verified=False`、`E_LEDGER_SCHEMA` 零写拒绝；改为真实 `art["hash"]` 正控签发成功。 |
| **#6 候选映射** | `src/codist/closure.py:998-1000,1025-1030`；`src/codist/waiver_snapshot.py:74-81`；`src/codist/ledger_store.py:86-91`；`src/codist/drawing.py:1185-1188` | 保持 T12 闭环语义并消除二次读活树 TOCTOU：候选字节从已复制的 `staged/src` 覆写到 `staged/dst`，`source_map` 进 `identity_digest` 与收据，锁内校验 `source_map` 与候选源存在。 | `test_t12_input_identity_and_counterexamples`（`:1379-1384`，`RV-CAND`）与 `test_waiver_bound_to_finding_hash`（`:942-1027`，`RV-REG`）。 |
| **#7 同进程伪造 `mint_host_run`** | **不在本班范围（操作员已裁定单列记债）** | 按操作员裁定记入 backlog 与 REVIEW-DEBT（owner=`supervisor`、到期 `2026-12-15`）；保留既有 `HostRun` 空 `snapshot_digest` 与无 `_WITNESS` 拒绝（`waiver_receipt_model.py:18-32`、`ledger_store.py:82`）。 | `test_t12_input_identity_and_counterexamples`（`:1332-1340`）保留既有空摘要/无见证反例；未建进程隔离或密钥。 |
| **#8 `close_drawing` 的 `check_at` 与跨日重核** | `src/codist/drawing.py:1164,1179-1219`；`src/codist/waiver_receipt_model.py:18-32`；`src/codist/closure.py:1062,1387`；`src/codist/ledger_store.py:86-92` | `close_drawing` 与 `record_evidence_waiver` 准备阶段均用 `utc_now_ms()`，锁内 `_verify_drawing_waiver` 与 `_approve_waiver` 均读取最终时钟 `final_at = utc_now_ms()` 核验授权；`HostRun` 记录 `eval_day`（UTC 日），`close_drawing` 锁内跨 UTC 午夜时丢弃旧收据重新取证，`_verify_drawing_waiver`/`_approve_waiver`/`confirm` 均拦截跨日旧收据。 | `test_t13_snapshot_and_seven_counterexamples`（`:1507-1551`）：① 传 `at=11:59:59+08:00`、授权 `12:00:00` 到期、锁内推至 `12:00:01` → `E_LEDGER_SCHEMA` 零写（`11:59:59` 正控关图成功）；② 人工 AC `due=2026-12-01`、授权有效、准备在 `2026-12-01T23:59:59Z`、锁内推至 `2026-12-02T00:00:01Z` → `close_drawing` 重取证并报 `E_FIELD_OUT_OF_RANGE` 零写，`record_evidence_waiver` 锁内报 `E_LEDGER_SCHEMA` 零写。 |
| **#9（P2）同一瞬间两个时区** | `src/codist/evidence_waiver.py:46-50`；`src/codist/closure.py:990-997,1051-1054` | `evidence_waiver._iso_moment` 将有效带时区瞬间统一归一到 `timezone.utc`，使限期判定的日期恒取同一 UTC 日历日，与输入偏移及宿主机本地时区无关。 | `test_t13_snapshot_and_seven_counterexamples`（`:1520-1533`）：`due=2026-12-01` 时 `2026-12-01T16:01:00Z` 与 `2026-12-02T00:01:00+08:00` 均通过；`2026-12-02T00:01:00Z` 与 `2026-12-02T08:01:00+08:00` 均以 `"绿门或 PRD AC"` 拒绝。 |

## 2. 必须自证命令、退出码与收据摘要

1. **C-47**：`$env:PYTHONPATH="src"; py -X utf8 -m unittest tests.test_m10_waiver -v` → **exit 0**
   - 收据：`Ran 10 tests in 62.400s — OK`（6 个 PRD 方法 + `test_cross_drawing_successor_inherits_obligations` + `test_scoped_cases_setup_order_and_failure` + `test_t12_input_identity_and_counterexamples` + `test_t13_snapshot_and_seven_counterexamples` 全部 `ok`）。
2. **C-48**：`$env:PYTHONPATH="src"; py -X utf8 -m unittest tests.test_m10_waiver.Waiver` → **exit 0**
   - 收据：`.......... / Ran 10 tests in 56.077s — OK`。
3. **C-49**：`$env:PYTHONPATH="src"; py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt` → **exit 0**
   - 收据：`Ran 31 tests in 83.531s — OK`。
4. **图纸检查**：`$env:PYTHONPATH="src"; py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → **exit 0**
   - 收据：`pass`。
5. **ARCH 检查**：`$env:PYTHONPATH="src"; py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**
   - 收据：`arch.line_limit: 400`，仅既有施工期告警 `W_ARCH_PLANNED_MATERIALIZED`（`waiver_snapshot.py` 待督导转正）与 `W_ARCH_BUDGET_UNCALIBRATED`，无 block。
6. **ARCH headroom**：`$env:PYTHONPATH="src"; py -X utf8 -m codist.arch headroom` → **exit 0**，八文件均无负剩余。

## 3. 行数与余量表（全部满足合同上限与 ARCH headroom）

| 文件 | 变更前 | 变更后 | 合同上限 | 净变化 | ARCH headroom |
|---|---:|---:|---:|---:|---:|
| `src/codist/waiver_snapshot.py` | 新建 | 98 | ≤ 100 | +98 | 302（普通 400） |
| `src/codist/closure.py` | 1493 | 1497 | ≤ 1554 | +4 | +3（1500 锚） |
| `src/codist/waiver_manifest.py` | 120 | 46 | ≤ 120（净减 ≥ 40） | **−74** | 354（普通 400） |
| `src/codist/waiver_receipt_model.py` | 188 | 189 | ≤ 190 | +1 | 211（普通 400） |
| `src/codist/evidence_waiver.py` | 296 | 294 | ≤ 310 | −2 | 106（普通 400） |
| `src/codist/drawing.py` | 1665 | 1676 | ≤ 1710 | +11 | +4（1680 锚） |
| `src/codist/ledger_store.py` | 425 | 423 | ≤ 425（净增 0） | **−2** | +122 |
| `tests/test_m10_waiver.py` | 1438 | 1557 | ≤ 1560 | +119 | 不适用 |

## 4. 独立复审轨迹（`gpt-6.2-astra`, `effort=high`）

- r1（[astra-r1.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-r1.md)）：`fail`（3 类 P1：`~` 前缀文件名、Windows `.WAIVER-TMP` 大小写、跨 UTC 午夜人工 AC）→ 修补并重跑。
- r2（[astra-r2.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-r2.md)）：`fail`（3 P1 + 1 P2：文件/目录同名排除、`Path.walk(on_error=...)`、无尾斜杠 `workspace`、大小写敏感卷测试可移植性）→ 修补并重跑。
- r3（[astra-r3.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-r3.md)）：`fail`（2 P1 + 1 P2：`TEMP` 文件/目录区分、`order/./cfg.json` 规范化、`_collect` 复扫 `OSError` 转换）→ 修补并重跑。
- r4（[astra-r4.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-r4.md)）：`fail`（1 P1：`order/cfg.json/` 带尾斜杠指向已有普通文件）→ 修补并重跑。
- r5（[astra-r5.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-r5.md)）：`fail`（1 P1：Windows 8.3 短名别名与 `order/cfg.json/` 独立端到端用例）→ 在副本上以 `Path.resolve()` 统一计算 `ws`/`locked` 并拆分独立用例重跑。
- r6（[astra-final.md](file:///F:/codist/dispatch/DRW-0057/T13/astra-final.md)）：**`verdict: pass`**（0 P0 / 0 P1 / 0 P2）。

## 5. 明确未做的事

- 未修改任何保护区文件（真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试）、未改 `review.waived` 到期语义、未改 `finding.adjudicated` v1 解释。
- 未实现 T12 #7 的进程隔离与一次性密钥（按操作员决定单列记债，owner=`supervisor`、到期 `2026-12-15`）。
- 未执行 `arch register` 或将 `waiver_snapshot` 从 `planned` 转正为 `existing`（属督导受理后动作）。
