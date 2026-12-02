STATUS: blocked

# DRW-0057 / T12（r2）阻塞回执：门禁与行数已全绿，卡在独立复审 `codex exec -s read-only` 沙箱执行挂起

> 严格遵守“复审到 `verdict: pass` 才写 `STATUS: ready` 和 `report.md`”规则，本轮未创建 `dispatch/DRW-0057/T12/report.md`，也不标 `STATUS: ready`。

## 一、已跑到哪一步（1–3 项全部完成并实跑通过）

### 1. 三条红用例根因定位与修复

实测诊断确认三条失败均源自同一跨时区日界问题（并非清单误拒或基线未接线）：
- 本机系统时区为 `UTC-05:00`（EST），夹具常量 `T0 = 2026-12-01T10:00:00+08:00` 经 `arch_impact.verdict_day` 归一化为本地日历日 `2026-11-30`；
- 夹具 `RUN-DEBT.json` 默认 `due` 设为 `"2026-11-30"`（到期当天未过期），导致 `closure.check`/`closure.confirm` 中 `check_debt_tables` 未产生 `E_RUN_DEBT_EXPIRED` 缺口（`findings == []`），从而：
  - `test_green_gate_still_required` 的 `gaps` 只剩 `E_MILESTONE_NOT_READY`；
  - `test_report_has_three_columns` 无需豁免，`counts.waived` 为 `0`；
  - `test_waiver_bound_to_finding_hash` 竞态撤权后仍无缺口，返回 `0` 而非 `2`。

本次修复（严格限制在 T12 九文件写集内，**零删减断言、零放宽判据**）：
- `src/codist/closure.py`：
  - `run_waiver_rerun`（`closure.py:1033,1061-1063`）与 `_manual_acs_verified`（`closure.py:1017-1022`）接收可选 `today` / `day`，`_collect_fixed`（`closure.py:1112`）透传与 `check_debt_tables` 一致的 `today`，彻底消除里程碑收口与宿主豁免复跑之间的跨时区日界不一致；
  - `_host_finding_hashes`（`closure.py:1008`）对 `today is None` 改为 fail-closed；`_manual_acs_verified`（`closure.py:1022`）对缺失/无时区的 `at` 改为 fail-closed；
  - `_collect`（`closure.py:1089-1092`）与 `_run_evidence`（`closure.py:733-757`）透传 `check_identity`，覆盖里程碑收口取证期的中途改写+恢复。
- `tests/test_m10_waiver.py`：
  - `_seed_run_debt`（`test_m10_waiver.py:106`）与 `_setup_milestone_fixture`（`test_m10_waiver.py:308`）的默认过期债日由 `"2026-11-30"` 改为 `"2026-11-29"`（在 UTC-12 至 UTC+14 任意主机时区均严格早于 `T0`）；
  - 压缩导入与重复夹具字典换行，将文件从 **1453 行** 收到 **1438 行**（上限 1443，余量 +5），所有 9 个用例与全部断言零删减。

### 2. 九个文件行数与余量（全部 ≥ 0）

| 文件 | 实测 / 合同上限 | 合同余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_manifest.py` | 120 / 120 | 0 | 280（400 普通限额） |
| `src/codist/waiver_receipt_model.py` | 188 / 190 | +2 | 212（400 普通限额） |
| `src/codist/evidence_waiver.py` | 296 / 310 | +14 | 104（400 普通限额） |
| `src/codist/closure.py` | 1493 / 1554 | +61 | +7 |
| `src/codist/drawing.py` | 1665 / 1710 | +45 | +15 |
| `src/codist/ledger_store.py` | 425 / 425 | 0 | +120 |
| `src/codist/closure_debt.py` | 430 / 430 | 0 | 0 |
| `src/codist/closure_model.py` | 930 / 935 | +5 | 0 |
| `tests/test_m10_waiver.py` | 1438 / 1443 | +5 | 不适用 |

### 3. 六项必跑门禁 + 补充回归（全部实跑通过）

- C-44：`PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v` → **exit 0**（Ran 9 tests in 39.475s, OK）
- C-45：`PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver` → **exit 0**（Ran 9 tests in 34.688s, OK）
- C-46：`PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_debt` → **exit 0**（Ran 27 tests in 68.707s, OK）
- 图纸门禁：`PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → **exit 0**（`pass`）
- 架构检查：`PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**（仅既有 `W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` 施工期告警）
- 行数余量：`PYTHONPATH=src py -X utf8 -m codist.arch headroom` → **exit 0**（九个文件均无负剩余）
- 补充回归：`PYTHONPATH=src py -X utf8 -m unittest tests.test_closure_clock tests.test_milestone_close tests.test_event_payload_shapes tests.test_ledger_core_closure` → **exit 0**（Ran 48 tests in 2.956s, OK）

### 4. 复审题已就绪

已写入 `dispatch/DRW-0057/T12/review-task-r1.md`，逐条对照 `dispatch/DRW-0057/T11/astra-final.md` 的 8 条 P1 + 1 条 P2 列出改动 `file:line`、修复机理及锁死反例位置。

## 二、卡点定位（为什么停在这里）

- **卡在对象 / 规则**：第 4 项 `gpt-6.2-astra` 独立只读复审（`scripts/review.py` → `codex exec -s read-only`），未拿到 `verdict: pass` 不得写 `report.md`。
- **实测故障现象**：
  1. 执行 `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T12/review-task-r1.md --out dispatch/DRW-0057/T12/astra-r1.md --model gpt-6.2-astra --effort high --timeout 600`，两次尝试（601s / 600s）均超时退出（`exit 1`），`dispatch/DRW-0057/T12/astra-r1.md` 为 0 字节。
  2. 检查 `dispatch/DRW-0057/T12/astra-r1.attempt1.log`、`astra-r1.attempt2.log` 与对应 Codex 会话记录：API 连接正常，`gpt-6.2-astra` 在 10–18 秒内返回首段回复并发出第一个 `exec_command` 工具调用，随后 **`codex exec -s read-only` 在 `exec_command` 处无限挂起**，直至 600s 被 `review.py` 强杀。
  3. 最小复现探针（`low` effort、仅读 `src/codist/waiver_manifest.py` 第 1 行）同样在 18 秒内收到模型发出的 `exec_command`（`Get-Content -LiteralPath 'src/codist/waiver_manifest.py' -Encoding UTF8 -TotalCount 1`），随后挂起超过 70 秒无返回（已取消清理）。
  4. 本轮严格遵守沙箱边界，未尝试放宽 `-s read-only` 或改动宿主 Codex 配置/服务。

## 三、未碰禁区确认

- 除 `src/codist/closure.py`、`tests/test_m10_waiver.py` 与 `dispatch/DRW-0057/T12/{review-task-r1.md,blocked.md,astra-r1*}` 外，未修改任何文件；
- 未改动账本、图纸、PRD、ARCH、`reviews/`、`docs/` 或其它测试；未执行任何 Git 写操作。

## 四、可执行下一步

请督导或操作员在宿主主终端（或确认 `codex-windows-sandbox-service` 响应正常后）直接运行独立复审：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T12/review-task-r1.md --out dispatch/DRW-0057/T12/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800
```

若 `dispatch/DRW-0057/T12/astra-r1.md` 产出 `verdict: pass`，再由下一棒或督导据实落盘 `dispatch/DRW-0057/T12/report.md`（`STATUS: ready`）；若仍有新 finding，则按 finding 修补后再复审。
