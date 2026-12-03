**建议将 DRW-0058 升到 rev2，增加一个前置 repair `T04`，按 `T01 → T04 → T02 → T03` 施工。无需先做整个 DRW-0060。** R2-01 至 R2-10 都有可定位的失败路径，10 条 P1 均应在 **0058/T02 受理前**关闭。R2-10 由 T04 修，T02 用正式收口入口复验。R2-12 虽是 P2，也应随 T02 修掉，否则同一个 `CURRENT_POLICY_ID` 仍有两个答案。其余五条 P2 都能并入本次已有改动，没有另起后续任务的必要。

有两处会实质改变派工。**R2-02 要取消的是未受理任务借用历史红转绿规则的资格**，没有依据把“所有未受理任务一律拒绝收口”加成新门禁。**R2-10 的分歧发生在遍历输入树时**，`evidence_waiver.decide` 拒绝不一致的摘要是正确行为。修复必须统一生成端，并保留比较强度。[图纸的历史兼容与退役约定](F:/codist/drawings/DRW-0058.md:28) · [主 L1 与两栏分别计算](F:/codist/src/codist/closure.py:1197) · [豁免摘要核验](F:/codist/src/codist/evidence_waiver.py:223)

## 一、逐项裁决

下表的“本轮”均指 T02 受理前。验收栏是下一次施工必须取得的证据，本调查没有运行这些用例。

| R2 | 归属 | 代码事实与关闭条件 |
|---|---|---|
| 01 · P1 | T02 | `actual == expect` 早于配对分支。显式临时红步复跑仍为 1、独立绿步为 0、无 `basis` 时，当前 L1 必须在红步报告 `E_MILESTONE_NOT_READY`。保留带 `expect_code` 的永久负例按码核验。[分支](F:/codist/src/codist/closure_model.py:303) |
| 02 · P1 | T02 | `.get()` 混淆“无受理键”和“有键、值为 `None`”，`confirm` 只看主 `gaps`。对同一旧图红转绿样例分别测已受理无基、从未受理。后者历史栏为 `unaccepted`、当前栏及主 L1 有缺口、`confirm` 零追加。另保留空账本纯绿可检查的原合同。[路由](F:/codist/src/codist/gate_pairing.py:336) · [落账条件](F:/codist/src/codist/closure.py:1437) |
| 03 · P1 | T02 | 无基路径反向取整个事件流的最后一个请求，仅凭 `returned` 和部分信封字段即可取证。按同坐标的受理事件截点绑定 worker 请求、结束事件和正式 `DoneEnvelope`，核对 `ready_to_accept`、ID、路径和摘要。受理后的另一次派发不得替代原派发，`propose_pending`、缺字段或归属不明均须留缺口。[绑定与解析](F:/codist/src/codist/gate_pairing.py:221) · [正式信封测试](F:/codist/tests/test_worker_notifier.py:25) |
| 04 · P1 | T02 | 消费端把 code artifact 的 `rev` 与图纸 `drawing_rev` 比较。按 code 合同核 `kind/id/rev/hash`，图纸版本和哈希另从账本绑定。必须成对证明“图纸 rev2 的新派发、code rev1”可用，以及 rev1 旧派发不能套用。[错误比较](F:/codist/src/codist/gate_pairing.py:245) · [code 制品夹具](F:/codist/tests/test_review_bridge.py:77) |
| 05 · P1 | T02 | 已核摘要与非零退出不能区分目标断言失败和模块未加载。用同一份已核字节识别原生单例失败终局，真实断言失败可配，`_FailedTest`、导入错误、收集错误不可配。[红证读取边界](F:/codist/src/codist/closure.py:230) |
| 06 · P1 | T02 | 正则显式接受任意正整数个通过。分别覆盖 unittest 的 `Ran 2 tests`、pytest 的 `2 passed`，并保留精确到一个参数节点的单例正例。无需采集运行时 test ID。[摘要规则](F:/codist/src/codist/gate_pairing.py:34) |
| 07 · P1 | T02 | 文件消费键含报告原始路径拼写。同一派发、两个真实 gate 位置分别指向 `run/a.out`、`run/./a.out` 时，只能消费一次。规范化应在已校验的仓内路径边界完成。[消费键](F:/codist/src/codist/gate_pairing.py:276) |
| 08 · P1 | T02 | pytest 节点的文件部分未规范化，runner 分类也漏了 `unittest.__main__`。在新候选的 `list/full` 都测路径别名红探针和 `unittest.__main__ discover`，两者都须在 wiring 负例位置报 `E_STEP_INTENT`。[分类](F:/codist/src/codist/gate_pairing.py:105) · [wiring 判定](F:/codist/src/codist/gate_pairing.py:391) |
| 09 · P1 | T02 | `_collect` 暂存时剪掉归档，而注册 C-05 从自身 `__file__` 所在仓读 `M9.json`。将真实归档原样留存的断言放在已有独立交付测试，C-05 用隔离根分别测归档存在、损坏、缺失。验收必须由正式暂存入口实际执行注册的 C-05 命令。[暂存](F:/codist/src/codist/closure.py:1158) · [C-05](F:/codist/tests/test_m10_gate_consistency.py:1720) · [独立留存测试](F:/codist/tests/test_closure_replay_basis.py:84) |
| 10 · P1 | **T04 修，T02 复验** | 原树签发与锁内落账使用 `_waiver_tree`，收口复跑的根已由 `_closure_tree` 剪枝。含归档的隔离仓须走完性质评审、签发、真实落账、`_collect` 消费及 `confirm`；另证修改真实断言仍拒绝。只补一个摘要相等的纯函数测试不够。[签发](F:/codist/src/codist/closure.py:997) · [落账](F:/codist/src/codist/ledger_store.py:87) · [消费](F:/codist/src/codist/closure.py:1206) |
| 11 · P2 | T02 | 红证时序取原树，确认锁内只复核账本头和字节快照。记录实际消费的红输出与实现文件的时序依据，锁内廉价复核；只改 mtime、反转先后关系时，不得提交旧结论。[取证](F:/codist/src/codist/closure.py:1198) · [锁内复检](F:/codist/src/codist/closure.py:1441) |
| 12 · P2 | **T02** | `POLICY_JUDGES[CURRENT]` 仍进 `_exact_green_pair`。让 `resolve_policy(CURRENT)`、公开 `evaluate_red_flip` 和正式 L1 委托同一纯判定；同输入同结果，旧调用缺证据返回缺口，legacy 与未知策略行为分别保留。[公开策略表](F:/codist/src/codist/closure_policy.py:292) · [正式路由](F:/codist/src/codist/gate_pairing.py:329) |
| 13 · P2 | T02 | 消费端只排除本对红步复跑 ID 和已用绿 ID。预留本批红步复跑 ID，两对之间交叉复用在两种遍历顺序下都应拒绝。正常执行器已给绿步分配独立 ID，修复归纯判定端。[检查位置](F:/codist/src/codist/gate_pairing.py:310) · [执行器回归](F:/codist/tests/test_m10_gate_consistency.py:1338) |
| 14 · P2 | T02 | 限字节不等于限 JSON 深度，bundle 数组也能到对象访问处。用摘要匹配的畸形收据、bundle 数组和非法 `changed` 元素分别走实际取证边界；坏任务出缺口，邻接好任务继续。不能让用例先被摘要不符挡掉。[异常边界](F:/codist/src/codist/closure.py:216) |
| 15 · P2 | T02 | 红、绿两端都直接用 `run.id` 查集合。数组 ID 会在已有结构 finding 后再抛 `TypeError`。两端先验非空字符串，`list/full` 返回结构化 findings。[红绿两端](F:/codist/src/codist/gate_pairing.py:373) |
| 16 · P2 | T02 | C-03 的 unittest 探针文件也先 `import pytest`。拆开探针，标准库环境运行 C-03；保留原生 pytest 的通过、跳过、多例集成断言，在锁定依赖的离线测试环境强制执行并单列收据。缺 pytest 时跳过后计绿不能关闭此项。[现有探针及断言](F:/codist/tests/test_m10_gate_consistency.py:1349) |

这 16 条没有一条可以仅凭“评审越界”撤销。可以裁掉的是扩大后的修法，包括强制所有旧任务先受理、为配对采集 test ID、把 pytest 加入生产运行依赖，以及为解决归档差异放宽摘要验证。

## 二、方案 A：rev2 的最小有界改图

**先拆 R2-02 的共享夹具，只需新增一个测试文件的写权。** `test_milestone_close.build_root` 现在把零事件账本和需要历史规则才能翻绿的 `-c exit(0)` 放进同一默认场景。`test_closure_idempotent` 明确要求初始事件为 `[]`，`test_contract_closure_e2e` 还要求全流程最多写一条 `milestone.closed`。全局补 `task.accepted` 会破坏两者。建议默认夹具保留空账本，给幂等、锁和门禁解耦测试使用普通绿步骤；在 `test_milestone_close.py` 内单建**已受理无基**的历史场景，保留原有红转绿留痕、`pair_id`、`expect/actual` 断言；再用原来的未受理红控制作拒绝反例。这样不用改两个下游测试文件，也不用过滤 `events()` 美化计数。[共享夹具](F:/codist/tests/test_milestone_close.py:104) · [须保留的配对断言](F:/codist/tests/test_milestone_close.py:267) · [空账本断言](F:/codist/tests/test_closure_idempotent.py:35) · [四阶段合同](F:/codist/tests/test_contract_closure_e2e.py:74)

以下是可录入 `drawing amend` 的字段差量。数值是**建议硬上限**。源码名均相对 `src/codist/`，测试和依赖清单列出仓内路径。

**1. 图级。** `revision=2`，`entry=T01`。保留已受理 T01 机器块。新增 `T04.kind=repair`，`depends_on=["T01"]`，`prerequisite` 含 `task_accepted(T01)`。T02 保留对 T01 的依赖，并在 `depends_on` 和 `prerequisite` 增加 T04 与 `task_accepted(T04)`。T03 继续依赖 T02。T04 复用 `REQ-195/AC-221/c5` 作退役兼容修复；无需扩大 PRD scope。新源模块按图纸既有 provisional/ARCH 流程登记。[现行任务依赖](F:/codist/drawings/DRW-0058.md:307) · [模块与额度登记规则](F:/codist/drawings/DRW-0058.md:46)

**2. T04 专修 R2-10。** `declarations.writes` 限定为 `ledger_store.py` **≤423**、`closure.py` **≤1502**、`evidence_waiver.py` **≤310**、`waiver_receipt_model.py` **相对派工基线净增 ≤0**、`tests/test_m10_waiver.py` **≤1720**。均列 `modified`，`created=[]`。`ledger_store.py` 的改动限 `_waiver_tree` 与锁内使用的输入口径，`waiver_receipt_model.py` 限收据发版接线。建议新设 `C-09/X-09`，命令为 `{python} -m unittest tests.test_m10_waiver.Waiver.test_archive_manifest_through_closure`，加入 `steps`、`expected`、`done_when.evidence` 和对应 deliverables。

- 由一处遍历规则在**读字节前**剪掉 `docs/closure/replay-basis/`，供性质评审基线、签发复跑、账本锁内复核和正式收口使用。保留各调用原有的投影、评审报告、临时目录排除差异，不能把整棵 closure 树与 waiver 树简单视为相同。
- 当前收据是 `codist/waiver-rerun@3`，最终还校验整份收据的 `rerun_digest`。建议新口径发 `@4`，以固定样本锁住 `@3` 和 `@4`。历史事件及原摘要保持可读。对仍需用于新收口的旧豁免，能按原签口径验证才可沿用；旧签名包含归档且无法在零读取条件下验证时，须按新口径重新独立授权、签发，再验正式消费。验收前核对受影响的在用豁免，不能把“之后重签”记作已兼容。本次未读取账本，无法断言这类旧豁免的数量。[版本与硬检查](F:/codist/src/codist/evidence_waiver.py:14) · [整份收据校验](F:/codist/src/codist/evidence_waiver.py:230)

**3. T02 承接 R2-01～09、11～16，并复验 10。** 保留 rev1 已列的七个写路径，**精确新增五个**：

- `closure_policy.py`，`modified`，**≤400**。收回当前策略的旧分支，保留公开签名兼容、历史策略和未知策略错误码。
- `gate_pairing_core.py`，`created`，domain，**≤360**。承载单例 runner 结果、同断言配对及消费规则。公开策略和 `gate_pairing` 共用此纯内核。当前 `gate_pairing` 已导入 `closure_policy`，不能再直接反向导入形成环。[现有依赖](F:/codist/src/codist/gate_pairing.py:17)
- `closure_red_receipt.py`，`created`，service，**≤240**。承载受理截点绑定、正式信封解析、有限读取、规范路径及锁前取得和锁内复核的红证事实。让 `closure.py` 保留编排职责，domain 不依赖 worker I/O。
- `tests/test_milestone_close.py`，`modified`，**≤400**。拆分上述空账本与历史红控制夹具。
- `tests/requirements-gate-pytest.txt`，`created`，**≤64**。只锁原生 pytest 交付测试需要的离线依赖。原生断言可留在已有门禁测试文件，以专门测试入口执行；保留无 pytest 的标准库 C-03 收据和有 pytest 的原生收据。

T02 原七路径预算建议写为 `gate_pairing.py ≤400`、`closure_model.py ≤925`、`drawing_checks.py ≤2362`、`plan_inputs.py ≤172`、`closure.py ≤1502`、`tests/test_m10_gate_consistency.py ≤2150`、`tests/test_closure_replay_basis.py ≤300`。前五个源码上限保留 T01 基线的净额约束；T04、T02 共享的 `closure.py` 按同一最终上限结算，不能分别再领增量。此次读取的对应源码物理行是 **400、924、2361、170、1502**，另有 `closure_policy.py` **400**。因此“行限紧”属实，worker 估计的“还需 60–100 行”并非实测下界。[现行交付物与写集](F:/codist/drawings/DRW-0058.md:353) · [worker 净额基线](F:/codist/dispatch/DRW-0058/T02/blocked.md:45)

**4. T02 的验收字段。** 同步更新 D-08 至 D-14 的 `shape`、新增路径的 `deliverables` 和 `declarations.created/modified`。保留 C-01/C-02 原断言以及 C-03/C-04/C-05 的方法名、`expected` 和 W-04～W-06 接线。新增 `C-10/X-10` 覆盖“正式暂存树执行注册 C-05，且证据确有退出 0”。将 T04 的 C-09 在 **T02 最终基线**重跑，并把公开策略同输入同判、`confirm` 的 mtime 竞争、原生 pytest、共享夹具下游回归列入交付收据。`done_when.fail` 明列“任一 R2 P1 可复现、C-05 只在工作树运行、合法新豁免未被正式消费”。归档字节留存由独立测试与已记录的基线 SHA-256 对照。[原收口字段](F:/codist/drawings/DRW-0058.md:446) · [归档基线记录](F:/codist/dispatch/DRW-0058/T02/blocked.md:51)

## 三、方案 B 与相邻图顺序

**方案 B 不可行。** rev1 的 `declarations.writes` 只有七个路径，拆出任何新 `.py` 都已越过写集。即使通过重构把三个顶线文件腾出空间，`closure_policy.resolve_policy(CURRENT)` 仍能独立调用旧判定，真实原树的豁免签发和锁内复核也不会因此改用相同输入。前者不能靠改正式 L1 调用点修好，后者不能靠收口偷偷读回原树归档修好。[rev1 精确写集](F:/codist/drawings/DRW-0058.md:498) · [公开分发表](F:/codist/src/codist/closure_policy.py:312) · [锁内原树复核](F:/codist/src/codist/ledger_store.py:80)

**DRW-0060/T01 保留自己的账本工作，排在 0058 后。** 只把上述 waiver 输入清单的变更交给 0058/T04。T04 提交后，0060 以该提交为基线，保留自身仍需的 `ledger_store.py` 写权；若其任务声明也认领了同一 waiver 清单规则，应删除该项重复责任，并把 C-09 加为消费者回归。无需因为先后都写一个文件而删除 0060 的整个文件写权。若组织上只能由 0060 持有该文件，可将**这个最小 repair** 放到 0060 先交付，0058/T02 等其接缝收据再受理；把 R2-10 仅登记到未来的 0060 验收，不能解除 0058 的阻塞。按限定阅读范围，我没有核对 0060 正文，以上是字段调整条件，不是对其现有任务内容的推定。

**DRW-0056/T02 没有已知的直接文件写冲突，但共享工作树不能并行验收。** 0058 不需要写 `review_checks.py`、`doc_review.py` 或 `review_model.py`。不过 `closure.run_cases` 和 `_review_debt_gate` 都直接消费 `review_checks.gates(...)[“closure”]`，而 0056 的混合 WIP 已被 worker 报为全仓 `arch check` 的红项。可在固定提交的独立工作树并行开发。按用户优先级，先验 0058；0056 合入时再验 review 门的放行、拒绝以及 code artifact 收据接缝。三张已注册图的 `full` 和 75 条本地测试均为 worker 回执，不能当作我对混合工作树或合并结果的复验。[直接调用](F:/codist/src/codist/closure.py:1341) · [收口前置门](F:/codist/src/codist/closure.py:1355) · [WIP 与验证范围](F:/codist/dispatch/DRW-0058/T02/blocked.md:35)

**督导下一步是 amend 后分两次重派，先 T04，再 T02。** 以上为只读静态裁决和建议预算。我没有写盘、运行测试、修改图纸或签署受理。