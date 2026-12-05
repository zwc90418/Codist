verdict: fail  
P0=0 P1=9 P2=4 P3=0

C-03 仍能在缺少受理绑定的修前红、或复用同一次执行时报告配对成功。C-04 漏拦了一类精确红探针。C-05 已删除过渡判定代码，历史归档字节一致，但正式收口入口仍会读取归档。

## Findings

**C-03 · 配对与执行证据**

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F01 | P1 | [gate_pairing.py:172](F:/codist/src/codist/gate_pairing.py:172) | 未识别的 Python 模块、普通脚本及其他可执行文件默认获得窄断言键。例如 `{python} -m compileall tests/` 可因语法修复由 1 变 0，全程没有运行测试断言。 | 只为可识别的精确方法或有明确身份的单断言探针发键。未知命令返回 `None`，将该例同时加入 C-03、C-04。 |
| F02 | P1 | [closure_model.py:322](F:/codist/src/codist/closure_model.py:322)、[gate_pairing.py:292](F:/codist/src/codist/gate_pairing.py:292) | 当前策略开启 `allow_legacy_unannotated`。对 `@1–@6` 无 intent、无 basis、无红收据的任务，两个同命令的修后 0 就能产生 `red_control_flipped=True`。 | 旧口径只用于 `legacy@1` 历史栏。当前栏缺修前红时返回 `E_MILESTONE_NOT_READY`，补同一输入的两栏回归。 |
| F03 | P1 | [gate_pairing.py:214](F:/codist/src/codist/gate_pairing.py:214)、[closure.py:264](F:/codist/src/codist/closure.py:264) | 无 basis 时，任务目录收据自报的 `dispatch_id` 就能获得采信，即使没有对应派发事件。随后记录上的图纸版本和哈希直接取自当前任务，旧版同名步骤的证据可被标为新版。 | 从已验证的派发及受理事实绑定任务、版本和收据摘要。无法建立绑定时给当前栏记缺口。补“旧收据、同命令、新版本”反例。 |
| F04 | P1 | [closure.py:267](F:/codist/src/codist/closure.py:267)、[worker_receipt.py:397](F:/codist/src/codist/worker_receipt.py:397) | 即使 basis 钉住了收据，修前时序仍按任务目录里**当前** `code-bundle.json` 的 `changed` 文件计算。换成下一轮的 bundle，就会用另一批实现文件的 mtime 裁定上一轮的红。 | 先用已绑定收据的 `artifact.hash` 核对 bundle 原始字节，再把同一份已核对内容交给时序校验。补换束后拒绝的回归。 |
| F05 | P1 | [closure.py:266](F:/codist/src/codist/closure.py:266)、[gate_pairing.py:260](F:/codist/src/codist/gate_pairing.py:260) | 每个红步都重新按命令和退出码扫描全部 receipt gates。两个同命令红步可选中同一条 gate；报告分别指向同一输出的两份副本时，消费键因路径不同而允许两次配对。 | 按派发合同中的步骤位置绑定 receipt gate，以派发、收据摘要和 gate 位置标记消费。补“两条路径、一条收据记录”的反例。 |
| F06 | P1 | [closure.py:673](F:/codist/src/codist/closure.py:673)、[gate_pairing.py:317](F:/codist/src/codist/gate_pairing.py:317) | 修后运行按命令缓存，配对却按绿步骤 ID 去重。两份独立红收据配两个同命令绿 ID 时，实际只运行一次绿命令，两对均可通过。 | 让参与独立配对的绿步骤获得可区分的实际执行收据，按执行收据消费。回归应检查执行次数。 |
| F07 | P1 | [gate_pairing.py:264](F:/codist/src/codist/gate_pairing.py:264)、[evidence_waiver.py:37](F:/codist/src/codist/evidence_waiver.py:37) | 支持的 pytest 精确目标被 skip 时可以退出 0。pytest 的 `1 skipped` 不匹配现有 unittest 风格的受损输出判据，摘要仍然存在，因此会记为干净绿。 | 对支持的 runner 核实该目标确有通过结果；证据不足时留缺口。补原生命令的 skip 反例，无需采集 test ID 或改写执行入口。 |

**C-04 · 编写期阻断**

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F08 | P1 | [gate_pairing.py:387](F:/codist/src/codist/gate_pairing.py:387) | 把已有 `intent=red` 的精确 unittest 方法原样填入 `wiring[].negative`，声明 `expect_exit=0` 和已知错误码，会进入测试运行器分支并通过。检查 `red_probe_cmds` 的 `elif` 不会执行。 | 在运行器分类前检查红探针复用。对同一个精确红命令、外层退出 0 的情形，在 `list/full` 都断言接线路径报 `E_STEP_INTENT`。 |
| F09 | P1 | [gate_pairing.py:377](F:/codist/src/codist/gate_pairing.py:377)、[closure.py:213](F:/codist/src/codist/closure.py:213) | 编写期只要求配对绿步进入 `done_when.evidence`。若只列绿步、漏列红步，C-04 放行，L1 投影随即丢掉红步。即使 basis 列有该红引用，收口也不会核验它的修前收据。 | 编写期要求红绿两端都进入收口证据；当前策略另核对已钉红引用是否全部得到判定。 |
| F10 | P2 | [test_m10_gate_consistency.py:1304](F:/codist/tests/test_m10_gate_consistency.py:1304) | 合法候选正例先过滤掉所有非 `E_STEP_INTENT` findings，再断言空列表。夹具缺 `confirmation`，真实 `full` 入口会报 `E_CONFIRMATION_MISSING`，这条“放行”断言仍然成立。 | 给正例提供完整可校验的候选及签名，对 `list/full` 断言完整阻断列表为空。负例继续精确断言错误码和路径。 |

**C-05、错误处理与交付约束**

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F11 | P2 | [closure.py:1172](F:/codist/src/codist/closure.py:1172)、[closure.py:1453](F:/codist/src/codist/closure.py:1453) | 正式 `_collect` 和确认前复核仍调用全树快照。快照会读取 `docs/closure/replay-basis/M9.json` 并把摘要计入输入身份。归档内容已不能放行失配任务，但归档不可读仍可阻断收口。 | 在收口专用的快照枚举与提交复核中使用一致的归档排除范围，保留通用账本快照契约。通过正式入口验证对归档零读取。 |
| F12 | P2 | [gate_pairing.py:209](F:/codist/src/codist/gate_pairing.py:209)、[closure.py:266](F:/codist/src/codist/closure.py:266) | 可解析的损坏收据如 `{"gates":1}` 会在候选枚举时抛 `TypeError`。枚举位于异常处理外，整次收口中断，无法为该任务输出两栏缺口。 | 先验证 `gates` 是记录数组，畸形时返回该任务的 `E_MILESTONE_NOT_READY`，并测试其他任务仍得到判定。 |
| F13 | P2 | [DRW-0058.md:371](F:/codist/drawings/DRW-0058.md:371)、[DRW-0058.md:410](F:/codist/drawings/DRW-0058.md:410) | 五个文件均满足绝对行数上限。但相对已受理 T01 `f86a2317`，`closure_model.py` 从 922 到 933，净增 11，D-09 限净增 3；`closure.py` 从 1503 到 1511，净增 8，D-12 写明净减 1。 | 按 T01 实际基线收回增量，或通过图纸修订明确调整净额预算。 |

## 测试证据范围

| 条目 | 源码中可复核的覆盖 | 尚未证明 |
|---|---|---|
| C-03 | 调用真实 `pair_red_green`、`l1_closure`、`_collect_fixed` 和 `_verify_red_evidence`。覆盖常见宽套件、跨任务、同路径重复消费、永久 `expect_code` 翻绿、红证据时间倒挂。 | 纯函数正例直接构造 `verified=True`；文件夹具使用精简收据并设置 mtime。它们未证明正式派发绑定、换束、异路径重复消费、缓存执行次数或 pytest 跳过。 |
| C-04 | 经真实 `drawing.validate_machine` 和 `drawing_checks.run_checks`，对孤红、宽绿、若干 W-08 形状断言 `E_STEP_INTENT`。也覆盖 `@6`、已注册哈希、同版改内容及升版候选。 | 未覆盖 F08、F09。合法候选的完整 `full` 放行受 F10 影响。 |
| C-05 | 六个过渡符号已从 `plan_inputs.py` 删除，`_l1_inputs` 已切断调用。隔离夹具经真实 `_collect_fixed` 检查伪造 `red_reverified` / `superseded` 不生效，失配任务得到 `E_MILESTONE_NOT_READY`。 | 测试绕过 `_collect` 的快照读取。归档测试前后比较的是同一次运行开始时读到的文件，不能证明交付前未改字节；该项已另用 Git 对象核实。 |

T01 的 c1/c2 方法及断言仍在。对照 WIP 前基线，两方法原有的 **39、95** 个断言调用逐项匹配。C-03 至 C-05 的关键判定没有被 mock 替换。按要求未运行测试套件、未写盘；测试退出码和七张图完整 `drawing check --stage full` 的运行结果均为**静态不可证**。

## 历史、写集与 Git

- **历史图**：重算 `DRW-0054` 至 `DRW-0060` 七张正文哈希，均匹配对应 revision 的 registry 条目及 `drawing.validated` 事件。A4 会跳过这些已注册正文。A3 当前栏仍有 F02 的假绿，历史栏可以继续按受理策略解释。
- **历史归档**：`M9.json` 与 WIP 前、WIP 快照及当前 HEAD 的 Git blob 逐字节相同，SHA-256 为 `a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c`。
- **写集**：索引无暂存差异。相对 HEAD，已跟踪的代码及测试改动均在 T02 写集；另有 `dispatch/M10/status.md` 的派工状态记录。`doc_review.py`、`review_checks.py`、`review_model.py` 与混合 WIP `93d35d70` 逐字节一致。禁改文件对 HEAD 无差异，未见 T02 新增事件类型或队列 schema。
- **物理行数**：`gate_pairing` 396/400，`closure_model` 933/936，`drawing_checks` 2361/2362，`closure` 1511/1512，`plan_inputs` 170/172。
- **`git diff --check`**：Git 进程在初始化时以 `0xC0000142` 退出，未取得命令通过收据。独立比对 Git 对象与工作树，所查新增行未发现行尾空白或缩进空格后接 Tab。