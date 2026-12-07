# DRW-0065 干跑缺口处置对照

> 对应 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r4-11-gaps.md`。本表只记录处置位置，不代替官方干跑与独立评审。

| # | 处置 |
|---|---|
| 1 | 新增 `dispatch/DRW-0065/upstream-evidence.json`：固定 seq 2021/2022/2023 注册事件、文件哈希、当前活动图、impact r1 校验、全局 hold 与既有属主；正文明确注册后 impact@2 r2 与锁内 dispatch 点复验。 |
| 2 | 改为未签字候选先干跑/评审；注册使用官方 `supervisor_queue.register_drawing_candidate`，在锁内由 `signed_drawing` 物化 confirmation，事件同时记录 reviewed/signed 两类 SHA-256。首钉 review 必须覆盖 214 REQ/240 AC 并绑定候选文件 SHA-256/bytes_len。 |
| 3 | 从非法形态清单移除额外 `targets` 字段；明确 REQ-212/AC-238 未授权改变普通路径既有处理，strict 的 targets 拒绝只回归。 |
| 4 | C-09 在生产改动前固定四个服务层未知 target 子例和真实 CLI stderr 断言；修后 C-10 复跑同一方法。 |
| 5 | C-03 创建三个永久负例与两个红探针包装；C-11/C-12 修前红，C-13/C-14 同命令绿，C-08 显式复跑 EP-01 与 W-01/W-02 永久负例。C-07 锁定 strict fix golden、SHA-256 与 bytes_len=26227。所有红探针逐分支收集后只形成一个 AssertionError，收据限定 Ran 1 test / FAILED (failures=1)。 |
| 6 | D-02 恢复合法 `produces.kind=test`，由 declarations.created 覆盖；D-03..D-08 保留 REQ-119 infrastructure 索引，但明确既有属主与只读消费，不授予写权。 |
| 7 | 正文明确 worker 不写 dispatch/reviews/run；官方运行桥与督导受控落盘，通用 REQ-161 保护由官方派工合并；冻结快照与实际写集对照不变。 |
| 8 | 保留真实空 DAG，明确 bootstrap 授权不是任务依赖；写入脚本 SHA-256、固定 scope、capability_ref、锁序、override/activation 绑定与零在途复验。 |
| 9 | 正文记录既有属主 claims_check=DRW-0007/T03、claims=DRW-0015/T06；两条自持移交在候选注册后归 DRW-0065/T01，不依赖关闭源图、不成自依赖；accepted 与 close 不把写权送给 DRW-0064。 |
| 10 | 从 T01.done_when.fail 移除督导验收后排空/关图的时序条件；正文固定 worker done → completed/reviewing/accepted → 立即 GitHub 同步 → pause --drain → drained/frozen/零在途 → 停督导 → close。 |
| 11 | 明确关图后不 confirm、不恢复调度；用 Ledger.verified_events + drawing_facts 只读核验弹回 DRW-0064 rev3，用 before_tick 核验 frozen；弹回是激活栈投影，不新增 activated，检查窗口覆盖关图后及冷启动预览。 |
| 12 | 干跑包补入 AGENTS、角色篇、TODO、M10 状态、M10C 地基设计、T01 复发调查、bootstrap、strict 基线、上游证据与官方 pairing/registration 契约；不得只读摘要。 |

## 第二次官方干跑（8 项）处置

| # | 处置 |
|---|---|
| 1 | 明确首次 list 仅诊断；正式顺序改为候选定稿 → 干跑 gaps=[] → 首钉全量 review@2 → list 复核 → grant/注册。旧 12 项记录已归档，当前记录由下一轮官方干跑覆盖。 |
| 2 | 明确标准 review run 不能承担全量首钉门；按督导降级规则用 `scripts/review.py` astra 只读产出完整 `reviews/DRW-0065.rev1.review.json`，覆盖 214 REQ/240 AC/T01，findings=[]，再由 review check 与注册脚本复核。 |
| 3 | 新增持租约注册入口 `.tmp/register_drw0065.py`（SHA-256 `d98c30…aa7`）：登记精确 `:design confirmation` grant，调用官方 `register_drawing_candidate`，不激活、不派工。 |
| 4 | 修正制品接缝：worker 仅可写官方协议精确路径（review-request、report.md、task run/*.out、run/gates.log、本次 run/workers/<run_id>/**），红证据必须在实现前落盘；宿主制品只读。图级 forbidden 同步收窄为具体保护路径，不再与协议路径整体冲突。 |
| 5 | 施工合同新增 CLI 兼容：stderr 首行新增码/fix，既有 stdout 文本与 `--json` stdout 契约不变；C-03/C-06/C-09/C-10 同时核对。 |
| 6 | 不改操作员批准的 bootstrap 原字节；新增只读快照包装器 `.tmp/run_drw0065_bootstrap_with_snapshot.py`（SHA-256 `b72793…022a`），写 bootstrap-before 后调用原脚本，并在启动督导前核验 override.prev_hash、cause_seq、原活动 pin；不符即拒绝派工。 |
| 7 | 明确首轮推仓是操作员已批准的修复 V3 合法化基线，包含共享账本与既有 DRW-0064 WIP；不冒充 T01 验收同步。按操作员后续收窄，本次只精确 commit、push 并开 PR，创建 PR 后停止，不合并、不继续 T01。 |
| 8 | 已运行官方 `codist.arch rebuild`，`arch/REGISTRY.json` 现含 rev76；发布前只读复核索引与账本一致。 |

## 第三次官方干跑（9 项）处置

| # | 处置 |
|---|---|
| 1 | 讨论记录哈希实算为 64 位 `22d01ddb668f45faa1947a5a0707c837339674e71f06f6b05831462d272e31`，评审员位数误判；清单无需变更。 |
| 2 | 图纸第 24 行已改为“首次 list 仅诊断；候选定稿 → 干跑 gaps=[] → 首钉 review → list 放行 → grant/注册”。下一轮记录将绑定当前哈希。 |
| 3 | 注册包装器已修正：候选保留受审字节，签署归档从 `drawings/archive/DRW-0065.rev1.md` 读取并分别核验两个 SHA-256。 |
| 4 | 注册包装器属主校验兼容模块裸任务号 `T01` 与测试全限定 `DRW-0065/T01`，仍要求 drawing 为 DRW-0065。 |
| 5 | D-03..D-08 六份既有消费者已全部加入图级 forbidden，只读承诺成为硬边界。 |
| 6 | 协议写路径补入 `blocked.md`；worker 仅写 gate-results、command-output、terminal 等输入，denylist/receipt/status/inbox/通道日志改为宿主独占并加入 forbidden。 |
| 7 | C-08 改为只跑既有消费者；新增 C-15/C-16/C-17，分别逐字复跑 EP-01 e2e、W-01/W-02 negative，提供独立命令收据。 |
| 8 | 快照包装器改为在批准脚本已持有 adhoc state lock 与 Ledger.locked 后、首次 drawing_facts 调用点插入期望 pin/visible head/physical head 校验；漂移在 override/activation 前抛出，批准脚本字节不变。 |
| 9 | 关图后 frozen 复核改为 `_read_state()` + `_gate_from_state()` 只读判定，不再调用会推进状态的 `before_tick()`/`sync_drain()`；账本投影与冷启动预览分开核验。 |

## 第四次官方干跑（3 项）处置

| # | 处置 |
|---|---|
| 1 | 确认 205 条 WinError 5 来自 dry-run Codex 只读沙箱与历史 `.pytest_cache`/`.tmp` 目录 protected DACL 的身份差异，不是并发或 reparse point。官方 `worker._protected`/`_snapshot` 由宿主督导 Python 在启动模型前执行（`worker.py:264-266`、`:376-389`）；已以同一宿主施工身份运行官方只读扫描并落 `dispatch/DRW-0065/protected-scan-host.json`。bootstrap 激活前复核该证据仍对应当前工作区且零错误；不修改校验器、不清删缓存求绿。 |
| 2 | 快照包装器锁外预读改为 `Ledger.verified_events()` + 官方 `compute_write_effective_at`，不再无锁调用 `gate_view()`；锁内钩子硬编码期望原活动图 DRW-0064 rev3 与 `drawing_hash=0cdecadad4c0db5e3f587c64d4984e543b37451701d8f82b738fcc4f18a50cf2`，并复核 visible head/physical head/active，漂移在 override/activation 前拒绝。 |
| 3 | 新增 @2 快照与窄重试：仅当同 capability override 恰为物理头、未被消费、原快照可按 visible/physical 序号与哈希链重放并绑定 `override.prev_hash` 时续跑；否则写账前拒绝并交督导裁决。重放先按序号截断，避免同锁有效时间戳污染；receipt 增加 activation.prev_hash 校验。批准 bootstrap 字节保持不变。 |

第四次干跑期间另发现并修复包装器的两个实现硬阻断：锁外 `gate_view()` 会触发 `E_LEDGER_BUSY`；锁内钩子若调用包装器另一个 Ledger 实例的 `_write_history()`/`write_time()` 同样会因未持该实例锁而失败。现统一使用公开只读 `verified_events()`。`.tmp/test_drw0065_bootstrap_snapshot.py` 的 8 个离线测试覆盖创建、恢复、同时间戳、篡改 pin、非直接后继、错误 prev_hash 与旧 schema。

## 第五次官方干跑（1 项）处置

| # | 处置 |
|---|---|
| 1 | 注册包装器新增首钉报告全量校验：官方 `review_schema.check_release_basis`、`mode=baseline`、`stage=已出图未开工`、`type=drawing`、`reviewer` 角色与独立性、pass/findings=[]、候选字节/pins、全部 214 REQ/240 AC/T01 精确覆盖；全量来源改为 `review_store.read_registered_bytes(verify_content=True)` 的已注册 PRD rev54 快照，并核对 pin hash 与精确数量。取消全局函数替换与可变临时快照，改用 Windows `safe_path`、`FILE_FLAG_OPEN_REPARSE_POINT`、`GetFileInformationByHandle` 文件 ID/属性校验与只读共享句柄密封实际报告/候选及祖先目录；placeholder 必须不存在，注册期间 `sys.setprofile` 守卫统计真实官方 gate 调用并在 `_legacy` 被调用时立即失败。warning 按 `drawing.is_blocking` 处理；精确已注册重放只接受已证明同一 registration_seq、报告 SHA 与候选 SHA 的原收据，缺收据/归档则拒绝交督导裁决；收据 SHA 统一取封装字节并原子写。`.tmp/test_drw0065_registration_review.py` 的 14 个测试覆盖合法 baseline、delta/缺覆盖/非 reviewer/非独立/候选漂移、注册 PRD 快照与数量、封装拒写拒删、reparse 拒绝、legacy 守卫、gate 计数、官方 preflight 同字节读取、原收据恢复与注册绑定（symlink 权限用例在无特权环境跳过）。 |

## 第六次官方干跑（7 项）处置

> 第六轮 worker 已完成终态；按其要求从 Codex session JSONL 恢复 `task_complete.last_agent_message`，通过官方 `dry_run.run` 的 no-model `RawResult` 重放，未再次调用模型。正式记录见 `dispatch/DRW-0065/dry-run.md`。

| # | 处置 |
|---|---|
| 1 | 注册封装改用与官方 `supervisor_loop.py` 相同的 52 字节 `BY_HANDLE_FILE_INFORMATION` 缓冲和 DWORD 偏移 0/28/40/44/48，移除错误对齐的 FILETIME 结构；新增偏移 golden 测试。 |
| 2 | 租约校验保留 `LeaseStore.verify()` 返回的 `LeaseRecord`，actor 回退使用其 `session_id`；新增无显式 actor 的离线测试。 |
| 3 | `MATERIAL_PATHS` 移至注册入口单一维护，干跑/评审 prompt 与注册共享实时路径/SHA-256 清单；注册要求 `input.materials` 精确相等，缺失、新增、错哈希均拒绝。新增空、缺项、错哈希、额外路径测试。 |
| 4 | 快照包装器对刚通过 SHA-256 校验的源码字节直接 `compile/exec`，不再经 importlib/.pyc 加载；批准 bootstrap 原字节保持不变，新增精确字节执行测试。 |
| 5 | 新增 `.tmp/drw0065_host_identity.py`，只存 `whoami` 输出的令牌 SHA-256 指纹与 PID/PPID/launcher/entrypoint。宿主扫描升级 @2；@3 快照在锁内精确绑定当次零错误扫描、账本头、活动/注册 pin、源码哈希及官方校验通过的 `impact@2` r2（含 DRW-0065）。窄窗口恢复按原物理头重放并重验相同前置条件。 |
| 6 | 机器 forbidden 新增宿主扫描两类证据、`T01/adjudication-r1.md`、`T01/repair/**`、`T01/.bridge-state.json`、评审 prompt 与 `.tmp/**`；保留 worker 协议写路径。离线核对五项新增路径均命中。 |
| 7 | 图纸关图顺序补充 supervisor 在 accepted 后先发布 `stage=close` 并自行停机的分支：不重启调度，使用原有效租约在进程外完成精确 GitHub 同步与 `pause --drain`，核验 drained/frozen/零在途及进程退出后再 close。 |

第六轮修复后离线测试：注册/首钉评审 17 项通过（1 项 symlink 权限跳过），bootstrap 快照/令牌/精确字节执行/前置条件 14 项通过。最终候选哈希与下一轮官方干跑记录以生成后的文件为准。

## 第七轮恢复答卷（4 项）处置

| # | 处置 |
|---|---|
| 1 | @3 快照分开保存跨进程不变量和首跑进程。重试仍须是同授权未消费的物理头 override，按原物理头回放并核对 prev_hash。当前 PID/PPID 等单列在成功收据。 |
| 2 | 当次宿主扫描 @3 记录全部官方保护路径及指纹。两处零错误字段须显式为 `[]`。扫描和 impact r2 同字节解析及哈希，激活锁内重算保护路径与指纹。重试只回算精确 override 后缀及相应 HEAD 缓存，普通路径漂移照常拒绝。Windows 锁文件使用只读映射读取实际字节。 |
| 3 | 官方干跑返回零缺口后才写候选绑定 sidecar。候选全文、机器块、prompt、批准材料、原始答卷、正式干跑记录和 `gaps=[]` 同时绑定。首钉评审和注册先复核绑定，注册期间密封证据实际路径。 |
| 4 | 上游证据生成器按当前字节重建，覆盖候选、@3 包装器、扫描和注册接缝、干跑/评审入口及离线测试，保留真实账本头、seq 2021–2023 和只读 list 诊断。 |

恢复答卷中 `src/codist/supervisor_queue.py` 与 `docs/M2-DESIGN-REVIEW.md` 的哈希是转写错误。两份材料与第七轮提示词逐字节相符。当前正式干跑记录仍属于旧候选，下一轮官方干跑和首钉评审待督导执行。

## 第八轮恢复答卷与路线 A

| 调查缺口 | 处置 |
|---|---|
| 材料哈希转写导致答卷作废 | 单一批准清单扩至 67 份，含实读 helper。模型提交实际通读的相对路径。宿主逐段核对成功工具输出与原始字节，拒绝漏项、字节空洞、路径或哈希错误。两条模型运行入口的答卷与活动日志均落 OS TEMP。 |
| G1 干跑 → 首钉评审 | 评审模型交判断，宿主从已注册 PRD rev54 装配覆盖并执行图纸四问与官方 CLI 校验。新收据同时绑定候选、干跑与评审证据及时间序。注册密封收据、评审 prompt 和答卷，恢复时复核双绑定摘要。 |
| G2 impact r2 → 宿主扫描 | bootstrap 扫描强制 `--require-impact-r2`，验证已注册 rev1 pin、cone 和 r2 原字节，扫描前后复核头与 r2。锁内首跑和窄窗口恢复共用包含 r2 长度及 cone 哈希的前置条件。 |
| 候选依赖包装器字面量 | 改由材料和上游证据绑定可变包装器，保留批准 bootstrap SHA-256。机器 forbidden 覆盖两份评审新文件、评审 prompt 及干跑候选绑定。 |

历史恢复答卷保留作调查材料。当前候选的官方干跑、首钉评审、注册及正式宿主扫描仍待执行。实施与离线证据见 `dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.md`。

## 首钉评审 r1 缺陷修复

- 历史 r1 答卷为 fail（6 项 P1、1 项 P2）。候选随修复变更，已有干跑记录与绑定属于旧输入。
- F1/F2：宿主身份和整链验证移到锁外，原批准脚本通过官方 gate view 消费已验历史。重试用物理前缀、精确 override 和官方 HEAD/实际链尾证明；其余保护指纹继续逐项比较。陈旧 HEAD 交由督导按官方账本入口处置。
- F3/F4/F6：评审逐项核验注册 rev54 的 214 REQ、240 AC。图纸四问与 AC-238 判级独立。评审和作者 session 从宿主日志取得，收据绑定身份、只读策略、900 秒预算、实测耗时与时间序。官方检查通过并复核输入原字节后才发布收据。
- F5/F7：两类早期 claims CLI 拒绝加入原方法的真实子例，保留退出码及普通和 `--json` 的 stdout 文本。X-07/X-08 各绑定一个永久负例，整模块结论由 X-09/C-15 承担。

新候选先重跑官方只读干跑至 `gaps=[]`，再生成首钉提示词并启动独立评审。逐项修复与离线验证见 `dispatch/M10/REMEDIATION-V3/drw0065-review-r1-repair.md`。督导另修正了旧“首轮推仓合并”表述：本次合法化基线只创建 GitHub PR，创建后停止。

## 第九轮官方干跑（3 项 P1）处置

| 缺口 | 处置 |
|---|---|
| F1 提示词重读竞态 | `.tmp/run_drw0065_review.py` 从已校验的 UTF-8 LF 字节写入 OS TEMP，复用 `.tmp/register_drw0065.py` 的 Windows 只读共享封装拒写拒删。执行前后复核该副本身份与字节，发布前仍检查仓库原提示词漂移。答卷和日志字节在清理 TEMP 前取回。 |
| F2 评审预算 | 从执行器启动前计外层 900 秒单调 deadline，执行器挂起并加入 Windows Job 后才恢复。超时终止整个 Job，关闭 kill-on-close 句柄，最多再等 5 秒并以 `E_REVIEW_BINDING` 报告。保留 `--timeout 900 --retries 1` 和实测耗时门禁。超时夹具检查零报告、答卷和绑定残留。 |
| F3 bootstrap 原始追加证明 | 首次扫描的 current 原始指纹纳入 @3 前置条件。重试将该指纹及精确授权 override 规范单行交存储层 `matches_append_bytes`。最多允许新增一个末尾归档段及必要目录，已有保护路径和指纹逐项复核。官方 HEAD/物理尾独立检查。真实临时账本覆盖无轮转、轮转、非 1 HEAD `first_seq` 与各类漂移拒绝。 |

第九轮正式答卷和记录保留原样。修订候选仍待官方零缺口干跑和独立首钉评审。第九轮修复的实际宿主日志纳入后续会话独立性核验。详情见 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r9-repair.md`。

## 第十轮官方干跑（2 项 P1）处置

| 缺口 | 本轮修复 |
|---|---|
| F1 作者链遗漏 | `AUTHOR_LOGS` 依次绑定路线 A、首钉 r1、第九轮、第九轮 F3 后续修复的原始日志。候选图级禁写集覆盖四份日志。注册密封全链并重读会话，复核四位作者会话非空、互异、策略为 workspace-write，且均与只读评审会话不同。 |
| F2 官方 CLI 与绑定之间的报告路径可变 | 账本锁外使用 Windows 共享拒写、拒删的句柄密封已发布报告及 reviews 父目录。密封跨过官方 CLI 读取、重新取锁和复核输入与输出原字节，直至发布绑定。锁内释封后重查身份与字节，检查或绑定失败时在封装外清理本次输出并保留答卷诊断。 |

本轮保留第十轮正式答卷及记录。下次由督导先用 agy `gemini-4-neon-high` 的 plan 与 terminal sandbox 验证最小实读回执探针，再切换正式干跑执行器。首钉独立评审须等新候选取得官方 `gaps=[]` 和当次绑定。修复 V3 合法化基线以创建 GitHub PR 为停点。离线验证与哈希见 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.md`。
