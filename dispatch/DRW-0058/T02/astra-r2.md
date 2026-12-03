verdict: fail  
P0=0 P1=10 P2=6 P3=0

正式收口仍有两种方向相反的错误。无 `basis` 的显式红步复跑仍失败时，当前栏可以漏报缺口。图纸升到 rev2 后，合法的新 worker 收据又会因制品版本固定为 1 被拒。C-05 也不能在正式收口的暂存树中完成自身的归档断言。

## Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R2-01 | P1 | [closure_model.py:308](F:/codist/src/codist/closure_model.py:308) | 显式 `intent=red`、无 `expect_code` 的步骤复跑得到预期的 1，会走 `actual == expect`，跳过配对。无 `basis` 时也没有钉住的引用兜底。同命令的独立绿步稍后返回 0，当前栏即可无缺口，全程没有修前红收据。 | 当前策略先处理显式修前红。复跑仍红或缺收据都记 `E_MILESTONE_NOT_READY`。补“无 basis、红步复跑 1、绿步复跑 0”的 L1 用例。 |
| R2-02 | P1 | [gate_pairing.py:341](F:/codist/src/codist/gate_pairing.py:341)、[closure.py:1439](F:/codist/src/codist/closure.py:1439) | `task_bases.get(key)` 把“从未受理”和“已受理但历史事件无 basis”都变成 `None`。两者在 `@1–@6` 主 L1 都走 legacy。前者即使历史栏显示 `unaccepted`、当前栏有缺口，只要主 `gaps` 为空，`confirm` 仍可落账。 | 用 `key in task_bases` 区分两种事实，仅给可定位的历史受理保留兼容路由。分别断言无基已受理 `@2` 与从未受理 `@2` 的主判定和两栏。 |
| R2-03 | P1 | [gate_pairing.py:221](F:/codist/src/codist/gate_pairing.py:221)、[gate_pairing.py:242](F:/codist/src/codist/gate_pairing.py:242) | 无 basis 时取整个事件序列中该目标最后一次请求，没有受理截点，也未限定 `kind=worker`。信封只核对 ID、路径和摘要。现有正例信封缺正式合同必填的 `terminal_state`、`duration_s`、`suggested_action`，仍能成为红证据。`returned/0` 也涵盖 `propose_pending` 等终态。 | 把候选请求限定到对应受理轮次和 worker，复用正式 `DoneEnvelope` 解析，核对可受理终态。用真实信封形状补正例，再测受理之后的另一派发、pending 和缺字段。参见 [supervisor_reconcile.py:26](F:/codist/src/codist/supervisor_reconcile.py:26)、[测试夹具:95](F:/codist/tests/test_m10_gate_consistency.py:95)。 |
| R2-04 | P1 | [gate_pairing.py:250](F:/codist/src/codist/gate_pairing.py:250) | `artifact.rev` 与 `binding["drawing_rev"]` 被要求相等。正式 code review 的制品版本固定为 1，worker 将它原样写入收据。图纸 rev2 的合法新派发也会因此失去红证据。现有升版测试只断言旧收据被拒。 | 按 code artifact 合同核验 `artifact.rev`，图纸 revision/hash 单独取账本绑定。用正式 producer 的收据形状补“rev2 新派发通过、rev1 旧派发拒绝”成对用例。[review_model.py:497](F:/codist/src/codist/review_model.py:497)、[worker_receipt.py:320](F:/codist/src/codist/worker_receipt.py:320) |
| R2-05 | P1 | [closure.py:236](F:/codist/src/codist/closure.py:236)、[worker_receipt.py:394](F:/codist/src/codist/worker_receipt.py:394) | 修前端核了命令、非零退出、输出摘要与时序，但没有区分断言失败和目标未加载。例如 unittest 找不到测试模块，产生 `_FailedTest`、`ModuleNotFoundError` 和退出 1，这份真实收据也能配上后来一次通过。 | 从同一份已核对的输出识别原生 runner 的单例失败摘要。加载错误、收集错误或无法确认目标运行时留缺口。补“修前加载错误、修后目标通过”的反例。 |
| R2-06 | P1 | [gate_pairing.py:98](F:/codist/src/codist/gate_pairing.py:98)、[gate_pairing.py:162](F:/codist/src/codist/gate_pairing.py:162) | pytest 的 `file.py::test_x` 可以选中多个参数实例，`2 passed` 也被认作单一窄绿。unittest 同样接受 `Ran 2 tests`。因此一个选择器字符串可以用多次执行的汇总完成一次“同断言”配对。 | 核对原生终局摘要恰有一个执行结果。参数化目标需要时钉到具体参数节点。补多参数 pytest 和多用例 unittest 摘要反例，无需采集 test ID。 |
| R2-07 | P1 | [gate_pairing.py:282](F:/codist/src/codist/gate_pairing.py:282)、[worker_receipt.py:391](F:/codist/src/codist/worker_receipt.py:391) | 文件消费键保留报告中的路径拼写。两个不同 gate 位置分别引用 `run/a.out` 和 `run/./a.out`，读取的是同一文件，消费键却不同。相同输出可以支撑两对。 | 在收据读取边界生成规范的仓内相对路径，或拒绝非规范路径，再形成文件消费键。补两个真实 gate 位置引用同一文件别名的用例。 |
| R2-08 | P1 | [gate_pairing.py:105](F:/codist/src/codist/gate_pairing.py:105)、[gate_pairing.py:395](F:/codist/src/codist/gate_pairing.py:395) | A4 已拦住逐字相同的红探针，但 pytest 红目标改写为 `./tests/...` 后，断言键和命令键都不同，`expect_exit=0` 的 wiring 负例仍可通过此门。另一个漏口是原生命令 `{python} -m unittest.__main__ discover`，它会运行套件，却未被归为测试运行器。 | 规范化 pytest 节点的路径部分，统一识别受支持 runner 的 `.__main__` 入口。对两种写法分别在 `list/full` 断言 wiring 路径报 `E_STEP_INTENT`。 |
| R2-09 | P1 | [test_m10_gate_consistency.py:1728](F:/codist/tests/test_m10_gate_consistency.py:1728)、[closure.py:1163](F:/codist/src/codist/closure.py:1163) | 正式 `_collect` 不把归档复制到暂存树，C-05 却以测试文件的 `__file__` 定位该树，首先断言 `M9.json` 存在并读其字节。直接在工作树跑 C-05 与正式收口运行 C-05 的输入不同。现有 `_collect` 夹具运行的是 demo 命令。 | 将真实仓库的归档留存检查保留在独立交付测试中。注册的 C-05 用隔离夹具验证归档存在、损坏、缺失时判定一致，并从正式暂存树运行一次 C-05。 |
| R2-10 | P1 | [closure.py:1208](F:/codist/src/codist/closure.py:1208)、[closure.py:1011](F:/codist/src/codist/closure.py:1011) | 豁免签发和落账的 `_waiver_tree` 包含归档，正式收口却从已经删去归档的暂存树生成豁免复跑收据。对含 `M9.json` 的同一仓库，两端的 `snapshot_digest` 和 `assertions_sha256` 不同，合法纪律豁免会被判漂移。 | 给签发、落账、收口复核使用的豁免输入清单建立一致的版本与兼容规则。补“仓内有归档，先签发有效豁免，再由正式 `_collect` 消费”的接缝用例。[ledger_store.py:87](F:/codist/src/codist/ledger_store.py:87)、[evidence_waiver.py:230](F:/codist/src/codist/evidence_waiver.py:230) |

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| R2-11 | P2 | [closure.py:1198](F:/codist/src/codist/closure.py:1198)、[closure.py:1444](F:/codist/src/codist/closure.py:1444) | 红证时序取自原工作树的 mtime，确认锁内只复核文件字节摘要及账本头。核验后仅改变红输出或实现文件的 mtime，即可反转先后关系，锁内复核仍相等。 | 把本次消费的红证时序事实纳入确认前复检。补“只改 mtime、字节不变”的确认竞争用例。 |
| R2-12 | P2 | [closure_policy.py:292](F:/codist/src/codist/closure_policy.py:292)、[closure_policy.py:330](F:/codist/src/codist/closure_policy.py:330) | 正式 L1 已改走新配对器，但公开的 `evaluate_red_flip(CURRENT_POLICY_ID, …)` 和 `resolve_policy` 返回的当前判定器仍可凭同命令的两个 0 放行。相同策略 ID 存在两套答案。 | 让公开当前策略入口委托同一配对权威。旧调用缺少红证据时返回缺口，并给公开入口补直接回归。涉及写集外的 `closure_policy.py` 时需调整图纸写集。 |
| R2-13 | P2 | [gate_pairing.py:321](F:/codist/src/codist/gate_pairing.py:321) | 纯判定器只比对本对的 `red_exec` 和已消费的绿执行。第一对的绿 `exec_id` 若等于第二对的红步复跑 ID，两对仍可通过。正常 `_run_evidence` 已为绿步分配新 ID，缺口在消费端。 | 预留本批红步复跑的全部非空执行 ID，再分配绿收据。对两对交叉复用同一 ID 做顺序无关的回归。 |
| R2-14 | P2 | [closure.py:232](F:/codist/src/codist/closure.py:232)、[closure.py:237](F:/codist/src/codist/closure.py:237) | `{"gates":1}` 已能按任务拒绝。仍有畸形输入会中断整个收口，例如尺寸限额内的深嵌套收据在 `json.loads` 抛 `RecursionError`，或已绑定的 bundle 为 JSON 数组，时序校验调用 `.get` 抛 `AttributeError`。 | 在任务证据边界校验 JSON 深度、bundle 对象及 `changed` 元素类型。用一坏一好两任务验证坏任务出缺口、好任务继续判定。 |
| R2-15 | P2 | [gate_pairing.py:381](F:/codist/src/codist/gate_pairing.py:381) | 候选红步的 `run.id` 若为数组，以它查询 `done_ids` 会抛 `TypeError`。先前 `check_steps` 即使已记下 `E_STEP_NO_RUN`，`run_checks` 仍会调用 A4。绿端第 387 行有同样问题。 | 两端均先确认 ID 为非空字符串，再查集合。用畸形红、绿 ID 验证 `list/full` 返回结构化 findings。 |
| R2-16 | P2 | [test_m10_gate_consistency.py:1350](F:/codist/tests/test_m10_gate_consistency.py:1350) | C-03 无条件启动 pytest，连 unittest skip 探针所在模块也先 `import pytest`。按项目现有安装说明建立的纯标准库环境会在这里失败，仓库没有声明这项测试依赖。 | 将 unittest 探针移入独立模块，为原生 pytest 集成用例声明可离线安装的测试依赖，并在执行 C-03 的测试环境中固定它。[pyproject.toml:9](F:/codist/pyproject.toml:9)、[README.md:19](F:/codist/README.md:19) |

## F01–F13 复核与测试证据范围

| R1 | 状态 | 静态复核结果 |
|---|---|---|
| F01 | open | C-03 已断言 `compileall`、普通脚本、`-c`、任意二进制返回 `None`，C-04 在两阶段覆盖 `compileall`。单目标选择器仍可产生多例配对，见 R2-06。 |
| F02 | open | `allow_legacy_unannotated` 已移除。已受理无基 `@6` 的双栏夹具有历史通过、当前缺口断言。未受理任务的主收口及公开当前策略入口仍有旁路，见 R2-01、02、12。 |
| F03 | open | 已拒绝只靠目录自报 ID，也已测试 rev1 旧收据不能套给 rev2。无基派发的受理归属、正式信封和合法 rev2 新收据仍有缺口，见 R2-03、04。 |
| F04 | closed | `braw` 只读一次，原始字节摘要与 `artifact.hash` 相等后，同一份 `braw` 送给 `_verify_red_evidence`。换束反例进入 `_collect_fixed`。[closure.py:230](F:/codist/src/codist/closure.py:230) |
| F05 | open | 合同步骤位置和双键都已实现，测试覆盖同位置换路径。不同位置引用同一物理文件的路径别名仍可重复消费，见 R2-07。 |
| F06 | open | 测试对真实 `subprocess.run` 计数，两红两绿同命令期望执行三次，两次绿执行各自独立。跨对红、绿 ID 冲突仍可通过纯判定，见 R2-13。[测试:1338](F:/codist/tests/test_m10_gate_consistency.py:1338) |
| F07 | open | 原生 pytest `1 skipped` 和 unittest skip 均有拒绝断言，pytest 真通过也有正例。原生多例摘要仍会被当作单例绿，见 R2-06。 |
| F08 | open | 红探针复用检查已移到 runner 分类之前，原样复用并声明 `expect_exit=0` 有两阶段反例。等价路径与套件入口仍漏拦，见 R2-08。 |
| F09 | closed | 编写期检查红、绿两端均进入 `done_when.evidence`。当前策略另将未进入配对判定的钉住红引用记为缺口。两处均有反例。[gate_pairing.py:344](F:/codist/src/codist/gate_pairing.py:344)、[测试:1294](F:/codist/tests/test_m10_gate_consistency.py:1294) |
| F10 | closed | 正例有完整 `@7` 候选及 `confirmation.drawing_hash`，`list/full` 都检查全部阻断项，并调用 `drawing.is_blocking`。测试显式传入 `strict=False`。[测试:1573](F:/codist/tests/test_m10_gate_consistency.py:1573) |
| F11 | closed | 原 finding 所指的初扫、暂存复扫和 confirm 锁内快照已统一走 `_closure_tree` 并剪枝归档目录。夹具监视了 `_collect` 的 `Path.read_bytes`，没有直接执行 confirm。此次排除引出的 C-05 与豁免回归见 R2-09、10。 |
| F12 | open | `gates` 非数组有直接函数断言。双任务集成反例改了收据，但没有同步更新信封摘要，实际先被摘要不符拦下。其他畸形形状仍可中断收口，见 R2-14。[测试:1416](F:/codist/tests/test_m10_gate_consistency.py:1416) |
| F13 | closed | 五项物理行数与净额均达标。T01 的 c1/c2 原有断言调用逐项保留，分别为 39、95 个。 |

**交付边界。** 相对 `f86a2317`，`gate_pairing` 为新建 400 行，`closure_model` 922→924（+2），`drawing_checks` 2358→2361（+3），`plan_inputs` 230→170（−60），`closure` 1503→1502（−1）。工作树相对本次 HEAD 的源码及测试差异均在 T02 写集内。禁改文件与该 HEAD 字节一致。T01 到 HEAD 另含其他施工线已提交的修改。未见 T02 新增事件类型、队列 schema、运行时 test-ID 采集或配对执行包装器。

`M9.json` 与 T01 Git 对象逐字节一致，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。DRW-0054 至 DRW-0060 七张正文的当前 revision/hash 均与 registry 和对应 `drawing.validated` 匹配。

**静态不可证**：C-03 至 C-05、完整回归套件、七张图 `drawing check --stage full` 的实际退出码，以及真实并发下的确认结果。本次只读源码、测试和 Git 对象，未运行测试套件，未写盘。