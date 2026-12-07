# codist 项目规则 · 总纲

> 本文件是所有 agent 的总纲：定位、流程、硬规矩、架构纪律、通用纪律。角色细则拆在 `docs/roles/`，**先按 §0 判定自己的角色，再必读对应一篇**。
> 优先级：PRD 与本总纲 > 角色篇 > 派工书 > `worker/<type>.md` 类型卡 > skill 教学。上下冲突按高者执行，并把冲突记进 `docs/TODO.md`。

## 0. 先判角色

| 角色 | 判据 | 必读 |
|---|---|---|
| 督导 | 与操作员直接对话，持有施工链推进权：起督导进程、派工、验收、裁决、代签、收口、交接 | [`docs/roles/SUPERVISOR.md`](docs/roles/SUPERVISOR.md) |
| worker | 提示词来自派工书 `dispatch/**/prompt.md` 或 `codist.worker` 派发：施工、制品草稿、干跑、独立调查 | [`docs/roles/WORKER.md`](docs/roles/WORKER.md) |
| reviewer | 被要求只读评审，产出 `codist/review@2` 报告或 `codex-r*.md` | [`docs/roles/REVIEWER.md`](docs/roles/REVIEWER.md) |

- 一次只担一个角色。判断不了就按最窄权限（reviewer 的只读口径）行事，并问发起者。
- 操作员直接指派的一次性改仓任务（工具维护、文档整理）按本总纲执行；一旦涉及派工、验收或签字，即为督导，读督导篇。
- 开工第一步先做本角色的前置检查：**督导**跑 `{python} -m codist.doctor --preflight supervisor`（起督导前的完整清单见 `docs/roles/SUPERVISOR.md` §4.1），**worker / reviewer** 跑 `{python} -m codist.next`（只读判阶段、唯一建议动作、该加载的 skill、被什么挡住；REQ-32）。两者都不写账本；判不了就按最窄权限行事并问发起者。

## 1. 定位

- codist 是施工链工具（需求 → PRD → 架构 → 里程碑 → 图纸 → 派工 → 评审 → 收口），**不是**主项目生产代码的仓库。
- 本仓只放工具与它的账本、图纸、评审记录，以及需求讨论记录（`reqdiscuss/`）。它服务任意主项目，主项目用自己的仓库与 Git。
- 需求讨论记录是 PRD 的**唯一输入源**，只记「当初说了什么」，不承担权威；权威是 `prd/` 与 `drawings/` 里已注册的机器块。
- 与旧项目 `dynamic_factor` 的 `construction-dispatch` **无代码继承关系**：只参考其校验断言与解析规则，不搬门禁与状态机。

## 2. 施工链流程

| 阶段 | 产物 | 执笔 | 过门 |
|---|---|---|---|
| 需求讨论 | `reqdiscuss/<项目>/*.md` + `coverage.json` | 督导与操作员对话 / 需求 worker | `sources check`、`claims check` |
| PRD | `prd/PRD-*.md` | 需求 worker 起草 | `prd check`、独立抽取复核、`review@2`、**操作员确认** |
| 架构 | `arch/ARCH-*.md` | 架构 worker | `arch check`、评审、签字 |
| 里程碑 | `docs/plan.milestones.json`（生成物） | 工程管理 worker | ARCH 门、`milestones check`、确认事件 |
| 图纸 | `drawings/DRW-*.md` | 工程管理 worker | `drawing check`、干跑、评审、注册、`drawing.activated` |
| 施工 | 代码 + 证据 + 收据 | 代码 worker | 轮内自审 P0/P1 清零、提交门 |
| 验收 | `accepted` | 督导 | `completed → reviewing → accepted` |
| 收口 | `milestone.closed` | 督导 | `closure check`、教学门、L4 清债 |

- 串行不并行；依赖门槛是 `accepted`；有 P0/P1 走 `repairing → completed → 再评审`（REQ-06）。
- PRD 每版由操作员确认；ARCH、里程碑、图纸可委派督导代签。代签只代表一致与完整，不授权改需求（REQ-27/72）。
- 下一步由工具判，不由 agent 猜；`docs/PROGRESS.md` 是生成物，不能代替 `codist next`。

## 3. 四条硬规矩

1. **一个事实一个权威**：`current_task` 只有 supervisor 能写；图纸 json 只有校验器能写；状态只从事件流水派生。
2. **worker 只申请，不自裁**：遇到缺口只 `propose(repair | fix-only | continue)` + 理由；不得改图纸、不得自行判断停不停。
3. **异步结果不进同步判据**：收口判据只能是轮内可确证的事实，评审结论归下一个 tick。
4. **需求不留白**：注册 PRD 前必须过需求覆盖门禁（`codist.sources`）。锚点没判定、`target` 指不到真实 REQ、某条需求没有 `source_refs` 回指，一律拒绝注册，不是警告。**沉默不等于同意**。

## 4. 需求讨论记录

- 一律放 `reqdiscuss/<项目名>/`（本项目 `reqdiscuss/codist/`），不放 `docs/`、`dispatch/` 或仓库根。
- 每个 `##` 小节是一个锚点 `<项目>/<文件名>#NN`，判定写在同目录 `coverage.json`。改标题等于换锚点、旧判定作废，所以**判定后标题别动**。
- 只许追加文档与小节；不许删锚点，不许把 `prd`/`to_prd` 降级为未决（REQ-60）。
- 讨论里的「不做 / 暂缓」也要落成 `out_of_scope` 锚点并写理由：没记录的取舍，下一轮会被当成漏掉。

## 5. 阶段与设计

- 进入新阶段或开始新设计前，先看现有 TODO 与缺口清单，不凭记忆开工：`docs/TODO.md`、`docs/M2-INPUT-GAPS.md`、`docs/M2-EXECUTABILITY-DESIGN.md` §8、`docs/M2-DESIGN-REVIEW.md` §5、`docs/HANDOFF_TWO_MACHINES.md` 状态段。
- **修复总计划完成前，所有角色在提出、修改、评审或执行任何设计前，必须完整阅读当前有效的全套设计，不得只凭摘要、记忆或单文件片段开工**：`docs/REMEDIATION-PLAN-V2.md`、`reqdiscuss/codist/` 中本轮修复讨论与 `coverage.json`、当前已注册 `prd/PRD-0001.md`、当前已注册 `arch/ARCH-0001.md`、`docs/plan.milestones.json`、当前活动与在研 `drawings/DRW-*.md`（至少 `DRW-0064`、`DRW-0065`，存在时必读），以及它们引用的本轮调查、交接和止损记录。发现版本不一致时先以账本注册快照为准，停下对齐，不得继续跑偏。
- 设计定稿前写一张对照表：待办里哪几条被本设计覆盖、哪几条明确不做（及理由）、哪几条顺延到哪个里程碑。表没写清不算定稿。
- 本轮新产生的 TODO 必须落进上述文件，不许只活在对话里。

## 6. 代码

- Python ≥ 3.12，单一解释器；命令写 `{python} -m codist.<模块>`。`{python}` 由启动器解析（有 `py` 用 `py -X utf8`，否则 `python -X utf8`），不假定裸 `python`。
- 小模块、显式边界、防御性校验；不为未来需求预造抽象。
- 写集口径：只有禁止写集是硬边界；图纸/派工声明写集用于影响面、评审和实际变更对照，不得实现为允许列表。agent 可在禁写集内选择最优实现；超出声明写集须说明理由并更新实际写集证据，不得借此绕过 scope、权限或架构门。
- 每个模块必须有离线测试；必须有「假 worker / 假评审」夹具，**整轮可离线跑通**。
- 中文文档 UTF-8；机器字段与文件名用稳定 ASCII。

## 7. 架构纪律（M1 + R1–R22）

> 来源：DF 仓库 `AGENTS.md` 同名章节，编号固定。这是 codist 自带的**推荐基线**，不是普适标准：其它项目由操作员按 `skills/` 流程确认自己的清单，评审 pass 3 的 `rule` 只引用**被确认的那一份**；本仓沿用这份编号（REQ-13/79）。
> 本仓只有 Python 与 JSONL，涉及 Rust/SQL/研究的条目按等价物执行：领域类型与枚举 → Python 类型与 JSON schema；研究时间 → 事件时间与可注入时钟。
> 机器能判的由校验器与离线测试兜住，判不了的由评审 pass 3 兜住；「计划检查」不算检查。

- **M1 元规矩**：新能力 = 实现 + 检查 + 可复核收据，缺一不能关闭任务。
- **R1 规模**：冻结现状基线；新增或恶化即阻断，存量按棘轮递减；例外须有 owner 与到期日。不以「全仓立即拆分」作恢复前置。
- **R2 依赖方向**：生产依赖无环；禁止依赖与层级白名单由 CI 检查，领域归属争议走评审。
- **R3 逻辑归属**：每条跨层业务规则只有一个权威归属；边界层仍做格式、完整性与纵深防御校验。
- **R4 单一事实来源**：契约值用常量、枚举或 schema；跨语言、存储、DTO 的语义有一致性测试；重复字面量只作定位信号。
- **R5 契约类型化**：标识用领域类型、状态用枚举；对外 DTO 与存储记录分离，以消费者测试证兼容。
- **R6 错误分类**：业务拒绝、输入错误、系统故障、冲突及 retryable/terminal 可区分；不从错误文案猜状态。
- **R7 幂等与事务**：写操作声明幂等键与唯一约束；读改写用版本/CAS；事务边界由应用层显式声明。
- **R8 可观测性**：后台组件有启动、心跳、关键路径、关联 ID、失败、指标与就绪状态；health 反映监督结果。
- **R9 回填与退役**：新约定登记回填策略；旧路径有退役日期或删除计划，禁止无期限双路径。
- **R10 决策记录**：不可逆决策写不可变 ADR 并写推翻条件；新 ADR 取代旧 ADR。
- **R11 状态机集中**：领域层定义状态转移；存储负责闭集、完整性与并发复检；业务代码不得绕过状态服务改状态。
- **R12 契约版本化**：已发布 V1 不原地改语义；破坏性变化升 V2，并用 golden fixture 锁定。
- **R13 配置运行时化**：影响 worker 启停的值不得只靠编译期常量；配置运行时加载、校验、输出生效摘要，降级进 health。
- **R14 门禁基础设施**：CI、工具链、lint、依赖准入与可执行测试持续运行；模板或「计划添加」不算完成。
- **R15 接缝覆盖**：先证类型与契约一致，再做 E2E；关键 producer/consumer 要有「真实输出被消费者严格解析」的证据。
- **R16 变更理由边界**：按共同变更理由切模块；拆分须证明减少跨目录修改与公共耦合。
- **R17 时间语义**：时间用专用类型、显式绑定时点、时钟可注入；检索、评测、回放用同一时间解析并证明无未来数据。
- **R18 并发一致性**：按不变量选锁、CAS、版本或隔离；锁不跨网络 await；竞争测试覆盖关键路径。
- **R19 故障恢复**：优雅停机、停止领取、在途上限、租约、worker 监督、超时退避、卡住扫描、毒丸终态。
- **R20 安全边界**：每个 HTTP/后台入口登记认证、scope、输入校验、审计与密钥边界；非回环绑定必须认证；应用与 migrator 分权。
- **R21 资源上限**：每个入口登记 body、速率/并发、超时、队列、连接池、分页上限、N+1 风险与溢出策略，并由测试或审查证明。
- **R22 确定性**：影响输出的集合显式排序、时钟可注入；产物带输入快照、代码/配置版本与内容哈希。

## 8. 通用纪律（三个角色都适用）

- **禁用宿主长程机制**：严禁 DSH Goal、Antigravity `/goal`、Codex/Claude 的 Stop-Hook 自循环。长程目标只归 `codist.supervisor`；宿主 Goal 会与它抢方向盘，把「合法停机等人」顶成无限唤醒。派工书与交接书写「本班职责：…」，不写「你的目标：…」（会被宿主当成 goal 触发词）。
- **不把回合挂在「等」上**：报告与唤醒都是外部投递，回合不结束就收不到。等待只能是「受管后台任务 + 结束回合等通知」；回合内禁止 `job_output(wait=true)`、`Start-Sleep` 轮询或任何阻塞等文件的调用（2026-11-27 事故：唤醒已发出，agent 卡等 30 分钟）。
- **不伪造**：没跑的命令不写成跑过；不手改账本、`REGISTRY.json`、图纸机器块、评审报告；`gates.log` 只许工具追加。
- **越权即拒并留痕**：权限是一份能力清单，只在一处判定（REQ-03）。
- **环境与凭据**：仓库内不写机器路径、主机名或凭据，密钥只放内存；环境是否达标只在 `codist.doctor` 一处判定；缓存缺失按冷启动处理，不算损坏。
- **廉价轮询**：按 `mtime/size` 判断变化，不反复整文件解析大 JSON。

## 9. Git

- 验证后立即提交，小提交；只暂存本任务精确文件；不 reset/checkout/clean 覆盖他人改动。
- 功能性提交不混入纯格式化。
- 施工轮运行期间，任何人不得在同一工作区写 Git；worker 一律不写 Git。

## 10. 汇报

- 结论先行；表格不超过两屏；操作员用手机读。
- 阻塞时说清「卡在哪个对象的哪条规则」，给出可执行的下一步，或 A/B 选项加推荐。

## 11. 文档地图

| 要找 | 去哪 |
|---|---|
| 角色细则 | `docs/roles/SUPERVISOR.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md` |
| 派工书模板 | `docs/DISPATCH-TEMPLATE.md` |
| worker 操作指南与类型卡 | `docs/WORKER.md`、`worker/<type>.md` |
| 评审口径原文 | `src/codist/prompts/review.md`、`skills/codist-review/SKILL.md` |
| 通道与预算配置（唯一权威） | `.codist/agents.json` |
| DSH 会话桥 | `docs/DSH-BRIDGE.md` |
| 码表 | `docs/DRAWING-CODES.md` |
| 待办与缺口 | `docs/TODO.md`、`docs/M10-BACKLOG.md` |
| 交接与状态 | `docs/HANDOFF_TWO_MACHINES.md`、`dispatch/<里程碑>/status.md` |

<!-- codist-rules:begin -->
codist-rules-version: 2
codist-rules-digest: 18225de0d93870418856886a875f46a8d88b8b92c20b4788cbbbc7bd670c08f8

# codist 施工规则（工具注入，勿手改本块）

- 开工第一步跑 `{python} -m codist.next`：阶段、唯一动作与要加载的 skill 由它判，不凭记忆。
- 一次只加载一片 skill（五片 skill + 一片路由见 `skills/`）；加载两片以上视为阶段判断错误。
- 账本、注册表与进度报告只由工具写：不手改 `ledger/`、`REGISTRY.json`、`docs/PROGRESS.md`。
- 每个阶段先过门禁再进下一阶段；卡住就停下来问人，不绕过门禁、不改校验器求绿。
- 长程目标只由 codist.supervisor 持有：不启用宿主 Goal / `/goal` / 自循环；入队或派工后结束 Turn，不 sleep 硬扛。
- 本块的版本与 digest 要与 `{python} -m codist.rules check` 一致；报 STALE 就停下重新注入。
<!-- codist-rules:end -->
