verdict: fail

**worker 写集内** `P0=0 P1=1 P2=1 P3=0`  
**外部非写集前置项** `P0=0 P1=0 P2=2 P3=0`，仅 F08、X01。

R5 写集内五项关闭三项。R3-01 仍允许精确 pytest 节点的 skip 通过绿门。F04 修复了 `-q -rN` 的原例，但新切分顺序会丢弃真实的外层短摘要，误拒一类合法红证。17 个声明文件均满足行限。

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R3-01 | P1 | [gate_pairing_core.py:25](F:/codist/src/codist/gate_pairing_core.py:25) · [closure_model.py:317](F:/codist/src/codist/closure_model.py:317) · [pytest 8.3.5 terminal.py:239](E:/python/Lib/site-packages/_pytest/terminal.py:239) | 锁定版本把 `--fulltrace` 和 `--full-trace` 注册为同一选项，`_PT_SAFE` 只收录后者。现有 `test_pt_skip` 使用 `--fulltrace` 时，精确节点键退为 `None`，正式任务绿门跳过 `runner_passed` 核验，skip 的退出 0 即可放行。 | 补齐 `--fulltrace`。用同一精确节点分别验证两种拼写生成相同的键，并在现有 `closure.confirm` 参数表验证真通过追加一条、skip 退出 2 且零追加。 |
| F04 | P2 | [gate_pairing_core.py:225](F:/codist/src/codist/gate_pairing_core.py:225) · [异常判定:202](F:/codist/src/codist/gate_pairing_core.py:202) · [pytest 摘要顺序:917](E:/python/Lib/site-packages/_pytest/terminal.py:917) | `pre_cap` 从首个 `Captured` 标题截到末尾，连 pytest 随后生成的外层 `FAILED … - …` 也丢掉。用 `-q --tb=native` 运行先 `print` 再 `assert` 的单例时，原生 traceback 的异常行以 `AssertionError` 开头，现有解析器只从 `E ` 行、`路径:行号: 类型` 或短摘要取证。短摘要被截后，真实的 `1 failed` 会被拒。 | 结合实际报告选项划定捕获区和外层摘要，或解析原生 traceback 的最终异常。补 `--tb=native` 下有捕获输出的断言失败与 `RuntimeError` 成对用例，保留 `-rN` 嵌套摘要和混合结果反例。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | ARCH rev69 的 `modules` 仍缺 `gate_pairing_core`、`closure_red_receipt`，符合 `E_ARCH_MODULE_UNMAPPED` 判据。 | 由 ARCH 所有者分别按 domain、service 登记，同步 `target_state`，取得 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [gate_pairing.py:288](F:/codist/src/codist/gate_pairing.py:288) | `@7` 注册夹具仍用整个 unittest 模块作 wiring 负例，先触发 `E_STEP_INTENT`，注册拒绝与零追加无法证明命中了目标豁免分支。 | 由夹具所有者换成断言内层拒绝码的精确测试方法，并保留注册拒绝和零追加断言。 |

### R5 七项闭环状态

| R5 项 | 六轮状态 | 核查依据 |
|---|---|---|
| R3-01 | 部分关闭，P1 | `--verbosity=0` 已有真通过与 skip 两端的正式落账断言，`--no-fold-skipped --no-showlocals` 也有 skip 反例。遗漏 `--fulltrace`。[正式参数表](F:/codist/tests/test_m10_gate_hardening.py:379) |
| R5-01 | 已关闭 | 已核报告的 `input.materials` 传入同一份 bundle 的校验，按 `diff` 和完整 `file:<path>` 映射严格比较。反例只改材料中的 diff 摘要，同步外层摘要后经正式消费断言拒绝。[实现](F:/codist/src/codist/closure_red_receipt.py:158) · [反例](F:/codist/tests/test_m10_gate_consistency.py:1613) |
| F04 | 原例关闭，同项回归，P2 | `-q -rN` 捕获嵌套短摘要已有原生用例，混合结果拒绝断言仍在。新增截断影响 `--tb=native` 带捕获输出的路径。[原生用例](F:/codist/tests/test_m10_gate_hardening.py:360) · [混合结果断言](F:/codist/tests/test_m10_gate_hardening.py:372) |
| F07 | 已关闭 | 夹具使用根级 `" sp.py"` 与 `"sp.py"`，断言采集保留首空格、锁内先通过，再仅翻转前者的 mtime 并断言拒绝。旧 `.strip()` 行为无法满足这组断言。[夹具](F:/codist/tests/test_m10_gate_consistency.py:1687) · [锁内复核](F:/codist/src/codist/closure_red_receipt.py:235) |
| R5-02 | 已关闭 | 报告原件按 65,536 字节上限读取，链接数取自同一打开句柄的 `fstat`。65,537 字节尾随空白及多硬链接均有正式消费反例。[实现](F:/codist/src/codist/closure_red_receipt.py:102) · [反例](F:/codist/tests/test_m10_gate_consistency.py:1606) |
| F08 | 外部待办，P2 | 两个模块仍待 ARCH 所有者登记。 |
| X01 | 外部待办，P2 | 模块级 wiring 负例仍待历史夹具所有者修订。 |

### 行限、写集与验证边界

按原始字节计行，再用 `rg -c '^'` 独立复算，17 项一致。以下按 D 编号顺序列实际行数／上限。D-18 基线与当前均为 189 行，净增 0。[T04 交付声明](F:/codist/drawings/DRW-0058.md:596)

```text
D-15…D-20   422/423    1456/1520   300/310    189/189   277/300    360/360
D-21…D-26   240/240     394/400    398/400      7/64    289/400    908/925
D-27…D-31  2358/2362    170/172   2147/2150   244/300   397/400
```

相对 `HEAD d2ccd9d4`，索引与 HEAD 一致，生产源码和测试代码差异均在声明写集内，`drawing_checks.py` 属 D-27 授权。禁改源码、`tests/test_m10_waiver.py`、已跟踪 `arch/**` 和历史 `M9.json` 均与 HEAD 字节一致。AC-221 的 C-01、C-02 原有 39、95 个断言调用逐项保留。[写集声明](F:/codist/drawings/DRW-0058.md:877)

共享树仍有 R5 已记录的四个已跟踪写集外差异，即 `dispatch/M10/status.md`、`drawings/DRW-0058.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl`。写入者**静态不可证**，未计作 worker 越权。[R5 边界记录](F:/codist/dispatch/DRW-0058/T04/astra-r5.md)

本轮只读，未运行测试套件。C-09、C-10、C-11 的正式调用与结果断言均已定位。当前工作树的测试退出码、实际账本增量、锁内竞争结果、三图 `--stage full` 与完整 `arch check` 结果均为**静态不可证**。[C-09](F:/codist/tests/test_m10_waiver_archive.py:165) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:47) · [C-11](F:/codist/tests/test_m10_gate_hardening.py:149)