请独立复审 DRW-0057 rev8 / T12（AC-211 收尾：两层输入清单、断言基线、宿主重算原 finding、候选映射显式化、写边界产物证人与最终时刻、销债限期人工 AC 时钟统一）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T11/astra-final.md`、`dispatch/DRW-0057/T12/prompt.md` 与 `drawings/DRW-0057.md`（T12 段 D-69…D-77、C-44…C-46、`must_not`）；范围严格限合同九个代码/测试文件。
请逐条核对 `astra-final.md` 的 8 条 P1 + 1 条 P2 是否已被真实修补并被反例锁死；若发现新的可静态复核反例，请按 P0/P1/P2 写出具体反例与 `file:line` 并给 `verdict: fail`；若全部闭环且无阻断，请给 `verdict: pass`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T11/astra-final.md`（8 条 P1 + 1 条 P2）

| # | 原复审项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| 1 | **P1 · D-61/D-63：清单漏项（缺失输入/反向误拒）** | `src/codist/waiver_manifest.py:52-120`（`script_refs`/`command_refs`/`classify_paths`/`entry_state`/`input_manifest`）；`src/codist/closure.py:975-1005,1073-1081,1395-1396`；`src/codist/ledger_store.py:62-83` | 扫描命令及 `.py` 脚本 AST 引用并区分存在/缺失（`{"exists": False, "kind": "file", "sha256": None}`）；锁内用 `_read_identity` 与 `manifest_digest` 复核。`_closure_manifest_paths` 纳入 PRD `rerun_spec()["snapshot_paths"]`（如 `assets/proof.txt`），修复收口副本遗漏。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1352-1404`）：`hold.json` 收集时不存在、落账/拿锁前创建 → 签发与收口均拒且零写；`assets/proof.txt` 在收口副本正常通过。 |
| 2 | **P1 · D-61/D-63：首尾字节相同不证明执行时相同** | `src/codist/waiver_manifest.py:93-102`；`src/codist/closure.py:622-645,676-688,715-755,1039-1064,1089-1092` | `classify_paths` 将已存在文件与受保护树锁定在 `identity`，仅新建写目标与 `.waiver-tmp/` 入 `workspace`。`_FIXED_PYTHON` 审计钩子在执行期禁止写入任何非 `workspace` 路径；每次 setup/case/command 结束后 `check_id()` 即刻重算 staged identity，并在跑后复算真实根 `after_identity_sha256`；`_collect` 亦将 `check_id` 传入 `_run_evidence`。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1405-1416`）：`RV-SETUP-MUT` 中 `cfg.json` 初始为 `"bad"`，setup 暂改 `"ok"`、c2 恢复 `"bad"` → `green_gate_ok=False`，签发报 `E_FIELD_OUT_OF_RANGE` 且零写。 |
| 3 | **P1 · D-61/D-62：断言完整性没有评审时的基线** | `src/codist/waiver_manifest.py:119-120`；`src/codist/closure.py:1030-1032,1066`；`src/codist/waiver_receipt_model.py:170-171,181`；`src/codist/evidence_waiver.py:214-216,227-228` | `assertions_digest` 对全部 `.py` 身份状态、命令与文件断言求哈希；性质评审原件必填 `assertions_sha256` 基线，缺失或与当前复跑不符时 `assertions_intact=False` 且 `decide()` 以 `E_LEDGER_SCHEMA` 拒绝。 | `test_waiver_bound_to_finding_hash`（`tests/test_m10_waiver.py:983-1002`：`RV-PRE-MUT` 评审后、首张收据前改断言为 `pass`，即使第二授权绑定改后收据仍被拒）与 `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1379-1385`：`RV-NOBASE` 缺基线被拒）。 |
| 4 | **P1 · D-61：跨图身份对了，义务仍可漏** | `src/codist/waiver_receipt_model.py:114,122-127` | `_supersession_checks` 核对 `target.get("prd") == block.get("prd")`；`covers()` 核对 `traces.prd` 精确相等、`req_refs`/`ac_refs` 子集、以及 `prerequisite`/`steps`/`expected`/`deliverables`/`must_not`/`done_when` 全部义务字段。 | `test_cross_drawing_successor_inherits_obligations`（`tests/test_m10_waiver.py:664-699`）：`missing-prereq`（删 `prerequisite`）与 `wrong-prd`（改 `traces.prd.hash`）均 `successor_complete=False` 并零写拒绝。 |
| 5 | **P1 · D-64：原 finding 可由调用方自证** | `src/codist/closure.py:1006-1016,1063`；`src/codist/waiver_receipt_model.py:133-138,172,181`；`src/codist/evidence_waiver.py:229-230` | 宿主在 `_host_finding_hashes` 从当前 `staged` 的 `RUN-DEBT.json` / `teaching` / `REVIEW-DEBT.json` 重算有效 finding 哈希集合，无真实债行或未过期时 `finding_verified=False`，`decide()` 直接拒。 | `test_scoped_cases_setup_order_and_failure`（`tests/test_m10_waiver.py:713-720`）：无 `RUN-DEBT.json` 时自填 `"c"*64` 构链（`RV-NO-DEBT`），`finding_verified=False` 并以 `E_LEDGER_SCHEMA` 零写拒绝。 |
| 6 | **P1 · D-64：读到了候选，门却未必读到候选** | `src/codist/closure.py:996-1005,1023-1028,1036-1044,1064`；`src/codist/waiver_manifest.py:108-117`；`src/codist/drawing.py:1144,1184`；`src/codist/ledger_store.py:77-83` | 候选路径通过 `source_map = {primary: source}` 显式声明并纳入 `manifest_digest` 与收据；`_stage_manifest` 同时记录原盘正本与候选状态，并将候选字节 staging 到门读取的 `drawings/<id>.md`；写边界与图纸消费均核对 `source_map` 及候选文件存在。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1417-1422`：`RV-CAND` 候选在 `candidate.md`、文件断言读 `drawings/DRW-CAND.md`，`source_map` 显式记录且文件断言与绿门通过）及 `test_waiver_bound_to_finding_hash`（`tests/test_m10_waiver.py:967-982`）。 |
| 7 | **P1 · D-65：写边界验证了内容，未验证宿主来源** | `src/codist/waiver_receipt_model.py:14-35`；`src/codist/ledger_store.py:71-83`；`src/codist/drawing.py:1184` | `HostRun` 增加模块私有见证 `_WITNESS` 与 `verified_origin()`，拒绝空清单或非 `mint_host_run` 构造对象；`_approve_waiver` 在锁内重读实时磁盘 `live_id`，独立重算 `manifest_digest(live_id, source_map)` 并核对 `receipt["tree_snapshot_sha256"]` 与评审原件在清单内。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1369-1377`）：同进程构造空清单 `HostRun` 及带路径但无产地见证 `HostRun` 并注入 `_host_waiver` → 写边界以 `E_LEDGER_SCHEMA` 零写拒绝。 |
| 8 | **P1 · D-65：授权在最终复核前已可能到期** | `src/codist/drawing.py:1168-1169,1186`；`src/codist/ledger_store.py:84`；`src/codist/evidence_waiver.py:219-221`；`src/codist/closure.py:1397-1399` | 写边界 `_approve_waiver` 以 `at=event["at"]`、`check_at=utc_now_ms()` 分别传给 `decide()`，不再用 `event["at"]` 冒充 `check_at`；`decide()` 对 `wgrant` 同时校验 `waiver_at` 与最终 `verify_at` 均 `< expires_at`。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1386-1391`：`RV-MIDEXP` 在 11:59:59 拿锁、进入 `_approve_waiver` 时钟推进到 12:00:01，12:00:00 到期的授权被 `E_LEDGER_SCHEMA` 零写拒绝）。 |
| 9 | **P2 · D-66：销债复跑混入另一个时钟** | `src/codist/closure_debt.py:270`；`src/codist/closure.py:1017-1022,1033,1061-1063,1112` | `waive_decision` 显式透传 `check_at` 给 `run_waiver_rerun`；`_manual_acs_verified` 按核验瞬间（`eval_day` 与 `ra <= moment`，不再回退机器当天且拒无时区/缺失 `at`）判限期人工 AC；`_collect_fixed` 透传同一 `today` 给 `run_waiver_rerun` 消除跨时区日界不一致。 | `test_t12_input_identity_and_counterexamples`（`tests/test_m10_waiver.py:1423-1434`：`RV-MAN` 在次日墙钟重放 `2026-12-01T11:59+08:00` 通过，重放 `2026-12-02T09:00+08:00` 被拒）。 |

## r2 补充说明（三条红的根因修复）

r1 末段因网络断线未收尾时出现的 3 条失败（`test_green_gate_still_required`、`test_report_has_three_columns`、`test_waiver_bound_to_finding_hash`）经实测定位为跨时区日界问题：测试夹具 `T0 = 2026-12-01T10:00:00+08:00` 在本机本地时区（UTC-5）下由 `arch_impact.verdict_day` 归一化为 `2026-11-30`，而夹具 `run_debt_due` 恰好设为 `"2026-11-30"`（到期当天未过期），导致 `closure.check`/`closure.confirm` 未触发 `E_RUN_DEBT_EXPIRED`。本次同步做了两处修正：
1. `src/codist/closure.py:1008,1017-1022,1033,1061-1063,1112`：`run_waiver_rerun` 接收可选 `today`，`_collect_fixed` 透传同一 `today`，保证里程碑收口 `check_debt_tables` 与 `run_waiver_rerun` 使用同一判定日；`_host_finding_hashes` 对 `today is None` 改为 fail-closed；`_manual_acs_verified` 对非法/缺失 `at` 改为 fail-closed；`_collect` 将 `check_id` 传入 `_run_evidence`。
2. `tests/test_m10_waiver.py:106,308`：夹具默认过期债日由 `"2026-11-30"` 改为 `"2026-11-29"`（在全球任意时区 UTC-12..UTC+14 下均严格早于 `T0`），并压缩重复夹具声明使文件从 1453 行降至 1438 行（≤ 1443 上限），断言零删减。

## 本地门禁与行数自证（供复审参考，非独立复核）

- C-44 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 9 tests OK。
- C-45 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 9 tests OK。
- C-46 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_debt`：exit 0，Ran 27 tests OK。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0（仅既有 `W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` 施工期告警）。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，九个文件均无负剩余：

| 文件 | 实测 / 合同上限 | 合同余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_manifest.py` | 120 / 120 | 0 | 280（普通 400） |
| `src/codist/waiver_receipt_model.py` | 188 / 190 | +2 | 212（普通 400） |
| `src/codist/evidence_waiver.py` | 296 / 310 | +14 | 104（普通 400） |
| `src/codist/closure.py` | 1493 / 1554 | +61 | +7 |
| `src/codist/drawing.py` | 1665 / 1710 | +45 | +15 |
| `src/codist/ledger_store.py` | 425 / 425 | 0 | +120 |
| `src/codist/closure_debt.py` | 430 / 430 | 0 | 0 |
| `src/codist/closure_model.py` | 930 / 935 | +5 | 0 |
| `tests/test_m10_waiver.py` | 1438 / 1443 | +5 | 不适用 |
