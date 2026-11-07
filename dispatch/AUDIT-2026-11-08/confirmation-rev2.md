```codist-prd
{
  "schema": "codist/prd@2",
  "prd_id": "PRD-0001",
  "revision": 2,
  "title": "codist：从需求讨论到可验证施工的完整契约",
  "goal": "以事件流水为唯一运行真值，将讨论来源、PRD、系统架构、里程碑、图纸与施工评审串成可追溯、可执行、可收口的链；用机械门处理可计算项，用有记录的评审处理语义与授权。",
  "requirements": [
    {
      "req_id": "REQ-01",
      "statement": "事件流水是唯一运行真值；任务状态、current_task、进度与评审待办只由fold派生，视图不得回写，快照可删除重建，不引入持久数据库参与判据。 [audit changed requirement]",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#01"
      ],
      "acceptance": [
        "AC-01",
        "AC-109"
      ]
    },
    {
      "req_id": "REQ-02",
      "statement": "封套固定为v/seq/event_id/type/at/actor/object/cause_seq/payload/prev_hash/hash：v=1、seq从1跨段连续、UUIDv7、UTC毫秒时间；固定键序、LF、无BOM，hash不含自身。payload不带事件时间，confirmed_at签名事实为唯一例外。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#05",
        "codist/REQUIREMENTS.draft#06"
      ],
      "acceptance": [
        "AC-02",
        "AC-110"
      ]
    },
    {
      "req_id": "REQ-03",
      "statement": "事件采用版本化闭集，基础29项与后续明确新增的supervisor.handover、milestone.closed、架构注册及图纸生命周期事实分别登记；未知事件拒绝，不重复记finding.opened或round.*。新增闭集同步合同验收；task.resumed待Q-01确认，不据历史计数臆定已批准。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rulings#05",
        "codist/2026-10-23-closure#04",
        "codist/2026-11-01-drawing-lifecycle#02",
        "codist/2026-11-05-architecture-milestones#13",
        "codist/REQUIREMENTS.draft#07",
        "codist/REQUIREMENTS.draft#21"
      ],
      "acceptance": [
        "AC-03"
      ]
    },
    {
      "req_id": "REQ-04",
      "statement": "append前集中校验能力清单：validator写注册/校验事实，worker只申请、note与dispute，reviewer提交报告，其余由督导入口执行；operator动作经督导且带capability_ref。system.recovered归validator，幂等键为type与last_hash。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-review-round2#03",
        "codist/REQUIREMENTS.draft#08"
      ],
      "acceptance": [
        "AC-04"
      ]
    },
    {
      "req_id": "REQ-05",
      "statement": "账本只存commit、退出码、sha256、seq事实及不超过4KB的判定摘要；大对象用path/sha256引用，必须为已提交git的仓库相对路径。diff由git show获取，已落账commit不得amend/rebase。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#03"
      ],
      "acceptance": [
        "AC-05"
      ]
    },
    {
      "req_id": "REQ-06",
      "statement": "提供tasks表格/JSON和单语句sql查询，fold状态与图纸依赖边在内存连接；不得持久化查询库、UPDATE状态或回写结果。优化先分片再快照，达到8MiB或全量查询超过200ms才评估只读索引。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#02"
      ],
      "acceptance": [
        "AC-06"
      ]
    },
    {
      "req_id": "REQ-07",
      "statement": "活动段达到8MiB或20000条的90%高水位时，下次追加前先切段；当次跨越100%完整写完。轮转依次快照、归档、index、HEAD、新current，seq/hash跨段连续、段号按seq，归档不自动删。空段强制轮转幂等退出0，目录不存在退出2。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#02",
        "codist/2026-10-22-review-round2#05",
        "codist/REQUIREMENTS.draft#13"
      ],
      "acceptance": [
        "AC-07",
        "AC-111"
      ]
    },
    {
      "req_id": "REQ-08",
      "statement": "热查询只读快照加最新段；HEAD/snapshot是可重建索引缓存。缺失视为冷启动，静默全量重建且不记recovered；HEAD存在但与链不符才全量校验并由工具记恢复。快照seq/hash与current首条prev_hash和连续seq须匹配。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#09",
        "codist/REQUIREMENTS.draft#13"
      ],
      "acceptance": [
        "AC-08"
      ]
    },
    {
      "req_id": "REQ-09",
      "statement": "历史消费者使用唯一跨段读取面，按seq升序提供逻辑连续流；读取不缓存、不自愈、不验链，校验由独立能力完成。消费者不得自行遍历归档或静默跳过缺段。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-review-round2#02"
      ],
      "acceptance": [
        "AC-09"
      ]
    },
    {
      "req_id": "REQ-10",
      "statement": "seq空洞、段重名/缺失是结构拒绝，不许读取时重建或跳过；每个消费者退出2，stderr首行code: detail，不得漏成内部错误或traceback。空账本夹具删除整个ledger目录。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-rev7#01",
        "codist/2026-10-23-rev7#03",
        "codist/2026-10-23-rev7#04"
      ],
      "acceptance": [
        "AC-10"
      ]
    },
    {
      "req_id": "REQ-11",
      "statement": "内容哈希不受机器、时钟、mtime、locale、换行影响；路径为仓库相对POSIX，不含绝对路径、盘符、~或..。命令用{python}占位，确认字段不进内容哈希；事件/报告证据哈希承诺历史原字节，actor.id不用机器名。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#10"
      ],
      "acceptance": [
        "AC-11"
      ]
    },
    {
      "req_id": "REQ-12",
      "statement": "同一commit和达标环境可换机继续，不传状态文件。codist.toml仅存非机密并启动校验；秘密只走环境。解释器仅执行时解析sys.executable或CODIST_PYTHON；命令按POSIX拆argv、shell=False，禁管道/重定向/展开，全库扫描机器路径和凭据。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#11"
      ],
      "acceptance": [
        "AC-12"
      ]
    },
    {
      "req_id": "REQ-13",
      "statement": "doctor统一检查Python≥3.12、git、至少一个通道CLI、工作区可写及所用凭据；缺依赖拒启动，缺凭据标通道不可用。DSH端点动态发现；凭据按记录键读、兼容kind变化，仅报set/unset/形状不符，不打印值、不联网读凭据。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#12",
        "codist/2026-10-23-closure#18",
        "codist/REQUIREMENTS.draft#11"
      ],
      "acceptance": [
        "AC-13"
      ]
    },
    {
      "req_id": "REQ-14",
      "statement": "工具与项目独立分发，项目不vendor工具；使用可编辑安装，不依赖仓库bin启动器或反复设PYTHONPATH。prerequisite支持package_installed(name)，由模块可发现性判断。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-review-round2#04",
        "codist/REQUIREMENTS.draft#11"
      ],
      "acceptance": [
        "AC-14"
      ]
    },
    {
      "req_id": "REQ-15",
      "statement": "单物理写者用OS文件锁，崩溃自动释放，不用pid/stale抢锁，不支持网络盘。锁外判据绑定head快照，锁内expected-head CAS，失配重验或拒；锁内仅head比对、append与索引写，禁全链校验/子进程。worker原子写inbox、由督导摄入。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#08",
        "codist/REQUIREMENTS.draft#11"
      ],
      "acceptance": [
        "AC-15",
        "AC-112"
      ]
    },
    {
      "req_id": "REQ-16",
      "statement": "正文是签名事实、历史以git为准，注册快照不可清理且不能只从事件派生。提交顺序为按hash幂等的内容快照→事件提交点→registry/OWNERS索引；事件前孤儿可回收，事件后可恢复索引，禁止删除有事件引用的快照。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#07"
      ],
      "acceptance": [
        "AC-16",
        "AC-113"
      ]
    },
    {
      "req_id": "REQ-17",
      "statement": "worker完成→review→accepted串联，p0/p1未清进入repairing后再完成和评审。worker只认current，依赖门槛为accepted；下一任务选择是全函数，输出可执行任务或带code/object/rule的等待原因。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#06",
        "codist/REQUIREMENTS.draft#04"
      ],
      "acceptance": [
        "AC-17"
      ]
    },
    {
      "req_id": "REQ-18",
      "statement": "事件派生pending/current/completed/reviewing/repairing/blocked/accepted/skipped八态，转移校验来源和证据；completed绑定本轮HEAD，accepted要求无未决p0/p1或dispute。非终态须有出口，终态由合法进入条件保证。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-skip#01",
        "codist/2026-10-21-skip#02",
        "codist/FLOW.draft#03",
        "codist/FLOW.draft#04",
        "codist/FLOW.draft#05",
        "codist/FLOW.draft#17"
      ],
      "acceptance": [
        "AC-18",
        "AC-114"
      ]
    },
    {
      "req_id": "REQ-19",
      "statement": "停摆是退避中的派生标记，不新增状态；环境/通道/超时/证据不足先重试、默认推进或降级通知，不自动blocked。只有须人补事实或做价值判断才停等，兜底禁止自动accepted或skip。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#01",
        "codist/FLOW.draft#02",
        "codist/FLOW.draft#07",
        "codist/FLOW.draft#08"
      ],
      "acceptance": [
        "AC-19"
      ]
    },
    {
      "req_id": "REQ-20",
      "statement": "默认worker≤3次/5400秒、退避60/300秒；review≤6次/900秒、退避30/60/120/300/300秒且每组合≤2次；连通性退避60/300/900秒循环。attempts/next_retry_at由事件派生，换道续上个commit且合同不变，耗尽通知并延后重试。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#11",
        "codist/FLOW.draft#12",
        "codist/FLOW.draft#13",
        "codist/REQUIREMENTS.draft#20"
      ],
      "acceptance": [
        "AC-20"
      ]
    },
    {
      "req_id": "REQ-21",
      "statement": "阻塞闭集覆盖确认、范围、授权、评审豁免、需求冲突、裁决冲突、账本不可恢复及后增变更预算；账本不可恢复仅loop。每条任务阻塞带suggested_action/default_if_ignored和可证解除条件，未知码拒绝。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-scope-drift#08",
        "codist/FLOW.draft#10"
      ],
      "acceptance": [
        "AC-21",
        "AC-115"
      ]
    },
    {
      "req_id": "REQ-22",
      "statement": "循环按缓存自检→通道探测→摄入inbox→选current→状态动作→心跳执行；tick默认2秒且最多一动作，心跳5秒、15秒失联降级。唤醒用≤1秒stat轮询且零token，无动作tick不落账。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-decisions#04",
        "codist/FLOW.draft#14",
        "codist/FLOW.draft#19"
      ],
      "acceptance": [
        "AC-22"
      ]
    },
    {
      "req_id": "REQ-23",
      "statement": "离线检查状态×失败×兜底表：非终态有出口、失败有下一档、默认值仅continue/upheld/repair/重派、阻塞不互等、重试有预算退避；路径收敛到受理、显式跳过或合法人答问题。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#15"
      ],
      "acceptance": [
        "AC-23"
      ]
    },
    {
      "req_id": "REQ-24",
      "statement": "升级只通知不改状态，reason限channels_degraded/retry_exhausted/review_budget_exhausted/evidence_insufficient/adjudicator_unavailable；同reason/object在30分钟内去重。blocked轮次目标<5%、同码连续≤3、无动作连续≤5分钟，越界可见。",
      "origin": "user",
      "source_refs": [
        "codist/FLOW.draft#16",
        "codist/FLOW.draft#18"
      ],
      "acceptance": [
        "AC-24"
      ]
    },
    {
      "req_id": "REQ-25",
      "statement": "note≤500字，不等于阻塞或申请。affects_current=true唤醒督导、目标≤5秒接手，worker默认继续；督导决定转债或block并在step边界停。非当前note不进轮内待办，stale查询供升版检查；关闭限fixed/accepted/duplicate/wontfix并写理由。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#12"
      ],
      "acceptance": [
        "AC-25"
      ]
    },
    {
      "req_id": "REQ-26",
      "statement": "一次dispatch即一次agent启动，记录id/kind/target/runner/硬超时/模板及prompt路径哈希；结束记录returned/timeout/error、退出码、错误类别与≤100行已提交excerpt。耗时派生，供应商模型属runner，重派用新id。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#09"
      ],
      "acceptance": [
        "AC-26"
      ]
    },
    {
      "req_id": "REQ-27",
      "statement": "DSH/codex/claude按通道与组优先级顺序回退，每通道≤3组、最多9候选；CLI版本零token探测，0通道拒启动、1通道degraded。首个有效结论生效，不并行投票，总预算优先于候选数。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#17"
      ],
      "acceptance": [
        "AC-27"
      ]
    },
    {
      "req_id": "REQ-28",
      "statement": "督导为常驻agent判断加Python确定性循环；agent仅申请，权限校验与落账归代码。judge(kind,evidence)输出闭集且离线可替换；codist.toml授权列动作/条件/上限，扩权仅operator签发，机械活不交agent。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-supervisor#01",
        "codist/2026-10-21-supervisor#02",
        "codist/2026-10-21-supervisor#03",
        "codist/2026-10-21-supervisor#04"
      ],
      "acceptance": [
        "AC-28"
      ]
    },
    {
      "req_id": "REQ-29",
      "statement": "会话交接记supervisor.handover的from/to/reason，不停止循环。每次判断保留结论理由、所见段位/seq/图纸rev/任务状态快照与path/sha256证据指针，受4KB限制；接班者可复核前任依据。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rulings#05",
        "codist/2026-10-21-rulings#06",
        "codist/2026-10-21-supervisor#05"
      ],
      "acceptance": [
        "AC-29"
      ]
    },
    {
      "req_id": "REQ-30",
      "statement": "争议经机械筛再由督导agent判既有finding，仅upheld/dismissed/adjusted；回发错误理由证据要求自查属于重派，仍反驳转人工。通道独立仅建议；超时/不可用默认upheld并标记，不重写原报告。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-decisions#05",
        "codist/2026-10-21-supervisor#04",
        "codist/2026-10-21-supervisor#06",
        "codist/REQUIREMENTS.draft#18"
      ],
      "acceptance": [
        "AC-30"
      ]
    },
    {
      "req_id": "REQ-31",
      "statement": "同一worker单次派发内串行biz→break→arch，各一次start/end，发现即追加finding，只读代码图纸、仅写本人报告目录；biz回指REQ/AC，break带blast，arch引用已确认rule；只读命令限package.commands，不设最短时长。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#16",
        "codist/REVIEW.draft#01",
        "codist/REVIEW.draft#02",
        "codist/REVIEW.draft#03",
        "codist/REVIEW.draft#04",
        "codist/REVIEW.draft#19"
      ],
      "acceptance": [
        "AC-31"
      ]
    },
    {
      "req_id": "REQ-32",
      "statement": "review.jsonl是追加式报告真值，seq连续、fid唯一，绑定review/dispatch、commit/package hash、rubric/checklist；locus须在本轮diff。md派生，review.json由校验器确定性生成，report_hash承诺原字节，失败不产件。",
      "origin": "user",
      "source_refs": [
        "codist/REVIEW.draft#06",
        "codist/REVIEW.draft#07",
        "codist/REVIEW.draft#09",
        "codist/REVIEW.draft#14",
        "codist/REVIEW.draft#18"
      ],
      "acceptance": [
        "AC-32"
      ]
    },
    {
      "req_id": "REQ-33",
      "statement": "p0/p1阻塞accepted，p2为收口债务，p3仅可选优化且说明改法；不确定边界分别取p0/p1/p2。p0/p1须可复现证据或精确locus；口径写入提示词，禁拿p3隐藏缺陷。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#19",
        "codist/REVIEW.draft#10"
      ],
      "acceptance": [
        "AC-33"
      ]
    },
    {
      "req_id": "REQ-34",
      "statement": "每项目开工前确认自己的架构纪律，推荐22条仅作可增删基线；缺确认不开arch遍。清单进git有版本，变更重确认，在途评审按旧清单，机器只判rule存在。",
      "origin": "user",
      "source_refs": [
        "codist/REVIEW.draft#05"
      ],
      "acceptance": [
        "AC-34"
      ]
    },
    {
      "req_id": "REQ-35",
      "statement": "越界按diff减本任务模块及wiring相邻模块path_prefix计算；undeclared非空须blast finding，命中forbidden必p0，删tests必p1起，改相邻公开契约须注明影响面，不用写集代替边界。",
      "origin": "user",
      "source_refs": [
        "codist/REVIEW.draft#11"
      ],
      "acceptance": [
        "AC-35"
      ]
    },
    {
      "req_id": "REQ-36",
      "statement": "报告校验覆盖结构、生命周期、内容、一致性、输入17项码，finding分类限12项业务/破坏/架构码；counts/verdict与finding一致。每码有JSON Pointer、具体可粘贴fix及触发夹具，失败不写产物。",
      "origin": "user",
      "source_refs": [
        "codist/DRAWING.draft#14",
        "codist/REVIEW.draft#12",
        "codist/REVIEW.draft#13",
        "codist/REVIEW.draft#15",
        "codist/REVIEW.draft#16"
      ],
      "acceptance": [
        "AC-36",
        "AC-116"
      ]
    },
    {
      "req_id": "REQ-37",
      "statement": "p2只能修或operator带理由豁免，项目收口前清零，不自动降p3；p3可检索、可polish派工。图纸收口p1/p2未关拒，p3须关闭或转owner/到期欠账，review.md不算归宿。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#10",
        "codist/REVIEW.draft#17"
      ],
      "acceptance": [
        "AC-37"
      ]
    },
    {
      "req_id": "REQ-38",
      "statement": "督导摄入算fingerprint=sha256(v1换行+code换行+相对路径换行+symbol)，不含行号/时间/机器名，空symbol用空串；记录recurrence_of，同指纹修一遍仍p2以上唤醒督导决定repair。",
      "origin": "user",
      "source_refs": [
        "codist/REQUIREMENTS.draft#17",
        "codist/REVIEW.draft#19"
      ],
      "acceptance": [
        "AC-38"
      ]
    },
    {
      "req_id": "REQ-39",
      "statement": "生成docs/PROGRESS.md，纯Markdown五表加缺口/未决，完整列里程碑、REQ、图纸交付效果、任务映射、AC覆盖及底层支撑。六档取最远阶段，任务映射直接读traces；只读生成，write/check无墙钟，同输入字节相等，里程碑文件由工具写。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-decisions#04",
        "codist/2026-10-21-progress-report#01",
        "codist/2026-10-21-progress-report#02",
        "codist/2026-10-21-progress-report#03",
        "codist/2026-10-21-progress-report#04",
        "codist/2026-10-21-progress-report#05",
        "codist/2026-10-21-rulings#02"
      ],
      "acceptance": [
        "AC-39"
      ]
    },
    {
      "req_id": "REQ-40",
      "statement": "PRD与ARCH注册后agent提议里程碑、用户确认后由工具独占生成plan.milestones.json；确认是可审计事实，文件存在不够。每REQ唯一归属、M加1至2位数按数值排序、起点/目标明确，after全序；改排期不重签PRD，首图归首里程碑，未确认不得出图。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-milestones#01",
        "codist/2026-10-21-milestones#02",
        "codist/2026-10-21-milestones#03",
        "codist/2026-10-21-milestones#04",
        "codist/2026-10-21-milestones#05",
        "codist/2026-10-21-milestones#06",
        "codist/2026-10-21-rulings#01",
        "codist/2026-10-21-rulings#02",
        "codist/2026-10-21-rulings#03",
        "codist/2026-10-21-rulings#04",
        "codist/2026-10-22-drawing-refine#09",
        "codist/2026-10-22-drawing-refine#10",
        "codist/2026-11-05-architecture-milestones#10"
      ],
      "acceptance": [
        "AC-40"
      ]
    },
    {
      "req_id": "REQ-41",
      "statement": "首次接入将督导/worker/reviewer约束性规则原样追加用户规则文件尾部并请确认，带版本与digest；按既有文件→环境→询问确定AGENTS/CLAUDE/Cursor/Copilot规则位置，不默认猜。旧标记区精确替换、只留一块，不合并改写用户正文，检测依据可复核。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rule-injection#01",
        "codist/2026-10-21-rule-injection#02",
        "codist/2026-10-21-rule-injection#03",
        "codist/2026-10-21-rule-injection#04",
        "codist/2026-10-21-rule-injection#06",
        "codist/2026-10-21-rulings#08",
        "codist/2026-10-21-rulings#09"
      ],
      "acceptance": [
        "AC-41"
      ]
    },
    {
      "req_id": "REQ-42",
      "statement": "规则对齐仅doctor判RULES_OK/STALE/DRIFT/MISSING；启动不重复判。没注入或确认用BLOCK_CONFIRM_REQUIRED阻塞；operator可带能力引用/理由显式放行，该例外持续显示doctor与进度，直到规则补齐。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rule-injection#05",
        "codist/2026-10-21-rulings#07",
        "codist/2026-10-21-rulings#10"
      ],
      "acceptance": [
        "AC-42"
      ]
    },
    {
      "req_id": "REQ-43",
      "statement": "交付一个工具、按记需求/PRD/出图/评审/督导五时刻切分的skill各≤200行、路由≤50行及注入规则；每时刻只加载一片，不复制契约。doctor核skill命令含子命令/flag真实支持，漂移报SKILL_DRIFT阻开工，阶段触发不一致报ROUTE_MISMATCH。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-delivery#01",
        "codist/2026-10-21-delivery#02",
        "codist/2026-10-21-delivery#03",
        "codist/2026-10-21-delivery#04",
        "codist/2026-10-21-rulings#12"
      ],
      "acceptance": [
        "AC-43"
      ]
    },
    {
      "req_id": "REQ-44",
      "statement": "next从账本与注册事实确定当前阶段、唯一建议动作、应加载skill和全部缺失/阻塞物；只读、不缓存、不取墙钟，agent开工先调，不自行猜阶段。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-delivery#05"
      ],
      "acceptance": [
        "AC-44"
      ]
    },
    {
      "req_id": "REQ-45",
      "statement": "来源章节由机器稳定编号，每锚点恰好显式判定且每REQ回指来源，两向互认；sources check给明细、prd register用同一门拒沉默。PRD显式含undecided并与源未决集合相等；未决可注册，但依赖任务须声明assumes。源仅讨论，开发守则不自动成为产品需求。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-decisions#02",
        "codist/2026-10-21-decisions#03",
        "codist/2026-10-21-decisions#04",
        "codist/2026-10-21-decisions#06",
        "codist/2026-10-21-traceability#01",
        "codist/2026-10-21-traceability#02",
        "codist/2026-10-21-traceability#03",
        "codist/2026-10-21-traceability#04",
        "codist/2026-10-21-traceability#05",
        "codist/2026-10-21-traceability#06"
      ],
      "acceptance": [
        "AC-45",
        "AC-117"
      ]
    },
    {
      "req_id": "REQ-46",
      "statement": "讨论记录只能追加锚点或修正文，不删除锚点/整份替换，不把prd/to_prd降为未决；来源基线入库，消失或降级硬拒，作废须retired的id/reason/by/at且保留正文标注。施工只提propose，不改源；讨论统一放reqdiscuss项目目录。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rulings#13",
        "codist/2026-10-23-closure#15",
        "codist/2026-10-23-closure#16",
        "codist/2026-11-02-prd-validation#01"
      ],
      "acceptance": [
        "AC-46",
        "AC-118"
      ]
    },
    {
      "req_id": "REQ-47",
      "statement": "来源基线除verdict/target还记录正文摘要与行区间，标题不变但正文改动必须重判，摘要不符报漂移，不以标题未变视为覆盖仍有效。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#09"
      ],
      "acceptance": [
        "AC-47"
      ]
    },
    {
      "req_id": "REQ-48",
      "statement": "条款覆盖在节锚点内按列表/表格数据行/规范句顺序机械切分，排除围栏/引用/变更表，id含c序号、digest与line；claims判prd/merged/out_of_scope/undecided并在注册前检查。新改节逐条判，存量高密度优先，atomic豁免须owner/到期/理由且不计已验证。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#01",
        "codist/2026-11-02-prd-validation#04"
      ],
      "acceptance": [
        "AC-48",
        "AC-119"
      ]
    },
    {
      "req_id": "REQ-49",
      "statement": "确定性归一化NFC、去围栏反引号/空白/中英文标点、转小写；statement相等或来源集合与命令集合均相等为结构重复并block。相似度≥0.9且共享来源只进评审候选，不用模型/向量自动判重复。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#02",
        "codist/2026-11-02-prd-validation#05"
      ],
      "acceptance": [
        "AC-49",
        "AC-120"
      ]
    },
    {
      "req_id": "REQ-50",
      "statement": "PRD评审逐条判需求拆分/合并/保留；机器按多来源、多AC、长并列句或重叠引用列可复现候选，不判语义。每候选均有split/merge/keep结论及理由，未解决只能转有owner和到期条件欠账。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#06"
      ],
      "acceptance": [
        "AC-50"
      ]
    },
    {
      "req_id": "REQ-51",
      "statement": "评审对照项目已确认纪律、层/模块和规模上限判每REQ能否被架构承载，结论带rule；驳回需求必须修改或立债。机器仅对显式不存在的模块/层/码给warning，不替人判架构合理性。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#07"
      ],
      "acceptance": [
        "AC-51"
      ]
    },
    {
      "req_id": "REQ-52",
      "statement": "评审列出实现需求必需的缓存/事务/入口/适配/配置等中间能力，每条新增REQ、并入REQ或登记owner/理由的infrastructure；图纸produces或infrastructure须兑现，评估器列待评审，缺失不得注册或收口。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#08"
      ],
      "acceptance": [
        "AC-52"
      ]
    },
    {
      "req_id": "REQ-53",
      "statement": "PRD注册前独立复核者仅看讨论记录、不看PRD或首次抽取，重抽并逐条处置漏抽/多抽/误读。记录同批入库，早于注册，声明隔离且字段齐；差异按锚点排序、无时间戳，机器判记录完整不判语义。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-prd-validation#09"
      ],
      "acceptance": [
        "AC-53"
      ]
    },
    {
      "req_id": "REQ-54",
      "statement": "PRD机器块可带glossary七段term/definition/writer/when/fields/empty_state/source_refs，确保定义纳入内容哈希；保留正文表兼容。需求使用专有词须有定义与源，未知词报E_TERM_UNDEFINED，不让正文表替代签名机器内容。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#03",
        "codist/2026-11-01-glossary#01"
      ],
      "acceptance": [
        "AC-54"
      ]
    },
    {
      "req_id": "REQ-55",
      "statement": "PRD检查闭集名字/规模是否与实现一致，以及所有verify.cmd模块/测试目标可解析；未知引用与不可达AC用E_REQ_REF_UNKNOWN/E_AC_UNREACHABLE给具体fix、仅warning，需求可先于实现注册。正式需求含req_id/statement/origin/source_refs/AC，推导项须理由。正式注册仅operator确认，digest绑定REQ/AC；摘要陈旧拒，同版内容不改写，首版1、后版递增，重复注册幂等。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-requirement-consistency#01",
        "codist/2026-10-22-requirement-consistency#02",
        "codist/2026-10-22-requirement-consistency#03",
        "codist/2026-10-22-requirement-consistency#04"
      ],
      "acceptance": [
        "AC-55"
      ]
    },
    {
      "req_id": "REQ-56",
      "statement": "PRD注册不可达AC仅警告；出图与收口默认调用严格可达门，命令目标不存在即block。strict不能只有开关无消费者，必须有真实出图与收口接线。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#03"
      ],
      "acceptance": [
        "AC-56"
      ]
    },
    {
      "req_id": "REQ-57",
      "statement": "图纸为正文加唯一机器块，UTF8/LF/无BOM，需求只引用不复制；机器内容改须升版，同版不改写，校验器独占产物/REGISTRY。list只读自检，full校验确认与证据后才注册，结构错短路、其他问题一次报全，失败无产物。",
      "origin": "user",
      "source_refs": [
        "codist/DRAWING.draft#02",
        "codist/DRAWING.draft#03",
        "codist/DRAWING.draft#04",
        "codist/DRAWING.draft#06",
        "codist/DRAWING.draft#12",
        "codist/DRAWING.draft#13",
        "codist/DRAWING.draft#15",
        "codist/DRAWING.draft#16",
        "codist/DRAWING.draft#17",
        "codist/DRAWING.draft#18",
        "codist/DRAWING.draft#19",
        "codist/DRAWING.draft#26",
        "codist/DRAWING.draft#27",
        "codist/DRAWING.draft#33"
      ],
      "acceptance": [
        "AC-57",
        "AC-121"
      ]
    },
    {
      "req_id": "REQ-58",
      "statement": "图纸声明milestone及非空不重复scope.req_refs/ac_refs；任务traces均在scope内且逐项覆盖，scope须为所属里程碑REQ子集。跨图总覆盖计算，不把单图当整体PRD；删任务不能掩盖漏覆盖。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#04",
        "codist/DRAWING.draft#07",
        "codist/DRAWING.draft#21"
      ],
      "acceptance": [
        "AC-58"
      ]
    },
    {
      "req_id": "REQ-59",
      "statement": "每任务有deliverables的id/kind/name/shape、expected断言、1至5条语义must_not；machine断言绑定本任务run并在done_when.evidence，fail至少一条看似绿但不算过的反例。steps.n连续且每步有run/id/cmd/expect_exit，不列写集。",
      "origin": "user",
      "source_refs": [
        "codist/DRAWING.draft#08",
        "codist/DRAWING.draft#09",
        "codist/DRAWING.draft#25"
      ],
      "acceptance": [
        "AC-59"
      ]
    },
    {
      "req_id": "REQ-60",
      "statement": "touches按persistence/concurrency/time/config/state/output/typing/errors/retire/contract触发对应声明：幂等事务、并发不变量、时钟、运行配置、领域状态、确定性、类型、错误分类、退役点及版本。na必须理由，authority单一，层依赖无环且符合声明边界。",
      "origin": "user",
      "source_refs": [
        "codist/DRAWING.draft#05",
        "codist/DRAWING.draft#10",
        "codist/DRAWING.draft#22"
      ],
      "acceptance": [
        "AC-60"
      ]
    },
    {
      "req_id": "REQ-61",
      "statement": "入口有真跑invoke的e2e，接线每边有e2e与畸形输入negative；节点可解析，每authority被消费、每模块被触达。集成任务0或1，有则依赖全部其他任务并跑全部入口；常驻声明shutdown/health/heartbeat。",
      "origin": "user",
      "source_refs": [
        "codist/DRAWING.draft#01",
        "codist/DRAWING.draft#11",
        "codist/DRAWING.draft#23",
        "codist/DRAWING.draft#34"
      ],
      "acceptance": [
        "AC-61"
      ]
    },
    {
      "req_id": "REQ-62",
      "statement": "图纸L1校验命令→入口→创建任务依赖闭包，不能先用后建；每入口唯一创建者，created_by真实且为authority属主或显式resolution_by；task_accepted不能自证且在闭包，PRD版本真实，命令解析到入口/声明模块/runner白名单，wiring被实际步骤走到且e2e签名等于invoke。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#01",
        "codist/2026-10-22-drawing-refine#06",
        "codist/2026-10-22-review-round2#01",
        "codist/2026-10-23-closure#11",
        "codist/2026-10-23-closure#17",
        "codist/2026-11-01-m2-executability#08",
        "codist/DRAWING.draft#20"
      ],
      "acceptance": [
        "AC-62"
      ]
    },
    {
      "req_id": "REQ-63",
      "statement": "步骤intent限red/green；red收据须失败且原因匹配，expect_exit不得0且expect说明失败原因；green证明成功。done_when可引用两类但必须区分，不把预期红测试当普通成功。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#07",
        "codist/2026-10-22-review-round2#06",
        "codist/DRAWING.draft#24"
      ],
      "acceptance": [
        "AC-63"
      ]
    },
    {
      "req_id": "REQ-64",
      "statement": "prerequisite是闭集DSL，仅prd_registered/task_accepted/milestone_confirmed及后增package_installed，参数按对象id和真实版本校验，不接受散文、任意command/path/env谓词或自满足依赖。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#08",
        "codist/2026-10-22-review-round2#04"
      ],
      "acceptance": [
        "AC-64"
      ]
    },
    {
      "req_id": "REQ-65",
      "statement": "图纸签署前由无出图上下文worker只读干跑，复述任务边界、判据映射和缺口；记录进dispatch/id/dry-run，确认含dry_run时间/摘要/findings。干跑须早于确认，缺口逐条改图/进PRD/不成问题且给理由。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#12"
      ],
      "acceptance": [
        "AC-65"
      ]
    },
    {
      "req_id": "REQ-66",
      "statement": "里程碑明确from_state/to_state，已实现需求仍进图纸用baseline任务补断言与收据，不伪装新实现；baseline同样completed→reviewing→accepted，不以现状已满足跳过评审。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#09"
      ],
      "acceptance": [
        "AC-66"
      ]
    },
    {
      "req_id": "REQ-67",
      "statement": "默认代码上限文件400行/类15成员/方法60行，文件360行及任务54条为高水位；达到后新增内容另起文件/图，一次跨400不截断、下次改前先处理，存量超限不得再增；规模债按棘轮登记owner/到期，不要求一次重写全仓。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#04",
        "codist/2026-11-02-architecture#09",
        "codist/DRAWING.draft#31",
        "codist/DRAWING.draft#32"
      ],
      "acceptance": [
        "AC-67"
      ]
    },
    {
      "req_id": "REQ-68",
      "statement": "图纸每个必填字段有REQ/AC认领且字段清单双向互指，未被需求认领报E_FIELD_NO_REQUIREMENT，不能只在schema私增产品规则。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#05"
      ],
      "acceptance": [
        "AC-68"
      ]
    },
    {
      "req_id": "REQ-69",
      "statement": "declarations键为闭集，未知键E_DECL_UNKNOWN；新增类须REQ/AC、可复跑收据和schema升版同时具备。缺口裁决保留gap/options/decision/owner/revisit；注册八问属主/码/顺序/幂等/锁/配置/确定性/证据逐项指REQ/AC或裁决，缺项拒。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#20"
      ],
      "acceptance": [
        "AC-69"
      ]
    },
    {
      "req_id": "REQ-70",
      "statement": "写权只由图纸modules显式声明的模块path_prefix授予，authority符号仅引用；测试按test_模块及后缀归模块，其余既有文件进仓库OWNERS表、一文件一主且有理由并随图注册，无属主一律越界，禁止per-task任意例外。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#21",
        "codist/2026-10-23-rev7#06"
      ],
      "acceptance": [
        "AC-70"
      ]
    },
    {
      "req_id": "REQ-71",
      "statement": "支持import_only声明调用方纯import迁移，路径仓库相对；必须证明diff仅import行变化才算已声明，包含其他行为变化即视新能力回到authority和正常边界。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-review-round2#07"
      ],
      "acceptance": [
        "AC-71"
      ]
    },
    {
      "req_id": "REQ-72",
      "statement": "提供drawing amend递交修订、比版本差集、过门禁再写新rev和注册事实，工具不猜拆任务和断言。督导授权内可增repair无需逐次人批；当前AC缺陷先repairing，跨任务/模块根因另增repair，scope外缺陷升级需求变更。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-repair#01",
        "codist/2026-10-21-repair#02",
        "codist/2026-10-21-repair#03",
        "codist/2026-10-21-repair#04",
        "codist/2026-10-21-repair#05",
        "codist/2026-10-21-repair#06",
        "codist/2026-10-21-repair#07"
      ],
      "acceptance": [
        "AC-72"
      ]
    },
    {
      "req_id": "REQ-73",
      "statement": "冻结单位是accepted任务：id/traces/断言/证据永久不变且不得消失，新scope必须包含全部已受理引用。派发未受理可授权skip并留理由，未派发可调整，任务id保持时进度自动从账本继承，不靠保存第二份状态。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-rulings#11",
        "codist/2026-10-21-scope-drift#03",
        "codist/2026-10-21-scope-drift#07"
      ],
      "acceptance": [
        "AC-73",
        "AC-122"
      ]
    },
    {
      "req_id": "REQ-74",
      "statement": "范围变更记录批准人、增删内容及减项去向；removed_refs含ref/去向/批准人/at，移出REQ不得再由旧任务认领。需求优先可更新PRD与图纸，但不得用缩scope伪装完成或静默删AC。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-scope-drift#01",
        "codist/2026-10-21-scope-drift#02",
        "codist/2026-10-21-scope-drift#06",
        "codist/2026-10-21-scope-drift#09",
        "codist/2026-11-01-m2-executability#12"
      ],
      "acceptance": [
        "AC-74"
      ]
    },
    {
      "req_id": "REQ-75",
      "statement": "新需求默认另出同里程碑新图，现图仅修已有REQ/AC缺陷并计预算。任务支持DRW-id/task形式跨图依赖，未知图/任务、环或未accepted前置不得开工，确保先修再继续由机器判。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-scope-drift#04"
      ],
      "acceptance": [
        "AC-75"
      ]
    },
    {
      "req_id": "REQ-76",
      "statement": "统一预算表默认任务≤60、同任务修复K=2、动工后改图≤3；只有新rev计amend，正文/重签/重跑不计。operator可签事件调整且降额不追溯，督导不得自加预算；到顶BLOCK_AMEND_BUDGET问开新图或调额，不自动放行或自动开图。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-scope-drift#08"
      ],
      "acceptance": [
        "AC-76",
        "AC-123"
      ]
    },
    {
      "req_id": "REQ-77",
      "statement": "历史图纸按注册时PRD的id/rev/hash在registry和账本核对，不要求工作树仍保留该版md；新图纸revision必须钉最新已注册PRD，不能因PRD升版让全部历史图失效。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-21-scope-drift#05",
        "codist/REQUIREMENTS.draft#15"
      ],
      "acceptance": [
        "AC-77"
      ]
    },
    {
      "req_id": "REQ-78",
      "statement": "PRD升版影响面覆盖statement/criterion/verify/acceptance链接/source_refs/glossary/out_of_scope七类；变更REQ/AC与图scope求交，受影响图失效并复验，无交集不受影响，不靠仅比statement遗漏合同变化。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#11",
        "codist/2026-11-01-m2-executability#05"
      ],
      "acceptance": [
        "AC-78"
      ]
    },
    {
      "req_id": "REQ-79",
      "statement": "DSH施工通道可自行新建会话并投递提示，凭据从DSH_HOME的凭据文件按client-connection/browser-session记录键只读入内存；认证/连接/服务端拒绝分码。不得停/重启/另起服务或依赖URL token；真实交付在src主路径，探针不算产品实现。外部宿主至少一条真实只读自检，可留痕跳过，离线夹具不能是唯一证据。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-rev7#02",
        "codist/2026-10-23-rev7#05"
      ],
      "acceptance": [
        "AC-79",
        "AC-130"
      ]
    },
    {
      "req_id": "REQ-80",
      "statement": "里程碑收口L0计算REQ/AC在同里程碑图与任务的覆盖闭包，L1复跑任务证据和AC、阶段具备后要求accepted，L2全绿由validator写milestone.closed，幂等键为milestone/prd_hash/evidence_digest。绑定计算时head，收口后修改须override再重收口。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#01",
        "codist/2026-10-23-closure#02",
        "codist/2026-10-23-closure#03",
        "codist/2026-10-23-closure#04",
        "codist/2026-10-23-closure#05",
        "codist/2026-11-01-m2-executability#04",
        "codist/2026-11-02-architecture#08"
      ],
      "acceptance": [
        "AC-80",
        "AC-124"
      ]
    },
    {
      "req_id": "REQ-81",
      "statement": "manual验收须追加人工判定，记录谁/何时/依据链接，无记录未验证；命令证据按输入、退出码、输出摘要/测试哈希排序计算evidence_digest，只存digest和条数，原文留dispatch；复核必须重跑比摘要，不信旧回执。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#06",
        "codist/2026-10-23-closure#07"
      ],
      "acceptance": [
        "AC-81"
      ]
    },
    {
      "req_id": "REQ-82",
      "statement": "REQ延后须owner/到期条件/去向；AC依赖后续里程碑时在docs/closure/里程碑.json列ac_deferred的ac_id/owner/due_milestone/destination，due必须更晚。显式延后计覆盖不计已验证，到期未验该里程碑收口红，不能永久豁免。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#08",
        "codist/2026-10-23-closure#22"
      ],
      "acceptance": [
        "AC-82"
      ]
    },
    {
      "req_id": "REQ-83",
      "statement": "图纸最后一步为收口并移交，图纸注册产物声明模块/承接图任务/生效revision/capability_ref，不把移交硬编码源码。收口任务未完成不得移交；图可收口由任务/证据/AC与评审债务派生，硬冻结以里程碑收口为准。",
      "origin": "user",
      "source_refs": [
        "codist/2026-10-23-closure#09",
        "codist/2026-11-01-drawing-lifecycle#01"
      ],
      "acceptance": [
        "AC-83"
      ]
    },
    {
      "req_id": "REQ-84",
      "statement": "已收口图可授权重开，记录reason/批准人/capability_ref/范围；仅增repair或fix-only，已受理traces和断言不改，修后再收口，重开计变更预算。已移交模块不得借重开抢回，须operator批准新移交记录。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-drawing-lifecycle#02"
      ],
      "acceptance": [
        "AC-84",
        "AC-125"
      ]
    },
    {
      "req_id": "REQ-85",
      "statement": "命令型证据与验收合同支持声明expect_code，声明时退出码和stderr首行码须同时匹配；未声明只判退出码且收口注明未声明码。以内置码拒绝的入口必须stderr首行code: detail，不许把缺码冒称已验证码。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-drawing-lifecycle#03"
      ],
      "acceptance": [
        "AC-85"
      ]
    },
    {
      "req_id": "REQ-86",
      "statement": "PRD/里程碑/图纸在机器校验后过agent制品评审，reviewer看机器结果并记录逐条意见、结论和授权来源；每版PRD由operator确认，里程碑和图纸可一次授权督导。会话授权不另造强制receipt，结论关闭或转可复核债务。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#11"
      ],
      "acceptance": [
        "AC-86"
      ]
    },
    {
      "req_id": "REQ-87",
      "statement": "每公开错误码/开关/子命令和交付物须回指REQ/AC，或登记infrastructure的owner/理由/回指；存量冻结基线、新增按棘轮判，同owner条数有上限，不准批量把存量全归基础设施逃避需求。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#01",
        "codist/2026-11-01-m2-executability#02"
      ],
      "acceptance": [
        "AC-87"
      ]
    },
    {
      "req_id": "REQ-88",
      "statement": "任务produces/consumes优先由declarations/authority/命令派生，不能派生才显式登记回指REQ；只登记文件/入口/事件/码。DAG判先产后用、闭包内消费、存在生产者和属主、认领REQ有产物；依赖不一致先warning，AC命令按归一化目标集合在认领任务steps真跑。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#01",
        "codist/2026-11-01-m2-executability#10"
      ],
      "acceptance": [
        "AC-88"
      ]
    },
    {
      "req_id": "REQ-89",
      "statement": "scaffold从已注册PRD和已确认里程碑给任务/依赖/交付物/traces草稿，不生成PRD正文；候选在注册口过full require-checks及L0/L1/L2和产物闭包才可落盘，生成器不自行宣布绿，只列缺口。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#06"
      ],
      "acceptance": [
        "AC-89"
      ]
    },
    {
      "req_id": "REQ-90",
      "statement": "evaluate只读显式PRD/图纸/里程碑/基线，不读工作树、不调用生成器；确定性JSON含机器通过率、逐条失败、review.pending，量化机器与人工差距，不作门禁。流程为机器检查→报告→agent评审→人工授权。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-01-m2-executability#07"
      ],
      "acceptance": [
        "AC-90"
      ]
    },
    {
      "req_id": "REQ-91",
      "statement": "PRD注册→已签字注册ARCH→里程碑确认→图纸注册为必经链；ARCH声明组件/层/依赖/数据所有权/扩展点/驱动/ADR并钉PRD，里程碑和图纸pin id/revision/hash，图模块层为子集。minimal也须注册一页并记理由，无ARCH拒下游，合理性归评审。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#01",
        "codist/2026-11-02-architecture#03",
        "codist/2026-11-05-architecture-milestones#01",
        "codist/2026-11-05-architecture-milestones#02"
      ],
      "acceptance": [
        "AC-91"
      ]
    },
    {
      "req_id": "REQ-92",
      "statement": "ARCH现状断言逐项带代码文件/行、migration/依赖或注册产物证据，机器判存在、评审核语义，计划文档不算已实现证据；同时列目标态、差距、迁移切片、旧路径退役点与owner，缺者不得注册。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#02",
        "codist/2026-11-02-architecture#04"
      ],
      "acceptance": [
        "AC-92"
      ]
    },
    {
      "req_id": "REQ-93",
      "statement": "质量属性写可测场景与并发/恢复/规模/确定性预算，驱动有优先级和冲突裁决；未校准预算仅告警。today由检查上下文注入，检查器不得取系统时钟，相同输入含时钟须逐字节相同。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#05"
      ],
      "acceptance": [
        "AC-93"
      ]
    },
    {
      "req_id": "REQ-94",
      "statement": "每现有模块恰映射一个组件和合法层，层规则及存量违反基线带owner/到期；每边界至少一个拒坏图反例。检查器只读注入的事件/registry/旧产物/人工记录，不自己读盘或拿root，新增违反拒绝、存量棘轮偿还。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#06"
      ],
      "acceptance": [
        "AC-94"
      ]
    },
    {
      "req_id": "REQ-95",
      "statement": "高代价/不可逆决策写gap/options/decision/owner/revisit五段ADR且重访条件可证伪；架构评审先核现状再评好坏，每边界反例或无反对意见加理由。升版有影响面，规模债行数是快照、增长拒，逾期留痕不静默改期。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#09"
      ],
      "acceptance": [
        "AC-95"
      ]
    },
    {
      "req_id": "REQ-96",
      "statement": "非专家流程只问≤5个规模/并发/集成/部署运维/未来变化领域问题，给一推荐、至多一备选与成本卡；可全按推荐，不知道则记默认假设及推翻条件。无driver不引pattern，服务化/CQRS/事件溯源须驱动/成本/ADR；minimal≤3组件、无并发、单部署且可复核。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-02-architecture#10"
      ],
      "acceptance": [
        "AC-96"
      ]
    },
    {
      "req_id": "REQ-97",
      "statement": "新契约resolution_by为有序外部属主数组：wiring序BFS首次触达、去重保序且去created_by，声明逐项相等。每跳为链上真实task且有符号，不重复/补猜；外部最多8跳，引用链32视图/16跳，环/超限/未知均block，旧版字符串只读兼容。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-04-multihop#01",
        "codist/2026-11-04-multihop#02",
        "codist/2026-11-04-multihop#03",
        "codist/2026-11-04-multihop#05"
      ],
      "acceptance": [
        "AC-97",
        "AC-126"
      ]
    },
    {
      "req_id": "REQ-98",
      "statement": "ARCH技术选型完整覆盖语言运行时、框架库/开源、前后端/API、存储、部署、扩展点、并发、安全、可观测与配置，每项决定加理由或na加理由，缺项拒。提供设计模板；重设计需解释上一版哪里不好、为何不用及推翻条件。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#03"
      ],
      "acceptance": [
        "AC-98"
      ]
    },
    {
      "req_id": "REQ-99",
      "statement": "建或买逐项登记需求/候选/选择/许可证/维护活跃度/退出成本/被否方案理由，能复用不自行开发，被否方案保留ADR options；机器判字段引用和许可证非空，合理性与维护风险归评审。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#04"
      ],
      "acceptance": [
        "AC-99"
      ]
    },
    {
      "req_id": "REQ-100",
      "statement": "层集合由项目ARCH声明，至少领域和交付层，可扩ui/platform/data；每层有定义/依赖规则/拒绝反例，检查按该集合而非全局六层。codist仍用六层，不能借开放层绕过既有边界。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#05"
      ],
      "acceptance": [
        "AC-100"
      ]
    },
    {
      "req_id": "REQ-101",
      "statement": "ARCH确认由operator或获授权supervisor签字；代签需capability_ref、理由和来源，未签/无来源等同未签且拒注册。确认不进arch_hash，重签不改变内容；可追溯谁、凭什么、何时。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#06"
      ],
      "acceptance": [
        "AC-101",
        "AC-127"
      ]
    },
    {
      "req_id": "REQ-102",
      "statement": "ARCH回滚为新revision加rollback_of、签字、理由和影响面，复用arch.registered不另造事件；注册内容快照可离线重建正文，索引重建不删引用快照。stale看最新内容hash而非rev，回滚同内容旧pin不stale，失败版本pin按影响面处理。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#07"
      ],
      "acceptance": [
        "AC-102"
      ]
    },
    {
      "req_id": "REQ-103",
      "statement": "影响记录绑定prd_rev/arch_rev对，最新一条生效不叠加，none/minor/major三级、缺记录按major；字段含受影响组件模块里程碑图、diff证据、理由、decided_by、能力引用和at。机器候选集可加宽不可删，引用确定性diff；按生效点棘轮，不判影响大小。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#08"
      ],
      "acceptance": [
        "AC-103",
        "AC-128"
      ]
    },
    {
      "req_id": "REQ-104",
      "statement": "none不阻不重钉，minor仅受影响集合重确认/重钉，major除已关闭未重开图外全阻里程碑/图纸/派工/收口；PRD/ARCH注册不受阻。解除仅新PRD+ARCH非major、PRD新rev revert_of、再升PRD非major或operator有scope/到期独立任务豁免；豁免不清全局hold，完工受影响立复验债。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#09"
      ],
      "acceptance": [
        "AC-104",
        "AC-129"
      ]
    },
    {
      "req_id": "REQ-105",
      "statement": "里程碑架构门核已注册且生效ARCH pin、无hold、图纸模块层子集及里程碑REQ图覆盖L0；切分粒度、组件边界、迁移切片和目标一致性由agent评审，不做架构好坏机器判定。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#10"
      ],
      "acceptance": [
        "AC-105"
      ]
    },
    {
      "req_id": "REQ-106",
      "statement": "里程碑接受平均完成X%或目标个数，记录个数推导依据；X%不是每个里程碑硬指标，默认基数REQ/AC数，工作量法须来源。保同组件首次交付不拆、after全序、草案记理由，scale_hint连ARCH引用进入plan-milestones@2。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#11"
      ],
      "acceptance": [
        "AC-106"
      ]
    },
    {
      "req_id": "REQ-107",
      "statement": "未评审制品注册须有可枚举placeholder的reason/target_milestone/prompt/created_by/at，门判占位或评审二选一。固定提示回stdout当前会话，以kind=review且affects_current=true的note唤醒督导，不增DSH send/新会话；历史评审债务列owner/到期和可读条数。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#12"
      ],
      "acceptance": [
        "AC-107"
      ]
    },
    {
      "req_id": "REQ-108",
      "statement": "新契约arch@3、plan-milestones@2、impact@1、placeholder@1版本化；回滚复用架构注册，影响面/占位先作产物不新增事件。每新门有闭集码、具体fix和断言内容的收据及至少一变异测试；测试含回滚、占位、扩层、缺签及生效前后。",
      "origin": "user",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#13",
        "codist/2026-11-05-architecture-milestones#14"
      ],
      "acceptance": [
        "AC-108"
      ]
    }
  ],
  "acceptance": [
    {
      "ac_id": "AC-01",
      "criterion": "同一事件序列重复fold得到相同状态；删除快照后与全量回放相等；查询前后事件和注册产物字节不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_event_truth -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-02",
      "criterion": "有效封套链哈希一致；跳号、错误UUID、非法actor/object、错误prev_hash及额外payload时间戳被拒；签名时间例外被接受。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_envelope -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-03",
      "criterion": "基础事件与已登记扩展均可解析，未知类型被拒；finding只随review.received摄入，轮次仅由dispatch.requested/ended表达。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_event_catalog -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-04",
      "criterion": "worker/reviewer/validator越权均拒绝且留痕；重复恢复同一不一致状态仅一条system.recovered，worker自报不能冒充系统恢复。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_capabilities -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-05",
      "criterion": "未提交、仓库外或摘要不符的引用被拒；超4KB不落账；完整报告可按路径哈希复核，事件无日志正文。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_external_evidence -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-06",
      "criterion": "tasks与SQL返回相同任务状态和依赖，退出后无数据库文件；写SQL拒绝且事件、图纸、current_task均未改。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_queries -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-07",
      "criterion": "两种90%边界均写前切段；单条跨上限不截断；空段重复轮转无新段；归档摘要、连续seq与新首条prev_hash正确。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_rotation -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-08",
      "criterion": "删缓存静默重建不增恢复事件；篡改现存HEAD触发全量复核和一条恢复事实；热查询不打开归档，不可恢复损坏明确阻塞。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_cache_recovery -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-09",
      "criterion": "注册、图纸、里程碑、进度在切段前后读到相同历史事实；缺段、重名和乱序显式报错，不返回部分成功结果。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_history_reader -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-10",
      "criterion": "对prd/drawing/milestones/plan注入三类损坏，均退出2并在stderr首行给码、无traceback，账本字节不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_corruption_exit -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-11",
      "criterion": "不同根路径与换行环境的同内容哈希相等，重签不改哈希；绝对路径和裸解释器命令被拒，证据原字节改变则哈希改变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_portability -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-12",
      "criterion": "两个合格环境派生相同任务；非法配置拒启动；解释器覆盖仅执行时生效；shell元字符拒绝，账本报告无凭据与真实解释器绝对路径。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_runtime_config -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-13",
      "criterion": "缺依赖、凭据和可写目录分别报对应不可用；同键kind变化仍可读；形状错误判红且任何输出无秘密值。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_doctor_environment -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-14",
      "criterion": "隔离环境可编辑安装后可从项目目录调用工具；卸载后package_installed为假、重装为真，跨平台不依赖专用shell启动器。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_installation -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-15",
      "criterion": "两请求基于同head竞争，仅一方直接提交、另一方重验或拒；崩溃释放锁，worker不append，锁内无子进程与全链回放。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_head_cas -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-16",
      "criterion": "三个提交边界注入崩溃：事件前无注册事实，事件后可恢复索引并读回相同内容；重放无重复事件，有引用快照不可清理。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_registration_commit -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-17",
      "criterion": "父任务completed未accepted时子任务不激活；清账后才派子任务；所有pending组合均有候选或具体原因，worker不能自行挑任务。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_serial_flow -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-18",
      "criterion": "遍历转移表，有效成功、非法来源拒；旧commit或缺证据不能completed，pending dispute不能accepted，重复事实不改变既有证据。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_state_machine -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-19",
      "criterion": "通道失败、评审超时及退避期间保留任务原态并可重试；超预算只升级通知，不产生伪造accepted/skipped或无授权阻塞。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_stalled -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-20",
      "criterion": "注入时钟核对预算与退避边界；due/stalled一致，第7次不在同预算窗执行，换道不重置合同或丢commit，不用真实sleep。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_retry_budget -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-21",
      "criterion": "逐一触发阻塞并核对解除证据；未知码、账本错误当task阻塞及缺建议/默认处置均拒；条件不满足仍停等。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_blocking_codes -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-22",
      "criterion": "注入时钟和inbox核对顺序、单tick单动作、心跳及失联降级；空转事件数不增，无变化轮询不打开事件正文。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_tick -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-23",
      "criterion": "删出口、删兜底、自动accepted、互等阻塞和无界重试各命中E_FLOW_DEAD_END；有效表离线通过。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_flow_dead_ends -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-24",
      "criterion": "29分钟内重复升级不刷屏，30分钟后可再报；升级前后状态相同，健康报告显示三种目标越界证据。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_escalation -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-25",
      "criterion": "当前note在5秒内接手且不自动停worker；显式停止在step边界执行；旧rev未关note可查，超长或无理由关闭拒绝。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_notes -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-26",
      "criterion": "正常、超时、认证/过载/崩溃均追溯到不可变提示与输出摘要；重派id不同，墙钟耗时可复算，账本无完整prompt。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_dispatch -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-27",
      "criterion": "故障组合按优先级展开且一次一路；首个有效报告后停止回退，0/1/多通道分别拒启动/降级/正常，探测不调用模型。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_channels -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-28",
      "criterion": "假judge离线驱动完整轮；非法decision/越权请求拒且不直接append；换agent通道不改变调度与能力判据。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_supervisor -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-29",
      "criterion": "交接改变session但tick连续；摘要快照和证据足以复核决定；不冒充loop重启，过大原文外置。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_handover -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-30",
      "criterion": "机械可筛的争议不调模型；自查反驳进入BLOCK_VERDICT_CONFLICT；单通道可用，超时upheld且原报告字节不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_disputes -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-31",
      "criterion": "合法三遍通过；乱序、漏遍、跨pass写finding、越权写或缺本遍字段均拒；完整快速评审不因时长短拒绝。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_three_pass_review -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-32",
      "criterion": "删md后可相同重建；改JSONL字节则report_hash变；重复fid、seq空洞、包不符和范围外locus拒且不产review.json。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_review_report -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-33",
      "criterion": "三个边界案例核对提示词与判级；无证据p0/p1、无改法p3无效；p2/p3可accepted但p2仍留可查债务。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_severity -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-34",
      "criterion": "缺失/未确认触发BLOCK_CONFIRM_REQUIRED，未知rule拒；已开评审继续用旧hash，新评审才用新确认版本。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_architecture_discipline -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-35",
      "criterion": "四组diff分别越界、禁改、删测试、改相邻API，漏报或严重度不足均命中对应码。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_blast_radius -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-36",
      "criterion": "17类报告缺陷各命中本码与具体fix；未知分类、错误counts和带p0/p1却无finding的verdict均拒绝。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_review_validation -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-37",
      "criterion": "p2未关项目收口拒、显式override可复核；p3可查选修并resolved，图纸收口无归宿p3报缺口。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_review_debt -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-38",
      "criterion": "改行号/根目录/时间指纹相等，改code/path/symbol指纹变；重复finding关联前轮并唤醒督导。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_fingerprint -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-39",
      "criterion": "包含全部REQ/AC且当前任务与同图后续任务分档正确；无代码块、无快照时间行；重复生成相等，改输入后check报过期。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_planning.ContractTests.test_progress -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-40",
      "criterion": "未注册输入、缺确认、重复/遗漏REQ、循环after均拒；M2排M10前，首图milestone匹配；仅改排期保持PRD内容哈希和签名不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_planning.ContractTests.test_milestones -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-41",
      "criterion": "四类项目写入正确文件，未知项目先询问；重复注入仅一块，旧用户正文逐字保留；块含版本digest，doctor摘要能解释选址。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_onboarding.ContractTests.test_rule_injection -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-42",
      "criterion": "工具升版、块内改字、无块或未确认分别判STALE/DRIFT/MISSING；无授权不启动，有授权放行但持续显示例外，补齐后清除提示。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_onboarding.ContractTests.test_rule_status -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-43",
      "criterion": "统计五片及路由行数、定位契约唯一源；删一skill所用flag触发SKILL_DRIFT；路由阶段不符触发ROUTE_MISMATCH。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_onboarding.ContractTests.test_skill_delivery -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-44",
      "criterion": "覆盖空项目至图纸阶段，每次输出唯一动作及完整缺件列表；重复输出相同，任何事件或索引均未改。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_onboarding.ContractTests.test_next_action -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-45",
      "criterion": "漏锚点、虚构REQ、target不存在和缺回指均拒；源/PRD未决集合差一条拒；合法未决不拦PRD，但图纸命中相关REQ却无assumes拒。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_source_coverage -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-46",
      "criterion": "删锚点、整体替换或降级时sources check拒；四段完整且正文保留的retired可审计；worker提缺口无源写入。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_source_retention -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-47",
      "criterion": "只改节内一条规范句保留标题，旧基线应报漂移；重判后摘要与行区间更新，未改章节字节不动。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_anchor_digest -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-48",
      "criterion": "混合Markdown夹具切分顺序与排除规则准确；漏条、错误摘要、成环merged与无主豁免拒；高密度节不可整体豁免，sources节级口径不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_claims -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-49",
      "criterion": "不同标点空白同义字面结构重复拒；同源同命令拒；0.9阈值共享源进sidecar但不阻，非共享源不凭相似度拦截。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_prd.ContractTests.test_duplicates -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-50",
      "criterion": "用含独立决定和相互耦合需求的样例生成候选；逐条记录split/merge/keep与理由，缺结论不得宣称评审完成。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "用含独立决定和相互耦合需求的样例生成候选；逐条记录split/merge/keep与理由，缺结论不得宣称评审完成。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-51",
      "criterion": "评审样例含越层及超规模需求，逐条有rule、结论与处置；不存在引用机器警告但不自动替用户改需求。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "评审样例含越层及超规模需求，逐条有rule、结论与处置；不存在引用机器警告但不自动替用户改需求。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-52",
      "criterion": "含隐藏适配器与事务边界的样例均列归宿；删一项图纸兑现关系后缺口可见，评审结论不能标完成。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "含隐藏适配器与事务边界的样例均列归宿；删一项图纸兑现关系后缺口可见，评审结论不能标完成。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-53",
      "criterion": "核对独立复核输入声明与按锚点排序的差异，每项有处理理由；缺复核、晚于注册或未处置差异不能登记完成。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "核对独立复核输入声明与按锚点排序的差异，每项有处理理由；缺复核、晚于注册或未处置差异不能登记完成。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-54",
      "criterion": "合法七段可解析；缺定义、重复term、无来源或使用未定义词均拒；改定义改变prd_hash但不冒称需求验收摘要也改变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_prd.ContractTests.test_glossary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-55",
      "criterion": "引用未知事件、谓词、码、错误规模和不存在测试均逐条警告但不拒注册；结构字段缺失仍拒，后续补实现后不可达警告消失。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_prd.ContractTests.test_prd_consistency -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-56",
      "criterion": "同一不存在的验收命令：PRD可注册且警告，出图与收口各被拒；补齐目标后两处均能继续，测试验证消费者真实调用严格门。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_prd.ContractTests.test_strict_ac_reachability -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-57",
      "criterion": "BOM、重复围栏、错误schema、同rev改写均拒；只改正文不改内容hash；list不写盘、full失败不产生JSON或注册事件，重复合法注册幂等。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_drawing_contract -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-58",
      "criterion": "scope漏REQ/AC、trace越界、跨里程碑认领和删任务后未覆盖分别拒绝；合法分图不要求首图覆盖全部PRD。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_drawing_scope -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-59",
      "criterion": "缺交付物、空禁区、machine绑外任务run、evidence漏run、空fail和跳步编号均拒；纯退出0壳命令不能代替断言输入输出。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_task_contract -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-60",
      "criterion": "逐个触发器缺声明拒，na无理由拒，重复authority与禁层依赖拒；未触发的关注点不强迫编内容。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_declarations -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-61",
      "criterion": "悬空边、无负例、孤儿能力、多个集成或集成不在最后均拒；合法小图无集成任务可过，入口e2e确实调用产品入口。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_wiring -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-62",
      "criterion": "依赖倒置、未知创建者、自依赖谓词、虚构PRD版、无入口命令、未走接线和不匹配e2e各拒；有效闭包可执行。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_drawing_relations -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-63",
      "criterion": "red退出0触发E_RED_EXPECT_ZERO，缺expect触发E_RED_NO_EXPECT；非零但原因不符仍拒，原因符合的红收据与green收据可分别复核。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_red_receipts -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-64",
      "criterion": "四谓词合法对象可判；未知谓词、畸形参数、虚构版本与任务自证拒绝，前置里程碑未确认不能开工。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_prerequisites -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-65",
      "criterion": "缺干跑、晚于确认和未处置缺口分别拒；有效记录逐条映射任务及判据，不修改实现，语义正确性留评审。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "缺干跑、晚于确认和未处置缺口分别拒；有效记录逐条映射任务及判据，不修改实现，语义正确性留评审。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-66",
      "criterion": "已有实现样例经baseline交付证据；缺实现新增不冒称baseline，baseline无评审不能accepted，起点与目标可对照。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_baseline_task -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-67",
      "criterion": "359→跨400一次可完整写但下次不得增加；360行文件与54条任务不再追加新职责；存量超限增长拒，未改存量不迫全仓重构。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_ceilings -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-68",
      "criterion": "增加一必填字段而未认领时拒；补真实REQ/AC及反向字段映射后通过；引用不存在REQ仍拒。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_field_requirements -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-69",
      "criterion": "forced等未登记键拒；新增声明三件缺一不注册；缺五段裁决或八问任一引用拒，已裁缺口只引用或反驳原记录。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_closed_declarations -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-70",
      "criterion": "仅引用authority不能取得写权；测试前缀解析归正确模块；仓库级文件缺OWNERS/理由拒；两图不能同时声明同一模块写权。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_ownership -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-71",
      "criterion": "纯import改名在声明内通过；同文件混入赋值、调用或其他语句即判越界，不可用import_only掩盖行为修改。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_import_only -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-72",
      "criterion": "合法增修任务生成新rev且旧产物保留；非法差集无产物；三类finding分别流向原任务修、增repair、需求升级，工具不自动造设计内容。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_amend -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-73",
      "criterion": "删或改accepted任务任一冻结字段均拒，缩scope漏其引用亦拒；未派发任务可改；升版同id保留历史状态证据。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_accepted_freeze -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-74",
      "criterion": "删REQ无去向/批准记录拒；记录齐但旧任务继续认领已移出REQ拒；已受理引用仍受冻结保护，变更前后范围差异可查询。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_scope_change -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-75",
      "criterion": "新图修复未accepted时旧图下游保持等待，受理后可继续；未知跨图引用和跨图环均拒，不靠督导口头记顺序。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_cross_drawing_dependencies -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-76",
      "criterion": "动工前改版不扣amend，动工后仅新rev计数；调低不使既有合法改动非法；超额阻塞且operator答复可追溯，督导自提自批拒。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_amend_budget -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-77",
      "criterion": "工作树PRD升版后旧注册图仍能查原pin，新图钉旧PRD拒；历史hash与账本不符仍拒，不能用只读兼容放过篡改。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_historical_prd -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-78",
      "criterion": "七类各单独修改均产生正确影响面；命中scope图失效，无交集图保持有效，术语或不做范围变化不能返回虚假空影响。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_prd_impact -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-79",
      "criterion": "通道可新建会话投递并获得结果；三类失败准确分码且输出无秘密；不调用重启服务，不把只在tests的探针算已交付。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_dsh_session -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-80",
      "criterion": "漏REQ、AC未被同图任务认领、证据失败和缺accepted分别拒；同证据重复收口只一事件；收口后未经override修改拒，head变化不能提交旧digest。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_milestone_close -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-81",
      "criterion": "删manual记录即拒；重跑同输入得到相同digest，改变退出码/输出使digest不同；无默认通过，事件不塞原始输出。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_closure_manual -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-82",
      "criterion": "删REQ延后或一条ac_deferred记录即L0红；同/更早due拒；记录齐只计覆盖，到期仍无验证时收口拒。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_closure_deferred -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-83",
      "criterion": "移交前收口任务未完成即拒，完成后读注册数据得到唯一新属主；改移交不需修改源码常量，范围内AC或p1/p2未清不能称可收口。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_drawing_handover -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-84",
      "criterion": "无授权、超范围、改accepted断言或抢回模块均拒；有效重开扣预算且只加修复，完成后可重新收口并追溯两次事实。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_drawing_reopen -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-85",
      "criterion": "正确退出码但错误stderr码拒；正确两者通过；无声明仅记未声明码而不伪造匹配；内置拒绝码不只打印stdout。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_evidence_codes -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-86",
      "criterion": "评审记录先列机器结果再给语义意见；确认来源可回会话；PRD不使用无限代签，未解决意见有owner到期而非静默消失。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "评审记录先列机器结果再给语义意见；确认来源可回会话；PRD不使用无限代签，未解决意见有owner到期而非静默消失。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-87",
      "criterion": "新增未认领开关或码即拒；有合法回指可过；同owner超上限拒；未改基线不强迫一次全登记。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_public_trace -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-88",
      "criterion": "先消费后生产、无生产者、无主产物、认领无交付及AC步骤换无关测试均拒；仅声明依赖差异先警告，等价unittest目标写法可匹配。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_product_closure -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-89",
      "criterion": "缺注册或确认拒生成候选；坏骨架不能绕过full门落注册产物；有效草稿可追溯输入，未生成或篡改PRD正文。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_scaffold -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-90",
      "criterion": "同输入重复输出字节相同，工作树无关文件变化不影响结果；失败有定位、机器判不了项进pending，评估不会写注册或代替授权。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_planning.ContractTests.test_evaluate -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-91",
      "criterion": "无ARCH或仅未注册文本时里程碑与图纸均拒；pin三方hash、版本和子集不符拒；合法minimal仍产生可查注册事实。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_stage -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-92",
      "criterion": "虚构文件行或仅计划声称已实现拒；没有差距/退役/owner拒；新项目明确空现状并给目标迁移，不能虚构存量模块。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_evidence -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-93",
      "criterion": "未校准预算越界只告警不阻；改宿主时钟而注入today不变时结果相同，缺场景或优先级有明确缺口。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_drivers -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-94",
      "criterion": "漏映射、重复映射和未知层拒；新增检查器直接读盘可被静态反例检出；已登记存量不全仓返工，每边界有可运行反例。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_mapping -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-95",
      "criterion": "逐项核对ADR五段、反例与证据检查；缺失或不可核对有处置，逾期保留历史与理由，不直接覆盖到期记录。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "逐项核对ADR五段、反例与证据检查；缺失或不可核对有处置，逾期保留历史与理由，不直接覆盖到期记录。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-96",
      "criterion": "样例会话不问用户要什么架构，问题不超5；不知道时有推荐、成本、假设与推翻条件；不满足minimal的项目不走豁免。",
      "verify": {
        "kind": "manual",
        "steps": [
          "取得已通过机器检查的输入制品与完整讨论来源；按本条criterion逐项核对。",
          "样例会话不问用户要什么架构，问题不超5；不知道时有推荐、成本、假设与推翻条件；不满足minimal的项目不走豁免。",
          "在评审记录逐条写依据、结论、处置与授权来源；未通过项只能关闭或立owner及到期条件的欠账，不记默认通过。"
        ]
      }
    },
    {
      "ac_id": "AC-97",
      "criterion": "三至七属主链按BFS通过；漏/多/乱序/重复/created_by混入、未知或第9跳均拒；引用最终新契约仍逐跳校验，不按集合放行。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_multihop -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-98",
      "criterion": "删任一设计维度或na理由即拒；完整项能登记，模板各维度齐；选型适合性留评审，上一版取舍有可追溯解释。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_technology_choices -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-99",
      "criterion": "缺许可证或被否理由拒登记，引用候选可核对；评审解释复用与自研成本，不以删除备选逃避取舍。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_reuse -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-100",
      "criterion": "外部项目合法ui层可过，缺定义/依赖/反例拒；未知层和禁依赖拒，codist样例仍保持原六层约束。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_project_layers -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-101",
      "criterion": "未签、无能力引用/理由/来源的代签均拒；合法operator或代签通过，改变签字时间而内容不变时arch_hash不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_signature -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-102",
      "criterion": "回滚新rev合法且可离线恢复正文；原地回退拒；回到同内容时旧pin不报stale，失败内容pin有处置记录而非静默保留。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_rollback -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-103",
      "criterion": "缺记录得major，两条记录只最新生效；删机器候选对象拒，人加宽可过；旧图生效前豁免至升版，记录diff输入可重算。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_impact_records -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-104",
      "criterion": "三档×四通道×制品的正反例验证阻塞范围；独立任务只放本scope、到期失效且全局hold仍可查；PRD/ARCH在hold期间仍能注册修复它。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_impact_holds -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-105",
      "criterion": "缺ARCH、hash不符、hold、越层模块与收口覆盖缺口各拒；纯语义切分意见进评审，不被机器伪装为已验证合理。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_planning.ContractTests.test_milestone_arch_gate -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-106",
      "criterion": "给百分比与个数两种输入均可重算目标数；不同规模里程碑不因未恰好X%拒；缺估算基数来源有缺口，草案和产物scale_hint一致。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_planning.ContractTests.test_milestone_scale -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-107",
      "criterion": "缺占位与评审双空拒；占位字段缺一拒；有效占位输出固定提示、产生规定note但不新开会话，历史债务可逐条枚举与计数。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_review_placeholder -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-108",
      "criterion": "版本旧新兼容规则可测；逐门删判据函数后本码消失，恢复后反例命中码；三档四通道各制品正反例和附加矩阵有内容断言，不只exit0。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_gate_versions -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-109",
      "criterion": "把派生current或状态投影改成与流水不同再重建，结果必须以流水为准，任何查询均不能将篡改投影回写事件。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_event_truth_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-110",
      "criterion": "修改历史payload一字节且不改hash，全链验证必须定位损坏序号；只删缓存不被误判成链篡改。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_envelope_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-111",
      "criterion": "模拟轮转各步骤失败，不能丢事件或重复seq；恢复后完整历史与未轮转逻辑流一致，空段强制轮转不制造归档。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_rotation_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-112",
      "criterion": "判据计算后有另一写者推进head，旧收口digest必须CAS失败；锁持有期间探针确认不执行外部命令。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_head_cas_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-113",
      "criterion": "注册事件提交后删registry与OWNERS索引，工具可用保留快照和事件重建；有事件引用的快照不能被恢复命令清掉。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_ledger.ContractTests.test_registration_commit_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-114",
      "criterion": "评审预算耗尽且没有合法豁免时，不能生成accepted；旧轮completed的commit不能让新轮任务完成。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_state_machine_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-115",
      "criterion": "无授权的人工豁免和无证解除事件被拒；阻塞仍可查询，自动退避不把人答问题静默清掉。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_flow.ContractTests.test_blocking_codes_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-116",
      "criterion": "每个公开错误码都有可单独触发的fixture与可粘贴fix；只打印PASS但不生成一致counts/verdict的伪报告不得通过。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_review.ContractTests.test_review_validation_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-117",
      "criterion": "从coverage移走一锚点并同时删对应REQ，机械索引与已有基线仍必须发现遗漏，不能因两侧同时删而转绿。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_source_coverage_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-118",
      "criterion": "把已判prd源降成未决或用新文件少锚点替换，基线拒且原始记录保留；retired缺by或at也拒绝。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_source_retention_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-119",
      "criterion": "围栏样例中的规范词不生成claim，嵌套列表与表格数据行生成claim；改正文摘要但不重判必须拒绝旧判定。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_sources.ContractTests.test_claims_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-120",
      "criterion": "两条不同需求只共享一个锚点且命令集合不相等不因共享来源硬拒；近似候选的keep处置需理由。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_prd.ContractTests.test_duplicates_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-121",
      "criterion": "机器块合法但确认摘要陈旧时full拒且不写注册表；正文更名不触发同revision内容改写错误。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_drawing_contract_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-122",
      "criterion": "把accepted任务从新版本删除或只放宽一条断言，均触发受理冻结拒绝；不能用scope调整洗掉过去证据。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_accepted_freeze_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-123",
      "criterion": "预算3降2时已发生第3次仍合法，但下一次被拒；重新签名与重复校验不耗额，督导自发grant不能加预算。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_change.ContractTests.test_amend_budget_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-124",
      "criterion": "六组变异逐个摘覆盖、改AC命令、改退出码、删manual记录、收口后改版、重复同证据；前五拒而最后幂等，还须拒删ac_deferred。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_milestone_close_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-125",
      "criterion": "图已移交后在未获operator收回授权下重开，原图仍不能写承接模块；普通repair授权不隐含扩权。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_closure.ContractTests.test_drawing_reopen_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-126",
      "criterion": "将有序声明改成同元素不同顺序、注入引用环或超过32视图/16引用跳均拒，绝不回退旧契约绕过逐跳检查。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_drawing.ContractTests.test_multihop_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-127",
      "criterion": "supervisor代签只补by/at却无授权来源拒，修改confirmation后内容hash保持稳定，不能把签名事实当架构改动。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_arch_signature_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-128",
      "criterion": "候选diff显示模块删除且已被图引用，人不得缩掉该图；同一对追加none替换major只在完整记录合法时生效。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_impact_records_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-129",
      "criterion": "已关闭未重开图可豁免major但必须立复验债，随后reopen立即失去豁免；任务豁免到期不影响PRD/ARCH注册解除阻塞。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_architecture.ContractTests.test_impact_holds_boundary -v",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-130",
      "criterion": "对当前真实宿主运行只读自检并记录命令/退出码/结果；若跳过须明确原因、owner与后续归宿，不得把离线夹具通过冒称真实连接已验证。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m unittest tests.test_codist_runtime.ContractTests.test_dsh_session_boundary -v",
        "expect_exit": 0
      }
    }
  ],
  "out_of_scope": [
    {
      "item": "成本/token/usage/自报耗时采集与计价报表",
      "reason": "REQUIREMENTS暂缓节明确不做，尤其三通道usage解析不纳入当前承诺。"
    },
    {
      "item": "持久数据库真值、可写状态表、进程级插件/外挂判据服务",
      "reason": "唯一事件流和单物理写者边界；只读查询在内存运行，不另造真值。"
    },
    {
      "item": "UML编辑器、自动替用户作架构决策、机器判设计好坏",
      "reason": "架构是结构化制品与候选模板，合理性由评审与用户判断。"
    },
    {
      "item": "向量或模型自动判重、步骤级产物账、符号/配置产物类别",
      "reason": "讨论明确不做；本版采用确定性候选与任务级文件/入口/事件/错误码闭包。"
    },
    {
      "item": "prd@3 capabilities与子句编号、完整术语使用侧新判据",
      "reason": "讨论明确暂缓，不能将下一版探索当当前必填schema。"
    },
    {
      "item": "两类skip、task.resumed与静态skipped依赖处置的未签细则",
      "reason": "2026-10-21-skip明确五条待签；本版Q-01保留待确认，不将提案当已裁决。"
    },
    {
      "item": "复制原项目图号、commit、rev18自举点和特定会话授权",
      "reason": "它们是历史执行证据或原项目计划，不是本空项目授权；本轮只注册新PRD首版。"
    },
    {
      "item": "占位主动开DSH会话、PRD原地回滚、未校准预算硬门",
      "reason": "最新架构记录明确排除；占位回当前会话、PRD回滚走新revision及revert_of，预算校准前只告警。"
    }
  ],
  "undecided": [],
  "constraints": [
    "需求唯一输入为reqdiscuss/codist的27份Markdown；不读取原项目答案、不把开发规则自动算成产品来源。",
    "本PRD为全新项目revision1，历史编号仅在来源引用中保留；正文与机器块冲突时机器块为合同。",
    "每个新门必须有码、具体fix、内容断言和正反例；注册不代表产品功能已经实现。",
    "后续施工验收命令使用{python}占位；本轮不创建产品测试或执行未来产品验收，不把空测试通过当完成。",
    "历史schema兼容按来源要求保留，只读旧契约不允许绕过新注册门。"
  ],
  "open_questions": [
    {
      "q_id": "Q-01",
      "question": "2026-10-21-skip仍标五条待签：是否正式采纳superseded/deferred、task.resumed、不插队及拒依赖skipped？未签前本版不承诺这组细则，保留八态与accepted依赖和显式等待诊断。",
      "blocking": false
    }
  ],
  "sources": [
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-decisions.md",
      "sha256": "7fadf8d913ee7dc59dcaf377233e737387381d076fdba6e53fbf8871b2baf9b5"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-delivery.md",
      "sha256": "cde29002c35473c7c34c540a726ca7229f2979d845282ee24c482bfd623c487f"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-milestones.md",
      "sha256": "d0200bc587862b9e33db8e363548067c9adb8bf7875df3595ea31f9da27ce3ef"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-progress-report.md",
      "sha256": "41d6b2daa1c078860fa96fe1a61c0041e6b93a236bea488b270c81b6ee29a334"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-repair.md",
      "sha256": "8672a812fa9d8d0459db5475f80d31412705b324b0f9744d23ad836dd7ea8755"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-rule-injection.md",
      "sha256": "54d57aac5a257affaa4e57dec09fd12b10a181f913ed9244bbf591937fb010a3"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-rulings.md",
      "sha256": "31b135dc813a7bc588e980aac77244791e6038e0fead739650ac7843291419d6"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-scope-drift.md",
      "sha256": "c22eae42fba8c79bf634c6c8624fa2da59fe8863e00930a5aba135eb04ddd1b8"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-skip.md",
      "sha256": "97b642f2244b813b4ccac054ed5392976d3fba3658b0478df6a76f0d9d52e18f"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-supervisor.md",
      "sha256": "020921fddfbc6a6cd930b9968c8ebc763a634778266fcdd761104bc21dd65e4b"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-21-traceability.md",
      "sha256": "96ef756224fac894b2f14af4f90aa1c4319cb16af7fc5689f292b9cb8cfd1f00"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-22-drawing-refine.md",
      "sha256": "7fad398960944225d2f5501411071f741306c8d4ccd624aa4e9af598a5033eed"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-22-requirement-consistency.md",
      "sha256": "3d8b1f31151a26688bf51ea156b7ffe4bb84598414894ad0ac2eaf9c7d371ea1"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-22-review-round2.md",
      "sha256": "6aa4c03aebc19c80a06159888534ef0490613c24ee135ddc8dc84361ff39dee8"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-23-closure.md",
      "sha256": "3519510d3175bc079016562fd74831768987a603b207cf88bd184a4d7441bcd4"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-10-23-rev7.md",
      "sha256": "d1d3f2e5a34f7ba2e455a117f76cca2aa73c7c492722c250ba78911dd1bd0268"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-01-drawing-lifecycle.md",
      "sha256": "d3f4a20ac58d369ba8588cf69a492a5964d96685db96aa56e5cba81913661669"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-01-glossary.md",
      "sha256": "a86be88fe5594b590197ed1c723c84a700a46a2482e6ce42640056575a21c155"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-01-m2-executability.md",
      "sha256": "cbeb4fd12c4f8046ebc6d8a840d625c60fe4583328b33bf77472eb2946392da3"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-02-architecture.md",
      "sha256": "d52ade370d35cf35d91f10baca000294c4c126e0dc1b06fa9541adbbf18f4823"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-02-prd-validation.md",
      "sha256": "d71e311f28846ccc72a83fac0f8978c79a9589f186730e1c58a19908c2eb7cd8"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-04-multihop.md",
      "sha256": "af630a4111398148458cc848df99c24ce8f61c86f17931f6c4ac0999cddf07be"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/2026-11-05-architecture-milestones.md",
      "sha256": "a2ef2087445993227dac6cf540feb0524dcaae155c96667118e726226639e6f9"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/DRAWING.draft.md",
      "sha256": "8c91ab57b18163b9b3ba39b7a9d307c0c80057fc28010da6983df7dbf9033b62"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/FLOW.draft.md",
      "sha256": "abcc0d48d40303e8745e3440a9fa1685462016129bb274507cbbadc0072684d8"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/REQUIREMENTS.draft.md",
      "sha256": "5a708969eb8ee8e957af61c498f06442402b6e01ec8393db6016b5206c371523"
    },
    {
      "kind": "conversation",
      "ref": "reqdiscuss/codist/REVIEW.draft.md",
      "sha256": "424cbe3ed1ff732fa58e5c9d1c840598122cbdcdd03e93814486770ffbec7eba"
    }
  ],
  "glossary": [
    {
      "term": "ledger",
      "definition": "追加式事件流水，唯一运行事实源",
      "writer": "持OS锁的工具写入口",
      "when": "动作通过权限与判据之后",
      "fields": "current/归档段；事件固定11字段",
      "empty_state": "空项目没有已发生事件",
      "source_refs": [
        "codist/REQUIREMENTS.draft#06"
      ]
    },
    {
      "term": "HEAD",
      "definition": "段边界的可重建索引，不是真值",
      "writer": "账本工具",
      "when": "轮转与缓存重建时",
      "fields": "seg/first_seq/last_seq/head_hash/snapshot_seq",
      "empty_state": "缺失为冷启动重建，不是损坏",
      "source_refs": [
        "codist/REQUIREMENTS.draft#13"
      ]
    },
    {
      "term": "snapshot",
      "definition": "折叠到某seq的可删缓存",
      "writer": "账本工具",
      "when": "切段与缓存重建时",
      "fields": "seq及fold缓存和链摘要",
      "empty_state": "不存在时全量回放",
      "source_refs": [
        "codist/REQUIREMENTS.draft#13"
      ]
    },
    {
      "term": "archive",
      "definition": "旧段只读归档，永不自动删除",
      "writer": "轮转工具",
      "when": "达到高水位切段时",
      "fields": "段文件与索引seq/bytes/sha256",
      "empty_state": "无旧段时为空集合",
      "source_refs": [
        "codist/REQUIREMENTS.draft#13"
      ]
    },
    {
      "term": "segment",
      "definition": "事件流物理段，seq跨段不重置",
      "writer": "账本工具",
      "when": "轮转时创建",
      "fields": "活动current及归档段号/边界哈希",
      "empty_state": "空current允许幂等轮转",
      "source_refs": [
        "codist/2026-10-22-review-round2#05"
      ]
    },
    {
      "term": "fold",
      "definition": "由事件重放派生状态的函数",
      "writer": "确定性代码",
      "when": "查询和调度时",
      "fields": "任务状态/current/进度/债务",
      "empty_state": "无激活事件时无current",
      "source_refs": [
        "codist/REQUIREMENTS.draft#01"
      ]
    },
    {
      "term": "PRD",
      "definition": "说明要什么、验收与不做范围的签名需求制品",
      "writer": "需求agent拟稿，operator确认，校验器注册",
      "when": "来源显式判定与检查后",
      "fields": "requirements/acceptance/out_of_scope/undecided/confirmation",
      "empty_state": "未注册不得作下游输入",
      "source_refs": [
        "codist/2026-10-21-traceability#04"
      ]
    },
    {
      "term": "ARCH",
      "definition": "系统架构，连接已注册PRD与里程碑",
      "writer": "设计agent拟稿，operator或授权督导签字",
      "when": "PRD后、里程碑确认前",
      "fields": "组件/层/目标差距/技术取舍/驱动/ADR/pin/confirmation",
      "empty_state": "缺失阻止里程碑确认与图纸注册",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#02"
      ]
    },
    {
      "term": "drawing",
      "definition": "引用需求的可执行任务与接线合同",
      "writer": "agent设计，校验器独占注册产物",
      "when": "依据已注册上游及确认里程碑",
      "fields": "scope/tasks/architecture/pins/confirmation",
      "empty_state": "未注册不能派工",
      "source_refs": [
        "codist/DRAWING.draft#02"
      ]
    },
    {
      "term": "scope",
      "definition": "单图负责覆盖的需求与验收集合",
      "writer": "出图agent声明，工具核对",
      "when": "图纸设计与升版时",
      "fields": "req_refs/ac_refs",
      "empty_state": "两侧不得为空",
      "source_refs": [
        "codist/DRAWING.draft#07"
      ]
    },
    {
      "term": "dispatch",
      "definition": "一次agent启动事实，不等于任务状态",
      "writer": "督导代码按授权派发",
      "when": "启动与结束时",
      "fields": "id/target/runner/prompt/timeout/outcome",
      "empty_state": "尚未启动无dispatch事实",
      "source_refs": [
        "codist/REQUIREMENTS.draft#09"
      ]
    },
    {
      "term": "finding",
      "definition": "评审逐条发现的缺陷或建议",
      "writer": "reviewer追加报告，督导摄入",
      "when": "biz/break/arch遍内",
      "fields": "fid/severity/code/locus/evidence/refs或blast或rule",
      "empty_state": "没有finding时仍需完整三遍记录",
      "source_refs": [
        "codist/REVIEW.draft#07"
      ]
    },
    {
      "term": "stalled",
      "definition": "等待重试的派生标记，不是任务状态",
      "writer": "fold与注入时钟计算",
      "when": "上次派发结束后退避期间",
      "fields": "attempts/next_retry_at/due",
      "empty_state": "无尝试不构成stalled",
      "source_refs": [
        "codist/FLOW.draft#13"
      ]
    },
    {
      "term": "blocked",
      "definition": "必须等待人补事实或作价值选择",
      "writer": "督导代码校验并落账",
      "when": "闭集阻塞条件满足时",
      "fields": "code/suggested_action/default_if_ignored/解除证据",
      "empty_state": "普通失败不得自动成为blocked",
      "source_refs": [
        "codist/FLOW.draft#10"
      ]
    },
    {
      "term": "accepted",
      "definition": "评审清账后的任务终态",
      "writer": "督导写入口",
      "when": "无未决阻塞finding或争议且证据成立后",
      "fields": "受理事件与历史证据",
      "empty_state": "没有受理事实不算完成",
      "source_refs": [
        "codist/FLOW.draft#05"
      ]
    },
    {
      "term": "baseline",
      "definition": "已有实现只补断言与收据的任务种类",
      "writer": "出图agent",
      "when": "明确现状已满足的需求时",
      "fields": "交付断言/收据，完整状态链",
      "empty_state": "不适用时使用普通构建任务",
      "source_refs": [
        "codist/2026-10-22-drawing-refine#09"
      ]
    },
    {
      "term": "infrastructure",
      "definition": "不直接作产品承诺的中间支撑显式登记",
      "writer": "设计或评审agent",
      "when": "产物或公开能力无法直接归REQ时",
      "fields": "owner/理由/回指，受棘轮和数量上限",
      "empty_state": "无此类能力时为空，不可批量豁免存量",
      "source_refs": [
        "codist/2026-11-01-m2-executability#02"
      ]
    },
    {
      "term": "ADR",
      "definition": "高代价架构决策的可重访记录",
      "writer": "设计agent及授权决策者",
      "when": "重大取舍、重设计时",
      "fields": "gap/options/decision/owner/revisit",
      "empty_state": "没有高代价取舍不编造记录",
      "source_refs": [
        "codist/2026-11-02-architecture#09"
      ]
    },
    {
      "term": "CAS",
      "definition": "基于预期head的提交比较，防止旧判断覆盖新事实",
      "writer": "单写入口",
      "when": "锁外判断后锁内提交时",
      "fields": "expected head与当前head",
      "empty_state": "无旧快照不能假定已通过比较",
      "source_refs": [
        "codist/2026-11-02-architecture#08"
      ]
    },
    {
      "term": "impact",
      "definition": "某对PRD/ARCH的最新影响记录",
      "writer": "operator或授权agent，工具验形",
      "when": "上游升版与下游门检查时",
      "fields": "level/affected/evidence/rationale/decided_by/capability_ref/at",
      "empty_state": "缺记录按major",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#08"
      ]
    },
    {
      "term": "placeholder",
      "definition": "尚未完成制品评审的可枚举占位",
      "writer": "督导组织，工具检查字段",
      "when": "注册时无真实评审记录",
      "fields": "reason/target_milestone/prompt/created_by/at",
      "empty_state": "占位与评审都无则拒",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#12"
      ]
    },
    {
      "term": "evidence_digest",
      "definition": "收口判据执行结果的可重算摘要",
      "writer": "收口工具",
      "when": "复跑任务与AC后",
      "fields": "排序的命令/退出码/输出与测试摘要并绑定head",
      "empty_state": "未跑完不能冒称已验证",
      "source_refs": [
        "codist/2026-10-23-closure#06"
      ]
    }
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-11-07T23:31:18+08:00",
    "digest": "f476ef632114de8ec587528dfc47a1b4d9d61f1c38cea6d59acd469af4f84ab4"
  }
}
```
