# T04 二次收尾：关闭 R7 的 F04（native traceback 备注误放行）

只改 `src/codist/gate_pairing_core.py` 与 `tests/test_m10_gate_hardening.py`（T04 写集）。不要碰 ARCH、`tests/test_m10_waiver.py`、图纸、账本或任何禁改文件。

## 事实

`dispatch/DRW-0058/T04/astra-r7.md` 的 F04（P1）：`--tb=native -rN` 没有外层失败短摘要时，`RuntimeError` 带一条 `probe.py:7: AssertionError` 形式的 `add_note`，原生 traceback 会把备注写在异常头之后；`gate_pairing_core.py:222` 扫描整个异常段先命中备注并返回 True，真实异常头分支（:229）不执行。正式消费者会登记 `runner_failed=True`。

## 修法

按 traceback 格式分流：native 路径只以最终异常的类型头作判定，排除消息和备注中的定位行（`路径:行号: 类型`、`E   ...` 等不得当异常头）。补一个带该备注的 `RuntimeError` 拒绝用例，并保留“带捕获输出的真实断言失败”正例、`-rN` 嵌套摘要与混合结果反例。

## 自证

- `tests.test_m10_gate_hardening`、`tests.test_m10_gate_consistency`、`tests.test_m10_waiver_archive` 全绿；C-10/C-11 逐条 exit 0。
- 行数：`gate_pairing_core ≤360`、`test_m10_gate_hardening ≤400`；`git diff --check` 写集内 0。
- 写 `dispatch/DRW-0058/T04/report-repair2.md`（`STATUS: done`），列修改位置、测试命令/退出码、行数。
- 不做自评审、不 commit；督导跑 R8。
