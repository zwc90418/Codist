verdict: fail

写集内 `P0=0 P1=1 P2=1 P3=0`  
外部 `P0=0 P1=0 P2=2 P3=0`

**R3-01 是否彻底关闭：是。** `_PT_SAFE` 同时包含 `--fulltrace` 和 `--full-trace`。测试先断言无选项时得到具体的精确节点键，再逐一断言两种拼写、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals` 均得到同一键。正式路径仍从 runner 输出计算 `runner_passed`，由 L1 核验，有缺口时 `confirm` 在追加前退出。`--fulltrace` 的真通过和 skip 都调用了 `closure.confirm`，分别断言退出 0、追加一条，以及退出 2、零追加。[键解析](F:/codist/src/codist/gate_pairing_core.py:172) · [runner 取证](F:/codist/src/codist/closure.py:553) · [L1 核验](F:/codist/src/codist/closure_model.py:317) · [正式入口断言](F:/codist/tests/test_m10_gate_hardening.py:380)

**F04 是否彻底关闭：否。** R6 的原例已修复。当前代码先分出外层短摘要，再截去 `Captured` 区段。`-q --tb=native` 下先打印再断言的正例、打印后抛普通 `RuntimeError` 的反例、`-rN` 捕获嵌套摘要和 `1 failed, 1 passed` 混合结果反例均保留。仍有以下一条误放行和一条误拒绝。[报告切分](F:/codist/src/codist/gate_pairing_core.py:243) · [原生用例与混合结果断言](F:/codist/tests/test_m10_gate_hardening.py:355)

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F04-1 | P1 写集内 | [gate_pairing_core.py:221](F:/codist/src/codist/gate_pairing_core.py:221) · [closure_red_receipt.py:212](F:/codist/src/codist/closure_red_receipt.py:212) | `--tb=native -rN` 没有外层短摘要。解析器先按异常链分隔语切整段正文，只保留末段。若外层 `RuntimeError` 的 exception note 附有一段以 `AssertionError` 结束的完整异常链，真实的 `RuntimeError` 类型行会被切掉，note 中的 traceback 会被认作断言失败。其余收据检查满足时，正式消费端会据此生成 `runner_failed=True` 的红证。 | 对无短摘要的 native 输出，遇到无法区分真实异常链与异常附注的多段 traceback 时拒绝取证。补一对原生用例，验证带嵌套异常链附注的 `RuntimeError` 拒绝、普通单例断言仍通过。 |
| F04-2 | P2 写集内 | [gate_pairing_core.py:39](F:/codist/src/codist/gate_pairing_core.py:39) · [gate_pairing_core.py:249](F:/codist/src/codist/gate_pairing_core.py:249) | `_PT_COLLECT_BAD_RE` 在整个失败正文中搜索 `Interrupted`。同一个先 `print` 再 `assert` 的单例，只要真实断言消息是 `Interrupted`，即使终局为 `1 failed`、外层摘要为 `AssertionError`，也会在异常类型核验前被拒。 | 把收集错误和中断标志限定到 pytest 的报告标题或终局状态行。补含 `Interrupted` 消息的真实断言正例，保留真实收集错误反例。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | ARCH rev69 的 `modules` 仍缺 `gate_pairing_core` 和 `closure_red_receipt`。 | 由 ARCH 所有者分别按 domain、service 登记并同步 `target_state`，取得 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [gate_pairing.py:289](F:/codist/src/codist/gate_pairing.py:289) | `@7` 夹具仍把整个 unittest 模块用作 wiring 负例，会先命中 `E_STEP_INTENT`。注册拒绝和零追加无法证明目标豁免分支生效。 | 由夹具所有者换成断言内层拒绝码的精确测试方法，保留注册拒绝和零追加断言。 |

### 写集与验收入口

- **17/17 个声明文件均在上限内。** 两种计行方式结果一致。D-18 为 189 行，相对基线净增 0。D-20 当前为 **359/360**，D-31 为 **399/400**。第一份 repair 报告记录 D-20 为 358 行，当前源码已包含第二次 repair 的 `_pt_opts`。因此，“首轮只改两个代码文件”的逐字节归属**静态不可证**。[图纸写集](F:/codist/drawings/DRW-0058.md:877) · [第一次 repair](F:/codist/dispatch/DRW-0058/T04/report-repair.md) · [第二次 repair](F:/codist/dispatch/DRW-0058/T04/report-repair2.md)
- **禁改文件与空白检查。** 相对 `HEAD d2ccd9d4`，`tests/test_m10_waiver.py`、`arch/**`、图纸点名的禁改源码和历史归档均未见差异。共享树仍有 R6 已记录的四个已跟踪写集外差异，另可见未跟踪的 `reviews/DRW-0058.rev2.placeholder.json`，写入者静态不可证。工作树版 `git diff --check` 在本环境返回 **128**，未能独立确认报告所写的退出 0。改用索引内容逐文件执行 `git diff --no-index --check`，覆盖全部 17 项，得到 **0 条空白诊断**。[禁改边界](F:/codist/drawings/DRW-0058.md:852) · [R6 工作树记录](F:/codist/dispatch/DRW-0058/T04/astra-r6-final.md)
- **C-03、C-04、C-05、C-09、C-10、C-11 的正式入口及关键断言均保留。** 已定位 L1 配对、`list/full` 编写期拒绝、归档三态、豁免签发至 `confirm`、暂存执行 C-05 的 `(actual_exit, runner_passed) == (0, True)`，以及公开策略与 L1 的逐字段同判。T01 c1/c2 与 HEAD 按 AST 对照，原有 **39/95** 个断言调用逐项保留。[C-03](F:/codist/tests/test_m10_gate_consistency.py:1068) · [C-04](F:/codist/tests/test_m10_gate_consistency.py:1765) · [C-05](F:/codist/tests/test_m10_gate_consistency.py:2040) · [C-09](F:/codist/tests/test_m10_waiver_archive.py:165) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:47) · [C-11](F:/codist/tests/test_m10_gate_hardening.py:149)

本轮只读、未写盘、未运行测试套件。当前工作树的实际测试退出码和账本增量均为**静态不可证**。