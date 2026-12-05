请独立复审 DRW-0057 rev9 / T13 第 2 轮（针对 `dispatch/DRW-0057/T13/astra-r1.md` 指出的 3 类 P1 进行修补后的复核）。
只读，不运行测试、不改文件。请先读 `dispatch/DRW-0057/T13/astra-r1.md`、`dispatch/DRW-0057/T12/astra-final.md`、`dispatch/DRW-0057/T13/prompt.md` 与 `drawings/DRW-0057.md`（T13 段 D-78…D-85、C-47…C-49、`must_not`）；范围严格限合同八个代码/测试文件。
请注意：操作员已裁定 T12 复审第 #7 条（`mint_host_run()` 同进程可伪造）为单列残差并记债（owner=supervisor、到期 2026-12-15），不在 T13 本班范围内。
请逐条复核 `astra-r1.md` 的三类残留（#1/#3 的 `~` 前缀文件、#2 的 Windows 大小写异形目录、#8 的跨 UTC 午夜人工 AC 过期）以及已闭环项（#4/#5/#6/#9）是否无回归、无新反例；若仍有可静态复核反例请按 P0/P1/P2 给 `file:line` 并给 `verdict: fail`，若全部闭环请给 `verdict: pass`。不要把未运行的命令写成已通过。

## 逐条回应 `dispatch/DRW-0057/T13/astra-r1.md`（r1 遗留的 3 类 P1）

| # | r1 指出问题 | 改动位置（file:line） | 修复机理 | 锁死反例（tests/test_m10_waiver.py） |
|---|---|---|---|---|
| **#1 / #3** | `~hold.json`、`~examples.txt` 等以 `~` 开头的合法普通文件被 `normalize_rel` 拒掉、`is_excluded` 随即静默排除 | `src/codist/waiver_snapshot.py:24-52`；`src/codist/ledger_store.py:63-78` | `normalize_rel` 不再拒绝 `~` 前缀（Pathlib 不展开 `~`）；`is_excluded` 直接按真实相对路径分量判定排除，不再因 `normalize_rel` 返回 `None` 而静默丢弃合法树内文件。于是 `~hold.json`、`~examples.txt` 全程进入快照复制、`snapshot_digest`、`assertions_sha256` 基线与锁内重扫。 | `test_t13_snapshot_and_seven_counterexamples`：`tests/test_m10_waiver.py:1432-1445`（`join_gate.py` 同时检查 `Path('assets').joinpath('hold.json')` 与 `Path('~hold.json')`，签发前新增 `~hold.json` 报 `E_LEDGER_SCHEMA` 且零写）；`tests/test_m10_waiver.py:1468-1483`（`run_dt.py` 用 `glob.glob('*.txt')` 发现根目录 `~examples.txt`，评审后删空示例 `green_gate_ok=True` 但 `assertions_intact=False`，拒签且零写）。 |
| **#2** | Windows 大小写不敏感下 `.WAIVER-TMP/cfg.json` 未进 `locked_in_writable`，而 `_FIXED_PYTHON` 认 `.waiver-tmp/` 可写 | `src/codist/waiver_snapshot.py:20-21,34-52,59-67,80-84`；`src/codist/ledger_store.py:64,72,75`；`src/codist/closure.py:625-638,1019-1021,1062-1065` | `waiver_snapshot` 新增显式 `fold_case` 比较键 `_key(path, fold_case)`：`locked_in_writable` 默认 `fold_case=True` 保守锁定一切大小写折合后落入 `workspace` 的既有文件（Windows/macOS 覆盖大小写异形目录，Linux 下对非 workspace 路径为安全无害超集）；`diff` 与 `is_excluded` 接收 `fold_case=(os.name == "nt")` 与宿主文件系统一致，且 `diff` 比较 `before_keys` 亦按 `fold_case` 防大小写改名绕过。 | `tests/test_m10_waiver.py:1453-1467`：单测 `locked_in_writable({".WAIVER-TMP/cfg.json": ...}, (".waiver-tmp/",))` 返回 `(".WAIVER-TMP/cfg.json",)`；真实目录建 `.WAIVER-TMP/cfg.json="bad"`、`ws_mut.py` 用小写 `.waiver-tmp/cfg.json` 单命令暂改→断言→恢复 → 命中 `isolation_violation=True`、`green_gate_ok=False`、`E_FIELD_OUT_OF_RANGE` 零写拒绝。 |
| **#8（人工 AC 跨 UTC 午夜）** | 准备在 `2026-12-01T23:59:59Z`、锁内核验在 `2026-12-02T00:00:01Z` 时，授权仍有效但 `due=2026-12-01` 的人工 AC 已过期，锁内只复用旧绿收据 | `src/codist/waiver_receipt_model.py:18-32`；`src/codist/closure.py:1051,1375`；`src/codist/drawing.py:1164,1179-1217`；`src/codist/ledger_store.py:86-90` | `HostRun` 新增 `eval_day: str`（记录本轮 `run_waiver_rerun` 的 UTC 核验日，不进签名收据正文以免破坏合法重放的 `rerun_digest`）；`record_evidence_waiver` 与 `close_drawing` 准备阶段均用 `utc_now_ms()`；`close_drawing` 锁内发现 `waiver.eval_day != final_day` 时丢弃旧收据重取证（最多 2 轮，仍漂移报 `E_HEAD_MISMATCH`）；`_verify_drawing_waiver` 与 `_approve_waiver` 锁内均拦截 `eval_day != final_day`；`closure.confirm` 亦同步比对 UTC 日变化。 | `tests/test_m10_waiver.py:1526-1542`：`due=2026-12-01` 人工 AC、授权仍有效，准备在 `2026-12-01T23:59:59Z`，锁内推至 `2026-12-02T00:00:01Z` → `close_drawing` 丢弃旧收据按新日重取证并以 `E_FIELD_OUT_OF_RANGE` 零写拒绝；`record_evidence_waiver` 跨 UTC 午夜进入 `_approve_waiver` 亦以 `E_LEDGER_SCHEMA` 零写拒绝。 |

## 已闭环项保持（r1 已确认）

- **#4**：`waiver_receipt_model.py:106,111-128`（`depends_on` 跨图归一比较），`tests/test_m10_waiver.py:665-705`。
- **#5**：`waiver_receipt_model.py:134-140`、`closure.py:988`（评审债行绑定完整 `artifact` 含真实图纸哈希），`tests/test_m10_waiver.py:1484-1498`。
- **#6**：`closure.py:995-997,1012-1017`（候选字节从已复制 `staged/src` 写入 `staged/dst`，零 TOCTOU），`tests/test_m10_waiver.py:1410-1415`。
- **#7**：按操作员决定单列记债（owner=supervisor、到期 2026-12-15），不在本班范围。
- **#9**：`evidence_waiver.py:46-50`、`closure.py:989-994,1041-1043`（`_iso_moment` 统一转 UTC），`tests/test_m10_waiver.py:1512-1525`。

## 施工方自证记录（r2 修改后全量重跑，非独立复核）

- C-47 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver -v`：exit 0，Ran 10 tests OK（38.5s）。
- C-48 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver.Waiver`：exit 0，Ran 10 tests OK（37.8s）。
- C-49 `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt`：exit 0，Ran 31 tests OK（62.7s）。
- `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，`pass`。
- `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0。
- `PYTHONPATH=src py -X utf8 -m codist.arch headroom`：exit 0，八文件无负剩余：

| 文件 | 实测 / 合同上限 | 变化 / 余量 | ARCH headroom |
|---|---:|---:|---:|
| `src/codist/waiver_snapshot.py` | 96 / 100 | 新建 (+4) | 304（普通 400） |
| `src/codist/closure.py` | 1465 / 1554 | −28 (+89 合同 / 0 ARCH) | 0 |
| `src/codist/waiver_manifest.py` | 46 / 120（净减 ≥ 40） | −74（满足净减 ≥ 40） | 354（普通 400） |
| `src/codist/waiver_receipt_model.py` | 189 / 190 | +1 (+1) | 211（普通 400） |
| `src/codist/evidence_waiver.py` | 294 / 310 | −2 (+16) | 106（普通 400） |
| `src/codist/drawing.py` | 1675 / 1710 | +10 (+35 合同 / +5 ARCH) | +5 |
| `src/codist/ledger_store.py` | 420 / 425（净增 0） | −5 (+5 合同 / +125 ARCH) | +125 |
| `tests/test_m10_waiver.py` | 1547 / 1560 | +109 (+13) | 不适用 |
