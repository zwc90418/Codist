**1. 一句话结论**

常驻督导确实派出了 `DRW-0048/T01`：第一层是扫描误拒，第二层是自评审缺少制品生产者，第三层是**按设计暂停、但缺少裁决后的恢复链路**，第四层是**常驻督导没接上已有的定向重派入口**，不是没有入口或没有需求。直接证据：`ledger/current.jsonl:1325`、`ledger/current.jsonl:1326`、`ledger/current.jsonl:1327`、`dispatch/DRW-0048/T01/review-result-1.json:12`、`src/codist/supervisor_wake.py:173`、`src/codist/worker.py:438`。

**交付状态：正文在本回复，未写入文件。** 当前沙箱只读；实跑 `rg --stats '^' dispatch/M10/investigation-dispatch-r1.md` 返回 `1 files searched`、`0 bytes searched`，目标是空文件。实跑 `py -X utf8 -m codist.next` 和 `py -X utf8 -m codist.ledger verify --full` 均退出 1，原始输出均为 `No installed Python found!`。下文区分原始现场记录、当前工作树代码和拟议修法；**不声称全链校验或测试已通过**。未启动督导、派工、测试、宿主 Goal，也未修改仓库。

**2. 逐层调查**

**第一层｜派工扫描：仓内仍可能误拒；仓外 TEMP 已经接线。**

- **现场。** 当时的唤醒包列出了两处顶层 `run/` 下的 `WinError 5`，外层 `trigger` 实为 `E_SUPERVISOR_WAKE_INVALID`，不是包里直接写着 `BLOCK_WORKER_DENYLIST`。后者是 worker 的内部拒绝码。现场还记载：同一工作区，沙箱身份在 `dispatch/` 下遇到 6 个拒读，宿主身份为 0。证据：`run/supervisor/wake_packet.handled-20261130T013854.json:1`、`src/codist/worker.py:25`、`src/codist/worker.py:369`、`dispatch/M10/status.md:181`。
- **代码判定。** `_protected()` 从仓库根 `os.walk`，仅对顶层 `run` 及其后代的遍历、探测 `OSError` 不记错；因此仓内 `dispatch/**/channel-*` 不可读**仍会拒派**。真正位于仓外的 `%TEMP%\codex-*` 不在遍历树中，**不会因这个扫描器而拒派**。通道另外把 `channel-*` 放在 `request.log_dir` 下，并不由 `TEMP` 决定。这里是可重复的确定性拒绝，不是锁互等。证据：`src/codist/worker.py:35`、`src/codist/worker.py:50`、`src/codist/channel_adapter.py:286`、`tests/test_m10_preflight.py:55`。
- **权限边界。** 这次修改不授予任何读权限，已枚举的受保护文件若指纹读取遇到 `PermissionError`，仍记错；可确认的越界链接仍拒绝。但它确有**审计漏检**风险：保护规则按任意层级的 `registry.json` 匹配，如果 `run/` 下整个父目录不可枚举，子文件根本进不了指纹集。现有测试验证的是可见的 `run/registry.json` 仍入集，没有证明不可见子树里不存在保护对象。证据：`src/codist/worker.py:38`、`src/codist/worker.py:52`、`src/codist/worker.py:102`、`tests/test_m10_preflight.py:40`。
- **最小修法。** 不再造 TEMP 启动器。`doctor._temp_check` 实测候选目录可写；`worker._prepare` 在选组前调用预检；探针和真实 worker 分别建立仓外子目录，把 `TEMP/TMP/TMPDIR` 传给子进程，不改父进程。父环境指向仓内时，预检明确拒绝，不是静默兜底。证据：`src/codist/doctor.py:85`、`src/codist/doctor.py:345`、`src/codist/worker.py:258`、`src/codist/worker.py:381`、`src/codist/channel_adapter.py:29`、`src/codist/channel_adapter.py:243`、`src/codist/channel_adapter.py:296`。施工只需把残余临时目录的**创建侧**迁出仓库，区分临时 spool 与要保留的日志；在 `worker._protected` 收紧宽泛忽略，无法证明是纯临时目录就拒绝并报告路径。不要用“每次运行都遗留 ACL 残骸”作前提，现有证据只证明特定路径、特定身份发生过。

**第二层｜代码自评审：缺的是宿主本地预筛的生产步骤，不是评审核验太严。**

- **现场。** 该轮从北京时间 **2026-11-30 01:39:02** 请求并启动，到 **01:43:07** 已记 `dispatch.ended`；01:44 是重复唤醒时段，不是第一次派工时刻。实跑 `rg -c 'exit_code.*: 0' run/workers/71b002b6a6f544abad867b6bc28f3a4f/gate-results.json` 输出 `8`。同一 `run_id` 的宿主回执明确为 `E_FIELD_MISSING`、缺 `dispatch/DRW-0048/T01/code-bundle.json`、`input_incomplete`。**顺序是先拒评、再 `propose_pending`**，不是 pending 导致拒评。证据：`ledger/current.jsonl:1325`、`ledger/current.jsonl:1327`、`dispatch/DRW-0048/T01/review-result-1.json:4`、`dispatch/DRW-0048/T01/review-result-1.json:12`、`src/codist/worker_prompt.py:389`。
- **根因。** 实跑 `rg -n build_bundle src scripts dispatch/M10/make-bundle.py`：生产目录只有 `src/codist/code_bundle.py:118` 的定义，现场补救脚本在 `dispatch/M10/make-bundle.py:118` 有真实调用。`start_dispatch` 派工前检查派工轴、评审门、影响门和账本头，不检查尚未产出的本轮代码；worker 启动 `HostReview`，收到请求后 `review --task` 定位清单并调用 `verify_bundle`。`review_channel.py:970` 是**已有报告绑定的复核**，不是缺文件的首个读点。证据：`src/codist/supervisor_wake.py:383`、`src/codist/worker.py:382`、`src/codist/review.py:790`、`src/codist/review.py:810`、`src/codist/code_bundle.py:133`、`src/codist/review_channel.py:970`。所以准确说法是“**干净任务没有生产者就失败**”，不是“每次调用必败”。
- **最小修法。** 派工时固定任务、注册图纸、写集和工作区基线；**每轮评审请求通过身份、轮次和重放检查后，调用评审前**，由宿主本地预筛生成清单。建议在 `HostReview._process_request` 到 `_run_review` 的接缝注入 `prepare_review_bundle`，只保留一个生产者：由本轮基线提取实际变更和 `code.diff`，调用现有 `build_bundle`，原子发布清单并用 `verify_bundle` 回读，再调用原评审。已处理的同一请求不重建；新 delta 轮按新字节建包，使用持久绑定的输入时间，不临时取墙钟。证据与落点：`src/codist/review_channel.py:1332`、`src/codist/review_channel.py:1385`、`src/codist/code_bundle.py:90`、`src/codist/code_bundle.py:127`、`prd/PRD-0001.md:1993`。可复用 `src/codist/supervisor_loop.py:299` 的 Git 差异采集逻辑，但不能直接把全仓脏差异算给本轮。现场脚本的 `changed=present` 来自声明文件，不是实际变更，直接搬入生产会漏报未声明改动：`dispatch/M10/make-bundle.py:101`、`dispatch/M10/make-bundle.py:119`。

**第三层｜`propose_pending`：第一次停是正确的；删除文件不能确认一次裁决。**

- **生产与消费。** worker 收到非成功评审回执后按协议写终态；本轮 `terminal.json` 只有派工 ID、运行 ID 和 `terminal_state`，**不是一条带理由和 ID 的 `proposal.raised`**。worker 通知器投递信封，督导 reconcile 将该终态映射为 `returned` 并记 `dispatch.ended`。这里 `exit_code=0` 表示交还控制权，不表示任务成功。证据：`src/codist/worker_prompt.py:389`、`run/workers/71b002b6a6f544abad867b6bc28f3a4f/terminal.json:1`、`src/codist/worker_notifier.py:101`、`src/codist/supervisor_reconcile.py:30`、`src/codist/supervisor_wake.py:261`、`ledger/current.jsonl:1327`。
- **停在哪一步。** 有旧 wake 文件时，`tick` 直接请求停机；移走文件后，`_tick` 选择**最近一次该任务激活之后**的最后一个 `dispatch.requested`，按同一 `dispatch_id` 找到已结束事件，再把它交给 `_terminal`。`propose_pending` 不是 `ready_to_accept`，于是再次 `pause → publish → request_stop`，到不了 `_launch`。这不是 gate 空转，也不是把 `budget.active.status=completed` 当成在飞。两份 wake 指向同一信封，现场清预算后仍重现。证据：`src/codist/supervisor_wake.py:126`、`src/codist/supervisor_wake.py:157`、`src/codist/supervisor_wake.py:173`、`src/codist/supervisor_wake.py:270`、`src/codist/supervisor_wake.py:111`、`run/supervisor/wake_packet.handled-20261130T014444.json:1`、`run/supervisor/wake_packet.handled-20261130T014516.json:1`、`dispatch/M10/status.md:219`。
- **设计与缺陷的分界。** `REQ-174/AC-200` 明定 propose 必须唤醒并暂停。系统已有 `supervisor adjudicate --request-file`、lease 校验、幂等收据和 `proposal.decided`，并非没有裁决基础设施。缺的是把**这一次终态、这一次合法裁决、下一次允许的动作**接起来。即便普通 `proposal.decided` 消掉了 `_open_signal`，旧 `ended` 仍可命中 `_terminal`；本例甚至不能从终态文件拿到 proposal ID。无 lease 的 `intervene` 被拒是正确行为，有原始 `capability.denied`。证据：`prd/PRD-0001.md:2166`、`prd/PRD-0001.md:5965`、`src/codist/supervisor.py:201`、`src/codist/supervisor.py:233`、`src/codist/supervisor_authority.py:386`、`src/codist/supervisor_wake.py:44`、`ledger/current.jsonl:1328`。
- **最小修法。** 扩展既有 `adjudicate`，而非赋予 worker 或无凭证 agent 写权。终态缺正式提案时，由持 lease 的督导据原始拒评证据建立绑定该 `dispatch_id/run_id/ended.seq/图版/任务` 的稳定提案标识；裁决保留理由、证据、授权与幂等键。新增只读折叠 `terminal_disposition`，在 `_tick` 重放旧终态前核对：**没有匹配裁决继续停；拒绝不派；获准修复或继续才走相应的下一合法动作**。重复请求、冷启动、其他任务裁决都不能多派一轮；新一轮使用新派工 ID，绝不改写旧 `ended`。复用既有提案事件与 CAS，不新增 `resumed=true` 状态文件。落点：`src/codist/ledger_shapes.py:256`、`src/codist/supervisor_authority.py:386`、`src/codist/supervisor.py:237`、`src/codist/supervisor_wake.py:173`、`src/codist/supervisor_wake.py:329`。无人值守可以消费**已有明确授权**；不能把无人值守解释成默认同意。代决禁区仍按 `prd/PRD-0001.md:2210` 执行。

**第四层｜D11：`worker run --dispatch-target` 已存在，常驻路径没有使用。**

- **当前实现。** `queue add` 管的是图，不是任务；`next_model.select_stage` 在里程碑已关闭时可返回 `done`，`_ready_task` 按真正已受理的依赖筛选，而可执行 `route_fields` 的任务来自账本派生的 `current_task`。因此“尚未受理”的文字不是一个可以删掉就恢复派工的开关。常驻 `_tick` 在非 `dispatch` 时提前返回；`_launch` 调 `worker.prepare`，未传定向目标。证据：`src/codist/supervisor.py:352`、`src/codist/next_model.py:79`、`src/codist/next_model.py:100`、`src/codist/next_model.py:309`、`src/codist/next_model.py:346`、`src/codist/next.py:316`、`src/codist/supervisor_wake.py:140`、`src/codist/supervisor_wake.py:185`、`src/codist/worker.py:199`。
- **不要重写已有入口。** `worker run --dispatch-target` 会读取重派清单、检查目标唯一、调用 `judge_redispatch` 和收敛守卫；最终返回的是经核实的 current 路由，并非把用户字符串硬塞进路由。judge 检查关图、版号、现行激活、任务身份及写集漂移。一个值得补的负例：当前写集摘要只在候选存在 `write_set` 字段时比较，不能让新入口用删字段来代表“无漂移”。证据：`src/codist/worker.py:211`、`src/codist/worker.py:234`、`src/codist/worker.py:244`、`src/codist/worker.py:438`、`src/codist/supervisor_judge.py:295`、`src/codist/supervisor_judge.py:308`。
- **最小修法。** 给 `worker.prepare` 加可选 `dispatch_target`，给持 lease 的督导加一个窄命令 `redispatch --dispatch-target <DRW>/<T>`，只提交一次**有前置条件的重派请求**。督导在普通阶段路由提前返回前消费该请求，复用 `_dispatch_route → judge_redispatch → guard_dispatch`，通过后才走原 `_launch/start_dispatch`。不改图队列 schema，不另建任务优先队列，不新增任务状态或事件类型；以裁决/请求幂等键关联既有 `dispatch.requested`，锁内重验 head、活动图版、current、写集、在飞、冻结、预算及档四阻塞。普通 pending 恢复走第三层；**不要把仅限已收口里程碑的 D11 特例泛化成任意点名派工**。依据：`prd/PRD-0001.md:2155`、`prd/PRD-0001.md:2343`、`src/codist/worker.py:238`、`src/codist/supervisor_wake.py:383`、`tests/test_m10_redispatch.py:208`。

**附查 A｜amend 后 active pin 不匹配：是设计，不是应放宽的门。** 在有活动图且进入 dispatch 分支后，`drawing_drift`、缺路由图、或路由图的 `(id, revision)` 与活动 pin 不同，都走这条 `WAKE_INVALID`。**该行不是直接比较两个 hash**：正文机器块与注册 hash 先由 `next._read_drawing` 核验；图级激活按事件顺序只选择此前已注册的 `(id, rev)`，pin 的 hash 取自注册事件。`task.activated` 只选任务，不刷新图级 pin。显式带新版 `rev` 的任务事件和依赖当时上下文推版的旧式事件也不能混同。现场清单“正本就位 → 显式新版任务激活 → 新版图激活”可用；不能推出所有事件格式都必须任务先于图。两者都必须在 tick 的可见时间内。依据：`src/codist/supervisor_wake.py:140`、`src/codist/next.py:97`、`src/codist/deferred_resume.py:85`、`src/codist/supervisor_queue.py:123`、`src/codist/ledger_view.py:91`、`src/codist/ledger_view.py:99`、`src/codist/supervisor_adhoc.py:26`、`AGENTS.md:79`。修诊断即可：分别报正文漂移、注册版和活动版，保留现有拒绝。

**附查 B｜预算 BOM：人工重写，不是写到一半。** `last-run.err` 明确在启动读预算时报首字符 BOM；现场记录具名说明使用了 PowerShell 5.1 的 `Set-Content -Encoding UTF8`。备份显示旧派工 `status=completed`，不能由此推断是预算组件生成了 BOM。正式写者是 `SupervisorBudget._save → _write_pinned`：无 BOM UTF‑8、临时文件、flush/fsync、原子替换；`_load` 严格解码，再检查重复键与 schema。**取舍：保留严格读取，不静默改成 `utf-8-sig`，也不因损坏而重建默认预算。** 改善处是启动时把这类 `BudgetError` 输出为可执行诊断；若提供恢复，由持权限工具先备份、只去单个前缀、完整校验、原子替换，并保持 epoch、预算及熔断计数。依据：`run/supervisor/last-run.err:43`、`run/supervisor/last-run.err:75`、`dispatch/M10/status.md:214`、`run/supervisor/budget.backup-20261130T014516.json:1`、`src/codist/supervisor_budget.py:213`、`src/codist/supervisor_budget.py:279`、`src/codist/supervisor_budget.py:294`、`src/codist/canonical.py:33`。

**3. 是否要升 PRD**

**No。按本报告的最小范围，不新增 REQ，也不需要先升 PRD 才能派工。** `PRD-0001` rev51 已注册，直接凭据是 `ledger/current.jsonl:1304`。D11 已有精确到命令、权限、失败条件的 **REQ-190 / AC-216**，不是相似需求：`prd/PRD-0001.md:2343`、`prd/PRD-0001.md:6509`。`DRW-0048` 也已明确承接 D11 和 TEMP 预检：`drawings/DRW-0048.md:4`。

| 本轮范围 | 既有合同与处理 |
|---|---|
| 接通清单生产者、验证实际子进程 TEMP | `REQ-159`、`REQ-192/AC-218`；补实现及生产者—消费者测试，不重复立项。`prd/PRD-0001.md:1993`、`prd/PRD-0001.md:6567` |
| 暂停后消费**明确、合法**的督导裁决 | `REQ-149/174/178` 已划分申请、暂停、代决权限；补冷启动、错配和幂等回归，不赋新权。`prd/PRD-0001.md:1881`、`prd/PRD-0001.md:2166`、`prd/PRD-0001.md:2210` |
| D11 接通常驻督导 | `REQ-190/AC-216` 已覆盖；不改 `REQ-173` 的图队列语义。`prd/PRD-0001.md:2155`、`prd/PRD-0001.md:6509` |
| 明确不做 | 无授权自动批准、重开已关图、任选非 current 任务属于**改权限或产品行为**，不能借本次实现修复引入。`prd/PRD-0001.md:1039`、`prd/PRD-0001.md:1881`、`prd/PRD-0001.md:2343` |

**4. 施工顺序与验收**

以下是**给施工 worker 的验收命令，本调查没有执行**。在可用的 Python ≥3.12、仓外可写 TEMP、离线假 worker/假评审环境运行；标“新增”的测试须随实现提交，不能把下表当绿灯。

| 顺序 | 工作与验收命令 | 放行判据 |
|---|---|---|
| A1，可与 A2/A3 并行 | 扫描与 TEMP：`py -X utf8 -m unittest tests.test_m10_preflight.ProtectedScan tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit` | 增加真实不可枚举子树负例；仓内 `dispatch` 拒读不得放行；父环境不变，实际子进程 TEMP 在仓外。既有基线：`tests/test_m10_preflight.py:40`、`tests/test_m10_preflight.py:247`。 |
| A2，正常派工的首要修复 | Bundle：`py -X utf8 -m unittest tests.test_code_bundle tests.test_review_bridge.HostReview.test_fresh_dispatch_builds_bundle_before_review`（后者新增） | 空任务目录起步，无手工脚本；基线和 delta 均能消费真实清单；同请求重放字节一致，材料变更拒用旧报告，未声明改动不消失。已有 stale 基线：`tests/test_code_bundle.py:79`。 |
| A3，可并行 | 恢复：`py -X utf8 -m unittest tests.test_supervisor_wake.WakePacket.test_three_triggers_and_risk_note_with_unrelated_control tests.test_supervisor_wake.WakePacket.test_decided_terminal_resumes_once`（后者新增） | 同一 `ended` 冷启仍停；无 lease、错任务、旧版或仅收到 wake 均不恢复；合法裁决后重启两次只产生一个新派工，旧轮不被受理。既有暂停基线：`tests/test_supervisor_wake.py:568`。 |
| B，复用 A3 的裁决与幂等 | 定向重派：`py -X utf8 -m unittest tests.test_m10_redispatch tests.test_supervisor_wake.DirectDispatch.test_explicit_redispatch_from_closed_milestone`（后者新增） | 普通 `next` 不指向目标时，合格目标仍精确派一次；已关图、已受理、无活授权、写集缺失/漂移、冻结或档四未解除均零启动。既有负例：`tests/test_m10_redispatch.py:107`、`tests/test_m10_redispatch.py:208`。 |
| 独立低风险项 | Pin：`py -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_newest_registration_requires_body_and_pin_to_match`；BOM：`py -X utf8 -m unittest tests.test_supervisor_budget.SoftBudget.test_bom_is_diagnosed_without_reset`（后者新增） | 单补任务激活不刷新图 pin，正文/hash 错误继续拒绝；BOM 有明确诊断，原预算字节和计数不被覆盖。依据：`tests/test_m10_preflight.py:421`、`src/codist/supervisor_budget.py:279`。 |

最后在有解释器的宿主复核 `py -X utf8 -m codist.ledger verify --full` 和 `py -X utf8 -m codist.next`。两项分别验证账本完整性和当前普通路由，**不能替代**上表对假通道启动次数、重放和实际受审字节的断言。

**5. 不要做的**

- 不扩大 `dispatch/**`、整个 `run/**` 的错误白名单，不关 TLS 校验，不改沙箱权限来让测试变绿。TEMP 和权限审计是两条不同的边界。`src/codist/worker.py:38`、`src/codist/doctor.py:345`。
- 不在派工前预制“最终清单”，不令 `changed=declared`，不让缺清单时退回评裸文件，也不重签旧报告。`src/codist/code_bundle.py:100`、`src/codist/review.py:810`、`dispatch/M10/make-bundle.py:119`。
- 不把 `returned`、退出码 0、八项 gate 绿或 `propose_pending` 当验收成功。也不把现场手补 `task.accepted` 的处置固化为自动路径。`ledger/current.jsonl:1327`、`ledger/current.jsonl:1330`、`prd/PRD-0001.md:2166`。
- 不靠删 inbox、移 wake、清 `budget.active` 或无条件再写 `task.activated` 解锁；这些动作不能代替裁决，最后一种还会改变 `_tick` 查找旧派工的起点。`src/codist/supervisor_wake.py:157`、`dispatch/M10/status.md:219`。
- 不令任务队列、重派清单、历史激活成为第二份 current；不为定向重派跳过 lease、关图、冻结或收敛守卫。`src/codist/supervisor_judge.py:295`、`src/codist/worker.py:241`、`prd/PRD-0001.md:2343`。