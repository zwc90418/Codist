# 修复 V3 状态

## 当前事实

- 操作员授权：`operator@2026-12-06T05:05-05:00:m10-remediation-v3#<object>` 与 `operator@2026-12-06T06:30-05:00:m10-remediation-v3-f02-f04#<object>`，逐字记录见 `dispatch/M10/operator-authorizations.md`。V3 合法化链、T01 受理、PR #3 合并与 DRW-0065 关图均已完成。
- 当前活动图：DRW-0064 rev3；DRW-0065 rev1 已于 seq 2065 关闭，T01 已于 seq 2064 accepted。操作员 2026-12-07T10:58:12-05:00 授权在技能修改后恢复无人值守推进，按既有门禁恢复 DRW-0064/T01。
- 当前 PR：[GitHub PR #4](https://github.com/zwc90418/Codist/pull/4)（关图记录）head `ac265b8d` 已有绑定报告（P0/P1/P2=0、P3=1），已按 merge commit 合并，merge SHA `016060c4`；本地 `main == origin/main`。PR #3 merge SHA 为 `2036d4e0`。
- 当前无遗留唤醒包；`codist.next` 建议派工 DRW-0064/T01。旧 `propose_pending` 记录只保留在历史状态中，不手改运行时或账本。
- 新执行偏好：worker 第一 agy neon/high，第二 Codex gpt-6.2-sol/high；review 第一 Codex gpt-6.2-sol/high，第二 agy carbon/high。本地 accepted 后立即推时间戳 PR，不先合并；云端 review 报告到达后逐条修 findings。按操作员 2026-12-07T07:39 与 10:58 新规则，通知不得自动停摆，修复推送后立即恢复官方督导，不等待下一份云端报告；合并仍须 findings 关闭/裁决且报告 SHA 对齐。
- V2 已移入 `docs/REMEDIATION-PLAN-V2.md`；V3 执行基线见 `docs/REMEDIATION-EXECUTION-V3.md`。
- 真实写集规则已同步：只有禁止写集是硬边界；声明写集用于影响面、评审和实际变更对照，不是允许列表。

## 当前进度

- reqdiscuss/coverage/claims 与 PRD rev54 已落入真实树；14 锚点/57 claims，sources/claims/strict 均退 0。
- PRD rev54 已注册：seq=2021，prd_hash=`a40bd13d9e848253c05faa8359abec3637f43c69fc088f1064b6c14a2b06dccf`，文件 SHA-256=`530342945d95181c0f62c05664893225aa820e86fdd3c0f6e86841b99c5c4519`，bytes=388955；正式 review@2 为 pass/findings=[]。
- ARCH rev76 已注册：seq=2022，arch_hash=`d9b1f1610fa924505f04c5ce7d40a230ba0efc78ce6a429e6038ae6e502bc1f1`；官方占位已落。
- impact@2 r1 已写入并通过 `impact check`：`first_order` 真实为空，`affected` 显式含 review/spec-drawing/spec-sources/supervisor/worker-runtime、arch_compass/claims/claims_check/repair_admission、M10B/M10C。
- plan rev43 已确认：seq=2023，plan_digest=`59cb307ddbfaab0c3a1108021eb6d1ec233764de363f8ed45621ceab0cb8c97b`。
- DRW-0065 已填真实 pin 并复制到 `drawings/DRW-0065.md`。首次官方干跑因 Windows Codex 只读沙箱拒绝临时 cwd 报 3 条访问缺口，未作为放行依据；原文归档 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r1-access-denied.md`。后续 timeout 根因是官方 code worker 单轮上限硬编码（B49）；操作员已授权仅把 code 的 120 秒实验值改为 3600 秒，其它代码/数字/测试不动，全局可配置化仍放入下一张图。第二/第三轮官方干跑分别提出 8/9 项图纸缺口，均已逐条关闭；第四轮提出 3 项包装器/扫描身份缺口，已修复并补 8 个离线测试；第五轮只剩 1 项首钉报告 baseline/锁内同字节绑定缺口，已改为 Windows reparse/file-ID 密封实际路径、legacy fail-closed 守卫并补 14 个离线测试。第六轮 worker 终态含 7 项新缺口（FILETIME 偏移、租约回退、材料清单精确绑定、精确字节执行、同令牌扫描/impact r2 前置绑定、宿主路径禁写、关图自行停机分支）；已从 Codex session JSONL 恢复终态答案并用官方 no-model `RawResult` 重放，未重复调用模型。7 项均已修复，注册/评审 17 项与 bootstrap/前置条件 14 项离线测试通过（1 项 symlink 权限跳过）。第七次模型调用返回 4 项新缺口，但答案中两份材料哈希转写错误，且并行宿主扫描自测产物触发官方 `E_DRY_RUN_WROTE_REPO`，未形成放行记录；终态已从 session JSONL 恢复。操作员随后授权派 `gpt-6.2-sol` worker 修复，4 项均已落盘，待下一轮官方干跑复核至 gaps=[]。首钉版全量独立评审仍是独立注册门。
- 官方 `codist.review run` 因 rev53 只有人工 @2 报告、无可重放文档收据，曾把全部旧项判为 `missing_prior_report`；历史 PRD 评审依当时授权用 codex 手工通道。当前 rev54 合法化 baseline 和 DRW-0065 首钉统一使用第二十三轮 Carbon 分块宿主，在同一会话完成 5 个评审部分，重放从批准原字节重新生成行号视图并合并答卷。
- rev54 合法化一次性 override 已在 seq 2024 登记，hash=`5faa64aada022843faf2b4d3853033acb829faee4850a07aabb8ccccde404304`，尚未消费。正式 baseline 旧 attempt 收齐 17 个材料回执，终审达到 65,536 输出 token 后报错，宿主在 1800 秒超时，无正式报告和 binding。原件保存在 [失败 attempt](prd-rev54-legalization-13a6a9a0671a451fa1fd4af86a8017ba)。
- PRD 全量评审 r1：fail，P0=0/P1=5/P2=2；报告 `dispatch/M10/REMEDIATION-V3/prd-review-r1.json`。F-01..F-12 均已关闭；r5 正式报告为 pass/findings=[]。
- F-02 已获操作员批准：DRW-0065 声明写集加入 `src/codist/claims.py`，claims CLI 拒绝码与 fix 改到 stderr 首行；strict/merged 行为仍只回归。
- F-03 已关闭：REQ-213/AC-239 c13 不再把未来 REQ-213 实现当作恢复前置；关图弹回沿用 REQ-173/AC-199 c3，恢复须新授权并只恢复一次。
- F-04 已获独立授权：bootstrap 最终脚本 SHA-256=`e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`，使用 06:30 新 capability_ref。快照包装器 SHA-256=`5004eab084b82a65cc89f660ea98de5381fb5608a6836c2bbdf4a73eacd820bc`，从已校验源码字节直接 compile/exec，锁内固定 DRW-0064 rev3 原活动 pin、同令牌零错误宿主扫描与含 DRW-0065 的 impact@2 r2，并只支持 override 物理头窄窗口恢复；批准脚本字节未改。
- 第四轮干跑暴露的 205 条扫描错误已定位为 dry-run Codex 沙箱与历史缓存 protected DACL 的身份差异；官方扫描由宿主督导 Python 执行，历史宿主证据落 `dispatch/DRW-0065/protected-scan-host.json`；注册与 impact r2 后须以同一受管启动令牌重跑并落 `protected-scan-bootstrap.json`，bootstrap 锁内重算令牌指纹、核对零错误/账本头/活动与注册 pin/源码哈希。
- 第七轮恢复答卷有 4 项设计链缺口，已由操作员授权的 `gpt-6.2-sol` worker 修复：分开绑定首跑与重试进程，要求宿主扫描 @3 完整指纹与锁内零错误复核，增加正式零缺口干跑的候选绑定 sidecar，并重建上游证据及 66 份材料清单。督导独立复跑注册/评审 25 项与 bootstrap/保护扫描 21 项离线测试，共 46 项通过（1 项 symlink 权限跳过）；13 个 Python 文件 AST、候选哈希、forbidden、prompt 清单与 25 条上游文件事实均核对一致。旧正式干跑记录保留，当前候选待下一轮官方干跑、首钉评审及注册。逐项验证见 `dispatch/M10/REMEDIATION-V3/drw0065-design-repair-r7.md`。
- F-05 已改方案：停止新建 impact@1，使用官方 `impact_cone.write_record` 的 @2 通道；`.tmp/remediation_v3_impact_record.py` 保留纯新增空 `first_order` 并显式加宽 `affected`。
- F-06 已关闭：AC-238 增 c5，DRW-0065 增 C-09/C-10 同断言 red/green，覆盖归一化后未知 target。
- F-07 已关闭：ARCH rev76 补 REQ-203/207/208/209→review、REQ-204/205→supervisor、REQ-206→spec-drawing。
- 首次 repair 不使用未实现的 `push_repair`：改为 operator.override + 同锁顺序 `Ledger.locked()` 内核验并直接 append `drawing.activated` 的一次性受审引导。adhoc 门已硬要求 `status=idle && resume_pending=false`，配置 budget 时要求 duty running；9 个夹具全绿，设计窄复审 r4/r7 均无新增 P0/P1，`DRAWING_BLOCKS=[]`、`ARCH_UNCOVERED=[]`。
- 历史在途 `D-268ab6a244db46c68edc1e37cf536244` 已通过官方 startup reconciliation 结算：`reconciled_recorded=1`，未跑 tick、未派工；结算时 head seq=2019、hash=`420e953d9149068e7c9dabbc0b865d2ad8354864f019f7ea1482ad0a3e663de3`，`in_flight=[]`。

## 独立审查历史

- 需求审查 r1：fail，P0=0/P1=6/P2=4；报告 `docs/claude/scratch/remediation-v3/requirements/review-r1.md`。已退回修订 AC-238、REQ-213 锁/CAS、REQ-214 输入边界、评审顺序、M10C 归属与 guidance 非授权。
- 设计审查 r1/r2/r3：分别关闭图纸语义、impact 方案、首次 repair 有界引导、`pause --drain` 机器停点与 PRD confirm→review→register 顺序；r3 新增的 adhoc `resume_pending/drained/draining` P1 已在 r4 关闭。
- 需求审查 r2：fail，P0=0/P1=2/P2=2；已继续修订停机、REQ-214 AST 输入、普通 target 专属 fix 与验收文档顺序。

## 硬停点

- 找不到无 T01 依赖的 OP-01 恢复闭包时停止请示，不提取未验收 `ledger_time_view` 入主干。
- DRW-0065 关图前停督导；关图后不得新增越权 `dispatch.requested`。
- 每个任务 accepted 后立即 GitHub 同步；施工轮运行期间不写 Git。

## DRW-0065 路线 A 设计链修复

- 已按 agy 调查实现宿主实读回执与两处时序补门。新干跑候选绑定按 67 份材料封存实读摘要。首钉评审用结构化模型判断装配 214 REQ/240 AC 与图纸四问，注册消费当次评审绑定收据，恢复同样检查双绑定摘要。
- 注册后的正式 @3 扫描须带 `--require-impact-r2`，绑定已含 DRW-0065 rev1 pin 的 r2。bootstrap 首跑与窄窗口恢复用相同的扫描/r2 前置条件。批准 bootstrap 的原 15,490 字节及 SHA-256 保持有效。
- 当前停在离线验证与证据封存。督导后续串行推进官方干跑至 gaps=[]、首钉全量独立评审、注册、impact r2、同令牌扫描与 bootstrap。实施和测试记录见 `drw0065-route-a-repair-r1.md`。

## DRW-0065 首钉评审 r1 修复

- 历史 r1 答卷判 fail，6 项 P1、1 项 P2。候选和宿主脚本已按 F1–F7 修订，当前仍为未签字候选，旧干跑绑定随输入变更失效。
- 当前停点为修订版官方干跑。取得新 `gaps=[]` 记录与候选绑定后，督导再启动 900 秒预算的独立首钉评审。仅当正式报告与绑定均满足门禁时才进入注册、impact r2、同令牌扫描与 bootstrap。
- 逐项改动和离线证据见 `drw0065-review-r1-repair.md`。督导独立复跑注册/评审 35 项（34 通过、1 项 symlink 权限跳过）与 bootstrap 28 项全通过；14 份 Python AST、候选解析、107 条 forbidden 无重复及批准 bootstrap 哈希均通过。
- 督导另将候选与 V3 文档中的旧“首轮推仓合并”改为操作员最新的“创建 GitHub PR 后停止”，未改机器块；候选全文 SHA 因此变化，旧干跑绑定继续失效，须对新全文重跑干跑与首钉评审。

## DRW-0065 第九轮官方干跑修复

- 第九轮正式记录提出 3 项 P1。候选已同步 TEMP 提示词密封及前后复核、900 秒 Windows Job 整树超时，以及原始 current 指纹与唯一授权 override 的存储层追加证明。候选机器禁写集纳入第九轮修复作者日志，候选仍未签字。
- 离线验证结果与新候选哈希见 `drw0065-dry-run-r9-repair.md`。督导下一步对新候选串行执行官方干跑至 `gaps=[]` 并封存绑定，再启动 900 秒独立首钉评审。注册、impact r2、同令牌正式扫描和 bootstrap 均在各自前置门通过后执行。
- 本次修复 V3 合法化基线向 `main` 创建 GitHub PR 后立即停止。合并 PR、继续 T01 及恢复 DRW-0064/T01 均留待后续授权。

## DRW-0065 第十轮官方干跑修复

- 第十轮正式干跑记录有两项 P1。候选补入第九轮 F3 后续修复的原始日志，四份作者日志均进入注册封装、会话独立性绑定和图级禁写集。首钉报告现场封装覆盖锁外官方 CLI 至复取账本锁发布绑定，释封后核对身份和字节，失败后在封装外清理。
- 候选仍未签字。下次官方干跑按操作员授权改用 agy `gemini-4-neon-high`，通过 plan 与 terminal sandbox 先验证最小实读回执探针，再切换执行器以保留双工作区零写入、实读覆盖与官方绑定。首钉评审沿用 codex `gpt-6.2-astra` / high / 900 秒，在新候选零缺口和候选绑定后执行。
- 本轮离线验证、候选与材料摘要见 `drw0065-dry-run-r10-repair.md`。合法化基线向 `main` 创建 GitHub PR 后立即停止。

## DRW-0065 agy neon 干跑执行器

- 官方干跑执行器已从 Codex `gpt-6.2-sol` 切到 agy `gemini-4-neon-high`，使用 `--mode plan --sandbox --dangerously-skip-permissions --output-format stream-json`，不传 `--effort`。宿主核对 CLI 日志中的 terminal sandbox 与 plan 生效标记、init/result 单一会话一致性、模型身份和成功终态；3600 秒外层 deadline 在执行器启动前计时，Windows Job 覆盖进程树。
- 实读证据只从成功的 `run_command` 工具输出解析，拒绝模型文本中的回执、失败 helper、截断内容、重复 JSON 键和会话混入；仍按启动前材料字节核对每条回执的区间/SHA-256 和 100% 覆盖。官方双工作区检查之外，宿主额外快照 `dispatch/DRW-0065` 与 `ledger`，模型运行期间变化即拒绝。
- 离线验证：注册/评审套件 44 项，43 通过、1 项 Windows symlink 权限跳过；bootstrap/保护扫描套件 40 项全通过。真实 agy neon 探针退出 0，终态答案 `{"ok": true}`，流日志 3,966 字节，`.tmp/drw0065_test_scratch.py` 实读 366/366 字节、1 段。
- 切换执行器时的候选全文与机器块保持原样：63,318 字节，SHA-256=`3da5507477cfe09ba2cf4212463982601b011b7067424c30d1906552ef86ec81`，`drawing_hash=0020f0a862cb71256d93c911eb122bd63604e36040c3a195bfae2eeaca0a290c`，109 条 forbidden 无重复。首次官方 agy neon 干跑在结果被接收前由督导停止，该次运行未形成放行依据。

## DRW-0065 第十一轮作者链补门

- 第十一轮结束时，未签字候选的作者链按路线 A、首钉 r1、第九轮、第九轮 F3 后续、第十轮排序。第五份是 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log`，记录 workspace-write 会话 `01a24cdf-0b45-7d73-92bf-ad42d7533258`。五份原始日志均纳入评审绑定、注册封装与图级禁写集。
- 第十一轮候选与生成证据见 `drw0065-author-chain-r11.md`。

## DRW-0065 第十二轮作者链闭包

- 当前未签字候选的七份原始作者日志按路线 A、首钉 r1、第九轮、第九轮 F3 后续、第十轮、第十一轮、第十二轮排序，均纳入评审绑定、注册封装与图级禁写集。
- 第六份 `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r11.log` 对应 workspace-write 会话 `01a24ced-9084-71c3-8692-3349d4fc1ae4`。第七份 `dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r12.log` 对应本班 workspace-write 会话 `01a24cf3-df99-7162-9243-77c57e391dd2`。本班原始日志已纳入闭包。
- 候选与离线证据见 `drw0065-author-chain-r12.md`。当前候选待官方 agy neon 干跑达到 `gaps=[]` 并生成当次绑定，随后才进入 Codex `gpt-6.2-astra/high` 首钉评审。若干跑发现问题，下次修复须另开会话并将该班原始日志一并纳入作者链。
- 督导宿主已独立复跑：注册/评审 45 项，44 通过、1 项 Windows symlink 权限跳过；bootstrap/保护扫描 40 项全通过。七份真实日志会话互异且全部命中 forbidden；候选 63,906 字节、SHA-256=`ccd11cf45f5c5324d9ce30253e77216c5408e2748f94d5f19b20ae107b22cfbc`、`drawing_hash=3208223bb3c851838ad9e24019afc3913e478fea82632c27f7cc44051ce3905f`，112 条 forbidden 无重复。批准 bootstrap 字节哈希不变。

## DRW-0065 第十三轮干跑宿主修复

- 首次完整 agy neon 官方干跑退出 1，宿主报 `E_DRY_RUN_BINDING: bad material read receipt: missing or truncated tool output for dispatch/M10/operator-authorizations.md`，该次未形成放行记录。
- 8 KiB 真实探针完整返回授权文件 0–8192 字节，工具输出 8,430 字节，首段回执校验通过。全文需要覆盖 45,132 字节，宿主以 8,192/45,132 拒绝未完成覆盖。helper 现强制单段和每批原始字节上限 8192，后续段从实际回执的 `end` 继续读。
- agy 进程退出失败、终态、CLI 模式或实读回执校验失败时，宿主在仓外 OS TEMP 以唯一文件名保留原始 stream-json，向 stderr 回报路径及字节数。成功时清理当次进程临时输出。
- 候选作者链共八份，最后一份是第十三轮自纳入的 `dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log`，对应 `workspace-write` 会话 `01a24d2b-6dc7-7b01-a5be-348e0c244104`。八个会话互异，八份日志均进入评审绑定、注册封装和图级禁写集。候选正文 `drawing_hash` 已按最终机器块重算。
- 当前候选仍未签字，待取得新的官方零缺口干跑与候选绑定。离线核验见 `drw0065-dry-run-r13.md`。
- 督导宿主独立复跑：注册/评审 48 项，47 通过、1 项 Windows symlink 权限跳过；bootstrap/保护扫描 40 项全通过。八份真实作者会话互异且全部命中 forbidden；候选 64,452 字节、SHA-256=`7020b15fcb5678a35b7dc6b14ee4afee7ac5e5616fd668c55f940239ebd48b99`，正文与机器块 `drawing_hash=b362aeff924ce96e6e76a56afa10a289ccb16b4435c55b82dd875fb75b757e42` 一致，113 条 forbidden 无重复。批准 bootstrap 字节哈希不变。

## DRW-0065 第十四轮终端可见文本比对

- 第二次完整 agy neon 官方干跑退出 1。旧宿主逐字节比对工具输出正文，无法接受终端过滤的控制字符。现在只对 agy 正文两侧移除 C0（保留 TAB、LF、CR）及 DEL，沿用既有 CRLF 换行处理，逐行完全相等才接受。回执 JSON、原材料区间与 SHA-256、完整覆盖继续核验原始字节。额外可见行也会拒绝。
- 指定旧快照目录拒绝读取。用与旧提示词清单一致的修前 67 份材料复核保留流，540 段原始回执覆盖 4,121,612 字节，539 段通过正文比对。唯一拒绝段是 `dispatch/M10/operator-authorizations.md` 的 16384–24576 字节，原始局部字节为 `\x1bffort high`，移除 ESC 后为 `ffort high`，终端实际为 `fort high`，少一个可见 `f`。终态答卷列出全部 67 份材料且 `gaps=[]`，整流仍因可见文本不一致拒绝。
- 上游证据和干跑提示词已重建。候选仍未签字，本轮离线诊断未形成正式干跑记录或候选绑定。详情见 `drw0065-terminal-visible-r14.md`。

## DRW-0065 第十五轮 ANSI 可见文本修复

- 授权文件第 204 行的唯一 `\x1bffort high` 已恢复为 `effort high`。只替换了第 21008 个字节（从零计数），复读确认全文件 ESC 数为 0。旧材料中的 `ESC f` 被 agy 整体过滤，留下 `fort high`。
- 宿主先校验回执 JSON、原材料区间、总长和 SHA-256，再比对正文。agy 正文两侧沿用 CRLF 换行处理，逐行移除完整的 ESC 起始 ANSI 序列（CSI、OSC、DCS、PM、APC 及 `ESC f` 等），再移除剩余 C0（保留 TAB、LF、CR）与 DEL。规范化后每行必须完全相等，原材料区间仍须完整覆盖。Codex 比对沿用原规则。
- 指定快照的首份文件读取遇到权限拒绝。逐段核对原始 SHA-256 恢复材料，并验证 67 份材料与修前清单摘要一致。新版解析器接受保留流的全部 540 段，覆盖 4,121,612 原始字节，终态答案有 0 项 gaps。该诊断只用于旧运行。
- 已重建上游证据和干跑提示词。候选仍未签字，正等待新的官方干跑及当次候选绑定。离线检查和摘要见 `drw0065-ansi-visible-r15.md`。
- 督导宿主独立复跑：注册/评审 52 项，51 通过、1 项 Windows symlink 权限跳过；bootstrap/保护扫描 40 项全通过。授权文件 ESC 数为 0，候选正文与机器块哈希一致，八份作者会话互异且全部命中 forbidden，113 条 forbidden 无重复。保留流终态答案经宿主复核为 67 份材料、`gaps=[]`；该旧运行仅作诊断，不生成绑定。

## DRW-0065 第十六轮答卷材料清单诊断

- 第三次完整 agy neon 官方干跑退出 1，宿主报 `E_DRY_RUN_BINDING: answer materials differ from the current approved materials`。当时答卷校验失败未触发保留，临时目录清理了原始 stream-json，具体路径差异无从核对。该次未形成放行记录。
- 宿主现为模型返回后的答卷、实读及证据校验失败保留一份原始流，在 stderr 报告仓外 OS TEMP 路径和字节数。成功仍按原流程清理。答卷路径按原规则精确匹配，拒绝时按缺失、额外、重复分别列出有界的路径明细。
- 已重建上游证据与干跑提示词。JSON 示例中的 `materials_read` 从清单生成，覆盖全部 67 个路径，每份恰一次。候选仍未签字，本班使用离线夹具验证，未形成新的正式干跑记录或候选绑定。结果见 `drw0065-answer-material-r16.md`。
- 督导宿主独立复跑：注册/评审 55 项，54 通过、1 项 Windows symlink 权限跳过；bootstrap/保护扫描 40 项全通过。候选、八份作者链和 113 条 forbidden 均未变化，正文与机器块哈希一致，批准 bootstrap 字节哈希不变。

## DRW-0065 第十七轮 PRD 合法化工具与任务边界

- 操作员选择 A，授权 ref 为 `operator@2026-12-06T19:36-05:00:v3-process-compliance-legalization#PRD-0001.rev54`。F-01 的一次性 override 及全量 baseline 宿主已实现。督导须对注册 rev54 原字节取得 214 REQ、240 AC、PRD 六问和完整实读回执，零发现才可继续。注册包装器密封并复核合法化证据及材料哈希，在官方签字锁内复核未消费的精确 override。
- F-02 已修复。T01 的 `task_boundaries` 和 `criteria_map` 由机器块生成，注册证据逐字段复核。基线 PR、首钉评审、保护扫描、bootstrap 与督导派发/关图的缺口归干跑的 `gaps`。
- 候选未签字。九份原始作者日志均进入评审绑定、注册封装与图级禁写集。第九份 `drw0065-legalization-r17.log` 的 workspace-write 会话为 `01a24df1-a95c-7093-a685-140cc3f951ac`。候选 `drawing_hash=e632a63d24ac221cc6ff6d0acb4bdacc6e02955441be30baa4f82a908584ee45`，114 条 forbidden 互异，批准 bootstrap 字节哈希不变。
- 本班完成离线验证。68 份 DRW 批准材料中，待生成合法化 baseline 报告后再重建上游证据和干跑提示词。正式 override、评审和注册均待督导执行。验证、作者链与工作区清理交接见 `drw0065-legalization-r17.md`。
- 督导独立复跑四套离线测试：55 项（54 通过、1 项 Windows symlink 权限跳过）、40 项、2 项、13 项，合计 110 项，109 通过、1 跳过；204 份 `.tmp` Python 源文件 AST 通过。候选 65,526 字节、SHA-256=`c1e0818dc2a7c6db0bf73fb2f4919078cfa284dd807d6a75ac39dcf46bd9ed2b`，`drawing_hash=e632a63d24ac221cc6ff6d0acb4bdacc6e02955441be30baa4f82a908584ee45`，114 条 forbidden 互异；九份作者会话互异；批准 bootstrap 哈希不变。68 份材料唯一缺件为待生成的合法化报告。
- 督导另修正上游证据生成器中遗留的“八份/第十三轮”作者链描述，并让首钉补充提示词从 `MATERIAL_PATHS` 派生材料数量；已清理 worker 报告所指的空临时目录。上述修改发生在真实合法化评审和材料冻结前。
- 独立审计发现 r17 合法化宿主存在占位证据 P0、工具边界/原始证据/材料绑定/清理 P1 及恢复收据 P2，已由第十八轮修复。督导独立复跑四套测试共 115 项，114 通过、1 项 Windows symlink 权限跳过；204 份 `.tmp` Python AST 通过。候选 66,210 字节、SHA-256=`12a786aa7f28837f688e7c0bed25b06cb70f2ff0ce6c5cc0b75366760c362062`，`drawing_hash=51efdf559831049b7f2f85b43a941407b69081096fcb8e96d14900900d7192f0`，115 条 forbidden 互异；十份作者会话互异；72 份材料路径唯一，唯一缺件仍为合法化报告；批准 bootstrap 哈希不变。详见 `drw0065-legalization-audit-r18.md`。

## DRW-0065 第十八轮合法化审计修复

- 独立审计的 1 项 P0、4 项 P1、2 项 P2 已逐项处理。PRD baseline 增加原文编号、实际六问引用和占位判断校验；原始会话仅允许批准 helper。注册从密封并匹配批准清单的源码执行回放，核对原始 prompt、CLI 会话、终答、实读回执与报告。恢复时校验并散列同一次密封读取的原收据。Git 精确入库清单交督导。
- 未签字候选为 66,210 字节，SHA-256 为 `12a786aa7f28837f688e7c0bed25b06cb70f2ff0ce6c5cc0b75366760c362062`，正文与机器块的 `drawing_hash=51efdf559831049b7f2f85b43a941407b69081096fcb8e96d14900900d7192f0` 一致。115 条图级 forbidden 唯一。第十份作者日志为 `drw0065-legalization-audit-r18.log`，真实 workspace-write 会话为 `01a24e0a-7d29-7193-bb0c-aa5ea73484ca`。十份会话互异且依序命中禁写集、评审绑定和注册封装。
- 四套离线测试共 115 项，114 通过、1 项因 Windows symlink 权限跳过；204 份 `.tmp` Python 文件 AST 通过。机器哈希回推证明机器块只追加了第十份作者日志的禁写条目，F-02 的 T01 边界和判据仍由机器块派生。批准 bootstrap 字节哈希保持 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- DRW 批准材料共 72 个唯一的路径，唯一缺件为正式 PRD rev54 合法化 baseline 报告。只读账本核对到 seq 2023，本次一次性 override 与 DRW-0065 注册待督导执行。正式 baseline 通过后再重建上游证据和干跑提示词，随后串行完成干跑、首钉和注册。审计逐项证据及 Git 入库清单见 `drw0065-legalization-audit-r18.md`。

## DRW-0065 第十九轮合法化证据与运行时闭包修复

- 第二轮独立审计的 1 项 P0 和 2 项 P1 已离线修复。PRD rev54 的 214 REQ 与 240 AC 逐项核对原文 ID 和定义行，拒绝纯编号、AC 交叉引用、跨条目区间与模板理由。九份运行时源码密封并散列，runner 和会话适配器从已核对字节私有加载。合法化 binding、会话适配器和执行器进入首钉批准材料，注册按批准哈希重建 binding。
- 未签字候选 67,487 字节，SHA-256 `4b045ace40a42e3d71e674e621684dacc03ac3e4e0f6d3006469072e2608446c`，正文与机器块的 `drawing_hash=9e5ea9d6fbb70ac927c1b298a8a459c73edf7ff0dbcc3d21df09802063dfdeb0` 一致。机器块仅追加第十一份作者日志的图级 forbidden。116 条 forbidden 唯一，十一份真实 `workspace-write` 会话互异且全部命中禁写集。末位为 `drw0065-legalization-evidence-r19.log`，会话为 `01a24e1e-68d7-7eb3-a0de-06b28a362088`。
- 四套离线测试共 120 项，119 通过、1 项因 Windows symlink 权限跳过。205 份 Python 源文件 AST 通过，批准 bootstrap 字节哈希保持原值。75 个批准材料路径唯一，待真实 baseline 通过后物化合法化报告与 binding。
- 真实 override、PRD baseline、上游证据与干跑提示词重建、官方干跑、首钉、注册、激活与 Git 写入均未执行。逐项修复、复跑命令与摘要见 [第十九轮报告](drw0065-legalization-evidence-r19.md)。

## DRW-0065 第二十轮 Carbon 评审通道

- PRD rev54 合法化 baseline 与 DRW-0065 首钉共用 agy `gemini-4-carbon-high` 原始证据宿主，预算依次为 1800 秒和 900 秒。`.codist/agents.json` 的 `review.code` 和 `review.prd` 已切到 agy/google/carbon/high。施工继续用 sol，官方干跑继续用 agy neon。
- 未签字候选 67,694 字节，SHA-256 `d7b194366ba73dd0c5bfd9892204a5f7998998f2689a1eadffe81ea5a368ceea`，正文和机器块的 `drawing_hash=354ae91f6aae438453c67cb57043775501826bbd153dc9a2244cb08e73425781` 一致。117 条 forbidden 唯一，十二份真实 workspace-write 作者会话互异且全部命中禁写集。第十二份为 `drw0065-carbon-review-r20.log`。
- 首钉批准材料为 77 个唯一路径，待物化合法化报告与 binding。五套离线测试 119 通过、1 项 Windows symlink 权限跳过，206 份 Python AST 与 `codist.rules check` 通过。批准 bootstrap SHA-256 未变。
- 只读账本核对至 seq 2023。真实 override、baseline、上游证据及干跑提示词构建、官方干跑、首钉、注册、激活和 Git 写入均未执行。当前 worker 令牌读取实际仓快照遇到既有临时目录的 WinError 5，正式模型启动前仍须由督导宿主通过完整扫描。[第二十轮报告](drw0065-carbon-review-r20.md)

## DRW-0065 第二十一轮 Carbon 分块 stdin

- rev54 合法化 baseline 与 DRW-0065 首钉采用 agy Carbon 双向 stream-json。每次评审的批准材料原字节进入同一会话，每条消息内容至多 160,000 UTF-8 字节，两条路径均用 1800 秒 Windows Job 外层预算。材料块只确认接收，最终答卷取自绑定 request_hash 的 `structured_output`。全程零工具调用。官方干跑继续用 agy neon、3600 秒与 8192 原始字节 helper 上限。
- 两份 @4 binding 记录 stdin 与逐消息摘要、全部终态及审批材料覆盖。注册从密封原件重建两份 binding。首钉的三个干跑补充文件以原字节进入 stdin，报告密封、官方校验及全部语义门保留。
- 候选仍未签字、未注册、未激活。全文 68,428 字节，SHA-256 `9dfd8550899c404c0864798d8421edb1494e04323a11f1736e81ce5820d9c615`，`drawing_hash=b33f3cedb248250356b71954020f956f7586ec3b9e09a5567804d1067dd991f8`。118 条唯一 forbidden 覆盖 13 份互异作者会话。77 份批准材料路径唯一，待系统产生正式合法化报告及 binding。批准 bootstrap SHA-256 保持 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 本轮仅做离线验证。真实 override、合法化 baseline、上游证据及干跑提示词构建、官方干跑、首钉、注册、impact r2、扫描、bootstrap、激活、督导派工和 Git 写入均未执行。正式运行前由督导宿主完成完整零写入快照。[第二十一轮报告](drw0065-carbon-stream-r21.md)

## DRW-0065 第二十二轮 Carbon 行号补充视图

- r21 独立 Carbon 审计实跑 686.375 秒，4 条消息、13 份材料、零工具。原件离线重放核实结论为 fail，F-01–F-03 为 P1，F-04 为 P2。
- 两条正式 Carbon 评审路径均使用 1800 秒、分块 stdin 和最终 structured_output。共享宿主由批准原字节生成每份材料的行数与 454 条 PRD 定义的精确 1 起算区间，供模型引用。重放重算补充视图并逐字节核对，binding 记录 `supplemental_coverage`。首钉三个干跑补充文件继续按原字节和摘要传入。提示词、上游证据生成器和图纸正文已统一当前口径。官方 neon 干跑使用 3600 秒和 8192 原始字节 helper。
- 候选 69,385 字节，SHA-256 `049d526881635c1323b5dbb3879347ad58509212738f3dfb9cbc88bd198ffe29`，正文和机器块的 `drawing_hash=f2ae6e8e020a95d1537efd3c5d1636d090e5474c7467c01d2856e61cbebc1616` 一致。119 条唯一 forbidden 覆盖 14 个互异的真实 workspace-write 作者会话。77 个批准路径唯一，待生成合法化报告及 binding。批准 bootstrap 摘要保持 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 五套离线全量 126 项，125 通过、1 项 Windows symlink 权限跳过。Python AST、候选解析、规则块及只读验链通过。候选仍待正式评审，尚未签字、注册或激活。真实 override、合法化 baseline、上游证据及干跑提示词构建、官方干跑、首钉、impact r2、宿主扫描、bootstrap、督导派工和 Git 写入均未执行。[第二十二轮报告](drw0065-carbon-line-map-r22.md)

## DRW-0065 第二十三轮 Carbon 多部分终审

- 合法化 baseline 与首钉以同一会话的 5 个评审部分分摊 214 REQ 与 240 AC。宿主从注册快照派生各部分精确键集，校验逐消息 request_hash 链，按顺序确定性合并正式答卷。第五部分产生最终元数据。两份 @5 binding 记录逐部分证据；注册从九件密封 attempt 原件重放，包含 `review-parts.jsonl`。全程零工具、行号视图、独立作者链与官方报告门继续有效。
- PRD baseline 和首钉的外层预算分别为 3600 秒和 5400 秒，覆盖材料轮、评审部分和宿主重放。官方 neon 干跑沿用 3600 秒与 8192 原始字节 helper。
- 候选 70,976 字节，SHA-256 `a42318e879aec8024e1d3ada2770996ca2444ae08cb012392d35408aaecc66d8`，`drawing_hash=a71e9c4d67f1d48d842a988d0ca0e4791cb5d335b682a4ced2b8d7af845088dd`。120 条唯一 forbidden 覆盖十五份作者日志。PRD baseline 为 58 个批准路径，首钉为 77 个批准路径。
- 五套离线全量共 132 项，131 项通过，1 项因 Windows symlink 权限跳过。候选解析、规则和完整账本校验通过。正式 `drawing check --stage list` 仍卡在当前稿干跑和首钉评审记录。
- 正式 baseline 重跑、上游证据与干跑提示词生成、官方干跑、首钉、注册和激活仍待执行。离线证据与范围见 [第二十三轮报告](drw0065-carbon-multipart-r23.md)。

## DRW-0065 合法化链完成与首轮派工（2026-12-07）

- PRD rev54 合法化 baseline 已正式通过：`conclusion=pass`、`findings=[]`，报告 `reviews/PRD-0001.rev54.legalization-baseline.json`，binding `dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json`。
- 官方 neon 干跑已发布零缺口记录与候选绑定：`dispatch/DRW-0065/dry-run.md`、`dispatch/DRW-0065/dry-run-candidate-binding.json`。
- 首钉评审已通过：214 REQ、240 AC、T01 全覆盖，官方 `review check` 通过；报告 `reviews/DRW-0065.rev1.review.json`，binding `dispatch/DRW-0065/review-binding-receipt.json`。恢复边界见 `drw0065-first-pin-recovery-note.md`。
- DRW-0065 rev1 已注册 seq 2026，impact@2 r2 已写入，`protected-scan-bootstrap.json` 零错误；批准 bootstrap 已执行，activation seq 2028。
- 官方督导已启动并派发 T01：dispatch `D-d3f36e3f734d439ca7bfdab653f6d1d4`，run `49df5e71b4314065963951381e91c39e`。worker 终态 `propose_pending`，`gate-results.json` 的 red/green 命令均符合预期，`denylist.json` 为 964 项零改动零错误；尚未经督导裁决，也未 accepted。
- GitHub PR #3 已创建且未合并。当前工作树在 PR 之后还有 worker 的 `src/codist/claims.py`、`src/codist/claims_check.py`、`tests/test_remediation_claims.py` 与账本 `dispatch.ended` 改动，以及本次交接所需的配置/文档调整；新任督导须先核对，不得把旧 PR 当作已包含这些后续改动。
- Drive Review 技能与 watcher 已实测：鉴权与通知链路正常，Drive 文件夹当前 0 文件；技能阶段顺序和正文读取能力不符合操作员新流程，详见 `drive-review-skill-test.md`，已列入下一张图优先清理。

## PR #3 云端审查实测与处置（2026-12-07T06:41:24-05:00）

- Drive 报告已落盘并由督导导出正文：`PR3_第1次审查_remediation-v3-drw0065-legalization.md`，审查 SHA `7b47672d` 与当前 PR head 一致。
- 督导实跑核验后裁定 **先修、不合并**：P0-2 三道文档门禁已在本工作树修复并复绿；P0-1 属已批准 V3 合法化边界；P0-3 部分为已知 B14/时间契约夹具债；P2-1 的 worker/activation 新增回归真实存在，需独立 repair。
- 当前未提交、未派工、未 accept、未合并。完整证据、逐条裁定与 base/head 对照见 [PR3 Drive Review 实测记录](pr3-drive-review-verification.md)。

## PR #3 回归修复轮完成（2026-12-07T07:26:29-05:00）

- 真实新增回归已在独立工作树修复：activation 锁前校验/`LedgerBusy`/两类轮转竞态，以及 worker 预算与 Lifecycle 夹具；未改 `submit.py`、`ledger_store.py`、`worker_runtime.py`。
- 三轮独立复审最终 `pass`；督导复跑 13/13 定向与容差用例通过，全套 184 项仅余两条 base 既有失败。
- 已推送：修复提交 `33185ca367542303c7bf336ca9ab3718ac680d9d` 已更新 PR #3，PR 正文已加入复核文档与证据链接。
- 待办：读取绑定 PR #3 最新 head 的云端 review；当前仍不 accept、不合并、不恢复 DRW-0064/T01。

## 2026-12-07T07:39-05:00 执行规则调整

- 操作员明确要求：云端 findings 处理并推 PR 后继续跑督导程序，按本地计划推进，不等待云端复审；每个任务 accepted 后立即 PR。
- 新规则已写入 `docs/roles/SUPERVISOR.md` §5.2 与授权记录。当前 `codist.next` 仍建议派工 DRW-0065/T01；本班据此恢复官方督导，不等待新云端报告。

## 2026-12-07 agy 官方派工链修复

- failed wake 已定位为 agy 30,000 字符/Windows 命令行限制；修复改为 stdin NDJSON，并保留 65,534 字节残余 argv 守卫。
- 修复相关 165 项测试通过，真实 38,512 字符 agy 探针成功；主工作树已应用补丁，preflight/dry-run/rules/diff check 全绿。
- 旧 REQ-170/AC-196/DRW-0027 传输文本尚未同步，按操作员 07:47 直修授权作为已授权契约偏差运行，已列入 TODO 下一张图登记。
- 下一步重启官方督导继续 DRW-0065/T01。

## 2026-12-07 PR #3 第 2 次 Drive Review

- 报告绑定 `40311259`：P0=0、P1=3、P2=4、P3=1，暂不合并。
- P1-3 已用官方 grant 生命周期清理 seq 2039–2041；P1-1 平台测试/B14 与 P1-2 绑定 `.tmp` 材料分别按 B/C 记录排期。
- 复核文档已追加逐条裁决；下一次 PR 推送后以新 SHA 触发第 3 次云端审查。

## 2026-12-07T08:36-05:00 failed 终态恢复完成

- failed terminal resume 修复已应用主工作树，独立复审无 P0/P1/P2；相关 246 项测试全绿。
- r2 `terminal_resume(continue)` seq 2042 已落账，旧 wake 已归档；下一步重启官方督导继续 DRW-0065/T01。

## 2026-12-07T08:45-05:00 T01 累计包续派

- 续派 17 个门禁全绿、denylist 零改动；宿主自审因零 diff 被拒。r3 裁决 seq 2046 采用官方累计包通道，保留实现与原始红/绿收据。
- 累计包已在裁决后 head `0bf9fd23…` 重新暂存；下一步重启官方督导完成正式自审/评审链。
- stage 后状态文档更新造成材料漂移，已定位为 B60；归档旧 stage 后重新暂存，之后不再改工作区直接启动。

## 2026-12-07T08:57-05:00 T01 累计包自审漂移修复

- 新 dispatch 的 17 个门禁全绿、denylist 零改动；宿主自审因 `channel_adapter.py` 478 行触发 ARCH 棘轮门，live `arch_check` 与累计包不一致而返回 `E_REVIEW_RECORD_STALE`。
- 按操作员 07:47 授权将适配器等价压缩回 475 行；`arch check` 与 150 项直接回归通过，T01 实现/累计包/diff 哈希未变。
- r4 批准一次有界官方续派；落账后按最新 head 重新暂存，暂存后不再改工作区。仍不 accept、不合并 PR #3。

## 2026-12-07T09:07-05:00 宿主评审通道修复

- r4 派工门禁全绿，但宿主 self-review primary 的 custom-cli argv 被安全门拒绝，fallback agy 又从旧 HEAD 快照启动。
- 五类 review primary 已改为原生只读 Codex；51 项测试与真实 Codex 探针通过，T01 实现/累计包/diff 未变。
- r5 批准一次有界续派；HEAD 快照限制登记为 B63/TODO。落账后重新暂存并重启官方督导，仍不 accept、不合并 PR #3。

## 2026-12-07T09:26-05:00 T01 正式自审与洁净累计包

- 原生 Codex 自审成功：声明三文件 P0/P1=0、AC-238/c1–c5 通过；唯一 P1 是累计包混入 30 个前置禁写路径。
- 原包已归档，按 HEAD 重建的新包 `91fb3d46…` 仅含三份声明文件、undeclared=[]，红收据 mtime 顺序有效。
- F-32/F-33/F-34 三项 P2 记录后继续，owner/due 已写入 B65/TODO。r6 批准使用洁净包续派；仍不 accept、不合并 PR #3。

## 2026-12-07T09:42-05:00 T01 accepted，进入立即 PR 同步

- `task.accepted` seq 2064；正式报告 pass-with-notes，P0/P1=0、P2=4，4 项 P2 已进入 `reviews/P2-DEBT.json`，due=2027-01-06。
- 按操作员规则立即更新 PR #3，不等待云端 review；PR 合并门未满足前不执行 drawing close，也不合并 PR。
- 提交 `a377814b…` 已推送并更新 PR 正文；PR open/未合并。close wake 暂缓，待最新 SHA 云端报告与合并门。

## 2026-12-07T10:02-05:00 Review 3 放行、合并与关图

- Drive Review 3 绑定 `d901e41e`，P0/P1=0；PR #3 已合并，merge SHA `2036d4e0`，本地 main 与 origin/main 对齐。
- 督导 drained、零在途；`drawing.closed DRW-0065 rev1 seq=2065` 已落账。
- M10C `closure check` 仍被 4 项 T01 P2 与 B67 review_debt 覆盖阻断；不执行 milestone close、不自动恢复 DRW-0064/T01。关图记录将单独精确提交。

## 2026-12-07T10:58:12-05:00 通知规则修订与无人值守恢复

- 操作员明确要求：收到云端 review 通知不得仅因本次决策中断推进；只有督导明确决定暂停时才暂停，修复/裁决/PR 推送完成后务必重启本地督导，不等下一份云端报告。
- `drive-review` 技能已加入最高优先级续推规则、A/B/C 定义、无报告/过期报告时继续本地 accepted/PR 但对应 PR 不合并的口径；watcher 通知与鉴权告警同步修改。
- 技能查询脚本改为便携配置定位，不再写死本机工作区路径；修改后的技能将打包到 `<skill-export-dir>` 供另一台机器使用。
- 操作员本条授权在技能修改完成后恢复无人值守推进；DRW-0065 已关图，下一步按既有门禁恢复 DRW-0064/T01。PR #4 仍等自己的绑定报告，不合并但不阻塞本地任务。

## 2026-12-07T11:05-05:00 PR #4 Drive Review 与合并

- PR #4 第 1 次审查绑定 `ac265b8d`，结论 P0=0/P1=0/P2=0/P3=1；放行文档与详细报告均已读取。
- 合并清单通过：P0/P1 无未修项、完整 head SHA 对齐、`mergeable=true`、`mergeable_state=clean`、CodeRabbit check 为 skipped 且无失败 commit status、关图工作树干净、合并方式符合仓库 merge commit 规则。
- PR #4 已合并，merge SHA `016060c4eaad0228452ea8729b4f7c53603881ad`；`git fetch` 后本地 `main == origin/main`。
- P3-1 所指 `docs/REMEDIATION-EXECUTION-V3.md` §3 状态段已同步；Linux/B14、`.tmp` 迁移与 review_debt 覆盖债仍保留，不冒充已清。随后立即恢复本地督导，不等待下一份云端报告。

## 2026-12-07T23:18-05:00 Carbon 止损与 2machine-transfer 收窄

- Agy Carbon 独立调查完成：`dispatch/M10/investigation-drw0066-overengineering.md`。结论为确有真实缺陷，但 DRW-0066 跨图迁移、预写代码与证据仪式已严重过度工程；T01 最终报告实为 4 P1 + 2 P2。
- 操作员要求设计一次性方案；随后明确收窄：只回 DRW-0064 rev3，不继续任务，写交接并推 PR。
- DRW-0066 候选、迁移脚本与未立项预写代码已备份到仓外归档，不注册、不激活、不追加 early-handover override。
- `2machine-transfer` 已继承 T01 WIP 并合并 `origin/main=edf9dd08`；`terminal_resume(continue)` seq 2101 已落账但未消费，不产生新 dispatch。
