# M7B T5-FIX1 验收回执

`STATUS: pass`

**结论**：`gpt-6.2-astra` r3 复审 **P0=0 P1=0 P2=0 P3=0（CONCLUSION: pass）**；r1 全部 9 P1 + 1 P2 及 r2 残留 3 P1 + 1 P2 advisory 全部闭环；已提交至主分支 **`1aaad43`**（`1aaad43ba48401768d65c75ffda4bf640382b03f`）。

---

## 1. 10 条 r1 Findings 逐条闭环表

| 编号 | 修法 | 回归用例 / 断言名 | 证据命令 |
|---|---|---|---|
| **P1-1** | `tests/gate_remedies.py:scan_emitted_codes` 新增 `MESSAGE_CODE_PREFIX` 扫描非文档串及 f-string 首段 `CODE:` 前缀，捕获 12 个真实 CLI 拒码（全集 407→419） | `GateLiveness.test_scanner_catches_message_prefixed_codes`（含 `--fail-on E_MADE_UP` 实跑及文档串排除） | `unittest tests.test_gate_liveness` |
| **P1-2** | 将 `E_PLACEHOLDER_MISSING` 从 `tests/fixtures/emitted-codes.json` 移入 `STATE_GATES`（F5），在 `F5b_placeholder_missing` 实证不改候选一字节、落匹配占位后清零 | `GateLiveness.test_c5`（`F5b_placeholder_missing`，前后比对 `candidate_bytes_before`） | `unittest tests.test_gate_liveness` |
| **P1-3** | `STATE_GATES` 全部 8 条 `BLOCK_*` 人工裁决条目改为完整必填参数的可执行操作员命令，移除所有只读 `flow check --ladder` 与纯 `ledger verify` | `GateLiveness.test_human_decision_remedies_are_executable_not_readonly_diagnostics`（8 条隔离根实跑 exit 0，回读 `review.waived`） | `unittest tests.test_gate_liveness` |
| **P1-4** | `_state()` 显式拆分 `state_changes`/`remedy`/`verify`/`alt_state_changes`/`alt_remedy`；`_prove_transition` 强制每步非空绑定；F6 拆 5 步逐码清零并实跑 5 码 `verify`；F7a 绑定 `alt_state_changes` 与 `alt_remedy[0..1]` | `GateLiveness.test_c5`（22 码逐条覆盖断言）+ `GateLiveness.test_corrupted_remedy_argv_is_detected`（含无效 argv 与空 `state_refs`/`cmd_refs` 负例） | `unittest tests.test_gate_liveness` |
| **P1-5** | 新增 `ProbeError`、`_probe_cli_json_result`、`_probe_cli_text_result(exit_code_requires=...)`，空 stdout / 坏 JSON / `E_INPUT` exit 3（含 F9 `3+E_INPUT`）一律抛错 | `GateLiveness.test_probe_rejects_unparseable_or_input_error_output`（含 `(3, "", "E_INPUT: ...")` 默认与 F9 配置双负例） | `unittest tests.test_gate_liveness` |
| **P1-6** | F7b 对隔离根真实已注册快照 `arch/ARCH-0001.rev3.md` 分别删除与篡改，验证 `arch rebuild` 拒报 `E_ARCH_SNAPSHOT_MISSING` / `E_ARCH_SNAPSHOT_HASH` 且不写 `REGISTRY.json`，恢复原始字节后重建通过 | `GateLiveness.test_c5`（`_run_f7` F7b，`corrupt_env_verified` 含两快照码） | `unittest tests.test_gate_liveness` |
| **P1-7** | 阶段一先对 4 张受影响老图执行真实 `codist.drawing close`（核验账本 `drawing.closed`），升版后 `prd_revision scan --json` 退 0，按 `item["drawing_id"]` 核对 `stale_drawings == []`、`historical` 精确含 4 图（`closure=="drawing.closed"`），无关图 DRW-0099 作对照；阶段二收口后再扫同一根确认 `stale_drawings == []` | `SixAcTighteningE2E.test_closed_affected_drawings_exempted_as_historical` + `SixAcTighteningE2E.test_c6` | `unittest tests.test_six_ac_tightening_e2e` |
| **P1-8** | 补全 6 条 AC 行为级正反例；AC-48 检命令/判定值（含 `merged`）/事件类型/错误码四维漂移；AC-81 校验四字段与解析门/白名单并真实写入 `Ledger(root)` `note.recorded(kind="command_substitution")`，`src/codist/closure.py` 统计 `counts.command_substitutions`（被拒=0、合法=1） | `SixAcTighteningE2E.test_c6`（回读 `Ledger(root).verified_events()` + `ledger verify --full` + 真实 `closure check/confirm` M1=1/M2=0） | `unittest tests.test_six_ac_tightening_e2e` |
| **P1-9** | 在最终写集（含 `closure.py`）重跑全量并覆盖写入 `dispatch/M7B/T5/full-suite.out`，确认无 `test_current_segment_references_have_explicit_repository_allowlist` 失败，仅剩唯一获准的 M6 已知红 | `dispatch/M7B/T5/full-suite.out`（3454 tests / 1 failure / 3 skipped） | `unittest discover -s tests -t .` |
| **P2-1** | F9d/F9e 纯函数探针改记真实名 `milestones.arch_gate_report`，并在解除前各自执行一次阻塞态真实 CLI `codist.milestones confirm --json`（exit 2 命中目标码）记入 `codist.milestones confirm` | `GateLiveness.test_c5`（`_run_f9` F9d/F9e，`liveness-summary.json` 双观测点） | `unittest tests.test_gate_liveness` |

---

## 2. AST 全码扫描与三分类计数（来源：`dispatch/M7B/T5/liveness-summary.json`）

| 分类 | 数量 | 说明 |
|---|---:|---|
| AST 扫描全集（`scan_emitted_codes()`） | **419** | 407 独立字面量 + 12 消息开头 `CODE:` 前缀；两两不相交且并集 = 419 |
| `STATE_GATES`（跨制品状态门） | **30** | 8 条 `human_decision_only`（全部 `BLOCK_*`）+ 22 条可执行状态门（100% 触发并实跑清零） |
| `CORRUPT_ENV`（账本/快照/环境损坏） | **26** | 含 `E_CHANNEL_CONFIG`、`E_LEDGER` 及 F7b 实跑验证的 4 码 |
| `EDIT_CANDIDATE`（`tests/fixtures/emitted-codes.json`） | **363** | 严格排序无重复（移除 `E_PLACEHOLDER_MISSING`，新增 9 条候选/用法拒码） |

---

## 3. 九族跃迁证明汇总（来源：`dispatch/M7B/T5/liveness-report.json`）

| 族 | 触发的码 | remedy / 变更与复验序列 | 结束活跃集 | override |
|---|---|---|---|---:|
| **F1** | `[]` | （改无关条款 + 新增 REQ，仅产 `W_ARCH_PRD_BEHIND_CLEAN`，0 状态码） | `[]` | 0 |
| **F2** | `E_IMPACT_MISSING`, `E_IMPACT_HOLD`, `E_ALIGNMENT_REQUIRED` | `impact_cone record` → `impact_cone check` ×2 → `drawing amend --reason align` → `task.accepted` → `impact_cone check` | `[]` | 0 |
| **F3** | `E_IMPACT_CONE_MISMATCH`, `E_IMPACT_CONE_UNANSWERED` | F3a/F3b 各执行 `impact_cone record` → `impact_cone check` | `[]` | 0 |
| **F4** | `E_ARCH_PRD_NOT_LATEST`, `E_ARCH_STALE`（另观测到 `E_IMPACT_HOLD`/`E_ALIGNMENT_REQUIRED`） | F4a：`prepare_arch_rev2_file` → `arch register` → `arch check`；F4b：`drawing amend --reason align` → 同步工作稿 → `drawing check --stage list` | `[]` | 0 |
| **F5** | `E_REVIEW_RECORD_STALE`, `E_PLACEHOLDER_MISSING` | F5a：`review request` → 写新评审 → `review check`；F5b：`review request` → 落匹配占位（不改候选字节）→ `review_placeholder check` → `arch register` → `arch check --placeholder` | `[]` | 0 |
| **F6** | `E_ARCH_LAYER_IMPORT_OVERDUE`, `E_ARCH_CLOCK_READ`, `E_ARCH_RATCHET`, `E_RUN_DEBT_EXPIRED`, `E_PORT_EXEMPTION_EXPIRED` | 逐项清 5 例外/债务（活跃集 5→4→3→2→1→0）并逐码实跑各自 `verify` CLI（`arch check` ×2、`closure check` ×2、`portability check`） | `[]` | 0 |
| **F7** | F7a：`E_IMPACT_HOLD`, `E_ALIGNMENT_REQUIRED`；F7b CORRUPT_ENV：`E_HEAD_MISMATCH`, `E_ARCH_SNAPSHOT_MISSING`, `E_ARCH_SNAPSHOT_HASH`, `E_REGISTRY_DRIFT` | F7a：`prepare_claiming_arch_file` → `arch register rev3` → `impact_cone record`；F7b：`ledger recover` + 真快照删/改触发拒码后恢复原字节 `arch rebuild` + `drawing registry rebuild` | `[]` | 0 |
| **F8** | `E_ALIGN_RETIRE_REQUIRED`, `E_ALIGNMENT_REQUIRED`, `E_MILESTONE_NOT_READY` | `retire_old_symbols_and_land_tests` → `closure check` ×2 → `closure confirm` | `[]` | 0 |
| **F9** | `E_LEDGER_EMPTY`, `E_DRAWING_NOT_ACTIVE`, `E_PROGRESS_MISSING`, `E_PROGRESS_STALE`, `E_MS_ARCH_HOLD`, `E_MS_ARCH_STALE` | `arch register`；`dispatch activate`；`plan --write` + `plan --check` ×2；阻塞态 `milestones confirm`(exit 2) → `impact_cone record` + `milestones confirm`；重钉 ARCH rev6 → `milestones confirm` | `[]` | 0 |

---

## 4. 六处 AC 收紧行为级证据（`tests/test_six_ac_tightening_e2e.py`）

| AC | 行为级正反例证据 |
|---|---|
| **AC-08** | `TightAC08.test_tool_only_layout_optional`：4 工具齐全且无仓库布局仍退 0（`layout_status='optional_missing'`）；缺任一工具即使有布局亦退 2 并点名缺失项 |
| **AC-48** | `TightAC48.test_enum_sync`：校验命令、判定值（必含 `merged`）、事件类型、错误码四维闭集同步；四类漂移负例均准确报对应 drift 码 |
| **AC-69** | `TightAC69.test_tiered_parseability`：形态非法/shell 注入/非白名单运行器（`pytest`）硬拒（`block`）；合法 `unittest` 目标暂不存在降为 `warn:E_AC_UNREACHABLE`；目标存在退 `ok` |
| **AC-70** | `TightAC70.test_empty_ledger_missing`：无目录与空目录在 `verified_events`/`verify:--full`/`verify:--schema` 一律 `E_LEDGER_MISSING` 且不含 `E_SEGMENT_TAMPERED`；对照坏 JSON 段报 `E_SEGMENT_TAMPERED` |
| **AC-81** | `TightAC81.test_command_substitution_declared` + 隔离仓端到端：未声明与缺 4 必填字段任一项按 `E_AC_NOT_EXECUTED`；`pytest`/shell 注入被解析门拒 `E_AC_UNVERIFIABLE` 且不写账本（`closure check` 计数=0）；合法声明写入 `Ledger(root)` 并经 `verified_events()` 与 `ledger verify --full` 核验，真实 M1 `closure check/confirm` 报 `command_substitutions=1`（M2=0） |
| **AC-111** | `TightAC111.test_reuse_verdict_required`：闭集四项（`stdlib`/`oss`/`framework`/`in-house`）+ 非空理由通过；缺 `reuse`、未知闭集值、空白 `reason` 均被拒 |

---

## 5. `rejected-overengineering` 清单

无（10 条 r1 findings 全部有仓内反例，已全部实质闭环；r2 新增 P2 advisory 亦一并闭环）。

---

## 6. 自审逐轮表

| 轮次 | 模型 | 耗时 | 结论 | 文件 |
|---|---|---:|---|---|
| r1 | `gpt-6.2-astra` | —（督导代跑） | `P0=0 P1=9 P2=1 P3=0`（fail） | `dispatch/M7B/T5/review/codex-r1.md` |
| r2 | `gpt-6.2-astra` | 174s | `P0=0 P1=3 P2=1 P3=0`（fail；7 项闭环，剩 P1-4/P1-5/P1-8 + 1 advisory） | `dispatch/M7B/T5/review/codex-r2.md` |
| r3 | `gpt-6.2-astra` | 71s | **`P0=0 P1=0 P2=0 P3=0`（pass）** | `dispatch/M7B/T5/review/codex-r3.md` |

---

## 7. 门禁退出码表（最终写集实跑）

| 命令 | 退出码 | 结果摘要 |
|---|---:|---|
| `python -m unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace -v` | **0** | 26 tests OK |
| `python -m codist.arch check arch/ARCH-0001.md` | **0** | 通过（仅预期施工期 `W_ARCH_PLANNED_MATERIALIZED` 与既有审批棘轮告警；`closure.py` 1436/1440） |
| `python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | **0** | `impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）` |
| `python -m codist.portability check --all` | **0** | `清理 0 处，冻结 74 处`（本轮写集 0 违规） |
| `python -m unittest discover -s tests -t .` | **1**（允许） | `Ran 3454 tests in 1132.752s` / `FAILED (failures=1, skipped=3)`；唯一失败是允许的 M6 已知红 `test_m6_check_adds_no_prd_resigned_to_copy_ledger`（`E_ARCH_MODULE_UNMAPPED: src/codist/alignment.py`），收据见 `dispatch/M7B/T5/full-suite.out` |

---

## 8. 文件行数变化（改前 → 改后）

| 文件 | 改前行数 | 改后行数 | 净变化 | 备注 |
|---|---:|---:|---:|---|
| `src/codist/closure.py` | 1439 | 1436 | **-3** | 允许生产写集；低于 1440 上限，余量 4 行 |
| `tests/gate_remedies.py` | 471（r1 前工作树） | 700 | +229 | 新增前缀扫描、可执行 `BLOCK_*`、`state_changes`/`verify`/`alt_*` |
| `tests/fixtures/emitted-codes.json` | 361 | 369 | +8 | 355 → 363 码 |
| `tests/test_gate_liveness.py` | 1520 | 2295 | +775 | 严格探针、全绑定校验、F5b/F7b/F9 补强与 4 条定向回归 |
| `tests/test_six_ac_tightening_e2e.py` | 537 | 933 | +396 | 双阶段已收口豁免对照、六 AC 行为级实证、真实账本/收口替换计数与收口后再扫描 |

---

## 9. 提交信息

- Commit：`1aaad43ba48401768d65c75ffda4bf640382b03f`（`1aaad43`）
- Message：`M7B T5：全码 AST 扫描、三分类与九族跃迁证明（astra r3 P0=0 P1=0）`

---

## 10. 未决项（边界记录，留给后续里程碑，不越界改动）

1. **`drawing.reopened` 与 `kind: "align"` 交互边界**：`src/codist/drawing_checks.py:1948` 的 `REOPEN_TASK_KINDS = frozenset({"repair", "fix-only"})`（不在 T5 允许写集且零余量）目前不允许已落 `drawing.closed` 的图纸在 `drawing reopen` 后追加 `kind: "align"` 任务（报 `E_REOPEN_TASK_KIND`）。后续若需支持「已收口老图重开后原地 align」或「新图代为清零已收口老图的冲击锥挂起项」，建议在 M8 统筹调整 `drawing_checks.py` / `ownership.py` / `alignment.py`。
2. **T6 待办项（已知红）**：`arch/ARCH-0001.md` 转正 `alignment.py` 为 `existing`（解除 M6 唯一红）及重生成 `rev35__rev26` `impact@2`（解除不带 `--pair` 的 `impact_cone check` 退 2）均归 T6 处理。
