verdict: fail  
P0=0 P1=3 P2=7 P3=0  
**worker 写集内** `P0=0 P1=3 P2=5 P3=0`。**外部非写集** `P0=0 P1=0 P2=2 P3=0`，仅 F08、X01。

**T04 尚不能受理。** 写集内有三条会改变收口结果的路径：带 `-rN` 的精确 pytest 绿门可以把 skip 算通过，无 basis 红证可以消费不满足正式合同的收据，锁前已去重的两份红输出也可能在 `confirm` 落账前变成同一物理文件。以下计数按根因去重，`-rN` 对 F03a/b/c 和 F04 的影响只计一次。

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R3-01 | P1 | [gate_pairing_core.py:185](F:/codist/src/codist/gate_pairing_core.py:185) · [测试:358](F:/codist/tests/test_m10_gate_hardening.py:358) | `-rN` 只改变报告显示，却被当成第二个测试目标，导致精确节点拿不到 `narrow_assertion_key`。正式 case、task、豁免绿门随即只看退出码，skip 的退出 0 可以放行。原生测试执行时用了 `--tb=short -rN`，回传判定器的命令却删掉了这两个参数。 | 识别不改变选择范围的报告选项。让测试从同一份 argv 生成执行命令与判定输入，分别断言真红可配、skip 在正式 `confirm` 零追加。 |
| F01 | P1 | [closure_red_receipt.py:110](F:/codist/src/codist/closure_red_receipt.py:110) · [收据合同:169](F:/codist/src/codist/worker_receipt.py:169) · [正例:100](F:/codist/tests/test_m10_gate_consistency.py:100) | 无 basis 分支已绑定报告、收据和 bundle 的摘要，但 `review` 只剩 `report_sha256` 也能通过，正式收据必需的 `conclusion/counts/handoff` 均可缺失。报告的 `rev=true` 也满足 `!= 1` 的反向检查。现有正例用真实函数生成了收据，手写报告的 artifact 仍缺正式合同要求的 `label`、`bytes_len`。 | 对已核摘要的无 basis 收据调用 `worker_receipt.check_receipt`，继续要求完成态 review。对报告复用正式制品字段校验，用通过报告校验的正例覆盖正常路径，再补残缺 review、布尔 rev 的同步摘要反例。 |
| F05 | P1 | [closure_red_receipt.py:216](F:/codist/src/codist/closure_red_receipt.py:216) · [锁内检查:227](F:/codist/src/codist/closure_red_receipt.py:227) · [落账入口:1400](F:/codist/src/codist/closure.py:1400) | 跨派发 inode 去重在采集时有效，但 `timing` 丢掉了已消费的文件身份。两份同内容、同 mtime 的独立输出在采集后变为硬链接时，路径内容快照与锁内时序检查都相同，旧的两对成功结论仍可落账。 | 将采集句柄取得的文件身份带入 `red_timing`，锁内复核身份和批内唯一性。沿现有锁竞争夹具覆盖同字节、同 mtime 的硬链接替换，断言 `confirm` 零追加。 |
| F04 | P2 | [gate_pairing_core.py:41](F:/codist/src/codist/gate_pairing_core.py:41) · [判定入口:229](F:/codist/src/codist/gate_pairing_core.py:229) | 最终异常判定已改进，但 `_PT_BAD_FAIL_RE` 仍先扫描整份输出。一个真实断言失败只要在 captured stdout 打印了 `1 passed`，就会在解析最终 `AssertionError` 和 `1 failed` 前被拒。 | 只在 pytest 的结果统计区检查多例和混合结果。补一个捕获日志含 `1 passed` 的真实单例断言失败，保留真正混合结果的拒绝用例。 |
| F06 | P2 | [drawing_checks.py:80](F:/codist/src/codist/drawing_checks.py:80) · [临时根:1835](F:/codist/tests/test_m10_gate_consistency.py:1835) · [预期值:1968](F:/codist/tests/test_m10_gate_consistency.py:1968) | 宿主边界测试从 `REPO_ROOT` 算预期，却让 `validate_machine` 在临时仓上探测。仓库与 TEMP 的大小写语义不同就会误报。两端还复用了同一探测函数，恒定返回值也可能让宿主断言通过。 | 在实际传给验证器的同一临时仓创建已知测试文件，用该文件的大小写别名是否指向同一文件独立建立预期，再分别验证 `list/full`。 |
| F07 | P2 | [closure_red_receipt.py:132](F:/codist/src/codist/closure_red_receipt.py:132) · [正式路径合同:62](F:/codist/src/codist/code_bundle.py:62) | 消费端先用 `normalize_rel` 消去 `./`、重复分隔符等，再比较 manifest 集合。只把合法 bundle 的 `code_facts.diff_path` 改为带 `./` 的别名并同步外层摘要，仍能通过；正式 `code_bundle` 会拒绝该原始路径。 | 在归一化前按 bundle 的正式路径合同检查 `changed/declared/files/diff_path`。补「只改一个路径拼写」的同步摘要反例，保留真实空 `changed` 正例。 |
| N01 | P2 | [test_m10_gate_hardening.py:288](F:/codist/tests/test_m10_gate_hardening.py:288) · [取证前置:180](F:/codist/src/codist/closure_red_receipt.py:180) | 64 KiB 流式暂存已实现。但正式 `_collect` 用例只追加 `task.accepted`，没有能绑定红证的派发、信封和收据。T01 在读 `.out` 前就会被拒，换成限内输出也满足同一个 `(False, True)` 断言。 | 建立可通过的完整红证链。分别用限内和超限输出更新绑定摘要，断言仅 T01 随大小边界翻转，并验证读取确实到达该 `.out`。 |
| R3-02 | P2 | [ledger_store.py:73](F:/codist/src/codist/ledger_store.py:73) · [C-09:196](F:/codist/tests/test_m10_waiver_archive.py:196) · [C-10:88](F:/codist/tests/test_m10_gate_hardening.py:88) | 流式改动后，归档「零读取」探针仍只拦 `Path.read_bytes`，实际遍历使用 `Path.open("rb")`。即使读了归档再丢弃，`touched == []` 也会通过。归档存在、损坏、缺失时摘要一致，只证明内容未影响结果。 | 在 C-05/C-09/C-10 的隔离根拦截实际读打开操作，访问归档即令用例失败，同时保留三种归档状态的摘要断言。 |
| F08 | P2 外部 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [完整性规则:98](F:/codist/src/codist/arch_model.py:98) | rev69 的 `modules` 仍缺两个已落盘模块，命中 `E_ARCH_MODULE_UNMAPPED`。 | 督导登记 `gate_pairing_core` 为 domain、`closure_red_receipt` 为 service，同步 `target_state`，取得登记后的 `arch check` 收据。 |
| X01 | P2 外部 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) · [A4 判据:288](F:/codist/src/codist/gate_pairing.py:288) | 历史夹具给未注册 `@7` 候选配置模块级 unittest wiring 负例，在要验证的豁免注册分支前触发 `E_STEP_INTENT`。 | 由夹具所有者改成能断言内层拒绝码的单一测试方法，保留注册和零追加断言。 |

### R2 全部 12 项闭环状态

| R2 项 | 三轮状态 | 核查结果 |
|---|---|---|
| F01 | 部分关闭 | 缺整个 review、`pending`、报告制品摘要错配均已拦截。残缺映射仍能放行。 |
| F03a | 原例关闭 | 已识别窄命令的 setup 停止条件、case `ok` 与 L1 finding 已对齐。测试断言 skip、空输出 `confirm` 返回 2 且零追加。显示选项漏识别另计 R3-01。 |
| F03b | 原例关闭 | 正式 `check` 先以完整 entry 判定 `verified`，再投影公开行；`runner_passed` 未进入摘要。 |
| F03c | 原例关闭 | 已识别窄绿要求 `runner_passed is True`。普通命令与合法非零负控制保留原判据。显示选项漏识别另计 R3-01。 |
| F04 | 部分关闭 | `ImportError` 断言消息与末端 `RuntimeError` 已有分支区分。捕获文本仍可误触结果统计。 |
| F05 | 部分关闭 | 同一采集批、两份派发收据的硬链接只能消费一次。文件身份尚未复核到提交点。 |
| F06 | 部分关闭 | 纯内核已分别覆盖敏感、不敏感和节点名保留大小写。宿主边界测试的预期取自另一目录。 |
| F07 | 部分关闭 | offset 时间、diff 摘要、材料集合、自引用及大小写冲突已有检查。原始路径仍宽于正式 bundle 合同。 |
| F08 | 外部待办 | 新增边的层级可行，rev69 登记缺失。 |
| N01 | 实现关闭，验收未闭 | 暂存逐块读取、复制、计算 SHA-256。超限夹具未抵达目标拒绝分支。 |
| N02 | 已关闭 | 红、绿两端在 `list/full` 都精确断言 `E_STEP_NO_RUN` 和 `/tasks/0/steps/{step_idx}/run`。[断言](F:/codist/tests/test_m10_gate_consistency.py:1973) |
| X01 | 外部待办 | 历史 wiring 夹具仍使用模块级命令。 |

### 架构、写集与历史基线

**新增生产依赖共 13 条。** 将两个新模块按拟登记层级放入内存中的 rev69 映射后，仓内静态导入扫描与独立 AST 对照结果一致：13 条边全部符合层规则，每条边的目标都没有返回源模块的依赖路径。`waiver_receipt_model → gate_pairing_core` 为 domain 同层边。这个结果关闭了新增依赖方向与成环疑问，F08 的登记缺口仍在。[层规则](F:/codist/src/codist/arch_layers.py:322)

**17 个声明文件全部满足物理行限。** 按 D-15 至 D-31 顺序，实际行数／上限为：

```text
D-15…D-20   422/423    1456/1520   300/310   189/189   273/300    359/360
D-21…D-26   234/240     394/400    398/400     7/64    289/400    908/925
D-27…D-31  2358/2362    170/172   2134/2150  244/300   369/400
```

D-18 对派工基线净增 **0 行**。相对 `HEAD d2ccd9d4`，索引与 HEAD 一致，生产源码及测试代码差异均在 `declarations.writes` 内。禁改通配符 `drawing*.py` 与图纸明确授权的 D-27 `drawing_checks.py` 有一处重叠；该文件确有修改，本评审按 D-27 计入写集。其余 54 个匹配的禁改源码和测试文件、179 个已跟踪 `arch/` 文件均与 HEAD 逐字节相同。共享树中的 `ledger/current.jsonl`、图纸正文和 registry 有差异，另有 `DRW-0058.rev2.json`；这些差异的写入者**静态不可证**。[写集声明](F:/codist/drawings/DRW-0058.md:877)

**T01/T02 原断言与归档已对照 Git 对象。** T01 `f86a2317` 的 C-01、C-02 分别保留全部 39、95 个原断言调用。相对 T02 `93d35d70`，C-03 的时序拒绝仍在，C-04 两个正例已加强为检查全部阻断项，C-05 的真实归档存在性、schema、里程碑和字节断言已迁至独立交付测试。`test_milestone_close.py` 原有 60 个断言调用均保留。`M9.json` 共 4,178 字节，与 T01 对象逐字节相同，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。[时序拒绝](F:/codist/tests/test_m10_gate_consistency.py:1740) · [C-04 正例](F:/codist/tests/test_m10_gate_consistency.py:1853) · [归档留存](F:/codist/tests/test_closure_replay_basis.py:94)

本轮只读，未写盘、未运行测试套件。C-03 至 C-05、C-09 至 C-11、原生 pytest、三图 `--stage full`、完整 `arch check` 的本轮退出码，以及硬链接竞争的实际运行结果，均为**静态不可证**。