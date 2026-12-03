STATUS: done

# DRW-0058/T04 三次收尾修复报告（R8：F04-1 / F04-2）

## 改动清单

1. **`src/codist/gate_pairing_core.py:39, 221-226, 249`**
   - **F04-1（`:221-226`）**：`_pytest_final_is_assertion` 在进入 native 分支前不再对整段失败正文做 `_PT_CHAIN_SPLIT_RE` 切分；当 `tb_style == "native"` 或失败段出现 `Traceback (most recent call last):` 时，若失败段非单一 `=== FAILURES ===`（`len(fh) != 2`）、包含任何异常链分隔语（`_PT_CHAIN_SPLIT_RE.search(fail_sec)`）或包含多段 traceback（`len(_PT_NATIVE_TB_RE.split(fail_sec)) != 2`），一律回退至 `sum_ok`（无外层短摘要时返回 `False` 拒绝取证），不再从 note/链尾截取 traceback。单段、无链分隔的普通 `AssertionError` / `Failed` 仍按首个非缩进异常类型头放行。非 native 路径保留原 `_PT_CHAIN_SPLIT_RE` + `_PT_LOC_EXC_RE` + `E ` 首行判定。
   - **F04-2（`:39, 249`）**：将 `_PT_COLLECT_BAD_RE` 收紧为行首锚定的 pytest 报告标题与终局状态行（`^=*[ \t]*no tests ran\b`、`^=+[ \t]+ERRORS[ \t]+=+[ \t]*$`、`^_+[ \t]+ERROR collecting\b.*_+[ \t]*$`、`^!+[ \t]+Interrupted\b.*!+[ \t]*$`），并在 `runner_output_failed` 中仅对 `(body, short_sec, last)` 做标题/终局行检查，不再扫描失败正文或断言消息里的普通 `Interrupted` 文本。

2. **`tests/test_m10_gate_hardening.py:320-322, 360-364`**
   - 新增 `test_pt_runtime_chain_note`（`:320`）：外层 `RuntimeError('boom')` 通过 `add_note` 附带包含 `During handling ...` 与 `AssertionError: fake` 的完整嵌套 traceback；在原生 pytest 实跑参数表补入 `--tb=native -rN` 与 `--tb=native` 拒绝用例（`:363-364`），同时补入 `--tb=native -rN` 下普通单例断言 `test_pt_fail` 通过用例（`:360`）。
   - 新增 `test_pt_assert_interrupted`（`:321`）：先 `print('Interrupted')` 再 `assert False, 'Interrupted'`；补入 `-q` 与 `-q --tb=native -rN` 接受用例（`:361-362`），并保留真实收集错误 `tests/test_collect_err.py::test_never` 拒绝用例（`:366`）。

## 自证命令与退出码

| 检查项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|
| 两组测试模块 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening tests.test_m10_gate_consistency` | 0 | `Ran 9 tests in 30.975s — OK` |
| C-10 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_formal_staging_runs_c05` | 0 | `Ran 1 test in 7.105s — OK` |
| C-11 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_public_policy_same_judgement` | 0 | `Ran 1 test in 0.070s — OK` |
| 写集空白检查 | `git diff --check -- src/codist/ tests/`（并复核两文件 UTF-8、LF、零尾随空白、尾行换行） | 0 | 写集内 0 告警 |

## 行数核对

| 交付项 | 文件 | 实际行数 / 上限 | 状态 |
|---|---|---|---|
| D-20 | `src/codist/gate_pairing_core.py` | 359 / 360 | 通过（本轮修改） |
| D-31 | `tests/test_m10_gate_hardening.py` | 399 / 400 | 通过（本轮修改） |

## 写集与边界声明

- 本轮仅修改 `src/codist/gate_pairing_core.py` 与 `tests/test_m10_gate_hardening.py`，并写入 `dispatch/DRW-0058/T04/report-repair3.md`。
- 未触碰 `arch/**`、`tests/test_m10_waiver.py`、图纸、账本或任何禁改文件；未做自评审，未执行 `git commit`。
