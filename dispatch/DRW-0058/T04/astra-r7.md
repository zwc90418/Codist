verdict: fail

写集内 `P0=0 P1=1 P2=0 P3=0`  
外部项 `P0=0 P1=0 P2=2 P3=0`，不计入 verdict。

**R3-01 是否彻底关闭：是，就 R6 所列选项而言。** `--fulltrace` 与 `--full-trace` 已并列进入 `_PT_SAFE`。测试逐一断言两种拼写、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals` 都产生与无选项相同的非空精确节点键。正式绿门仍核验 `runner_passed`，`confirm` 遇到缺口会在追加前返回 2。`--fulltrace` 的正式入口用例同时断言真通过返回 0、追加一条，skip 返回 2、零追加。[选项与解析](F:/codist/src/codist/gate_pairing_core.py:25) · [绿门](F:/codist/src/codist/closure_model.py:317) · [追加前拒绝](F:/codist/src/codist/closure.py:1393) · [键与落账断言](F:/codist/tests/test_m10_gate_hardening.py:381)

**F04 是否彻底关闭：否。** R6 的原例已修复。`-q --tb=native` 先 `print` 再 `assert` 时，解析器先取外层短摘要，再裁掉 `Captured` 区。测试保留了普通断言放行、打印嵌套摘要后抛 `RuntimeError` 拒绝、`-rN` 嵌套摘要和混合结果拒绝。剩余问题发生在原生 traceback 的**异常备注**，会让非断言失败成为正式红证，按 P1 计。[摘要切分](F:/codist/src/codist/gate_pairing_core.py:244) · [原生用例与混合结果反例](F:/codist/tests/test_m10_gate_hardening.py:357)

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F04 | P1 写集内 | [gate_pairing_core.py:222](F:/codist/src/codist/gate_pairing_core.py:222) · [正式消费:212](F:/codist/src/codist/closure_red_receipt.py:212) | `--tb=native -rN` 没有外层失败短摘要。若 `RuntimeError` 带一条 `probe.py:7: AssertionError` 形式的 `add_note`，原生 traceback 会把备注原样写在异常头之后。第 222 行扫描整个异常段，先命中备注并返回 `True`，第 229 行核验真实异常头的分支不会执行。其余收据条件满足时，正式消费者会登记 `runner_failed=True`。[pytest 原生格式化](E:/python/Lib/site-packages/_pytest/_code/code.py:668) · [Python 备注输出](E:/python/Lib/traceback.py:899) | 按 traceback 格式分流。native 路径以最终异常的类型头作判定，排除消息和备注中的定位行。补带该备注的 `RuntimeError` 拒绝用例，并保留带捕获输出的真实断言正例。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | ARCH rev69 的 `modules` 仍缺 `gate_pairing_core`、`closure_red_receipt`。 | 由 ARCH 所有者分别按 domain、service 登记，同步 `target_state` 并取得 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [gate_pairing.py:289](F:/codist/src/codist/gate_pairing.py:289) | `@7` 注册夹具仍用整个 unittest 模块作 wiring 负例，宽命令先触发 `E_STEP_INTENT`。零追加不能证明命中目标豁免分支。 | 由夹具所有者改用精确测试方法，核对内层拒绝码，保留注册拒绝与零追加断言。 |

### 写集与验收断言

- **两文件声明与可见证据一致。** 17 个声明文件中，仅 `gate_pairing_core.py`、`test_m10_gate_hardening.py` 的 mtime 晚于 R6 结论，两者也恰是相对 R6 行数发生变化的文件。`tests/test_m10_waiver.py` 与 HEAD 字节一致，已跟踪 `arch/**` 未见差异。共享树仍有 R6 已记录的 `dispatch/M10/status.md`、图纸正文、图纸注册表和账本四处已跟踪差异。缺少 R6 全量内容快照，本轮写入者及“只写过两个代码文件”的历史事实**静态不可证**。[R6 写集基线](F:/codist/dispatch/DRW-0058/T04/astra-r6-final.md) · [图纸写集](F:/codist/drawings/DRW-0058.md:877)
- **17/17 均在行限内。** 原始字节计行与 `rg -c '^'` 复算一致。D-20 为 **358/360**，D-31 为 **399/400**，D-18 为 **189/189、净增 0**。逐文件执行 `git diff --check`，已跟踪文件对 HEAD、新文件对空 blob，**17 项均退出 0，零诊断**。[交付上限](F:/codist/drawings/DRW-0058.md:596)
- **C-03、C-04、C-05 的正式入口与结果断言保留。** 分别核到正式 L1 配对、`drawing.validate_machine` 的 `list/full` 阻断、`closure._collect` 对归档存在／损坏／缺失的判定。T01 的 c1、c2 对照 HEAD 做了 AST 比较，原有 **39、95** 个断言调用的参数与顺序均保留。[C-03](F:/codist/tests/test_m10_gate_consistency.py:1114) · [C-04](F:/codist/tests/test_m10_gate_consistency.py:1856) · [C-05](F:/codist/tests/test_m10_gate_consistency.py:2120) · [c1](F:/codist/tests/test_m10_gate_consistency.py:408) · [c2](F:/codist/tests/test_m10_gate_consistency.py:571)
- **C-09、C-10、C-11 的正式入口与结果断言保留。** 分别核到豁免签发至 `confirm`、暂存树执行 C-05 并断言 `(actual_exit, runner_passed) == (0, True)`、公开策略与正式 L1 同输入同判。本轮未运行测试、未写盘。repair 报告所列实际退出码和账本增量**静态不可证**。[C-09](F:/codist/tests/test_m10_waiver_archive.py:165) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:64) · [C-11](F:/codist/tests/test_m10_gate_hardening.py:149)