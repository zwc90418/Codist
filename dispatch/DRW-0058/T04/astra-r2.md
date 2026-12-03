verdict: fail  
P0=0 P1=5 P2=6 P3=1

**T04 不能受理。** worker 写集内仍有 **5 项 P1、4 项 P2、1 项 P3**。最直接的假绿发生在正式收口入口：`AC-221` 本身使用 `verify.kind=cases`，其中一个精确测试被 skip 时，证据条目可以显示 `ok=False`，主 L1 却没有相应缺口，`confirm` 的 `gaps` 门仍可放行。另外 **2 项 P2 属于外部非写集**，分别是 F08 的 ARCH 登记与历史豁免测试夹具。即使督导完成这两项，写集内问题仍阻断受理。

### Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F01 | P1 | [closure_red_receipt.py:124](F:/codist/src/codist/closure_red_receipt.py:124) · [测试夹具:96](F:/codist/tests/test_m10_gate_consistency.py:96) | 只有 `receipt.review` 是映射时才比较 `report_sha256`。缺字段、`null` 或 `"pending"` 都会直接返回收据。报告也未核 schema，未把报告的制品摘要与收据的制品摘要交叉核对。现有正例写的是 `codist/review-report@2`，正式 worker 要求 `codist/review@2`。 | 无 basis 分支要求已完成的 review 映射及相等摘要，核对正式报告 schema 和同一 code artifact。用 `worker_receipt.code_receipt` 生成正例，补缺 review、同任务同派发但制品摘要不同的反例。 |
| F03a | P1 | [closure_model.py:384](F:/codist/src/codist/closure_model.py:384) · [closure_model.py:685](F:/codist/src/codist/closure_model.py:685) | 精确绿 case 的退出码为 0、`runner_passed=False` 时，`ok=False`，后续生成 finding 的分支却只检查退出码、隔离和 `expect_code`。`_ac_findings` 只取 `findings`。精确测试作为 setup 时也只看退出码，仍会执行后续 case。 | 让 case 的 `ok` 与 L1 finding 共用同一判定，同步修正 setup 的停止条件。以正式 `verify.kind=cases` 分别覆盖 skip、空输出、真通过，并断言前两者 `confirm` 零追加。 |
| F03b | P2 | [closure_model.py:877](F:/codist/src/codist/closure_model.py:877) · [closure.py:1171](F:/codist/src/codist/closure.py:1171) | 普通窄绿步虽已在内部 `entries` 保留 `runner_passed`，`summary_entries` 随即丢掉该字段。`three_column_report` 从摘要重算 `verified`，缺字段又满足 `is not False`。同一次 skip 可以同时出现在 L1 缺口和公开的 `verified` 栏。C-10 检查的是内部条目。 | 从完整执行事实计算 `verified`，再投影公开摘要。补断言检查 `check --json` 的 `columns.verified`，同时保留历史摘要兼容。 |
| F03c | P1 | [waiver_receipt_model.py:152](F:/codist/src/codist/waiver_receipt_model.py:152) · [closure_model.py:325](F:/codist/src/codist/closure_model.py:325) | `runner_passed is not False` 对缺失或 `None` 放行，又无条件作用于非零退出的负控制。合法窄负控制按约退出 1 时，runner 的“单例通过”自然为 `False`，豁免复跑便会错误地把 `negative_controls_ok` 判假。 | 根据声明的命令、预期退出码和 `expect_code` 选择判据。仅对精确窄绿要求 `is True`。分别覆盖窄绿缺字段、合法非零负控制和普通命令。 |
| F04 | P1 | [gate_pairing_core.py:41](F:/codist/src/codist/gate_pairing_core.py:41) · [gate_pairing_core.py:212](F:/codist/src/codist/gate_pairing_core.py:212) | 失败类型仍从整份输出搜索。真实断言的消息只要含 `ImportError` 就会被拒。反过来，关闭 short summary、保留 traceback 时，先发生断言失败、最终由另一个运行时异常结束的异常链，可以凭中间的 `E AssertionError` 与 `1 failed` 被接受。 | 将类型判定绑定到该次失败的最终异常。补两份原生 pytest 输出，一份是真断言且消息含 `ImportError`，另一份是异常链末端为运行时错误。 |
| F05 | P1 | [gate_pairing_core.py:278](F:/codist/src/codist/gate_pairing_core.py:278) | 物理文件键含 `dispatch_id` 和 `receipt_sha256`。同一收据内两个硬链接已能去重，但同批两个任务各用自己的派发、收据和路径引用同一物理输出时，三个消费键都不同，同一份修前红仍可配两次。 | 保留派发与 gate 位置键，另设本批独立的物理文件身份键。用两个任务、两个正式收据、一个硬链接文件断言最多成功一对。 |
| F06 | P2 | [gate_pairing_core.py:33](F:/codist/src/codist/gate_pairing_core.py:33) · [test_m10_gate_consistency.py:1908](F:/codist/tests/test_m10_gate_consistency.py:1908) | 生产代码按 `sys.platform` 决定是否折叠大小写，测试却在所有平台无条件要求大小写变体被拒。大小写敏感的 Linux 上两者直接矛盾，大小写敏感的 macOS 卷上也会合并两个不同文件。 | 在验证边界确定仓库路径的大小写口径并传入纯内核。分别测试敏感与不敏感两种口径，节点名在两者下均保留大小写。 |
| F07 | P2 | [closure_red_receipt.py:139](F:/codist/src/codist/closure_red_receipt.py:139) · [code_bundle.py:98](F:/codist/src/codist/code_bundle.py:98) | `{}` 已被拒，但正确 schema 和坐标，加上 `changed=[]`、`declared=[]`、`files=[]`、`code_facts={}`、`at="x"` 仍能通过，并回退到 bundle 自身的 mtime。这份制品缺少正式合同必需的 `diff_path`、diff 绑定和有效时间。 | 从同一份已核摘要字节验证正式 manifest 的结构不变量，包括 offset 时间、`diff_path`、`diff_hash` 与文件绑定。将上述近似合法对象加入摘要同步更新的反例，同时保留正式空 `changed` 正例。 |
| N01 | P2 | [ledger_store.py:77](F:/codist/src/codist/ledger_store.py:77) · [closure.py:1116](F:/codist/src/codist/closure.py:1116) | F10 修好了红证读取函数，但正式 `_collect` 会先暂存整树。`dispatch/<任务>/run/*.out` 在遍历范围内，`child.read_bytes()` 会在红证的 16 MiB 检查前把超限文件整份读入内存。现有超限用例只调用 `read_bounded`。 | 暂存遍历改为分块复制并增量计算相同摘要，红证消费者继续按自己的上限拒绝。由正式 `_collect` 覆盖超限输出和相邻正常任务。 |
| N02 | P3 | [test_m10_gate_consistency.py:1927](F:/codist/tests/test_m10_gate_consistency.py:1927) | 畸形 `run.id` 的断言仍接受两个错误码，并用子串匹配路径。同一步上的配对 finding 也能满足断言。 | 红、绿两端在 `list/full` 各自断言 `code == "E_STEP_NO_RUN"` 且 `path == f"/tasks/0/steps/{step_idx}/run"`。 |
| F08 | P2 | [ARCH-0001.md:1909](F:/codist/arch/ARCH-0001.md:1909) · [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | **外部非写集。** rev69 尚未映射两个已落盘模块，完整性与导入归层门仍受阻。 | 督导登记 `gate_pairing_core` 为 domain、`closure_red_receipt` 为 service，同步目标状态，取得登记后当前树的 `arch check` 收据。 |
| X01 | P2 | [test_m10_waiver.py:906](F:/codist/tests/test_m10_waiver.py:906) | **外部非写集。** 历史注册夹具把未注册 `@7` 候选的 wiring 负例改成模块级 `unittest tests.test_demo`。A4 会在它要验证的豁免注册场景之前产生 `E_STEP_INTENT`。 | 由夹具所有者改为真正断言内层拒绝码的单一方法，或固定坏输入 CLI，保留原豁免注册与零追加断言。 |

### F01–F10 闭环状态

| 项 | 状态 | 核查结果 |
|---|---|---|
| F01 | 仍开 | 普通报告、`-r2` 路径和错任务反例已补，缺 review 的收据仍可放行。 |
| F02 | 已关 | 原冷导入环已断开，C-11 分别启动新解释器先导入两个公开模块。 |
| F03 | 仍开 | 当前策略下普通 task 窄绿已拦 skip、空输出。AC cases、公开 `verified` 栏、豁免负控制仍有分歧。 |
| F04 | 仍开 | 已覆盖普通延迟导入错、除零、收集错和无类型摘要，最终异常归属仍未钉住。 |
| F05 | 仍开 | 同派发硬链接已覆盖，跨派发仍可重复消费同一物理文件。 |
| F06 | 仍开 | 默认 Windows 文件名别名已覆盖，敏感文件系统及其测试预期仍不一致。 |
| F07 | 仍开 | 正例已用真实 `build_bundle`、`verify_bundle`，消费端仍接受正式合同拒绝的 manifest。 |
| F08 | 外部非写集 | 拟登记层级可行，当前 ARCH 尚未登记。 |
| F09 | 已关 | 两版各有固定黄金摘要，合法历史 `@3` 已走到 `confirm`。污染样本的授权绑定旧摘要，直接断言命中断言基线拒绝，正式 `_collect` 断言保留 `E_RUN_DEBT_EXPIRED`。[黄金与正式入口](F:/codist/tests/test_m10_waiver_archive.py:181) · [污染反例](F:/codist/tests/test_m10_waiver_archive.py:250) |
| F10 | 已关 | 原 `stat` 后无界 `read_bytes` 的竞争已消除，同一打开句柄执行 `fstat` 与 `read(limit + 1)`。正式暂存入口的独立问题见 N01。[读取边界](F:/codist/src/codist/closure_red_receipt.py:66) |

### 架构、写集与历史基线

**两模块按拟定层级登记后，全部直接生产导入边符合 ARCH 规则，静态导入图中均无回到自身的路径。** `gate_pairing_core` 唯一出边是 domain 的 `waiver_snapshot`，入边来自 `closure_policy`、`gate_pairing`、`closure_red_receipt`。`closure_red_receipt` 唯一入边来自 service 的 `closure`；出边为同层 `code_bundle`、io 的 `ratchet_inputs`，以及 domain 的 `canonical`、`gate_pairing`、`gate_pairing_core`、`supervisor_reconcile`、`waiver_snapshot`、`worker_receipt`。检查器允许同层导入。[层规则](F:/codist/src/codist/arch_layers.py:331)

**17 个声明文件均满足物理行限。** 按 `D-15…D-31` 顺序，实测/上限依次为 `423/423`、`1456/1520`、`300/310`、`189/189`、`273/300`、`347/360`、`234/240`、`394/400`、`398/400`、`7/64`、`289/400`、`924/925`、`2361/2362`、`170/172`、`2081/2150`、`244/300`、`310/400`。D-18 相对派工基线净增 0 行。[T04 交付声明](F:/codist/drawings/DRW-0058.md:598)

以 `HEAD d2ccd9d4` 只读对照 Git 对象，索引无暂存差异，源码和测试代码差异均在声明写集内。55 个指定禁改源码及测试文件、已跟踪 `arch/**` 均与 HEAD 逐字节相同。共享树中的 `ledger/current.jsonl`、图纸及 registry 有差异，其写入者**静态不可证**，不能据此认定 worker 越权。

相对 T01 `f86a2317`，C-01 的 39 个、C-02 的 95 个原断言调用逐项保留。相对 T02 `93d35d70`，C-03 的时序拒绝断言保留，C-04 两个正例已加强为检查全部阻断项，C-05 的历史文件存在性、schema、里程碑与字节断言已迁至独立交付测试。`test_milestone_close.py` 原有 60 个断言调用全部保留。`M9.json` 与 T01 对象逐字节一致，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。[时序拒绝](F:/codist/tests/test_m10_gate_consistency.py:1698) · [C-04 正例](F:/codist/tests/test_m10_gate_consistency.py:1811) · [归档留存](F:/codist/tests/test_closure_replay_basis.py:94)

本轮未运行测试套件，未写盘。C-03 至 C-05、C-09 至 C-11、原生 pytest、三图 `--stage full`、完整 `arch check` 的本轮退出码，以及双侧 mtime 竞争的实际运行结果，均为**静态不可证**。