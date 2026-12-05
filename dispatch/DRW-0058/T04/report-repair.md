STATUS: done

# DRW-0058/T04 收尾修复报告（R6：R3-01、F04）

## 修复位置

1. **R3-01（P1）**
   - `src/codist/gate_pairing_core.py:25`：`_PT_SAFE` 补齐 `"--fulltrace"`（与 `"--full-trace"` 并列），保证 `narrow_assertion_key` 在 `--fulltrace`、`--full-trace`、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals` 等展示选项下不退化为 `None`，正式任务绿门（`closure_model.py:317`）与 `closure.confirm` 持续强制核验 `runner_passed`。
   - `tests/test_m10_gate_hardening.py:381-395`：断言 `--fulltrace` / `--full-trace` / `--verbosity=0` / `--no-fold-skipped` / `--no-showlocals` 与无选项精确节点生成完全相同的键；并在正式 `closure.confirm` 参数表补 `--fulltrace` 真通过（退出 0、追加 1 条）与 skip（退出 2、零追加）成对回归。

2. **F04（P2）**
   - `src/codist/gate_pairing_core.py:43-47, 203-250`：
     - 新增 `_pt_short_failed` 按命令实际 `-r` / `--no-summary` 选项判定 pytest 是否输出失败项外层 `short test summary info`。
     - `runner_output_failed` 先按实际报告选项切出最后一个外层 `short test summary info`（`-rN`/`--no-summary` 时不采信任何内层短摘要），再对前段按首个 `Captured` 标题截断以剥离捕获输出，不再丢弃真实外层 `FAILED …` 摘要。
     - `_pytest_final_is_assertion` 在存在 `=== FAILURES ===` 时仅在其后段解析最终异常链，并支持解析 `--tb=native` 原生 `Traceback (most recent call last):` 后的首个非缩进异常头（仅放行 `AssertionError` / `Failed`，拒绝 `RuntimeError` 等非断言异常，并防 `-rN` 下捕获伪造摘要或异常 note 误放行）。
   - `tests/test_m10_gate_hardening.py:320, 359-363, 373`：新增 `test_pt_runtime_prints`（先打印伪造 `AssertionError` 与嵌套短摘要再抛 `RuntimeError`），补充 `-q --tb=native` 与 `-q --tb=native -rN` 下有捕获输出的断言失败（放行）与 `RuntimeError`（拒绝）成对原生用例，保留 `-q -rN` 嵌套短摘要放行（line 359）与混合结果拒绝反例（line 373）。

## 自证命令与退出码

| 检查项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|
| 三组测试模块 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening tests.test_m10_gate_consistency tests.test_m10_waiver_archive` | 0 | `Ran 10 tests in 32.311s — OK` |
| C-03 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_pairing_unit` | 0 | `Ran 1 test in 9.594s — OK` |
| C-04 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_negative_blocks_at_authoring` | 0 | `Ran 1 test in 1.252s — OK` |
| C-05 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_replay_basis_retired` | 0 | `Ran 1 test in 1.058s — OK` |
| C-09 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_waiver_archive.WaiverArchive.test_archive_manifest_through_closure` | 0 | `Ran 1 test in 3.150s — OK` |
| C-10 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_formal_staging_runs_c05` | 0 | `Ran 1 test in 7.094s — OK` |
| C-11 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_m10_gate_hardening.Hardening.test_public_policy_same_judgement` | 0 | `Ran 1 test in 0.068s — OK` |
| 写集空白检查 | `git diff --check -- src/codist/ tests/`（另校验全部 17 个声明文件均无尾随空白、无 CRLF） | 0 | T04 写集 0 告警（注：不限路径的 `git diff --check` 退 2 仅因既知写集外脏文件 `dispatch/M10/status.md:2782` 尾随空格，本轮未触碰） |

## 行数核对

| 交付项 | 文件 | 实际行数 / 上限 | 状态 |
|---|---|---|---|
| D-20 | `src/codist/gate_pairing_core.py` | 358 / 360 | 通过（本轮修改） |
| D-31 | `tests/test_m10_gate_hardening.py` | 399 / 400 | 通过（本轮修改） |
| D-29 | `tests/test_m10_gate_consistency.py` | 2147 / 2150 | 通过（未改） |
| D-19 | `tests/test_m10_waiver_archive.py` | 277 / 300 | 通过（未改） |
| D-26 | `src/codist/closure_model.py` | 908 / 925 | 通过（未改） |
| 其余 12 项 | D-15..D-18, D-21..D-25, D-27..D-28, D-30 | 422/423, 1456/1520, 300/310, 189/189, 240/240, 394/400, 398/400, 7/64, 289/400, 2358/2362, 170/172, 244/300 | 全部通过（未改） |

## 写集与边界声明

- 本轮仅修改 `src/codist/gate_pairing_core.py` 与 `tests/test_m10_gate_hardening.py`，并写入本报告 `dispatch/DRW-0058/T04/report-repair.md`。
- 未触碰 `tests/test_m10_waiver.py`、`arch/**`、图纸、账本、PRD、reviews 或任何禁改文件；未执行自评审与 `git commit`。
