请独立复审 DRW-0057 rev9 / T13 第 4 轮（针对 `dispatch/DRW-0057/T13/astra-r3.md` 指出的 2 条 P1 + 1 条 P2 进行修补后的复核）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T13/astra-r3.md`、`dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请逐条复核 `astra-r3.md` 的 2 条 P1 + 1 条 P2 是否全部闭环且无新反例、无回归；若仍有可静态复核反例请按 P0/P1/P2 给 `file:line` 并给 `verdict: fail`，若全部闭环请给 `verdict: pass`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T13/astra-r3.md`（2 条 P1 + 1 条 P2）

| 级别 | 项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| **P1** | #1/#3：`TEMP`/`TMP`/`TMPDIR` 区分目录与同名普通文件 | `src/codist/ledger_store.py:67`；`src/codist/waiver_snapshot.py:52` | 双层校验：I/O 层 `_waiver_tree` 仅在 `(tp := Path(val).resolve()).is_dir()` 为真时把 `TEMP`/`TMP`/`TMPDIR` 加入 `temps`；纯函数 `is_excluded` 对 `temp_prefixes` 亦区分类型——仅当 `is_dir` 为真时允许匹配目录本体 `krel == kp.rstrip("/")`，普通文件仅在严格位于其下（`krel.startswith(kp)`）时排除，同名普通文件永不排除。 | `tests/test_m10_waiver.py:1393-1394`：断言 `is_excluded("tmpfile", is_dir=False, temp_prefixes=("tmpfile/",)) is False` 且 `is_excluded("tmpfile/x", is_dir=False, temp_prefixes=("tmpfile/",)) is True`。 |
| **P1** | #2：`order/./cfg.json` 等非规范 workspace 路径规范化统一 | `src/codist/waiver_snapshot.py:24-31,59-71` | `normalize_rel` 改为按 `/` 分段并过滤空段与 `.` 段（`parts = [p for p in text.split("/") if p and p != "."]`），折叠所有中间 `.` 与重复 `//`（拒绝 `..` 与空结果）。`normalize_workspace`、`locked_in_writable` 与传给 `_FIXED_PYTHON` 的 `CODIST_WAIVER_WS` 均消费同一规范化结果，杜绝 `order/./cfg.json` 与 `order/cfg.json` 两套路径语义。 | `tests/test_m10_waiver.py:1395,1440,1462-1467`：断言 `normalize_rel("order/./cfg.json") == "order/cfg.json"`、`locked_in_writable({"order/cfg.json": ...}, ("order/./cfg.json",)) == ("order/cfg.json",)`；端到端 `workspace: ["order", "order/./cfg.json"]` 下单命令暂改恢复 `order/cfg.json` → `isolation_violation=True`、`E_FIELD_OUT_OF_RANGE` 零写拒绝。 |
| **P2** | #1：`_collect` 命令间复扫与最终重扫捕获 `OSError` | `src/codist/closure.py:1072-1081` | `_collect` 内 `check_id` 捕获 `OSError` 并置 `mutated[0] = True`；最终 `diff` 重扫包裹 `try ... except OSError as exc: raise InputError("E_HEAD_MISMATCH", f"收口复扫工作树失败：{exc}") from exc`。三次遍历（首次复制、命令间复扫、最终重扫）全部转为受控 `InputError("E_HEAD_MISMATCH")`。 | `tests/test_m10_waiver.py:1421-1427`：`fail_rescan` 令 `_collect` 首次复制成功、后续复扫触发 `PermissionError` → 断言抛出 `closure.InputError` 且 `code == "E_HEAD_MISMATCH"`。 |

## 施工方自证记录（r4 修改后实跑，非独立复核）

- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（49.0s）；压缩 `_record_stage_grant` 纯格式后 `test_t13_snapshot_and_seven_counterexamples` 复跑 OK（8.8s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（46.6s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（72.3s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件无负剩余：

| 文件 | 实测 / 合同上限 | 变化 / 余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_snapshot.py` | 98 / 100 | 新建 (+2) | 302（普通 400） |
| `src/codist/closure.py` | 1483 / 1554 | −10 (+71 合同 / +17 ARCH) | +17 |
| `src/codist/waiver_manifest.py` | 46 / 120（净减 ≥ 40） | −74（满足净减 ≥ 40） | 354（普通 400） |
| `src/codist/waiver_receipt_model.py` | 189 / 190 | +1 (+1) | 211（普通 400） |
| `src/codist/evidence_waiver.py` | 294 / 310 | −2 (+16) | 106（普通 400） |
| `src/codist/drawing.py` | 1676 / 1710 | +11 (+34 合同 / +4 ARCH) | +4 |
| `src/codist/ledger_store.py` | 423 / 425（净增 0） | −2 (+2 合同 / +122 ARCH) | +122 |
| `tests/test_m10_waiver.py` | 1551 / 1560 | +113 (+9) | 不适用 |
