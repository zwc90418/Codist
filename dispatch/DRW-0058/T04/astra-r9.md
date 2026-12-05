verdict: fail

写集内 `P0=0 P1=0 P2=1 P3=0`  
外部 `P0=0 P1=0 P2=2 P3=0`

**R3-01 是否彻底关闭：是。** pytest 8.3.5 将 `--fulltrace` 和 `--full-trace` 注册为同一选项。当前 `_PT_SAFE` 已收录两种拼写。测试先断言无选项时得到具体节点键，再逐项断言两种拼写、`--verbosity=0`、`--no-fold-skipped`、`--no-showlocals` 均得到同一键。正式路径仍从实际输出计算 `runner_passed`，精确绿步的 skip 产生 L1 缺口，`confirm` 在追加前返回 2。`--fulltrace` 的正反例直接调用 `closure.confirm`，分别断言退出 0、追加 1 条和退出 2、零追加。[选项定义](E:/python/Lib/site-packages/_pytest/terminal.py:239) · [键解析](F:/codist/src/codist/gate_pairing_core.py:172) · [绿门判定](F:/codist/src/codist/closure_model.py:317) · [追加前拒绝](F:/codist/src/codist/closure.py:1393) · [正式回归](F:/codist/tests/test_m10_gate_hardening.py:381)

**F04 是否彻底关闭：否。** R6 的原例已修复。当前代码先分出外层短摘要，再从前段剥离 `Captured`。原生用例保留了先 `print` 再 `assert`、打印伪摘要后抛 `RuntimeError`、`-rN` 嵌套摘要及混合结果拒绝。仍有一种同命令、同样先打印再断言的合法红证，会因 pytest 正常截短摘要而被误拒。[解析顺序](F:/codist/src/codist/gate_pairing_core.py:245) · [原生用例及混合结果反例](F:/codist/tests/test_m10_gate_hardening.py:355)

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F04 | P2 写集内 | [gate_pairing_core.py:218](F:/codist/src/codist/gate_pairing_core.py:218) | 在非 CI、80 列终端下，若 `FAILED <nodeid>` 后恰余 6 列，锁定版 pytest 会输出 `FAILED <nodeid> - ...`。解析器读到的摘要正文恰为 `...`，长度为 3，直接返回 `False`，到不了第 225 行核验完整的原生 `AssertionError`。正式红证读取方随即丢弃这份输出。[pytest 截短规则](E:/python/Lib/site-packages/_pytest/terminal.py:1428) · [红证消费点](F:/codist/src/codist/closure_red_receipt.py:212) | 将纯 `...` 视为摘要未提供异常类型，继续核验捕获区外的原生 traceback。固定输出宽度和节点长度，给先打印的 `AssertionError` 与 `RuntimeError` 各加一例，分别断言放行和拒绝。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) | ARCH rev69 的 `modules` 仍缺 `gate_pairing_core` 和 `closure_red_receipt`，命中 `E_ARCH_MODULE_UNMAPPED` 判据。[校验规则](F:/codist/src/codist/arch_model.py:98) | 由 ARCH 所有者分别按 domain、service 登记，同步 `target_state` 并取得 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) | 注册夹具仍把整个 `tests.test_demo` 模块作为 wiring 负例，会先触发 `E_STEP_INTENT`。后续拒绝与零追加断言无法单独证明命中预期的豁免分支。[负例规则](F:/codist/src/codist/gate_pairing.py:288) | 将负例指向断言内层拒绝码的精确测试方法，保留外层注册拒绝与零追加断言。 |

### 写集与断言核对

- **17 个声明文件全部在上限内。** 按文件字节计行并用 `rg -c '^'` 复算，结果一致。D-18 为 189 行，相对基线净增 0。D-20 实为 **359/360**，repair 报告记为 358；D-31 为 **399/400**。报告记载的 `_pt_short_failed` 在当前源码中也已是 `_pt_opts`。本 verdict 针对当前可读源码；repair 当轮是否只改两个代码文件，**静态不可证**。[图纸交付声明](F:/codist/drawings/DRW-0058.md:596) · [repair 行数](F:/codist/dispatch/DRW-0058/T04/report-repair.md:35) · [当前函数](F:/codist/src/codist/gate_pairing_core.py:203)
- **禁改范围。** 相对 `HEAD d2ccd9d4`，`tests/test_m10_waiver.py`、已跟踪 `arch/**`、禁改源码和历史 `M9.json` 均字节一致。已跟踪的写集外差异仍是 R6 列出的 `dispatch/M10/status.md`、`drawings/DRW-0058.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl`。共享树另有未跟踪的图纸制品和评审占位文件，写入者**静态不可证**。[R6 边界记录](F:/codist/dispatch/DRW-0058/T04/astra-r6-final.md)
- **空白检查为零告警。** 对 17 个路径逐一用 Git `--no-index --check` 比较 HEAD 字节与工作树，新文件以空输入为基线，均无诊断。索引版 `git diff --cached --check` 退出 0。普通工作树版 `git diff --check` 在本只读环境退出 128，无法独立确认报告所列原命令的退出 0。
- **正式入口与原断言保留。** C-03、C-04、C-05 仍覆盖正式配对消费、编写期 `list/full` 阻断和归档三态收口。C-09 覆盖签发、落账、消费和 `confirm`，C-10 核验暂存树 C-05 的 `(actual_exit, runner_passed) == (0, True)`，C-11 对照公开策略与正式 L1。逐项比较断言调用的语法树，T01 c1 的 39 项、c2 的 95 项均与 HEAD 一致。按要求未运行测试、未写盘，本工作树的实际测试退出码与账本增量**静态不可证**。[C-03](F:/codist/tests/test_m10_gate_consistency.py:1488) · [C-04](F:/codist/tests/test_m10_gate_consistency.py:2028) · [C-05](F:/codist/tests/test_m10_gate_consistency.py:2120) · [C-09](F:/codist/tests/test_m10_waiver_archive.py:188) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:64) · [C-11](F:/codist/tests/test_m10_gate_hardening.py:165)