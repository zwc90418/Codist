# M10 后备清单：过度工程与制度债（2026-11-29，M9 收口后）

> 本清单只收录**M9 收口过程中实测**出来的摩擦与缺口，按"解锁价值 / 风险"排序。
> 每条都写了证据出处；没有证据的猜想不进来。astra 只读审计全文见
> `run/investigations/ASTRA-gate-audit/audit.md`，本次修复记录见 `dispatch/M9/GATE-CONSISTENCY/README.md`。

## 0. 材料索引（设计 M10 前先看这几份）

| 文件 | 里面是什么 |
|---|---|
| `docs/M10-BACKLOG.md`（本文件） | 唯一总账：A0 plan 债（已修）、A 门禁一致性 A1–A6、B 带债授权合同、C 棘轮摩擦、D 12 条运行时缺陷、E 记账债、F 施工顺序 |
| `docs/HANDOFF_TWO_MACHINES.md` §「M9 已收口」 | M9 收口事实（seq 1280/1281）、T05 受理与关图（seq 1286/1287）、plan rev31（seq 1282）、0043→0044→0046 承接链（seq 1283）、下一棒指向 |
| `run/investigations/ASTRA-gate-audit/audit.md` | astra 只读审计：六条"时间旅行"缺口的分类、Q1–Q6 结论、带债授权的三条硬约束、派工方案 A/B/C |
| `dispatch/M9/GATE-CONSISTENCY/README.md` | 门禁一致性两轮修复的变更记录：改了什么、为什么判据零改动、回放依据怎么翻译成绿灯配对 |
| `dispatch/DRW-0047/T05/supervisor-note.md` | T05 的完整取证：三绿、`run\tmp` 规避法为何撤回、无重派通道、手工受理（seq 1284–1286）与关图（seq 1287） |
| `docs/closure/replay-basis/M9.json` | 过渡件：6 条人工签署的回放依据（5 条 red_reverified + 1 条 superseded）；M10 的 A1/A2 落地后应删除 |
| `reviews/D-manual-20261129-host.json` | T05 的独立只读评审（`gpt-6.2-astra`，三透镜全 accepted、findings 0） |
| `dispatch/DRW-0047/T05/run/host-verify/` | 宿主证据原件：C-01 15/15、C-02 30/30、C-03 exit 0、以及 `run\tmp` 挂死时的 faulthandler 栈 |
| `docs/WORKER.md` §「沙箱里跑门禁的两个坑」 | worker 侧的操作口径：裸 `python` 是 3.13 无 tzdata；临时目录必须仓外可写（`run\tmp` 会挂死） |

## A0. M10 立图前必须先修的 plan 债（2026-11-29 已修，操作员授权「按三条手动重排」）

| # | 事实 | 处置 | 收据 |
|---|---|---|---|
| A0a | plan 钉 `PRD-0001 rev40`（`54fae0af…`），账本已注册 **rev47** | `milestones confirm` 升到 rev47（`71a06c7e…`） | `milestones.confirmed` seq 1282 |
| A0b | 同一份 plan 钉 `ARCH-0001 rev34`（`4e52872e…`），账本已注册 **rev48** | 同步升到 rev48（`ff416d9b…`），三方 pin（PRD 账本 / ARCH 注册事件 / 计划）逐对一致 | seq 1282；`gate=channel① impact minor` |
| A0c | `REQ-182` 没有归属 → `E_MS_REQ_ORPHAN` | **归 M10**，不塞回 M9：实现已由 M9 的 `DRW-0045/T01` 交付（seq 1170），但 M9 的 plan 钉的是 rev40、收口事实按 15 REQ / 17 AC 成立；回填 M9 等于事后改写已收口里程碑并迫使它再收口一次。M10 承接其正式验收（AC-208 四例重跑） | seq 1282；理由写进 `docs/MILESTONES.draft.md` 的「rev31」节 |
| A0d | `DRW-0047/T05` 未受理（代码已在树，宿主三绿：C-01 15/15、C-02 30/30、C-03 exit 0），M9 一收口就**选不到它** | **已受理（2026-11-29，seq 1286）**：操作员授权手工收尾——宿主取 C-01 + 独立评审 `reviews/D-manual-20261129-host.json`（三透镜全 accepted、findings 0）+ `task.accepted`；背景缺口见 D11/D12（沙箱内仍产不出 C-01、无显式派工路由） | 本清单 D11 / D12 |

`plan rev31` 落地后 `codist.next` 由「done」变成「写 M10 的第一张图纸并注册」（`stage=drawing`）——
这是 plan 债清掉之后应有的下一步，不是新债。

## A. 门禁一致性（正解，优先级最高）

M9 那 6 条"时间旅行"缺口靠人工签署的依据文件兜住了，那是**过渡手段**。正解是让判据自己知道"当时按什么规则放行"。

| # | 事项 | 证据 / 判据 | 预估 |
|---|---|---|---|
| A1 | 受理时钉规则版本：`task.accepted` 增 `basis{policy_id, drawing_rev, drawing_hash, dispatch_id, receipt_sha256, red_refs[]}`；收口按受理版解释历史、按现行规则判新证据 | astra Q2；`ledger_shapes.py:132`、`supervisor_wake.py:277` | 35–55 LOC |
| A2 | 收口侧按 `policy_id` 选纯判定函数，输出"历史事实 / 当前事实"两栏；旧摘要保留可读 | astra Q2；`closure.py:167,784,1021`、`closure_model.py:271,759,863` | 80–120 LOC |
| A3 | 红探针配对单元改为「同一任务、同一断言的一次修前红 + 一次修后绿」；允许窄命令，禁止"模块集合包含"式模糊匹配 | astra Q3；`closure_model.py:318-334` | 40–60 LOC |
| A4 | 负例编写期阻断：`steps[].intent=red` 必须有同任务窄绿；`wiring[].negative` 不得把"现在红的整套件"当永久负例（W-08 型号，修好即缺口） | astra Q4；`drawing_checks.py:275,1810,1624` | 60–80 LOC |
| A5 | 替代链接入账本：`DRW-0044/T01 → DRW-0046/T01` 仍未入账；须 `task.skipped(kind=superseded, superseded_by=…)` 且核齐九条 P2 义务映射 | 账本 seq 1117 / 1118 / 1187。**2026-11-29 已补**：`task.skipped` seq 1283（0043/T01 → 0044/T01 → 0046/T01 三跳齐全，`ledger verify --full` 通过） | 记账，0 LOC |
| A6 | A1–A4 落地后**删除** `docs/closure/replay-basis/M9.json`（人工依据不该长期存在） | 本次修复记录 | 0 LOC |

## B. 过度工程阻塞的人工授权（最后做，且有前置）

操作员要的"人工授权绕过"**不是**一键放行。astra 的合同：

- 只认 `grant.recorded` + `operator.override` 的专用 `scope.kind=closure_procedural_debt@1`；
- 白名单只收**一种**规则码：「底层行为已独立证实，仍缺重复的形式配对」；
- 报告分 `verified` / `closed_with_debt` / `blocked` 三值，**带债永远不算 verified**；`authorized_debt[]` 单列决策人、owner、到期、原因、修复动作、授权 seq；
- 到期自动重新变红，不自动续、不跨版继承；
- 前置没实现就**不上线**：锁内复核 + 授权绑定规范化摘要 + 报告单列（`closure.py:1044,1060,1083,1248,1349`）。

结论：M10 里排在 A 之后。M9 证明了一件事——**先把判据修对，授权通道就不急**。

## C. 棘轮与模块映射的摩擦（今晚实测三次撞墙）

| 尝试 | 结果 |
|---|---|
| 给 `closure_model.py` 加 67 行（历史/现行两栏的最小实现） | `E_ARCH_RATCHET_GROWTH`：906 上限 |
| 新建 `closure_basis.py` 放这 60 行 | `E_ARCH_MODULE_UNMAPPED`：新模块必须进 ARCH 模块表 → 要一次 ARCH 升版 |
| 给 `closure.py` 加 1 行导入 + 1 行调用 | 1438/1440 只够 2 行；最后压成**净增 0 行**（把 `apply` 塞进既有的返回表达式） |
| 给 `EVIDENCE_TIMEOUT` 加一行注释解释新依据 | 同样触发棘轮 → 只能改写既有注释行，不能加行 |

**结论**：现在"修门禁本身"必须先付一次架构升版的钱，这会把每个修复周期拖长一倍。建议给
「修门禁/修判据」一条**预授权增长额度**（例如每里程碑固定额度，带 owner + 到期，随收口销账），
而不是让每个修复都去改 ARCH 正文。这条本身就是对 R1「棘轮」的一次校准。

## D. 运行期缺陷（M9 前已知 6 条 + 今晚新增 2 条）

1. 评审产物 DACL 只给 SYSTEM/Administrators，沙箱 worker 读不到（`EPERM`）。
2. `worker.py` 全仓扫描把不可读目录记成违规 → `BLOCK_WORKER_DENYLIST` 假阳性（`DRW-0047/T05` 第二次派工就命中）。
3. `run/supervisor/inflight/*.json` 约 120 条陈旧残留。
4. `codist.drawing check` 通过即注册 revision（有副作用），与 `amend` 语义重叠。
5. `codex exec` 要求 Git 工作树；`--sandbox workspace-write` 只放开 `--cd` 目录。
6. 自评审通道 TLS `UnknownIssuer` 未定位。
7. **新增**：同一个沙箱限制让**用例写 `%TEMP%` 失败**（`E_INTERNAL: /agents.json: cannot write configuration`），
   worker 的门禁证据因此假红——`DRW-0047/T05` 两次派工都栽在这，代码其实是对的。修法要么给
   worker 的沙箱加 `%TEMP%`，要么派工时把 `TEMP/TMP` 指到仓内目录。**注意**：这条只解释了两条配置用例的红，
   C-01 在宿主上也跑不完——见 D12。
8. **新增**：多模块套件已到 106–113s，`EVIDENCE_TIMEOUT` 刚从 120 提到 300；长期应按套件规模定超时或拆门。

9. **新增（今晚实测）**：有一批用例**直接读真实仓状态**，里程碑一并就可能翻红——`tests/test_next_stage.py::test_milestone_to_prd_pin_is_a_named_gap`
   在 M9 收口后 1 分钟内从绿变红（`select_stage` 从 drawing 分支跳到下一里程碑，`_pin_missing` 不再被走到），
   导致收口后复查报 1 条缺口、证据摘要漂移。已把该用例的 `select_stage` 钉住；但**这类"状态依赖用例"要成批排查**，
   否则 M10 收口时会重演（`REQ-64 收口可复跑` 的实质要求）。

10. **新增（今晚实测）**：`evidence_digest` 把 `output_sha256` 算进历史比对键，但部分用例输出带 `%TEMP%` 随机目录名，
    归一化没抹干净 → 同一份树两次收口摘要不同（M9 的 seq 1280 与 1281、M4 的 seq 175/176 都是这个形状）。
    要么把归一化做到底（随机目录、run id、PID 全抹），要么把 `output_sha256` 从**历史比对键**里拿掉、只留在投影里。
    现状下"收口可复跑"只能验到"缺口 0 + 退出码一致"，验不到摘要逐字相等。

11. **新增（今晚实测，比前 10 条更结构）**：**已收口里程碑里的未受理任务没有重派通道**。
    `DRW-0047/T05` 在 `DRW-0047` rev6 里 `task.activated`，两次派工失败（seq 1273 / 1279）；M9 一收口，
    `codist.next` 只按 plan 阶段给 route（现为 `stage=drawing`，M10 出图），`codist.worker run` 只认这条 route
    ——**没有任何入口能按「图纸 + 任务」重派它**。实测：起督导 300 秒（pid 37812），127 个 tick 全是
    `supervisor.tick`，零决策、零唤醒包——它确实不再看 T05。
    缺口本身：`task.blocked` 的闭集里也没有「无路可派」这一类码（`flow_model.BLOCKED_CODES` 8 条全是业务阻塞），
    所以连"如实在账本里标一下卡在哪"都做不到，只能留在 `CURRENT`。
    修法（M10 候选）：给 `worker run` 加 `--dispatch-target <DRW>/<T>` 的显式路由（校验证书 + 允许写入集不变），
    或在 `task.blocked` 里加 `BLOCK_NO_ROUTE` 并把它算进"可重派"清单。

12. **新增（2026-11-29 复查）**：两条叠在一起的坑，都会让 C-01 卡死或假红。
    **（a）`TEMP=run\tmp` 的规避法会挂死套件**：临时工程落在仓内，`agents_config.project_root` 往上找到真实仓，
    而 `supervisor.main(["wait"])` 在**缺 `--timeout-s` 时无限等待**（`_parse_positive_int(None) == None`）；
    实测 14 条 `... ok` 后卡在 `SupervisorCli.test_unknown_subcommand_rejected`，
    faulthandler 栈见 `dispatch/DRW-0047/T05/run/host-verify/C-01-hang-stack.txt`。换回系统临时目录后同一命令 20.9 s 全绿
    （`C-01-default-temp.out`）。**（b）那条用例本身过期**：`tests/test_supervisor_budget.py:285-292` 仍把
    `queue / wait / intervene` 当"未实现"断言，M9 已实现 `wait`；它只在 `project_root` 解析失败时才"通过"，
    解析到真实仓就变成永久挂起而不是断言失败。修法：`supervisor wait` 无 `--timeout-s` 改为拒绝或有界缺省；
    用例改成 `["wait", "--timeout-s", "1"]` 并断言退出码。
    交付侧影响：给 worker 的沙箱必须有一个**可写的仓外临时目录**（仓内不行），否则 C-01 只能由宿主执行并落证据。

## E. 记账债

| 债 | 现状 | 下一步 |
|---|---|---|
| `DRW-0047/T05` 受理 | **已受理 seq 1286**（2026-11-29 操作员授权手工收尾：宿主取 C-01 + 独立评审 + `task.accepted`）；两次派工失败记录 seq 1273/1279，证据在 `dispatch/DRW-0047/T05/run/host-verify/` | 关闭；剩余的是通道缺口本身（D11）与沙箱临时目录（D12） |
| `DRW-0047/T01` 终态 | **不是遗留**：`task.skipped(kind=superseded, superseded_by=DRW-0047/T03)` **seq 1210**（操作员 `f01-spec-narrow` 授权）。此前只按 `DRW-0047/T01` 字面搜对象 id 漏掉了它，已更正 | 无需处理 |
| `DRW-0047` 关图 | **已关 seq 1287**（rev6，收口任务 T05 受理后由 validator 收口，capability_ref `operator@2026-11-29:full-m9-close#DRW-0047`） | 关闭 |
| `DRW-0044` 关不了图 | 图的收口任务＝`T01`，而 `T01` 是 `skipped(superseded → DRW-0046/T01)`；`drawing.close` 只认 `task.accepted`，这张图**永远关不了**（同型：M1–M4 有 18 张图收口任务仍是 pending，同样关不了） | M10 决策：允许「收口任务 skipped 且 superseded 目标已受理」作为关图条件（改 `close_drawing` 一处判定），或维持现状并记账 |
| `DRW-0044/T01 → DRW-0046/T01` 承接边 | **已入账**：`task.skipped(kind=superseded, superseded_by=DRW-0046/T01)` seq 1283 | A5 关闭 |
| `docs/closure/replay-basis/M9.json` | 过渡机制 | A6 |

## F. 建议的 M10 施工顺序

1. **A1 + A2**（受理版钉住 + 收口两栏）——一次把"历史证据按当时规则判"做进机制；
2. **A4**（负例编写期阻断）——防复发，成本最低；
3. **A3**（配对单元）——把红探针的语义说清楚；
4. **A5 / A6**（记账与删除过渡机制）；
5. **B**（带债授权）——前四项做完再上，且必须先有锁内复核与摘要绑定；
6. **C**（棘轮校准）与 **D**（运行期缺陷）穿插进行，D7 优先（它直接让 worker 证据失真）。


## G. 2026-11-29 晚复查新增（督导三路只读核查，均未改代码）

| # | 事实 | 证据 | 严重度 | 承接锚点 |
|---|---|---|---|---|
| G1 | **契约债时间炸弹**：4 条 manual_fields 债 due **2026-11-30**（REQ-29/30/33 的 AC-40/43/46/47）；`prd check --now 2026-12-01` 退出 2（`E_PRD_BASELINE_OVERDUE` ×4），`--now 2027-01-01` ×53 | `docs/prd-contract-baseline.json`；`--now` 模拟实跑 | P0 | m10-release#16 / Q5 |
| G2 | 12-30/31 集中到期：评审债 76 条记录（46 条 placeholder：drawing 27 / arch 17 / prd 2）、capability-baseline 22、RUN-DEBT 1、M1 manual 12（AC-02 仍 open） | 各 json 的 `due` 计数 | P1 | #16 |
| G3 | **文档类评审仍是占位**：不调模型、结论硬编码、`independent=false`，注册门认占位；`review-execution-bridge#03` 的「顺延 M10」被判 out_of_scope，**无 REQ 承接** | `dispatch/M9/M9-STOP-STATE.md:51-56`；`coverage.json` | P0（对发布） | #06 |
| G4 | **工作树 523 项未提交**：HEAD `59b73330`（PRD rev47 注册）；`ledger/current.jsonl` 148 条事件、M9 收口、src/tests 改动、本清单都不在 Git | `git status` | P0 | #18 / Q6 |
| G5 | 常驻督导**只自动派 code worker**：`supervisor_wake.py:142-145` 非 dispatch 阶段直接返回；账本 145 条 `dispatch.requested` 全是 `worker_type=code`；设计阶段只签已有草稿 | 子代理核查（REQ-140/141/160 已实现、REQ-173 部分） | P1 | #08 |
| G6 | 拒绝码的 fix 不进 finding 结构（`codes.py:106`、`drawing_codes.py:729`），`prd check` / `next --preflight` / supervisor 多数路径不输出 fix；`E_SUPERVISOR_WAKE_INVALID` 的 fix 指错方向 | 子代理核查 | P1 | #10 |
| G7 | 改稿后绑定连锁过期是第一大撞墙源（7 个码合计约 72 次） | `dispatch/**` 报告计数 | P1 | #12 |
| G8 | `doctor` 只判 Python ≥3.12，不查 tzdata / 仓外 TEMP / Git 工作树 / 模型名 / 遗留唤醒包 | `doctor.py:839-841` | P1 | #11 |
| G9 | `channel_startup_transient` 有界重试在代码里不存在（AGENTS.md 已定口径） | grep 0 命中 | P2 | #12 |
| G10 | 假 `stage=close`：督导不写 `drawing.closed`、不弹队列；`supervisor_queue.py:224-230` 硬编码 `missing_projection: REQ-169` | `docs/HANDOFF-M9-SUPERVISOR.md:59` | P1 | #15 |
| G11 | 软预算先发唤醒包再 `request_stop`，extend 可能够不着（**未核实** DRW-0042 是否已修） | 同上 :60 | P1（待核） | #15 |
| G12 | `review run` 缺 `--at` 落成 `unspecified`：`review check` 放行而 `check_release_basis` 拒 | `review.py:1033` | P2 | #15 |
| G13 | 已受理的图不能升版（`E_REVISION_DROPS_ACCEPTED` 与 `E_PRD_HASH_MISMATCH` 互斥），只能另开新图 | HANDOFF-M9-SUPERVISOR :65 | P2 | #15 |
| G14 | `docs/PROGRESS.md` 仍写「M1 当前实施」，生成器不认已收口里程碑 | `docs/PROGRESS.md:8` | P1 | #18 |
| G15 | `dispatch/M9/GATE-CONSISTENCY/README.md` 前半段乱码（GBK/UTF-8 错解码） | 文件 :1-27 | P3 | #18 |
| G16 | 无 LICENSE / CHANGELOG；仓根约 690 个 `.tmp-*`/`.log`；`run/t05-tmp-*` 拒绝访问 | 仓根 | P2 | #18 |
| G17 | `docs/TODO.md` 停在 M7B，约 30 条 `[ ]` 多数已过时；M2-* 三份缺口清单仅剩 `E_ENTRY_RELABELED` CLI 家族边界与引用链上限两项开放 | 子代理核查 | P3 | #18 |
| G18 | M9 冷启动 wall_hits=2，与 M8 持平：教学门只要求「有增量文档」，不要求撞墙下降 | `docs/teaching/M9.json:26-33` | P2 | #13 |

## H. 操作员 2026-11-29 的 M10 定义与对照表

M10 = **0.1.0 发布前最后一轮优化**。需求原文与设计见 `reqdiscuss/codist/2026-11-29-m10-release.md`（**v2，2026-11-29 22:00**：Q1–Q7 已由操作员拍板、六项追加决定、新增 §22；下一步写 `coverage.json` 判定，再拆 plan rev32 的 M10A/B/C）。

| 本清单条目 | M10 处置 | 锚点 |
|---|---|---|
| A1–A4、A6 | **覆盖** | #14 |
| A5 | 已完成（seq 1283） | — |
| B 带债授权 | **由 #04「证据性质评审与豁免」替代并扩展**（astra 的单项、绑定摘要、锁内复核、报告分栏约束全部保留） | #04 |
| C 棘轮摩擦 | **覆盖**（操作员定额：常设 50%、单次人工升至封顶 100%） | #03 |
| D1–D12 | **覆盖**；D7/D12 由预检与派工器自动设置仓外 TEMP 根治；D4 归 #12；D11 单列 | #09 #11 #12 #15 |
| E DRW-0044 / 21 张前账本图（全部任务 pending、账本零 task/dispatch 事件） | **覆盖**：§05 三种关图依据（`accepted_task` / `superseded_chain` / `historical_pre_ledger`），21 张走历史依据、0044 走替代链，**不补任何事件** | #05 |
| G1–G18 | 覆盖（见上表承接列） | — |
| 操作员第 1 项（简易修订通道） | 新增 | #02 |
| 第 2 项（棘轮授权） | 新增 | #03 |
| 第 3 项（证据缺失豁免） | 新增 | #04 #05 |
| 第 4 项（教学与提示词） | 新增 | #10–#13 |
| 第 5 项（文档评审桥 + 裁决） | 新增 | #06 #07 |
| 第 6 项（按阶段调不同 worker） | 核实为「一半已实现」，补自动派设计类 worker | #08 |
| 第 7 项（遗漏 PRD 与缺陷） | PRD 无孤儿 REQ（182 条全归属，coverage 412 锚全判定）；风险在到期债与未提交 | #16 #18 |
| 督导建议 | 人话决策收件箱、需求访谈引导**保留**；外部样例项目验收**移出 M10**（`out_of_scope`，0.1.0 发布后进 M11 首图，见文档 §17） | #17 #19 #20 |
| 统一授权命令 | 新增：§02/§03/§04/§05/§07/§19 六类授权的共同前件（现在 16 条 `grant.recorded` 都是一次性脚本写的） | #22 |
| **明确不做** | 通用 `--force`、全仓立即拆分、重收口 M1–M8、token 计费 / 持久 DB / 跨设备同步 | #01 |
| **顺延 0.1.1** | §17 外部样例项目全链无人值守（`out_of_scope`，0.1.0 发布后第一件事；同时是 §08 设计派工的真实 E2E） | #17 |
