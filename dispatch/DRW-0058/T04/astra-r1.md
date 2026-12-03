verdict: fail  
P0=0 P1=6 P2=4 P3=0

**T04 尚不能受理。** R2-10 的归档剪枝已经接入性质评审、签发、落账、正式 `_collect` 和 `confirm`。阻断受理的首要问题在 R2-03：实际 worker 把 `DoneEnvelope.report_path` 写为 `reviews/*.json`，消费端却要求 `dispatch/<任务>/report.md`。工作区现有 50 份带收据的 `ready_to_accept` 信封全部使用前一种路径。另有正式绿门漏判 skip、配对内核循环导入，以及两项新增 ARCH 阻断。

## Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F01 | P1 | [gate_pairing_core.py:233](F:/codist/src/codist/gate_pairing_core.py:233) | 无 basis 分支会拒绝正式 worker 的评审报告路径。测试手写 `dispatch/<任务>/report.md`，且信封只放 `evidence.receipt`，因此正例绕过了真实生产合同。正式 worker 从 `reviews/*.json` 选报告，并写入报告和收据的摘要。[生产端](F:/codist/src/codist/worker.py:314) · [夹具](F:/codist/tests/test_m10_gate_consistency.py:98) | 依据信封核验评审原件、`evidence.report`、收据及任务归属。任务目录的 `report.md` 单独用于读取红步行。用正式 producer 形状覆盖正常报告、带 `-r2` 的报告和换报告反例。 |
| F02 | P1 | [gate_pairing_core.py:13](F:/codist/src/codist/gate_pairing_core.py:13) | 顶层导入形成 `gate_pairing_core → supervisor_reconcile → ledger_core → closure_policy → gate_pairing_core`。在新解释器中先导入内核，`closure_policy` 会在内核定义 `LEGACY_POLICY_ID` 前读取该属性。现有测试的导入顺序可遮住这个故障。[回边](F:/codist/src/codist/closure_policy.py:20) | 将正式信封解析接线移到 `closure_red_receipt`，让配对内核只处理解析后的事实。分别以新解释器先导入内核和公开策略模块。 |
| F03 | P1 | [closure_model.py:312](F:/codist/src/codist/closure_model.py:312) | 普通窄绿步只看 `actual == expect`。`_command_receipt` 已能把 skip 或空输出标成 `runner_passed=False`，L1 却仍可放行。C-10 只断言退出 0 和没有 `self_skipped`，后者表示宿主跳过递归收口命令，无法识别 unittest 的 skip。豁免复跑同样会把退出 0、空输出的窄测试算绿。[C-10 断言](F:/codist/tests/test_m10_gate_hardening.py:108) · [豁免判定](F:/codist/src/codist/waiver_receipt_model.py:151) | 对声明为精确单例测试的绿门消费 `runner_passed is True`，把该事实保留到证据条目。通过正式 `_collect` 分别验证真通过、skip、空输出。保留普通非测试命令原有退出码合同。 |
| F04 | P1 | [gate_pairing_core.py:208](F:/codist/src/codist/gate_pairing_core.py:208) | pytest 修前红只要求 `1 failed` 汇总。测试方法在目标断言前因延迟导入抛出 `ModuleNotFoundError` 时，pytest 同样给出退出 1 和 `1 failed`，这份输出可被消费为断言失败。已有原生反例只覆盖模块收集阶段报错。 | 从同一份已核摘要的输出确认失败类型。用目标方法内导入失败与真实 `assert` 失败做成对反例；输出不足以确认时保留缺口。 |
| F05 | P1 | [gate_pairing_core.py:284](F:/codist/src/codist/gate_pairing_core.py:284) | 文件消费键仍以路径字符串区分文件。两个硬链接可以让不同 gate 位置读取同一物理输出；两条路径和两个 gate 索引都不同，两对均可消费。`resolve()` 只解决了 `run/./a.out` 这一类拼写差异。[读取边界](F:/codist/src/codist/closure_red_receipt.py:66) | 在已打开的红输出文件上取得文件身份，纳入消费键，或拒绝多硬链接的证据文件。增加两个 gate、两个硬链接、最多成功一对的用例。 |
| F06 | P1 | [gate_pairing_core.py:122](F:/codist/src/codist/gate_pairing_core.py:122) | pytest 节点的文件部分保留大小写。在本仓 Windows 环境中，`tests/test_demo.py::test_bug` 与 `tests/TEST_DEMO.py::test_bug` 可指向同一断言，A4 却得到两个键，`expect_exit=0` 的 wiring 负例可漏报 `E_STEP_INTENT`。 | 让文件部分按目标文件系统的路径语义比较，节点名保留原大小写。对同一实际文件的大小写别名分别覆盖 `list/full`。 |
| F07 | P2 | [closure_red_receipt.py:115](F:/codist/src/codist/closure_red_receipt.py:115) | 缺少 `changed` 的 bundle 被当作空清单，继而用 bundle 自身的 mtime 证明“红早于实现”。即使 `{}` 的摘要绑定正确，也没有任何实现文件参与时序核验。现有正例使用仅含 `changed` 的手写 JSON，正式 `verify_bundle` 不会接受这种制品。[正式合同](F:/codist/src/codist/code_bundle.py:140) | 从已核摘要的同一份 bundle 字节校验必要字段、任务坐标及清单形状，区分缺字段与合同允许的空清单。用真实 `build_bundle`、`verify_bundle` 产物做正例，并补摘要匹配的 `{}` 反例。 |
| F08 | P2 | [arch_model.py:98](F:/codist/src/codist/arch_model.py:98) | 当前 ARCH rev69 的 `modules` 和 `target_state` 都没有 `gate_pairing_core`、`closure_red_receipt`。完整性规则会对两者分别产生 `E_ARCH_MODULE_UNMAPPED`；只有已经登记为 planned 的模块才降为告警。 | 由督导按图纸约定办理两模块的 ARCH 登记，再留取当前树的 `arch check` 收据。此项不应由 worker 越过 T04 写集修改 ARCH。[登记约定](F:/codist/drawings/DRW-0058.md:48) |
| F09 | P2 | [test_m10_waiver_archive.py:242](F:/codist/tests/test_m10_waiver_archive.py:242) | `@3` 样本由当次 `@4` 收据替换 `schema` 后现算，两个版本都没有固定的预期摘要。含归档旧签名的反例又只改 payload 的 `rerun_digest`，授权 scope 仍绑定原 `d3`，会先因授权不匹配被拒；它没有验证目标摘要分支。[反例](F:/codist/tests/test_m10_waiver_archive.py:283) · [提前拒绝点](F:/codist/src/codist/evidence_waiver.py:198) | 固定独立生成的 `@3/@4` 收据和预期摘要。为含归档的旧签名配置与其一致的历史评审、授权和事件，从正式 `_collect` 断言拒绝原因；对可消费的旧样本再走一次 `confirm`。 |
| F10 | P2 | [closure_red_receipt.py:82](F:/codist/src/codist/closure_red_receipt.py:82) | `read_bounded` 先 `stat`，再用 `read_bytes()` 无上限读取。文件在两步之间增长时，信封、收据和红输出的读取上限都失效。 | 打开一次文件，从同一文件句柄最多读取 `limit + 1` 字节，超限即按该任务证据无效处理。 |

## 测试证据范围

以下记录测试源码实际经过的入口和断言。**所有测试的本轮退出码均静态不可证。**

| 项 | 已有证据 | 尚未证明 |
|---|---|---|
| R2-01 | 正式 `l1_closure` 输入显式红步复跑 1、独立绿步 0、无 basis，断言唯有红步报 `E_MILESTONE_NOT_READY`；带 `expect_code` 的永久负例仍按码通过。[测试](F:/codist/tests/test_m10_gate_consistency.py:1386) | 该组退出事实由夹具提供。 |
| R2-02 | 同一 `@2` 红控制夹具分别走真实 `check/confirm`。已受理无基保留 `pair_id`、`expect/actual`；从未受理显示 `unaccepted`、当前栏和主 `gaps` 有缺口、确认零追加。空账本纯绿夹具独立保留。[测试](F:/codist/tests/test_milestone_close.py:264) | 不覆盖正式 worker 信封。 |
| R2-03、R2-04 | 已测受理截点后的派发、`kind=review`、pending 和缺字段信封。`_collect_fixed` 有图纸 rev2＋code rev1 的正例及 rev1 旧派发反例。[绑定测试](F:/codist/tests/test_m10_gate_consistency.py:1497) · [版本测试](F:/codist/tests/test_m10_gate_consistency.py:1599) | 信封与制品均为手写。合法正式信封在 F01 被拒，完整 bundle 接缝见 F07。 |
| R2-05、R2-06 | 已覆盖摘要匹配的 unittest `_FailedTest`、pytest 收集错误、`Ran 2 tests`、原生 pytest 的两参数实例及钉到 `[a]` 的单实例。[测试](F:/codist/tests/test_m10_gate_consistency.py:1374) · [原生探针](F:/codist/tests/test_m10_gate_hardening.py:298) | 方法内异常仍可充当红证，见 F04。unittest 多例反例使用汇总文本。 |
| R2-07、R2-08 | 两个 gate 的 `run/a.out` 与 `run/./a.out` 有消费回归。pytest `./tests/…` 别名与 `unittest.__main__ discover` 均经真实 `drawing.validate_machine(list/full)` 检查 wiring finding。[消费测试](F:/codist/tests/test_m10_gate_consistency.py:1430) · [编写期测试](F:/codist/tests/test_m10_gate_consistency.py:1840) | 硬链接与 Windows 文件名大小写别名仍漏，见 F05、F06。 |
| R2-09、C-05、C-10 | **C-10 确实走正式暂存入口。** 它复制执行依赖，三次调用 `_collect`，从任务证据条目取出与注册 C-05 相同命令的 `actual_exit`；归档存在、损坏、缺失均有断言。读取探针委托真实 `Path.read_bytes`。[C-10](F:/codist/tests/test_m10_gate_hardening.py:96) · [C-05](F:/codist/tests/test_m10_gate_consistency.py:1981) | 不能据此排除 C-05 被 unittest 跳过或空输出，见 F03。 |
| R2-10、C-09 | `@4` 正例经过性质评审授权、`host_rerun_receipt`、真实落账、正式 `_collect` 和 `confirm` 追加。签发与锁内落账共用 `_waiver_tree`，正式收口也由它在读字节前剪枝；授权时序、断言摘要和整份收据摘要比较仍在。篡改真实断言会检查债项重新出现。[测试](F:/codist/tests/test_m10_waiver_archive.py:173) · [树遍历](F:/codist/src/codist/ledger_store.py:63) · [摘要比较](F:/codist/src/codist/evidence_waiver.py:219) | `@3` 正例只走到 `_collect`。版本固定及旧签名拒绝原因见 F09。当前 `ledger/current.jsonl` 中有 **0 条** `evidence.waived`。 |
| R2-11 | 真实 `confirm` 在进锁前被注入一次仅改红输出 mtime 的竞争，断言退出 2、账本条数不变。生产代码锁内同时复核红输出和实现文件的 mtime。[测试](F:/codist/tests/test_m10_gate_hardening.py:279) · [锁内复核](F:/codist/src/codist/closure.py:1395) | 测试只翻转红输出时间。真实并发调度结果静态不可证。 |
| R2-12、C-11 | 两个公开入口与正式 `l1_closure` 共用 `pair_red_green`。C-11 比较合法配对和缺证据拒绝，另测 legacy 与未知策略。[测试](F:/codist/tests/test_m10_gate_hardening.py:150) | 输入是构造的已核验记录，未验证文件来源；也未覆盖 F02 的冷导入顺序。 |
| R2-13 | 两对之间交叉复用红、绿执行 ID，按两种遍历顺序均断言只准一对成功。另有委托真实子进程的执行计数，验证两次绿步独立运行。[测试](F:/codist/tests/test_m10_gate_consistency.py:1408) | 交叉冲突由夹具注入；它验证消费端。 |
| R2-14、R2-15 | 深嵌套收据、数组 bundle、非法 `changed` 元素均同步更新摘要后进入 `_collect_fixed`，断言坏任务有缺口、相邻好任务通过。红绿两端数组 `run.id` 均走真实 `list/full`。[畸形证据](F:/codist/tests/test_m10_gate_consistency.py:1542) · [畸形 ID](F:/codist/tests/test_m10_gate_consistency.py:1858) | R2-14 未覆盖缺 `changed` 和并发超限读取。R2-15 仅断言存在阻断项，没有钉准畸形 ID 自身的路径与错误码。 |
| R2-16 | C-03 的 unittest 探针已拆开。单列的原生 pytest 方法真实启动 pytest，覆盖通过、skip、多例、固定参数、失败和收集错误；缺 pytest 时该方法会失败。[原生测试](F:/codist/tests/test_m10_gate_hardening.py:298) · [依赖清单](F:/codist/tests/requirements-gate-pytest.txt:3) | T04 的 C-09～C-11 不调用该方法。未见锁定依赖环境的独立执行收据，也未见无 pytest 环境的本轮 C-03 收据。 |

## 写集、兼容与交付边界

- **写集与行数。** Git CLI 在此环境启动失败。我只读比对了 HEAD `d2ccd9d4`、Git 索引和工作树，并按忽略规则列出未跟踪文件。暂存差异为 0；工作树有 14 个已跟踪差异，另有 22 个未忽略的未跟踪文件。源码和测试差异均在 T04 写集内，五个声明新建文件均存在。其余差异包括图纸、registry、账本、状态和派工材料，仅凭同树差异无法归属于 T04。所列禁改生产文件与当前 HEAD 一致。
- **D-15～D-31 全部满足物理行限。** `ledger_store.py` 为 423/423，`closure.py` 为 1456/1520，`waiver_receipt_model.py` 为 189→189。两个新增源模块分别为 351/360、219/240；两个新增测试文件分别为 291/300、373/400。
- **原断言与历史字节。** 相对 T01 提交 `f86a2317`，c1 的 39 个、c2 的 95 个断言调用逐项保留。C-03～C-05 原方法与注册命令保留；C-04 正例检查全部阻断项，真实 `drawing_checks` 和 c1 受理路径上的 `verify_bundle` 未被 mock。`test_milestone_close.py` 拆出了历史夹具，原有 60 个断言调用全部保留，现有 68 个。`M9.json` 与 T01 Git 对象逐字节一致，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。[历史归档断言](F:/codist/tests/test_closure_replay_basis.py:84)
- **三图与架构门。** DRW-0054 rev1、DRW-0057 rev12、DRW-0058 rev2 的正文重算哈希、registry、`drawing.validated` 和注册 JSON 相符。三图在**本轮工作树**执行 `--stage full` 的退出码，以及 `arch check` 的完整输出，均为**静态不可证**。旧 T02 回执早于本次改动；F08 已足以否定“只有既知 `review_checks.py` 红项”。本次评审未执行测试套件，未写盘。