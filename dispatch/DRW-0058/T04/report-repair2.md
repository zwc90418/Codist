STATUS: done

# DRW-0058/T04 二次收尾修复报告（R7：F04）

## 修复位置

1. **`src/codist/gate_pairing_core.py:203-252`**
   - 将 `_pt_short_failed` 扩展为 `_pt_opts`（`:203-216`），同时解析 pytest 命令的 `-r` / `--no-summary` 与 `--tb <style>` / `--tb=<style>`，避免 `--no-summary` 提前返回漏掉 `--tb`。
   - `_pytest_final_is_assertion`（`:217-232`）按 traceback 格式分流：
     - `tb_style == "no"` 时仅认外层短摘要，不扫描 body。
     - `tb_style == "native"` 或 `=== FAILURES ===` 最终异常段含 `Traceback (most recent call last):` 时进入 native 专属路径（`:222-225`），使用 `maxsplit=1` 取首个原生 traceback 块，核验其后存在缩进栈帧并以首个非缩进异常类型头（`_PT_NATIVE_EXC_RE`，仅 `AssertionError` / `Failed`）判定；彻底绕过 `_PT_LOC_EXC_RE` 与 `E ` 扫描，排除消息或 `add_note` 中的 `路径:行号: 类型`、`E   ...` 与嵌套 `Traceback` 伪造行。
     - 非 native 路径保留原 `_PT_LOC_EXC_RE` 与 `E ` 首行判定（兼容空 `E` 续行）。
   - `runner_output_failed`（`:245, 251`）透传 `tb_style` 给 `_pytest_final_is_assertion`。

2. **`tests/test_m10_gate_hardening.py:306, 319, 362-366`**
   - 新增 `test_pt_runtime_note`（`:319`）：`RuntimeError('boom\nprobe.py:7: AssertionError')` 并附加 `add_note('probe.py:7: AssertionError')` 与 `add_note('E   AssertionError: fake')`。
   - 在原生 pytest 实跑参数表新增 `--tb=native -rN`、`--tb native -rN`、`--tb=native`、`--tb=short -rN` 四组 `test_pt_runtime_note` 拒绝用例（`:362-364`），完整保留带捕获输出的真实断言正例（`:360`）、`-rN` 嵌套摘要（`:358`）与混合结果反例（`:373`）。

## 自证命令与退出码

| 检查项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|
| 三组测试模块 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening tests.test_m10_gate_consistency tests.test_m10_waiver_archive` | 0 | `Ran 10 tests in 33.253s — OK` |
| C-10 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_formal_staging_runs_c05` | 0 | `Ran 1 test in 7.112s — OK` |
| C-11 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_public_policy_same_judgement` | 0 | `Ran 1 test in 0.070s — OK` |
| 写集空白检查 | `git diff --check -- src/codist/ tests/`（并复核 `gate_pairing_core.py` 与 `test_m10_gate_hardening.py` 零尾随空白、零 CRLF、尾行换行） | 0 | 写集内 0 告警 |

## 行数核对

| 交付项 | 文件 | 实际行数 / 上限 | 状态 |
|---|---|---|---|
| D-20 | `src/codist/gate_pairing_core.py` | 359 / 360 | 通过（本轮修改） |
| D-31 | `tests/test_m10_gate_hardening.py` | 399 / 400 | 通过（本轮修改） |

## 写集与边界声明

- 本轮仅修改 `src/codist/gate_pairing_core.py` 与 `tests/test_m10_gate_hardening.py`，并写入 `dispatch/DRW-0058/T04/report-repair2.md`。
- 未触碰 `arch/**`、`tests/test_m10_waiver.py`、图纸、账本或任何禁改文件；未做自评审，未执行 `git commit`。
