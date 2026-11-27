# codist 项目规则

codist 是施工链工具（需求 → 图纸 → 账本 → 督导 → 派工 → 评审），**不是**主项目生产代码的仓库。

## 定位

- 本仓库只放工具与它的账本、图纸、评审记录，以及 agent 与用户的需求讨论记录（`reqdiscuss/`）。
- 需求讨论记录是 PRD 的**唯一输入源**；它记录"当初说了什么"，不承担权威 —— 权威是 `prd/` 与 `drawings/` 里已注册的机器块。
- 它服务任意主项目；主项目用自己的仓库与自己的 Git。
- 与旧项目（独立仓库 `dynamic_factor`）的 `construction-dispatch` **无代码继承关系**：只参考其校验断言与解析规则，不搬它的门禁与状态机。

## 需求讨论记录

- **所有需求讨论文档一律放 `reqdiscuss/<项目名>/`**；本项目是 `reqdiscuss/codist/`。不放 `docs/`、`dispatch/` 或仓库根，避免"当初说了什么"散落成两处真相。
- 文档里的每个 `##` 小节就是一个锚点（`<项目>/<文件名>#NN`），判定写在同一目录的 `coverage.json`；改小节标题等于换锚点，旧判定作废，所以标题一旦判定就别动。
- 只许追加新文档与小节，不许删锚点或把 `prd`/`to_prd` 降级为未决（REQ-60）。
- 讨论里的"不做/暂缓"也要落成 `out_of_scope` 锚点并写理由：没记录的取舍，下一轮会被当成漏掉。

## 阶段与设计

- **进入新阶段或开始一份新设计之前，先看一遍现有的 TODO 与缺口清单**，不许凭记忆开工：`docs/M2-INPUT-GAPS.md`（逐面缺口）、`docs/M2-EXECUTABILITY-DESIGN.md` §8（待办）、`docs/M2-DESIGN-REVIEW.md` §5（未完成项）、`docs/HANDOFF_TWO_MACHINES.md` 的状态段。
- 设计定稿前必须写一张对照表：待办里哪几条被这份设计覆盖、哪几条明确不做（及理由）、哪几条顺延到哪个里程碑。表没写清不算定稿。
- 本轮新产生的 TODO 也要落进上面几份文件，不许只活在对话里。

## 四条硬规矩

1. **一个事实一个权威**：`current_task` 只有 supervisor 能写；图纸 json 只有校验器能写；状态只从事件流水派生。
2. **worker 只申请，不自裁**：遇到缺口只 `propose(repair | fix-only | continue)` + 理由；不得改图纸、不得自行判断停不停。
3. **异步结果不进同步判据**：收口判据只能是轮内可确证的事实，评审结论归下一个 tick。
4. **需求不留白**：注册 PRD 前必须过需求覆盖门禁（`codist.sources`）。锚点没判定、`target` 指不到真实 REQ、或者某条需求没有 `source_refs` 回指，一律拒绝注册，不是警告。**沉默不等于同意**。

## 代码

- Python ≥ 3.12，单一解释器，入口用 `python -m codist.<模块>`；不假定裸 `python`。
- 小模块、显式边界、防御性校验；不为未来需求预造抽象。
- 每个模块必须有离线测试；必须有"假 worker / 假评审"夹具，**整轮可离线跑通**。
- 中文文档 UTF-8；机器字段与文件名用稳定 ASCII。

## 架构纪律（M1 + R1–R22）

> 来源：DF 仓库 `AGENTS.md` 同名章节，编号固定。**这是 codist 自带的一份推荐基线，不是普适标准**：被开发的其它项目由操作员按 `skills/` 的流程确认自己的清单，评审 pass 3 的 `rule` 字段只引用**被确认的那一份**。本仓自己沿用这份编号。
> 本仓只有 Python 与 JSONL：涉及 Rust/SQL/研究的条目按等价物执行（领域类型与枚举 → Python 类型与 JSON schema；研究时间 → 事件时间与可注入时钟）。
> 机器能判的由校验器与离线测试兜住，判不了的由评审 pass 3 兜住；"计划检查"不算检查。

- **M1 元规矩**：新增能力必须同时提交实现、检查和可复核收据；三者缺一不能关闭任务。
- **R1 规模**：冻结现状基线；新增或恶化阻断，存量按 ratchet 逐步减少；例外必须有 owner 和到期日。禁止把全仓立即拆分当作恢复前置条件。
- **R2 依赖方向**：生产依赖不得形成环；禁止依赖和层级白名单由 CI 检查，领域归属争议走评审。
- **R3 逻辑归属**：每条跨层业务规则只有一个权威归属；边界层仍保留格式、完整性和纵深防御校验。
- **R4 单一事实来源**：契约值使用常量、枚举或 schema；Rust、SQL、DTO 的语义必须有一致性测试，重复字面量只能作为定位信号。
- **R5 契约类型化**：标识符使用领域类型，状态使用枚举；对外 DTO 与数据库记录分离，并以消费者测试证明兼容。
- **R6 错误分类**：业务拒绝、输入错误、系统故障、冲突及 retryable/terminal 必须可区分；新 API 不得从错误文案猜状态。
- **R7 幂等与事务**：写操作声明幂等键和唯一约束；读改写使用版本/CAS；事务边界由应用层明确声明。
- **R8 可观测性**：后台组件必须有启动、心跳、关键路径、关联 ID、失败、metrics/tracing 和功能就绪状态；health 必须反映监督结果。
- **R9 回填与退役**：新约定登记回填策略；旧路径必须有退役日期或删除计划，禁止无期限双路径。
- **R10 决策记录**：不可逆架构决策使用不可变 ADR，并写明推翻条件；新 ADR 取代旧 ADR。
- **R11 状态机集中**：领域层定义状态转移；数据库负责闭集、完整性和并发复检；业务代码不得绕过状态服务直接改状态。
- **R12 契约版本化**：已发布 V1 schema/DTO 不原地改变语义；破坏性变化升 V2，并用 golden fixture 锁定。
- **R13 配置运行时化**：影响 worker 启停的编译期常量不得作为唯一运行合同；配置必须运行时加载、校验、输出生效摘要，降级必须进入 health。
- **R14 门禁基础设施**：CI、toolchain、lints、依赖准入和可执行测试必须持续运行；模板或"计划添加"不算完成。
- **R15 接缝覆盖**：先证明类型和契约一致，再做 E2E；关键 producer/consumer 必须有真实输出被消费者严格解析的证据。
- **R16 变更理由边界**：模块按共同变更理由切分；拆分必须证明减少跨目录修改和公共耦合。
- **R17 时间语义**：研究时间使用专用类型；正式历史研究显式绑定 T；检索、评测和回放使用同一时间解析并证明无未来数据。
- **R18 并发一致性**：按不变量选择锁、CAS、版本或隔离；锁不得跨网络 await；竞争测试必须覆盖关键路径。
- **R19 故障恢复**：实现优雅停机、停止领取、在途上限、租约处理、worker 监督、超时退避、卡住扫描和毒丸终态。
- **R20 安全边界**：每个 HTTP/后台入口登记认证、scope、输入校验、审计和密钥边界；非回环绑定必须认证；应用与 migrator 分权。
- **R21 资源上限**：每个入口登记 body、速率/并发、超时、队列/semaphore、连接池、分页上限、N+1 风险和溢出策略，并通过测试或审查证明。
- **R22 确定性**：影响输出的集合显式排序，时钟可注入；研究产物必须带输入快照、代码/配置版本和内容哈希。

## Git

- 验证后立即提交，小提交；只暂存本任务精确文件；不 reset/checkout/clean 覆盖他人改动。
- 功能性提交不混入纯格式化。
- 施工轮运行期间，督导不得在同一工作区写 Git。

## 运行

- **不许把回合挂在「等」上（2026-11-27 实测事故）**：报告与唤醒都是**外部投递**，agent 的回合不结束就收不到。所以 `scripts/supervisor_watch.py`、`scripts/dispatch_session.py wait`、任何轮询脚本都**只许用受管后台任务启动**（`run_in_background`），启动后**立刻结束本回合**；**禁止**在同一回合里用 `job_output(wait=true)`／`job_output(wait)`／`Start-Sleep` 循环去等结果。实测：08:20:18 的 repair 唤醒包已经发出并被操作员收到，agent 却卡在 `job_output(wait=true)` 上到 08:50 都没收到，白等半小时。判据：回合内出现任何「阻塞等某个文件或作业」的调用，就是违规——等待只能以「结束回合等通知」的形式存在。
- **启动常驻督导只用一条命令，且必须挂成受管后台任务**：`py -X utf8 scripts/supervisor_watch.py`。它**退出即代表收到唤醒**（退出码 0=有唤醒包并打印该包／1=等待超时／2=督导异常退出且无包）。**禁止**用独立进程起 `codist.supervisor run`（`Start-Process`、`.NET Process.Start`、`start /b`）——那样宿主不知道进程何时停，「后台任务已结束」这条唤醒通知永远不会到达 agent（2026-11-26 实测：49 分钟无人值守，worker 已 `propose_pending`，agent 收不到任何提示）。
- **图纸 amend 升版后，起督导前必须走完一张三步清单**（2026-11-27 实测，rev2→rev3 连踩两次）：
  1. **把候选稿搬进正本**：`drawing amend` 只注册，不搬文件；候选稿停在 `dispatch/M9/DRAW-*/`，`drawings/<DRW>.md` 还是旧版，`next` 会报「图纸正文 revision 与注册事件不一致」（`drawing_drift`），督导照样停。
  2. **补两条激活**（任务级 + 图级），`--at` 一律取**当前时刻**：`py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id <DRW> --task-id <T> --revision <新 rev> --capability-ref … --at <now> --write`，再 `--type drawing.activated --drawing-id <DRW> --revision <新 rev> --reason … --at <now> --write`。活动图引脚只认 `drawing.activated`，任务级事件不会刷新它；不补这一步，督导第一个 tick 就报 `E_SUPERVISOR_WAKE_INVALID: active drawing does not match the verified next route` 并停机（rev1→rev2 那次）。
  3. **别写未来时间**：账本读取按 `now` 过滤事件，写成「几分钟以后」的事件在到点前对督导**不可见**，表现是「账本里明明有 rev3 激活，督导仍按 rev2 停」（rev3 那次；`HEAD.json` 已经到 557，读出来只有 555 条）。
- **起督导前确认没有遗留唤醒包**：`run/supervisor/wake_packet.json` 留着上一轮的包时，新督导会把它当成「已唤醒」立刻停机，或让 watch 脚本误判（2026-11-27 实测：新督导 25 秒内被杀，R7 根本没派工）。`scripts/supervisor_watch.py` 现在会先记下遗留包、只有内容变化才认，并把子进程输出落到 `run/supervisor/last-run.{out,err}`；手工排查时先看这两份日志。
- 不重启、不停 DSH 服务；新建会话是纯 API 操作。配方见 `docs/DSH-BRIDGE.md`：用 `$DSH_HOME/.credentials.yaml` 里 `client-connection/browser-session` 的密钥本地签 `dsh-auth-<authority>` cookie，再 POST `/api/session/create`。**密钥只放内存**，不进文件、日志、prompt、账本；`?token=` 那条路 agent 用不了（token 只在进程内存里）。

### 长程编排权归属（宿主 Goal 与 codist 冲突）

- **`codist.supervisor` 是唯一的长程目标引擎**：队列、预算、熔断、唤醒都在常驻进程里；agent 督导只是「按需唤醒的中断处理器」。
- 本仓**严禁**启用宿主自带的长程机制（DSH Goal、Antigravity `/goal`、Codex/Claude 的 Stop-Hook 自循环）。宿主 Goal 会与 supervisor 抢方向盘，把「合法停机等人类」顶成无限唤醒，并诱发越权改文件。
- 收到「推进到某阶段 / 做到收口」这类长程指令时，正确动作是：`supervisor queue add`（或派工）→ 确认后台 `supervisor run` 在跑 → **立即结束当前 Turn 待命**。「没干完就停」不算违约，长程任务已由后台接管。
- worker 会话同样禁止开宿主 Goal：写完 `report.md` 必须回到 idle，否则收尾卡死。
- 交接书与派工书不写「你的目标：…」这种句式（会被宿主当成 goal 触发词），写「本班职责：…」。

### DSH 通道派工（施工 worker 一律走独立会话）

- **施工 worker 必须是新建的独立 DSH 会话，不用子代理**：子代理没有自己的派发能力，worker 会丧失再派工/再评审的手段。
- 派工命令（固定入口，不要每次手写一次性脚本）：

  ```
  py scripts/dispatch_session.py new --title "<任务名>" --prompt-file <prompt.md> --workspace-path .
  py scripts/dispatch_session.py wait --session-id <sid> --until-file <report.md>   # 后台任务等回执
  ```

- **模型与供应商（默认值，别选错）**：`provider = deepseek-account`、`model = deepseek-flash`、
  `reasoningEffort = high`，GUI 里显示为「DeepSeek 账号 / DeepSeek-V4.1-Flash」。
  - `deepseek-official` 是 V4 路由，不是 V4.1，**不要用**；`workbuddy-global`/`our-free-model` 只在评审通道用 codex。
  - 新建会话默认不吃 `agent-default-model`，**必须显式 `session/selectModel` 钉模型**，否则会落到 V4。
  - 不写 `max`/`xhigh`：本仓默认 `high`。
- worker 的合同写在 `dispatch/<图纸>/<任务>/prompt.md`：硬规矩、要读的文件、证据命令、自评审流程、收据与 `report.md` 格式。
- 评审由 **worker 自己发起**：`codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C <repo> -o <out.md> -`
  （或等价入口 `py -X utf8 scripts/review.py --prompt-file <f> --out <f> --model gpt-6.2-astra --effort high`），
  提示从 stdin 传入；评审者只读、不许跑测试套件（会挂死）。P0/P1/P2 修完再复审。**模型名必须写全 `gpt-6.2-astra`**：`gpt-6-astra` 是旧模板里的笔误（2026-11-27 实测，用它会静默落到旧模型）。
- 督导只做两件事：派工、按 `report.md` + 证据文件验收；不在施工轮里代改代码，也不替 worker 发起评审。
- 常驻进程必须有心跳、健康状态与优雅停机；轮询按 `mtime/size` 廉价判断，不整文件解析大 JSON。
- 越权动作一律拒绝并留痕；权限是一份能力清单，只在一处判定。
- 仓库内不写机器路径、主机名或凭据；环境是否达标只在 `codist.doctor` 一处判定；缓存缺失按冷启动处理，不算损坏。
- **agy 启动自检偶发 EOF 属通道瞬断，不判通道损坏、不按间隔退避**（2026-11-27 实测 + 前任督导复核）：`Eligibility check failed … EOF` 与 `backend returned an empty conversation id` 都是启动自检访问 Google 账号接口（`oauth2/v2/userinfo`、`v1internal:loadCodeAssist`）时的瞬时网络失败。**与「距上一轮结束的间隔」无因果关系**：314 秒后崩、310 秒后成功；间隔 <1 分钟的派工成功 8 次以上。所以处置是：不降级、不改通道、不按间隔退避；把这类崩溃当**可重试的通道启动失败**在督导内部吸收（有界重试 2–3 次、间隔 20–30 秒、独立错误类 `channel_startup_transient`），只有重试耗尽才唤醒 agent。真正的缺口是启动崩溃这条路既不重试也不冷却（冷却只挂在超时路径）。
- 派工模板（硬规矩、证据命令、自评审、回执格式，含「报告只能在评审落盘后写」「`gates.log` 只许工具追加」两条可执行判据）：模板见 `docs/DISPATCH-TEMPLATE.md`。

## 汇报

- 结论先行；表格不超过两屏；操作员通过手机阅读。
- 阻塞时说清"卡在哪个对象的哪条规则"，并给出可执行的下一步。
