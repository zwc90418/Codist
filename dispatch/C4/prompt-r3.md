# C4-r3：两处测试解析（唯一改动）

`arch check --json` 已经改成 `{findings, warnings}`（C4-r2）。只剩 `tests/test_arch_v4_gates.py`
里两处仍把顶层当数组解析：

- 第 91 行附近：`codes(json.loads(raw))` → 改为只取 `findings`；
- 第 122 行附近：`codes(json.loads(first[1]))` → 改为只取 `warnings`（该用例断言的是
  `W_ARCH_BUDGET_UNCALIBRATED` 只告警、退出 0）。

## 授权与要求

- **只改 `tests/test_arch_v4_gates.py` 这两处解析**，断言集合与退出码判据一个字都不许放宽。
- 改完跑：`python -m unittest tests.test_arch_cli_json tests.test_arch_register tests.test_arch_v4_gates`，
  写 `dispatch/C4/run/09-target-tests.out`（首行命令、末行 `[exit N]`），追加 `dispatch/C4/report-r3.md`
  （`STATUS: done|blocked` + 退出码）。
- 不碰 `src/`、`arch/`、`ledger/`、`drawings/`、`reviews/`、`prd/`；不许 Git 写；不许跑全量套件；
  不许注册/重建；不许起 codex。
