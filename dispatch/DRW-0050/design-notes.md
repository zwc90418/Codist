# DRW-0050：M10A 第三张图——仪式命令化

> 候选正本，未签署、未登记。只认领 REQ-193 / AC-219，钉 PRD rev51 与 ARCH rev56。下文写集、运行时写入与验收是未来施工合同，不是本次出图动作。

## 施工顺序与资源边界

T01 是唯一入点；T02、T03 消费它作为共同基线，T04 接 T02（同改 drawing），T05 接 T04（同改 supervisor_wake），T06 依赖 T01–T05。中间任务跑既有离线回归或用法烟测，T06 认领五条完整 case，不拿烟测冒充 AC。机器块声明源码、提示与唯一新测试的写集；运行时动态写入逐项在下文限定。

ledger_core 1070、ledger_shapes 580、supervisor 400 原地冻结。next_model 和 supervisor_loop 原位替换不增长，supervisor_wake 共只长 2 行。其余逐文件写预计施工后行数；新模块均不超过 400 行，只在 ARCH rev56 的既有层与 component 内落位，先由督导办 planned/临时映射，代码验收转 existing。按 splitlines() 复核增量，额度由督导另判；本图不授权，不动层白名单或 ADR。接线保持 io → domain、service → io/domain、cli → service/io/domain；同层按下述生产者到消费者单向接，不引入回调反向导入。

## T01：仅写入时拒未来时间

ledger_at 定义唯一 MAX_FUTURE_AT_S = 5；可信时钟是带时区 UTC 的 clock.utc_now，测试可注入 now_fn，--at/--now 不能替代可信时钟。Ledger.append（含 locked=True）在锁获取、拒绝留痕或持久写入前采钟并校验；显式值按带时区 ISO-8601 比较瞬时，at ≤ now + 5 s 保留原值，超出返回 E_LEDGER_FUTURE_AT 和校正时间的 fix，缺省用同次采钟格式化。无时区或格式非法仍是输入错误。只在写时执行，不读墙钟重判回放，不改写或钳制时间。c2 验证阈值、两侧各 1 ms、偏移等价、无时区拒绝及写入前后快照；收据列出常数与时钟。

## T02：督导自证、注册、原子搬正本、双激活

- 显式 drawing amend ... --apply --as supervisor --capability-ref <ref> --task-id <T>；无 --apply 保留现有行为。角色参数不是认证：用 supervisor_lease.caller_from_env 和 LeaseStore.verify 验证当前项目、session、epoch 与不透明 key；capability-ref 必须与已验证的操作员授权及候选确认记录匹配、覆盖该图和任务，缺证据就拒。锁内重查 HEAD 与授权事实；要求任务为此前活动目标并在候选中保留、未关闭。拒绝时只用既有 capability.denied 留痕，不产生注册、正本或激活写入；不得打印或记账 lease key。
- 通过既有差集、确认和登记门后写 drawing.validated；接续用同一份已验证字节原子写 drawings/<ID>.md，临时件在同目录，拒链接、目录穿越或替换不一致的目标，保留候选供重跑。复读正本比对后依次通过 Ledger 能力表写 task.activated（object.rev 为新版，沿用 task payload 中既有的 capability_ref 与 reason）及 drawing.activated（既有 {drawing:{id,rev}} payload）。显式 supervisor 角色发送两条激活，事件类型、能力表均不变；每次需要发事件时取 clock.utc_now，同次双追加共享这个当前时间，禁止用 --now、候选签署时刻或未来时刻替代。
- 以图 id/rev/hash、任务 id、注册 seq 识别已执行的前缀。写锁内注册→安装→任务级→图级逐步推进；故障不冒充成功，可重跑同候选补缺步而不重复事件；第二条失败后从第一条的有效前缀续做，采新的当前时间而不回填旧时间。若出现更高有效版或任务目标已前进，拒绝回拨；成功以 next 读取新活动图和任务引脚为证据。不直接改 current_task。

## T03：重算的三类和写集合

codist rebind（以及模块入口）要求 --dry-run 或 --apply 恰一个；只消费现有校验器、已验证注册输入及派生器，不接受人为提供的错误码当写入依据。输出 mechanical、rerun、operator 三个稳定排序数组，条目含对象、原码、证明或拒因与待执行动作。dry-run 不落盘；同对象存在 rerun 或无法证明的 finding 时不适用机械动作。

| 类别 | 判据来源与处置 |
| --- | --- |
| 机械重算 | ① E_PRD_HASH_MISMATCH：未签署未登记的 dispatch 候选，PRD id/rev 不变，核验事件、registry、已登记 JSON 的 hash 相同，仅重算候选的 /prd 与匹配 traces.prd 的 hash。② docs/PROGRESS.md：由 plan_inputs 与 plan_render 对可验证输入确定性重生成字节；不改输入账本或制品。③ E_DRY_RUN_OPEN：只允许未签署稿的本轮 dry-run 记录；候选 hash 和时序可验证，已有逐缺口有效终态的唯一对照、没有真实缺口，只有可机械重算的开关标记。候选修改仅改派生字段，且必须使旧 finding 消失、没有新 finding，否则交操作员。 |
| 需重跑 | E_REVIEW_RECORD_STALE、E_PLACEHOLDER_MISSING、E_CONFIRMATION_STALE、E_ARCH_STALE：分别需要评审、新记录、确认、重新注册时只输出豁免待办；禁止执行、不新增事件、不改历史、签名或存量制品。 |
| 判不了 | 其余码、机械类证据缺失/矛盾、未知来源或并发漂移：输出对象与原因交操作员；重复缺口、无效处置、错误 hash/时序一律不能关开关。 |

--apply 只对已证明机械的对象写入，限本轮 dispatch 候选/干跑派生状态及 docs/PROGRESS.md，重新核对输入和待替换字节指纹，拒链接和路径越界，同目录原子替换，字节相同则不写；不得变动正本、注册快照、registry 或账本。c3 混合输入三类与机械负例，用真实分类/应用入口验证实际磁盘变化和未改字节。

## T04：只读 check、显式登记、有界等待和独立锁重试

- 公开 drawing check 的缺省、--stage list 和 --stage full，成败都不进入写锁或修复分支，不写事件、registry、正本、JSON 或登记快照；full 仍执行原有验证门。显式 drawing register 才进入登记写路径，amend 保留受门禁的升版写路径。保留仅供现有督导显式登记代码调用的内部 check_file 兼容接缝，委派同一登记函数，不改 supervisor.py。同步 CLI help、next_model 及 AGENTS.md 的 fix 为先 check 再显式 register，升版走 amend。c4 比对成功和拒绝前后的事件段、HEAD、registry、正本、JSON 与文件清单，并检查提示。
- supervisor wait --timeout-s 缺省 7200 秒；dispatch_session.py 的 --timeout 7200 算有界默认，保留且用 monotonic 剩余时间限制各次查询/睡眠。非正或非法值明拒；注入时钟验证省略、显式、耗尽，不实等，不改变后台运行约定。
- ledger_cli_retry 只包 register 和 amend（含 apply）的最外层写锁获取，锁内执行体与提交绝不重放；LedgerBusy 首次后最多再试 2 次，每次固定 100 ms，原锁各次获取受已有时限约束；锁外睡，注入时钟和 sleep，读路径和非忙异常不重试。耗尽保留 E_LEDGER_BUSY 和可重试退出码 4，不共享通道重试预算。c5 验证恢复、耗尽、非忙和锁后失败不重放。

## T05：启动瞬断与唤醒清理

- channel_adapter 仅对原生 agy 的可信启动终态分类：非零、无有效会话 id、尚未启动任务，且启动自检同段出现 Eligibility check failed 和 EOF，或适配器明确得到 backend returned an empty conversation id。输出 channel_startup_transient 与受限诊断；已有会话、任务正文提及 EOF、其他通道或普通非零不归入，不新增事件类型。
- supervisor_wake.start_dispatch 为一个 ActiveRun 注入 channel_retry 控制；worker 只消费回调，不决定重试。只有上述分类，且确认未起任务/会话，才在同一 Runner 和派工 id 上最多重试 2 次，每次固定 25 秒。一个 wall budget 涵盖三次启动和间隔；预算不足或取消立即退出，等待不持账本锁、不阻塞 tick，不按派工间隔退避、不降级，保留独立尝试日志而不追加重复 STARTED。耗尽再交既有失败/唤醒路径。c5 注入钟、假通道进程与可取消间隔，验证恢复、耗尽、普通失败、取消和不同派工间隔同判。
- SupervisorLoop.run 在已验证的项目运行锁内、重整和首 tick 前调用 supervisor_startup，将 run/supervisor/wake_packet.json 的旧普通文件原样搬为 run/supervisor/wake_packet.handled-<UTC 时间戳>.json；无旧包则无操作。用不含冒号的可排序时戳且碰撞不覆盖旧档；拒链接和越界，归档失败走既有诊断并停机，不能把遗留包认作新唤醒。c5 验证前后字节、重复启动、归档故障与新包可见。

## 待办对照

| 现有待办 | 本图处置 |
| --- | --- |
| M10 仪式 §12（D4/D12、G9） | T01–T05 命令化，T06 执行五条 AC-219；本次不实现。 |
| M2 缺口清单、设计 §8、评审 §5 的图纸可执行性 | 逐边证据、逐 case 追溯；不重开已收口的 M2。 |
| 双机交接 M9 余债及其它 M10 需求 | 非 REQ-193，保持原里程碑归属，不重跑、不授权。 |
| 本图新增后续动作 | M10A 督导处理预映射、实测额度及 pin；内部旧 check_file 登记兼容名的退役由 M10A 收口时确认，不授本图 supervisor.py 写权。 |
