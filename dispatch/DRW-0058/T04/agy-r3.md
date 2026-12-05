已修改 [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py)（359/360 行）与 [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py)（399/400 行），写集内 `git diff --check` 退出 0。三组测试模块正在后台运行，待回执后补跑 C-10/C-11 逐条核验并写 `report-repair2.md`。
已完成 T04 二次收尾（关闭 R7 的 F04），报告已落盘 [report-repair2.md](file:///F:/codist/dispatch/DRW-0058/T04/report-repair2.md)。

### 修改位置
- [gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L203-L252)：`_pt_opts` 同时解析 `-r`/`--no-summary` 与 `--tb`；`_pytest_final_is_assertion` 按 traceback 格式分流（`no` 仅认外层摘要；`native` 或 `FAILURES` 含原生 `Traceback (most recent call last):` 时仅取首个原生块缩进栈帧后的首个非缩进异常类型头判定，不再走 `_PT_LOC_EXC_RE` 与 `E ` 扫描）。
- [test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py#L319-L366)：新增带 `probe.py:7: AssertionError` 消息/备注与 `E   AssertionError: fake` 备注的 `test_pt_runtime_note`（覆盖 `--tb=native -rN`、`--tb native -rN`、`--tb=native`、`--tb=short -rN` 四组拒绝用例），保留带捕获输出的真实断言正例、`-rN` 嵌套摘要与混合结果反例。

### 自证结果
- 三组测试模块（`test_m10_gate_hardening` / `test_m10_gate_consistency` / `test_m10_waiver_archive`）：`exit 0`（`Ran 10 tests in 33.253s - OK`）。
- C-10（`test_formal_staging_runs_c05`）：`exit 0`；C-11（`test_public_policy_same_judgement`）：`exit 0`。
- 行数与空白：`gate_pairing_core.py` **359/360**、`test_m10_gate_hardening.py` **399/400**；写集内 `git diff --check` 退出 0、零尾随空白/CRLF。
- 仅改动上述两个代码文件及报告，未做自评审、未提交。
