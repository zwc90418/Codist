verdict: fail

**worker 写集内** `P0=0 P1=2 P2=3 P3=0`  
**外部非写集前置项** `P0=0 P1=0 P2=2 P3=0`，仅 F08、X01。

T04 仍有两条 P1 路径会改变收口结论。精确 pytest 节点使用 `--verbosity=0` 时，skip 仍可凭退出码 0 通过绿门。无 basis 红证的报告即使列出与 bundle 不一致的材料摘要，也可被消费。17 个声明文件全部满足行限，新增依赖边符合分层且无静态导入环。

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R3-01 | P1 | [gate_pairing_core.py:175](F:/codist/src/codist/gate_pairing_core.py:175) · [closure_model.py:317](F:/codist/src/codist/closure_model.py:317) | 锁定的 pytest 8.3.5 支持 `--verbosity=0`、`--no-fold-skipped` 和 `--no-showlocals`。三者都只影响展示，却都会使精确节点的键退为 `None`。正式 task 绿门随即跳过 `runner_passed` 检查，skip 的退出 0 即可放行。 | 让精确节点加这些展示选项后仍须核实单例结果。扩展现有 `confirm` 参数表，至少覆盖 `--verbosity=0` 的真通过落账和 skip 退出 2、零追加。 |
| R5-01 | P1 | [closure_red_receipt.py:110](F:/codist/src/codist/closure_red_receipt.py:110) · [code_bundle.py:166](F:/codist/src/codist/code_bundle.py:166) | `_verify_code_report` 校验报告后只返回制品摘要和长度。把合法报告的 `input.materials["diff"]` 换成另一合法 SHA，再同步收据、信封和事件摘要，报告形状与制品绑定仍通过。正式 `verify_bundle(report_input=...)` 会因材料不符拒绝，收口端漏了这项比较。 | 将已核报告的材料映射传给 bundle 校验，与同一份已绑定 manifest 的 `diff_hash`、`files[].path/sha256` 按 `CodeBundle.materials()` 口径比较。补仅改 `materials["diff"]` 的正式消费反例。 |
| F04 | P2 | [gate_pairing_core.py:225](F:/codist/src/codist/gate_pairing_core.py:225) | 最终统计已取末行，但解析器先在整段正文中切分 `short test summary info`，随后才从前半段剥离 `Captured`。使用 `-rN` 时，若测试捕获了嵌套 pytest 的短摘要，日志中的标题和 `FAILED … - RuntimeError` 会被当作外层摘要，误拒外层真实断言失败。 | 识别捕获区后再判定哪些标题属于外层 runner。用 `-q -rN` 覆盖捕获嵌套短摘要、外层单例断言失败的情形，并保留真实混合结果拒绝断言。 |
| F07 | P2 | [test_m10_gate_consistency.py:1688](F:/codist/tests/test_m10_gate_consistency.py:1688) · [waiver_snapshot.py:26](F:/codist/src/codist/waiver_snapshot.py:26) | 生产路径已改为按原拼写取 mtime。夹具使用 `"impl/ sp.py"`，空格在路径中间，旧实现对整串调用 `.strip()` 也会保留它。锁内只断言 `False`，读错文件导致 mtime 不匹配同样能满足该断言。 | 改用 `" sp.py"` 与 `"sp.py"`。先让原文件晚于红输出、另一文件早于红输出，断言采集保留首空格且锁内通过。再只翻转原文件的 mtime，断言锁内拒绝。 |
| R5-02 | P2 | [closure_red_receipt.py:102](F:/codist/src/codist/closure_red_receipt.py:102) · [worker.py:319](F:/codist/src/codist/worker.py:319) · [review_report.py:102](F:/codist/src/codist/review_report.py:102) | 正式 worker 对报告原件执行 64 KiB 上限，并拒绝多硬链接。收口端按 1 MiB 读取，`validate_report` 只检查规范化后的长度。把合法 JSON 用尾随空白补到 65,537 字节并同步摘要，worker 会跳过，收口端仍可接受。 | 用现有单句柄读取函数按 `review_schema.MAX_REPORT_BYTES` 读取报告，并以同一 `fstat` 核对链接数。分别补原始字节超限和多硬链接反例。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | rev69 的 `modules` 仍缺 `gate_pairing_core` 与 `closure_red_receipt`，命中 `E_ARCH_MODULE_UNMAPPED`。 | 由督导分别按 domain、service 登记，同步 `target_state` 并取得 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [gate_pairing.py:288](F:/codist/src/codist/gate_pairing.py:288) | `@7` 注册负例仍把整个 unittest 模块用作 wiring 负例，先触发 `E_STEP_INTENT`，遮住目标豁免分支。 | 由夹具所有者改用断言内层拒绝码的精确测试方法，保留注册拒绝和零追加断言。 |

### R4 全部 10 项闭环状态

| R4 项 | 五轮状态 | 静态核查结果 |
|---|---|---|
| R3-01 | 部分关闭，P1 | `--disable-warnings` 的真通过与 skip、`-rN` 的 skip 均已走 `confirm` 并核对账本增量。其余展示选项仍有漏判。[正式入口断言](F:/codist/tests/test_m10_gate_hardening.py:377) |
| F01 | R4 原项关闭 | 两份正例均先过 `validate_report`。删除 `conclusion` 的负例同步了外层摘要，并检查正式消费结果。材料绑定和原件准入缺口分别计入 R5-01、R5-02。[报告反例](F:/codist/tests/test_m10_gate_consistency.py:1608) |
| F07 | 实现关闭，回归证据未闭，P2 | 采集和锁内都调用 `_checked_bundle_file`，保留原路径拼写。现有夹具无法区分修复前后行为。[采集](F:/codist/src/codist/closure_red_receipt.py:164) · [锁内](F:/codist/src/codist/closure_red_receipt.py:235) |
| F04 | 部分关闭，P2 | 打印完整 `1 passed in 0.01s` 的 `-q`、`-q -s` 用例以及真实混合结果拒绝断言均已补齐。捕获区内的短摘要标题仍可影响最终异常判定。[原生断言](F:/codist/tests/test_m10_gate_hardening.py:354) |
| N01 | 关闭 | 两份输入保留同一合法失败尾部，长度精确为 16,777,216 与 16,777,217 字节。测试同步摘要，探测实际 `.out` 读取，并分别断言两任务结果 `(True, True)`、`(False, True)`。[边界夹具](F:/codist/tests/test_m10_gate_hardening.py:282) |
| R4-01 | 关闭 | ANSI CSI 只从解析文本中剥离，红输出摘要仍取原始字节。彩色真红、真绿、skip 均使用与执行一致的 argv 判定。[解析](F:/codist/src/codist/gate_pairing_core.py:189) · [原生断言](F:/codist/tests/test_m10_gate_hardening.py:359) |
| R4-02 | 关闭 | 任务 diff 按 64 KiB 分块核对 SHA 与实际字节数。空 diff 正例只将 `bytes_len` 从 0 改为 1，同步外层摘要后断言拒绝。[实现](F:/codist/src/codist/closure_red_receipt.py:159) · [反例](F:/codist/tests/test_m10_gate_consistency.py:1675) |
| R4-03 | 关闭 | 集合查询前已检查 schema 类型。`schema: []` 断言返回 `E_LEDGER_SCHEMA`，合法 `@3`、`@4` 路径保留。[实现](F:/codist/src/codist/evidence_waiver.py:227) · [反例](F:/codist/tests/test_m10_waiver_archive.py:241) |
| F08 | 外部待办 | 两个新模块仍待 ARCH 登记。 |
| X01 | 外部待办 | 历史夹具仍使用模块级 wiring 命令。 |

### ARCH、行限与写集

`closure_red_receipt → review_schema` 符合 `service → domain`。沿当前源码的静态 `import` 和 `from … import` 递归检查，从 `review_schema` 无路径返回 `closure_red_receipt`，因此新增边未成环。[导入点](F:/codist/src/codist/closure_red_receipt.py:17) · [允许层边](F:/codist/arch/ARCH-0001.md:1849) · [目标模块归层](F:/codist/arch/ARCH-0001.md:2547)

按二进制逐行读取与 `rg -c "^"` 独立复算，17 个文件结果一致。下列数值按 D 编号顺序列出实际行数／上限。D-18 相对派工基线净增 **0 行**。[T04 交付声明](F:/codist/drawings/DRW-0058.md:596)

```text
D-15…D-20   422/423   1456/1520   300/310   189/189   277/300   360/360
D-21…D-26   239/240    394/400    398/400     7/64    289/400   908/925
D-27…D-31  2358/2362   170/172   2147/2150  244/300   392/400
```

相对 `HEAD d2ccd9d4`，索引与 HEAD 一致。生产源码和测试代码的差异均在声明写集内，`drawing_checks.py` 属 D-27 授权。其余 54 个禁改源码及测试文件、179 个已跟踪 `arch/` 文件、历史 `M9.json` 均与 HEAD 逐字节一致。C-01、C-02 原有的 39、95 个断言调用逐项保留。[写集声明](F:/codist/drawings/DRW-0058.md:877)

共享树有四个已跟踪的写集外差异：`dispatch/M10/status.md`、`drawings/DRW-0058.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl`。R4 已列出相同路径，写入者**静态不可证**，未计为 worker 越权。[R4 记录](F:/codist/dispatch/DRW-0058/T04/astra-r4.md)

本轮只读，未写盘、未运行测试套件。C-09、C-10、C-11 均找到对应的正式入口和结果断言。它们及 C-03 至 C-05、原生 pytest、锁内竞争、三图 `--stage full` 和完整 `arch check` 在当前工作树的实际退出码均为**静态不可证**。[C-09](F:/codist/tests/test_m10_waiver_archive.py:165) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:47) · [C-11](F:/codist/tests/test_m10_gate_hardening.py:149)