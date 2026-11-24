STATUS: blocked

# R05-A 完工汇报（T02 + T03）

**结论**：T02 与 T03 生产改动、单测、行数预算与 Codex 自评审（r2 写集内 P0/P1/P2/P3 全 0）均已完成；**阻塞于全量套件 7 条失败均来自授权写集之外（含 `no_write` 的 `docs/DRAWING-CODES.md`）**，按硬规矩 #1 未越权写入，申请 `propose(repair)` 增补授权后收口。

## 改动摘要（全部在 `order.json["write"]` 内）
- **T02**：`drawing_schema.py:76` 改为 `r"ADR-[0-9]{2,3}"`；`slice_digest.py` 增加 `_norm_adr`（字符串去前导零）与 `_resolve_adrs`（精确优先、唯一归一、同号多义 fail-closed，接入 `rel_adrs`）；`drawing_codes.py:73-76` 改为升版/同版两因并列 `fix`；`drawing_arch_pin.py` 零改动。
- **T03**：`worker.py` 的 `_protected` 纳入 `reviews/**/*.placeholder.json` 与 `dispatch/**/dry-run.md`（不碰 `reviews/*.report.md` / `RV-*.json`），并拒绝 `ledger`/`reviews`/`dispatch` 下指向仓内的目录 symlink/junction；`drawing_relations.py` 首注册强制完整 64 位 `drawing_hash:` 行 + 合法带时区 `at:` 行（已注册按 DEC-08 跳过）；`tests/change_support.py` 补 `at:` 行。
- **测试**：补 `tests/test_adr_id_format.py`，扩充 `test_slice_digest.py`、`test_drawing_relations.py`、`test_worker_entry.py`。

## 行数对照

| 文件 | 改前 | 改后 | 净增 | 预算 |
|---|---:|---:|---:|---:|
| `src/codist/drawing_schema.py` | 1011 | 1011 | +0 | +0 |
| `src/codist/slice_digest.py` | 350 | 362 | +12 | ≤+12 |
| `src/codist/drawing_codes.py` | 746 | 746 | +0 | +0 |
| `src/codist/worker.py` | 400 | 400 | +0 | ≤+0 |
| `src/codist/drawing_relations.py` | 341 | 356 | +15 | ≤+15 |
| `src/codist/drawing_arch_pin.py` | 713 | 713 | +0 | 禁改 |

## 测试与自评审
- 目标 4 套测试：`Ran 87 tests` → `OK`（exit 0）；`drawing check DRW-0024 --stage list` exit 0；`codist.doctor` exit 0。
- 全量套件（`discover`）：`Ran 3639 tests` → 除已修复的 1 条新测试拼写外，剩余 **7 fails**（60 条目标复核确认 exit 1）。
- 自评审（`codex-r1.md` → `codex-r2.md`）：2 轮；r1 发现 1 条 P1（`worker.py` 仓内目录链接盲区）与 3 条写集内 P2、1 条 P3，已全修并回归；**r2 最终计数：写集内 P0=0 / P1=0 / P2=0 / P3=0**（写集外待同步 P2=3）。

## 阻塞点与 `propose(repair)` 下一步
卡在 `order.json["write"]` / `no_write` 与硬规矩 #4（全量 0 失败）冲突，需督导授权同步以下 3 处（不放宽生产门禁）：
1. `docs/DRAWING-CODES.md:71`（`no_write: docs/**`）：同步 `E_ARCH_STALE` 新 `fix`（解 `test_drawing_codes_have_fix` 1 fail）。
2. `tests/test_artifact_closure.py:512-515`：内联 `dry-run.md` 补 `at:` 行（解 4 fails）。
3. `tests/fixtures/{amend-cycle/dispatch/DRW-9002,scope-change/dispatch/DRW-9004}/dry-run.md`：换完整 64 位 `drawing_hash:` 并补 `at:` 行（解 `test_change_dependency_e2e` 2 fails）。
