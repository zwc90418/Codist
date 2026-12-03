root agent idle; waiting up to 2h0m0s for 1 background task(s)
已修改 [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py)（358/360 行）与 [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py)（399/400 行），正在等待三组离线测试（`test_m10_gate_hardening` / `test_m10_gate_consistency` / `test_m10_waiver_archive`）后台运行完成，随后将逐条执行 C-03..C-05 与 C-09..C-11 并写入 `report-repair.md`。
三组测试模块（`test_m10_gate_hardening` / `test_m10_gate_consistency` / `test_m10_waiver_archive`）已全部通过（10/10，exit 0）。正在等待 C-03..C-05 与 C-09..C-11 逐条执行完成，随后写入 [report-repair.md](file:///F:/codist/dispatch/DRW-0058/T04/report-repair.md)。
已完成 DRW-0058/T04 对 R6 的 **R3-01（P1）** 与 **F04（P2）** 收尾修复，并将完整自证写入 [report-repair.md](file:///F:/codist/dispatch/DRW-0058/T04/report-repair.md)（首行 `STATUS: done`）。

### 修复摘要

- **R3-01（P1）**：在 [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L25) 的 `_PT_SAFE` 补齐 `--fulltrace`（与 `--full-trace` 并列）；在 [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py#L381-L395) 断言 `--fulltrace` / `--full-trace` / `--verbosity=0` / `--no-fold-skipped` / `--no-showlocals` 与无选项精确节点同键，并在正式 `closure.confirm` 参数表补 `--fulltrace` 真通过（退出 0、追加 1 条）与 skip（退出 2、零追加）。
- **F04（P2）**：在 [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L43-L47) 与 [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L203-L250) 新增 `_pt_short_failed` 按实际 `-r` / `--no-summary` 选项划定外层 `short test summary info` 与 `Captured` 捕获区，并在 `_pytest_final_is_assertion` 解析 `=== FAILURES ===` 后的 `--tb=native` 原生 traceback 最终异常头；在 [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py#L320) 与 [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py#L359-L373) 补 `--tb=native`（含 `-rN` 变体）有捕获输出的断言失败与 `RuntimeError` 成对用例，保留 `-q -rN` 嵌套摘要和混合结果拒绝反例。

### 自证结果

- 三组测试模块（`test_m10_gate_hardening` / `test_m10_gate_consistency` / `test_m10_waiver_archive`）：`Ran 10 tests — OK`（exit 0）。
- C-03、C-04、C-05、C-09、C-10、C-11 逐条均 exit 0。
- `git diff --check -- src/codist/ tests/` exit 0，17 个声明文件均无尾随空白与 CRLF（不限路径的 `git diff --check` 退 2 仅源于既知写集外脏文件 `dispatch/M10/status.md:2782`，本轮未触碰）。
- 行数：[gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py) **358/360**、[test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py) **399/400**、[test_m10_gate_consistency.py](file:///F:/codist/tests/test_m10_gate_consistency.py) **2147/2150**（未改）；其余声明文件均在上限内。未触碰 `tests/test_m10_waiver.py`、`arch/**` 或任何禁改文件，未做自评审或 commit。
