root agent idle; waiting up to 2h0m0s for 1 background task(s)
I have implemented the T02 and T03 changes and added the unit and regression tests strictly within the allowed write set. The targeted tests, `drawing check`, `doctor`, and full test suite are now running in the background; I will review the full results once they finish.
The 4 targeted test modules (`test_slice_digest`, `test_drawing_relations`, `test_worker_entry`, `test_adr_id_format`) all pass (86/86 OK), and all modified source files are within their line budgets. Waiting for the background full test suite (`task-67`) to finish so I can inspect the complete results.
The full test suite finished (3,639 tests): all 7 remaining failures are strictly caused by 3 out-of-write-set targets (`docs/DRAWING-CODES.md:71`, `tests/test_artifact_closure.py:512-515`, and `tests/fixtures/{amend-cycle,scope-change}/dispatch/*/dry-run.md`). Codex self-review (`r1`) is now running in the background; I will process its findings once it completes.
I have applied the fixes for Codex r1's P1 (blocking internal directory links under `ledger`/`reviews`/`dispatch` in `worker.py` at +0 lines) and the in-scope P2/P3 items (`slice_digest.py` leading-zero stripping, `drawing_schema.py` ASCII `[0-9]`, `worker.py` cross-platform `.lower()`, `change_support.py` docstring), plus added regression tests. Waiting for the targeted verification run (`task-110`) to complete before starting Codex r2 review.
All 87 targeted tests (`test_slice_digest`, `test_drawing_relations`, `test_worker_entry`, `test_adr_id_format`), `codist.drawing check drawings/DRW-0024.md --stage list`, and `codist.doctor` passed with exit code 0, and all source line budgets hold. Codex self-review `r2` (`task-114`) is now running in the background.
`STATUS: blocked`

**结论**：R05-A（T02 + T03）的全部生产代码改动、单测补充、行数水位控制与 Codex 两轮自评审（r2 写集内 **P0=0 / P1=0 / P2=0 / P3=0**）均已落地且严格守住 `order.json` 写集；但全量套件剩余 **7 条失败全部卡在授权写集之外的 3 处同步项**（含 `no_write` 中的 `docs/DRAWING-CODES.md`），按硬规矩 #1 未越权修改，已写入 [report.md](file:///F:/codist/dispatch/M8/REPAIR-03/R05A/report.md) 与 [receipt.md](file:///F:/codist/dispatch/M8/REPAIR-03/R05A/receipt.md)，提交 `propose(repair)` 请督导增补写权。

### 改动与行数水位

| 文件 | 改前 | 改后 | 净增 | 预算 | 关键改动 |
|---|---:|---:|---:|---:|---|
| [drawing_schema.py](file:///F:/codist/src/codist/drawing_schema.py#L76) | 1011 | 1011 | +0 | +0 | `ADR_ID_PATTERN` 改为 `r"ADR-[0-9]{2,3}"`（收两位/三位 ASCII，拒一位/四位/全角） |
| [slice_digest.py](file:///F:/codist/src/codist/slice_digest.py#L234-L265) | 350 | 362 | +12 | ≤+12 | `_norm_adr` 去前导零归一 + `_resolve_adrs` 精确优先、唯一归一、同号多义 fail-closed 并接入 `rel_adrs` |
| [drawing_codes.py](file:///F:/codist/src/codist/drawing_codes.py#L73-L76) | 746 | 746 | +0 | +0 | `E_ARCH_STALE` `fix` 拆为「上游升版重钉」与「同版核对订阅、勿升 revision」两因并列 |
| [worker.py](file:///F:/codist/src/codist/worker.py#L177-L188) | 400 | 400 | +0 | ≤+0 | `_protected` 纳入 `reviews/**/*.placeholder.json` 与 `dispatch/**/dry-run.md`（不误伤 `reviews/*.report.md` / `RV-*.json`），并阻断三棵受保护子树下的仓内目录 symlink/junction |
| [drawing_relations.py](file:///F:/codist/src/codist/drawing_relations.py#L305-L320) | 341 | 356 | +15 | ≤+15 | 首注册强制完整 64 位 `drawing_hash:` 行 + 合法带时区 `at:` 行；已注册按 DEC-08 跳过 |
| [drawing_arch_pin.py](file:///F:/codist/src/codist/drawing_arch_pin.py) | 713 | 713 | +0 | 禁改 | 未触碰 |

测试文件：[test_adr_id_format.py](file:///F:/codist/tests/test_adr_id_format.py)（新增）、[test_slice_digest.py](file:///F:/codist/tests/test_slice_digest.py#L1440-L1509)、[test_drawing_relations.py](file:///F:/codist/tests/test_drawing_relations.py#L47-L48)、[test_worker_entry.py](file:///F:/codist/tests/test_worker_entry.py#L291-L339)、[change_support.py](file:///F:/codist/tests/change_support.py#L118-L135)。

### 证据与自评审
- **目标四套测试**（`test_slice_digest` / `test_drawing_relations` / `test_worker_entry` / `test_adr_id_format`）：**87/87 OK**（exit `0`）。
- **只读检查与环境门**：`drawing check drawings/DRW-0024.md --stage list` exit `0`；`codist.doctor` exit `0`。
- **全量套件**：`Ran 3639 tests`，除已修复的 1 条新测试调用外，仅剩下列 7 条写集外失败（r2 后定向复核 60 条：`FAILED (failures=7)`，exit `1`）。
- **Codex 自评审**：
  - r1（[codex-r1.md](file:///F:/codist/dispatch/M8/REPAIR-03/R05A/codex-r1.md)）：`P0=0, P1=1, P2=6, P3=1`（修掉 `worker.py` 受保护子树目录链接 P1 及写集内 3 项 P2、1 项 P3）。
  - r2（[codex-r2.md](file:///F:/codist/dispatch/M8/REPAIR-03/R05A/codex-r2.md)）：写集内 **P0=0 / P1=0 / P2=0 / P3=0**；计入写集外待授权同步项共 **P0=0 / P1=0 / P2=3 / P3=0**。

### 阻塞点与可执行下一步（`propose(repair)`）
卡在 `order.json` 写集限制与硬规矩 #4（全量 0 失败）冲突，请督导授权同步以下 3 处（勿放宽生产门禁）：
1. [docs/DRAWING-CODES.md](file:///F:/codist/docs/DRAWING-CODES.md#L71)（`no_write: docs/**`）：同步 `E_ARCH_STALE` 新 `fix` → 解 `test_drawing_codes_have_fix`（1 fail）。
2. [tests/test_artifact_closure.py](file:///F:/codist/tests/test_artifact_closure.py#L512-L515)：内联 `dry-run.md` 补带时区 `at:` 行 → 解 4 fails。
3. [tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md](file:///F:/codist/tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md) 与 [tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md](file:///F:/codist/tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md)：换完整 64 位 `drawing_hash:` 行并补 `at:` 行 → 解 `test_change_dependency_e2e`（2 fails）。
