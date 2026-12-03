已完成 DRW-0058/T04 三次收尾，关闭 R8 的 **F04-1（P1）** 与 **F04-2（P2）**，报告已落盘 [report-repair3.md](file:///F:/codist/dispatch/DRW-0058/T04/report-repair3.md)。

### 改动摘要
1. **[gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L221-L226)（F04-1）**：`_pytest_final_is_assertion` 在进入 native 分支前不再对失败段做 `_PT_CHAIN_SPLIT_RE` 切分；当 `tb_style == "native"` 或失败段出现原生 traceback 时，凡非单一 `=== FAILURES ===`、存在异常链分隔语或多段 `Traceback` 的输出一律回退 `sum_ok`（无外层短摘要直接返回 `False` 拒绝取证），单段普通 `AssertionError` / `Failed` 仍放行。
2. **[gate_pairing_core.py](file:///F:/codist/src/codist/gate_pairing_core.py#L39) / [L249](file:///F:/codist/src/codist/gate_pairing_core.py#L249)（F04-2）**：`_PT_COLLECT_BAD_RE` 收紧为行首锚定的 pytest 报告标题与终局状态行（`no tests ran`、`=== ERRORS ===`、`___ ERROR collecting ... ___`、`!!! Interrupted ... !!!`），不再误拒含 `Interrupted` 消息的真实断言。
3. **[test_m10_gate_hardening.py](file:///F:/codist/tests/test_m10_gate_hardening.py#L320-L322) / [L360-L366](file:///F:/codist/tests/test_m10_gate_hardening.py#L360-L366)**：补齐 `test_pt_runtime_chain_note`（`--tb=native -rN` / `--tb=native` 拒绝）、`--tb=native -rN` 普通单例断言 `test_pt_fail` 通过、`test_pt_assert_interrupted`（`-q` 与 `-q --tb=native -rN` 接受），保留真实收集错误拒绝用例。

### 自证与行数
| 检查项 | 结果 / 退出码 |
|---|---|
| `tests.test_m10_gate_hardening tests.test_m10_gate_consistency` | 0（`Ran 9 tests in 30.975s — OK`） |
| C-10 `test_formal_staging_runs_c05` | 0（`Ran 1 test in 7.105s — OK`） |
| C-11 `test_public_policy_same_judgement` | 0（`Ran 1 test in 0.070s — OK`） |
| 写集 `git diff --check -- src/codist/ tests/` | 0（两文件均为 UTF-8 / LF / 零尾随空白） |
| 行数 | `gate_pairing_core.py` **359 / 360**；`test_m10_gate_hardening.py` **399 / 400** |

未触碰 `arch/**`、`tests/test_m10_waiver.py`、图纸、账本或禁改文件；未做自评审、未 commit，可由督导直接进入 R9。
