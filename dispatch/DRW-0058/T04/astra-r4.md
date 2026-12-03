verdict: fail

**worker 写集内** `P0=0 P1=3 P2=5 P3=0`  
**外部非写集前置项** `P0=0 P1=0 P2=2 P3=0`，仅 F08、X01。

T04 仍有三条会改变收口结果的路径：精确 pytest 绿门可能把 skip 算作通过，无 basis 红证可消费缺少正式必填字段的评审报告，bundle 中一个合法路径可能让收口读取另一文件的 mtime。17 个声明文件全部满足行限。

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R3-01 | P1 | [gate_pairing_core.py:176](F:/codist/src/codist/gate_pairing_core.py:176) · [closure_model.py:317](F:/codist/src/codist/closure_model.py:317) | `-rN` 已修。对同一精确节点加 pytest 自带的 `--disable-warnings`，解析仍返回 `None`。此时 `is_narrow_green` 为假，正式 task 绿门跳过 `runner_passed` 检查，skip 的退出 0 足以放行。 | 让精确节点加展示选项后仍须核实单例摘要。以 `--disable-warnings` 的真通过和 skip 成对走 `confirm`，分别断言成功落账和退出 2、零追加。 |
| F01 | P1 | [closure_red_receipt.py:90](F:/codist/src/codist/closure_red_receipt.py:90) · [正例:101](F:/codist/tests/test_m10_gate_consistency.py:101) · [报告合同:174](F:/codist/src/codist/review_schema.py:174) | 收据 `review` 和制品七字段已核验。报告本身仍只检查少数字段。当前正例就缺 `stage`、`coverage`、`exits`、`reviewer`、`brief` 等正式必填字段，仍被消费。只删除报告的 `conclusion` 并同步外层摘要，也没有相应拒绝分支。 | 对同一份已核摘要的报告调用 `review_schema.validate_report`，再核本任务、派发与 bundle 绑定。正例先断言通过正式报告校验，反例只删除一个必填字段并同步摘要。 |
| F07 | P1 | [closure_red_receipt.py:47](F:/codist/src/codist/closure_red_receipt.py:47) · [取时序:151](F:/codist/src/codist/closure_red_receipt.py:151) · [正式路径合同:62](F:/codist/src/codist/code_bundle.py:62) | 原始 `./` 已拒绝，但通过 `_relative` 的路径在打开时又经 `normalize_rel` 做 `.strip()`。正式 bundle 可声明首字符为空格的 `" impl.py"`。若它与 `"impl.py"` 同时存在，采集和锁内复核都会取后者的 mtime，可把晚于实际实现的红输出认作修前红。 | 对已通过 bundle 合同的路径按原拼写做仓内安全解析，并将这一路径传到锁内。用两个同名但有无前导空格、mtime 分居红输出两侧的文件验证。 |
| F04 | P2 | [gate_pairing_core.py:46](F:/codist/src/codist/gate_pairing_core.py:46) · [结果判定:220](F:/codist/src/codist/gate_pairing_core.py:220) | 捕获日志仅打印 `1 passed` 的原例已修。若打印完整一行 `1 passed in 0.01s`，该行恰好触发 captured 段的结束条件，随后与真实 `1 failed in …` 一起被计为两条统计，合法单例断言失败仍被拒。 | 从 pytest 终局位置识别统计行，捕获内容不参与计数。补打印完整统计行的原生失败用例，保留终局确实为混合结果的拒绝断言。 |
| N01 | P2 | [test_m10_gate_hardening.py:294](F:/codist/tests/test_m10_gate_hardening.py:294) · [读取探针:301](F:/codist/tests/test_m10_gate_hardening.py:301) | 正式链和限内正例已补。超限样本同时删除了 `Ran 1 test` 和 `FAILED (failures=1)`。即使删除 16 MiB 上限，runner 仍会拒绝它，`hit_out` 与 `(False, True)` 两个断言都能通过。 | 用同一份合法失败摘要，仅调整无语义填充，使两份输出恰为上限和上限加 1 字节。保留同步摘要、相邻任务和实际读取探针。 |
| R4-01 | P2 | [gate_pairing_core.py:172](F:/codist/src/codist/gate_pairing_core.py:172) · [绿摘要:198](F:/codist/src/codist/gate_pairing_core.py:198) · [红摘要:221](F:/codist/src/codist/gate_pairing_core.py:221) | 解析器已接受 `--color=yes`，但红绿摘要正则只接受纯文本。pytest 在统计文字前后写入 ANSI 颜色序列时，真实的 `1 passed` 和 `1 failed` 都不能匹配。 | 在解析用的文本副本上去掉 ANSI 颜色序列，原始输出继续用于哈希。用相同 argv 覆盖强制彩色的真绿、真红和 skip。 |
| R4-02 | P2 | [closure_red_receipt.py:145](F:/codist/src/codist/closure_red_receipt.py:145) · [正式 bundle 校验:151](F:/codist/src/codist/code_bundle.py:151) | `files[].bytes_len` 只检查类型与非负，随后被丢弃。在已有空 diff 正例上，将 diff 的 `bytes_len` 从 0 改为 1，保留空文件哈希并同步外层摘要，消费端仍可通过，正式 bundle 校验会拒绝。 | 保留材料的 `(sha256, bytes_len)` 绑定，对任务 diff 流式核对字节数与摘要。以上述单字段变更覆盖拒绝路径。 |
| R4-03 | P2 | [evidence_waiver.py:226](F:/codist/src/codist/evidence_waiver.py:226) | `decide` 的默认兼容分支用 `frozenset` 判断 schema。在其余授权与评审输入合法时，JSON 收据里的 `schema: []` 会触发 `TypeError`，违反该入口返回结构化拒绝的合同。 | 在集合查询前验证 schema 是字符串，补坏类型返回 `E_LEDGER_SCHEMA` 的断言，并保留合法 `@3`、`@4` 用例。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [完整性规则:98](F:/codist/src/codist/arch_model.py:98) | rev69 的 `modules` 仍缺 `gate_pairing_core`、`closure_red_receipt`，命中 `E_ARCH_MODULE_UNMAPPED`。 | 督导分别按 domain、service 登记，同步 `target_state`，取得新的 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [A4 判据:288](F:/codist/src/codist/gate_pairing.py:288) | 未注册 `@7` 候选的 wiring 负例仍调用整个 unittest 模块，会先触发 `E_STEP_INTENT`，挡住夹具要验证的豁免注册分支。 | 由夹具所有者改成断言内层拒绝码的精确测试方法，保留注册拒绝与零追加断言。 |

### R3 全部 10 项闭环状态

| R3 项 | 四轮状态 | 核查结果 |
|---|---|---|
| R3-01 | 部分关闭 | 原生执行与判定已共用 argv，`-rN` skip 已有正式 `confirm` 零追加断言。其他展示选项仍可使绿门退回只看退出码。 |
| F01 | 部分关闭 | 残缺 `review`、布尔 `rev`、制品长度错配均有拒绝路径。正式报告合同仍未闭合。 |
| F05 | 原项关闭 | 采集句柄的 `file_id` 已进入 `timing`，`confirm` 锁内重新 `fstat` 并检查批内唯一性。夹具在进锁前将两个同字节、同 mtime 的独立文件换成硬链接，并断言零追加。[锁内复核](F:/codist/src/codist/closure_red_receipt.py:218) · [竞争夹具](F:/codist/tests/test_m10_gate_hardening.py:269) |
| F04 | 部分关闭 | 短日志原例及真实混合结果已有区分。形似完整 pytest 统计行的捕获日志仍可误拒。 |
| F06 | 原项关闭 | 测试在传给 `validate_machine` 的同一临时仓创建文件，用 `samefile` 独立求预期，并分别检查 `list/full` 的 wiring 路径。[宿主边界断言](F:/codist/tests/test_m10_gate_consistency.py:1969) |
| F07 | 部分关闭 | 四类原始路径均已调用 `_relative`，`./` 同步摘要反例与正式空 `changed` 正例均保留。取 mtime 时仍可能改写路径。 |
| N01 | 部分关闭 | 已有可通过的正式链，探针也能指认 `.out`。超限用例尚不能区分大小拒绝与摘要格式拒绝。 |
| R3-02 | 原探针漏拦已关闭 | C-05、C-09、C-10 在归档存在时均拦截实际使用的 `Path.open`。损坏和缺失两态另有摘要对照，这两态的 `_collect` 在探针作用域外。[C-05](F:/codist/tests/test_m10_gate_consistency.py:2109) · [C-09](F:/codist/tests/test_m10_waiver_archive.py:196) · [C-10](F:/codist/tests/test_m10_gate_hardening.py:63) |
| F08 | 外部待办 | 两个模块仍未登记。 |
| X01 | 外部待办 | 历史夹具仍使用模块级 wiring 命令。 |

### 行限、写集与验收证据

按换行字节计数及文本逐行计数复算，17 个文件结果一致。以下各行按 D 编号顺序列出实际行数／上限。[T04 交付声明](F:/codist/drawings/DRW-0058.md:596)

```text
D-15…D-20   422/423   1456/1520   300/310   189/189   272/300   353/360
D-21…D-26   229/240    394/400    398/400     7/64    289/400   908/925
D-27…D-31  2358/2362   170/172   2137/2150  244/300   391/400
```

D-18 对派工基线净增 **0 行**。相对 `HEAD d2ccd9d4`，Git 索引与 HEAD 一致，生产源码和测试代码差异均在声明写集内。D-27 按图纸明确授权核算。其余 **54 个禁改源码及测试文件、179 个已跟踪 `arch/` 文件**均与 HEAD 逐字节一致。T01 的 C-01、C-02 分别保留原有 39、95 个断言调用。历史 `M9.json` 仍为 4,178 字节，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。[写集声明](F:/codist/drawings/DRW-0058.md:877)

共享树另有四个已跟踪写集外差异：`dispatch/M10/status.md`、`drawings/DRW-0058.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl`；另见 rev2 图纸快照、归档及未跟踪的夹具运行产物。这些差异的写入者**静态不可证**，未计作 worker 越权。

本轮未写盘、未运行测试套件。C-09、C-10、C-11 均有对应正式入口断言。它们与 C-03 至 C-05、原生 pytest、硬链接竞争、三图 `--stage full` 及完整 `arch check` 在本工作树的实际退出码均为**静态不可证**。