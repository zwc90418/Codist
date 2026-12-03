# 七轮复审：DRW-0058 rev2 / T04 收尾（R6 的 R3-01、F04）

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、R6 结论与 repair 报告。

## 基线

- `dispatch/DRW-0058/T04/astra-r6-final.md`：worker 写集内 P0=0/P1=1/P2=1；P1=R3-01（`--fulltrace`），P2=F04（`--tb=native` 捕获截断）。
- `dispatch/DRW-0058/T04/report-repair.md`：声称已补 `--fulltrace` 与 F04；只改 `gate_pairing_core.py`、`test_m10_gate_hardening.py`。
- 权威：`drawings/DRW-0058.md` T04 块、`dispatch/M10/investigation-0058-t02-scope-result.md`。

## 必须核查

1. `_PT_SAFE` 是否真正包含 `--fulltrace`（与 `--full-trace` 同义），精确节点在 `--fulltrace`、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals` 下键不退化为 `None`；正式 `closure.confirm` 是否仍核验 `runner_passed`；测试是否覆盖真通过追加、skip 退出 2 零追加。
2. F04：`-q --tb=native` 先 `print` 再 `assert` 时，外层 `FAILED` 短摘要是否不再被 `Captured` 截断误拒；`RuntimeError` 是否仍拒绝；`-rN` 嵌套摘要、混合结果反例是否保留。
3. 本轮只改两个文件？17 个声明文件行数是否仍在上限？`git diff --check` 写集内是否为 0？是否误改 `tests/test_m10_waiver.py`/`arch/**`/禁改文件？
4. C-03…C-05、C-09…C-11 的正式入口/断言是否仍在，未被本轮改动破坏；T01 c1/c2 断言是否保留。
5. 外部 F08（ARCH 未登记新模块）、X01（test_m10_waiver 旧夹具）是否仍未解决；它们是外部项，不计入 worker 写集 verdict，但请列出。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；写集内 P0/P1/P2 才 fail（外部 P2 单列）。
2. `P0=N P1=N P2=N P3=N`，分别标明写集内/外部。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. 明确写“R3-01 是否彻底关闭”“F04 是否彻底关闭”。
5. 静态不可证处写「静态不可证」。
