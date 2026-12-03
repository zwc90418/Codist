# DRW-0058/T04 收尾修复：关闭 R6 的 R3-01 与 F04

你是 T04 的收尾 worker。只改 T04 写集；**不要**碰 `tests/test_m10_waiver.py`（X01 外部项）、`arch/**`（F08 由督导登记）或任何禁改文件。

## 必读

`dispatch/DRW-0058/T04/astra-r6-final.md` 的 R3-01、F04；当前 `src/codist/gate_pairing_core.py`、`src/codist/closure_model.py`、`tests/test_m10_gate_hardening.py`、`tests/test_m10_gate_consistency.py`。

## 必须关闭

1. **R3-01（P1）**：`pytest 8.3.5` 把 `--fulltrace` 与 `--full-trace` 注册为同一选项；`_PT_SAFE` 只收了后者。补 `--fulltrace`，并确认展示选项（至少 `--fulltrace`、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals`）都不会让精确节点键退化为 `None`。在正式 `closure.confirm` 参数表补 `--fulltrace` 真通过追加一条、skip 退出 2 且零追加。
2. **F04（P2）**：当前 `pre_cap` 从首个 `Captured` 标题截到末尾，会连 pytest 随后生成的外层 `FAILED …` 短摘要一起丢掉；`--tb=native` 下先 `print` 再 `assert` 的单例会被误拒。按实际报告选项划定捕获区与外层摘要，或解析原生 traceback 最终异常。补 `--tb=native` 有捕获输出的断言失败与 `RuntimeError` 成对用例；保留 `-q -rN` 嵌套摘要和混合结果拒绝反例。

## 自证

- `test_m10_gate_hardening`、`test_m10_gate_consistency`、`test_m10_waiver_archive` 全绿；C-03..C-05、C-09..C-11 逐条 exit 0；`git diff --check` 0；行数仍在上限（`gate_pairing_core ≤360`、`test_m10_gate_hardening ≤400`、`test_m10_gate_consistency ≤2150`）。
- 写 `dispatch/DRW-0058/T04/report-repair.md`（首行 `STATUS: done`），列两条修复位置、测试命令/退出码、行数。
- 不做自评审、不 commit、不改图纸/账本/PRD/ARCH/reviews；督导会跑 R7。
