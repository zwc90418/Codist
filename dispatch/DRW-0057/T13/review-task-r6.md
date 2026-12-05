请独立复审 DRW-0057 rev9 / T13 第 6 轮（针对 `dispatch/DRW-0057/T13/astra-r5.md` 唯一遗留的 P1：Windows 8.3 短文件名别名以及 `order/cfg.json/` 单独端到端反例进行修补后的复核）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T13/astra-r5.md`、`dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请确认该 P1 已闭环且无回归、无新反例；若全部闭环请给 `verdict: pass`，若仍有可静态复核反例请按 P0/P1/P2 给 `file:line` 并给 `verdict: fail`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T13/astra-r5.md`（仅 1 条 P1）

| 级别 | 项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| **P1** | #2：在副本真实文件系统上用同一实际路径身份统一计算可写集与锁集（覆盖 Windows 8.3 短名别名、大小写、`.` 段及带尾斜杠普通文件） | `src/codist/closure.py:1001-1012,1036,1085` | 新增 `_resolve_workspace(staged, ws, before)`：在执行副本 `staged` 上对每条 `workspace` 声明调用与 `_FIXED_PYTHON` 完全相同的 `Path.resolve()`，解析 OS 真实规范相对路径 `canon`（自动消解 Windows 8.3 短文件名别名、NTFS 大小写与 `.` 段，拒绝逃出 `staged` 或等于根 `.`）；若解析目标是已有普通文件（`res.is_file()`），**不加入**可写集 `ws_out` 而是直接记入 `extra_locked`；若是目录或尚不存在路径，以解析后规范路径 `canon`（保留尾斜杠语义）入 `ws_out` 并经 `waiver_snapshot.locked_in_writable(before, ws_out)` 得出最终 `locked`。`run_waiver_rerun` 与 `_collect` 均消费 `_resolve_workspace` 产出的同一套规范路径身份。 | `tests/test_m10_waiver.py:1460-1474`：① `Path.resolve` 映射 8.3 短名 `order/CFG~1.JSO/` → `order/cfg.json`，断言 `_resolve_workspace` 返回 `ws_out=()` 且 `locked=("order/cfg.json",)`（已有文件既不进可写集又入锁集）；② 拆分独立端到端用例，分别以单独 `workspace: ["order"]`（`DRW-ORD1`）和单独 `workspace: ["order/cfg.json/"]`（`DRW-ORD2`，不混入父目录 `order`）跑 `ord_mut.py` 单命令暂改→断言→恢复，均命中 `isolation_violation=True`、`green_gate_ok=False`、`E_FIELD_OUT_OF_RANGE` 零写拒绝。 |

## r1–r5 已闭环项与施工方最终自证（非独立复核）

- r1–r5 已确认闭环：#1（全树快照、保留 `~` 前缀、文件/目录与 `TEMP` 区分、`on_error` 拒截断、`_collect` 复扫转 `E_HEAD_MISMATCH`）、#3（非 `.py` 断言源含 `~examples.txt` 与 `assets/.lock/examples.txt`）、#4（`depends_on` 跨图归一）、#5（评审债行绑定完整 `artifact` 含真实图纸哈希）、#6（候选映射零 TOCTOU）、#8（最终时钟 + 跨 UTC 午夜 `eval_day` 重取证/拒绝）、#9（`_iso_moment` 统一转 UTC）；#7 按操作员裁定单列记债不在本班范围。
- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（62.4s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（56.1s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（83.5s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件均无负剩余（`waiver_snapshot.py` 98/100、`closure.py` 1497/1554(+3 ARCH)、`waiver_manifest.py` 46/120(净减 74)、`waiver_receipt_model.py` 189/190、`evidence_waiver.py` 294/310、`drawing.py` 1676/1710(+4 ARCH)、`ledger_store.py` 423/425(+122 ARCH)、`tests/test_m10_waiver.py` 1557/1560）。
