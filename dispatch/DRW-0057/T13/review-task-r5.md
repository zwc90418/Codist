请独立复审 DRW-0057 rev9 / T13 第 5 轮（针对 `dispatch/DRW-0057/T13/astra-r4.md` 唯一遗留的 P1：`workspace` 带尾斜杠声明指向已有普通文件 `order/cfg.json/` 进行修补后的复核）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T13/astra-r4.md`、`dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请确认该 P1 已闭环且无回归、无新反例；若全部闭环请给 `verdict: pass`，若仍有可静态复核反例请按 P0/P1/P2 给 `file:line` 并给 `verdict: fail`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T13/astra-r4.md`（仅 1 条 P1）

| 级别 | 项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| **P1** | #2：`workspace` 带尾斜杠声明指向已有普通文件（`order/cfg.json/`） | `src/codist/waiver_snapshot.py:68-71` | `locked_in_writable` 将每条已规范化 workspace 项同时展开为文件本体 `w.rstrip("/")` 与目录前缀 `w.rstrip("/") + "/"`：`expanded = tuple(sorted({*(w.rstrip("/") for w in ws), *(w.rstrip("/") + "/" for w in ws)}))`。因此无论声明带不带尾斜杠、是否含中间 `.` 或大小写异形，只要快照 `before` 中存在同名普通文件或后代文件，均必然进入 `CODIST_WAIVER_LOCKED` 并在 `_FIXED_PYTHON` 审计钩子中于单命令执行期即刻阻断写入。 | `tests/test_m10_waiver.py:1441,1463-1468`：单测 `locked_in_writable({"order/cfg.json": "a"*64}, ("order/cfg.json/",)) == ("order/cfg.json",)`；端到端声明 `workspace: ["order", "order/./cfg.json", "order/cfg.json/"]` 并预置 `order/cfg.json="bad"`，`ord_mut.py` 单命令暂改→断言→恢复 → `isolation_violation=True`、`green_gate_ok=False`、`E_FIELD_OUT_OF_RANGE` 零写拒绝。 |

## r1–r4 已闭环项与施工方最终自证（非独立复核）

- r1–r4 已确认闭环：#1（全树快照、保留 `~` 前缀、文件/目录与 `TEMP` 区分、`on_error` 拒截断、`_collect` 复扫转 `E_HEAD_MISMATCH`）、#3（非 `.py` 断言源含 `~examples.txt` 与 `assets/.lock/examples.txt`）、#4（`depends_on` 跨图归一）、#5（评审债行绑定完整 `artifact` 含真实图纸哈希）、#6（候选映射零 TOCTOU）、#8（最终时钟 + 跨 UTC 午夜 `eval_day` 重取证/拒绝）、#9（`_iso_moment` 统一转 UTC）；#7 按操作员裁定单列记债不在本班范围。
- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（47.4s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（46.0s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（72.3s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件均无负剩余（`waiver_snapshot.py` 98/100、`closure.py` 1483/1554(+17 ARCH)、`waiver_manifest.py` 46/120(净减 74)、`waiver_receipt_model.py` 189/190、`evidence_waiver.py` 294/310、`drawing.py` 1676/1710(+4 ARCH)、`ledger_store.py` 423/425(+122 ARCH)、`tests/test_m10_waiver.py` 1552/1560）。
