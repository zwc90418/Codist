请独立复审 DRW-0057 rev9 / T13 第 3 轮（针对 `dispatch/DRW-0057/T13/astra-r2.md` 指出的 3 条 P1 + 1 条 P2 进行修补后的复核）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T13/astra-r2.md`、`dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请逐条核对 `astra-r2.md` 的 3 条 P1 + 1 条 P2 是否已闭环且无新反例、无回归；若仍有可静态复核反例请按 P0/P1/P2 给 `file:line` 并给 `verdict: fail`，若全部闭环请给 `verdict: pass`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T13/astra-r2.md`（3 条 P1 + 1 条 P2）

| 级别 | 项 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| **P1** | #1/#3：排除规则区分文件与目录 | `src/codist/waiver_snapshot.py:34-57`；`src/codist/ledger_store.py:73,76` | `is_excluded` 新增 `is_dir: bool = False`：`EXCLUDED_DIRS`（`.git`/`__pycache__`/`.pytest_cache`）与 `EXCLUDED_TOP`（`ledger`/`run`）只匹配目录分量 `dir_parts = kparts if is_dir else kparts[:-1]`；`EXCLUDED_FILES`（`.lock`）、`skip_projections` 与 `extra_excluded` 只在 `not is_dir` 时匹配。`_waiver_tree` 对子目录传 `is_dir=True`、对普通文件传 `is_dir=False`。故普通文件 `assets/__pycache__` 与目录 `assets/.lock/`（及其中的 `examples.txt`）均不被误排。 | `tests/test_m10_waiver.py:1404-1419,1473-1489`：单测 `is_excluded("assets/__pycache__", is_dir=False) is False`、`is_excluded("assets/.lock", is_dir=True) is False`、`is_excluded("assets/.lock/examples.txt", is_dir=False) is False`；端到端验证落账前新增普通文件 `assets/__pycache__` 报 `E_LEDGER_SCHEMA` 零写，以及评审后删空 `assets/.lock/examples.txt`（按 `rglob('*.txt')` 发现）命中 `assertions_intact=False` 零写拒绝。 |
| **P1** | #1：遍历失败拒绝静默截断 | `src/codist/ledger_store.py:70-71,87-88`；`src/codist/closure.py:1015-1030,1054-1055,1065-1066,1383-1384`；`src/codist/drawing.py:1183-1184` | `_waiver_tree` 为 `base.walk()` 显式提供 `on_error=_fail_walk`（直接重抛 `OSError`）。`run_waiver_rerun` 捕获后按空根与 `source_ok=False`/`mutated=True`/`after_sha=""` fail-closed；`_approve_waiver` 报 `E_LEDGER_SCHEMA`；`_verify_drawing_waiver` 与 `_collect` 报 `E_HEAD_MISMATCH`；`confirm` 返回退出码 2 拒写。 | `tests/test_m10_waiver.py:1420-1431`：注入 `Path.walk` 调用 `on_error(PermissionError("unreadable"))`，同时覆盖取证期（`E_FIELD_OUT_OF_RANGE`，零写）与锁内 `_approve_waiver`（`E_LEDGER_SCHEMA`，零写）两条路径。 |
| **P1** | #2：无尾斜杠 `workspace` 统一语义 | `src/codist/waiver_snapshot.py:63-71`；`src/codist/closure.py:626-641` | `_FIXED_PYTHON` 拆分 `ws_dirs`（带尾斜杠项 + `scratch`，按目录及后代匹配）与 `ws_files`（无尾斜杠项，只按精确路径 `p == f` 匹配），与 `waiver_snapshot.in_writable` 语义完全一致；同时 `locked_in_writable` 额外展开无尾斜杠项的后代目录作纵深防御，确保无论何种写法，既有 `order/cfg.json` 均进入 `CODIST_WAIVER_LOCKED` 且执行期不可写。 | `tests/test_m10_waiver.py:1444,1463-1472`：单测 `locked_in_writable({"order/cfg.json": ...}, ("order",)) == ("order/cfg.json",)`；端到端声明 `workspace: ["order"]` 并预置 `order/cfg.json="bad"`，`ord_mut.py` 单命令暂改→断言→恢复 → `isolation_violation=True`、`green_gate_ok=False`、`E_FIELD_OUT_OF_RANGE` 零写拒绝。 |
| **P2** | #2：大小写敏感卷可移植性 | `tests/test_m10_waiver.py:1443-1462` | 保留同拼写 `.waiver-tmp/cfg.json` 作为跨平台无条件写保护断言（`isolation_violation=True`、`E_FIELD_OUT_OF_RANGE`、零写）；大小写异形目录 `.WAIVER-TMP/cfg.json` 的运行期测试按卷语义（`if (ws_root / ".waiver-tmp/cfg.json").exists():`）执行，而 `locked_in_writable({".WAIVER-TMP/cfg.json": ...}, (".waiver-tmp/",))` 纯函数断言保持跨平台无条件验证。 | `tests/test_m10_waiver.py:1443-1462`。 |

## 全项覆盖与无回归核对（#1–#9）

- **#1 / #3**：`waiver_snapshot.py` + `ledger_store._waiver_tree`（全树快照、保留 `~` 前缀、区分文件/目录排除、`on_error` 拒截断、`assertions_digest` 基于全树摘要），`tests/test_m10_waiver.py:1403-1431,1473-1489`。
- **#2**：`waiver_snapshot.locked_in_writable` + `diff` + `closure._FIXED_PYTHON`（`ws_dirs`/`ws_files` 一致 + 既有文件与祖先目录锁定 + 大小写折合），`tests/test_m10_waiver.py:1442-1472`。
- **#4**：`waiver_receipt_model.py:106,111-128`（`depends_on` 跨图归一比较），`tests/test_m10_waiver.py:640-680`。
- **#5**：`waiver_receipt_model.py:134-140`、`closure.py:988`（评审债行完整 `artifact` 含真实图纸哈希），`tests/test_m10_waiver.py:1490-1504`。
- **#6**：`closure.py:995-997,1012-1019`（候选从 `staged/src` 覆写 `staged/dst`），`tests/test_m10_waiver.py:1381-1386`。
- **#7**：按操作员决定单列记债（owner=supervisor、到期 2026-12-15），不在本班范围。
- **#8**：`drawing.py:1164,1179-1219`、`ledger_store.py:86-90`、`closure.py:1051,1387`（最终时钟检查 + 跨 UTC 午夜 `eval_day` 重取证/拒绝），`tests/test_m10_waiver.py:1505-1551`。
- **#9**：`evidence_waiver.py:46-50`、`closure.py:989-994,1041-1043`（`_iso_moment` 统一转 UTC），`tests/test_m10_waiver.py:1518-1531`。

## 施工方自证记录（r3 修改后全量重跑，非独立复核）

- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（51.0s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（49.5s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（74.3s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件无负剩余：

| 文件 | 实测 / 合同上限 | 变化 / 余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_snapshot.py` | 98 / 100 | 新建 (+2) | 302（普通 400） |
| `src/codist/closure.py` | 1477 / 1554 | −16 (+77 合同 / +23 ARCH) | +23 |
| `src/codist/waiver_manifest.py` | 46 / 120（净减 ≥ 40） | −74（满足净减 ≥ 40） | 354（普通 400） |
| `src/codist/waiver_receipt_model.py` | 189 / 190 | +1 (+1) | 211（普通 400） |
| `src/codist/evidence_waiver.py` | 294 / 310 | −2 (+16) | 106（普通 400） |
| `src/codist/drawing.py` | 1676 / 1710 | +11 (+34 合同 / +4 ARCH) | +4 |
| `src/codist/ledger_store.py` | 423 / 425（净增 0） | −2 (+2 合同 / +122 ARCH) | +122 |
| `tests/test_m10_waiver.py` | 1555 / 1560 | +117 (+5) | 不适用 |
