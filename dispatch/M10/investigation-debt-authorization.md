**结论：四笔急债都能真清偿，但不能在“不得修改任何 REQ/AC”的 repair 图内全部清偿。** 四条 AC 的 `verify` 都是只有 `kind` 和 `steps` 的 `manual`，确实缺 `why/judge/due`。补这三个字段也是修改 AC，不是改账本或补收据。最短合规路径是：**repair 图交付逐笔授权和只读复核；另经授权修订、评审并注册 PRD；最后逐笔交付授权和清偿证据。** 若不给 PRD 修订授权，正确终态仍是 `blocked`。`prd/PRD-0001.md:3014`、`prd/PRD-0001.md:3044`、`prd/PRD-0001.md:3082`、`prd/PRD-0001.md:3095`、`src/codist/closure_model.py:619`、`src/codist/closure_debt.py:172`。

**M10A 已关与七笔仍阻塞不矛盾。** 历史收据里 AC-223 跑的是四个 `unittest`，不是对生产仓运行一次 `closure_debt` 并取得七笔成功收据。修复应追加新证据，不重写 seq 1610 或历史收口包。以下以督导给定的 `--now 2026-12-02` 为业务日期；本次只读，未写代码、账本或运行测试套件。正文供宿主 `-o` 收集，未另行写文件。`docs/closure/M10A.json:1270`、`docs/closure/M10A.json:1287`、`docs/closure/M10A.json:1304`、`docs/closure/M10A.json:1321`、`tests/test_m10_debt.py:229`。

**一、授权事件：复用 grant，不新建事件类型**

选 `grant.recorded` 的新 `scope.kind="debt_extension@1"`。现有事件已经具备操作员决定来源、supervisor 写权、有效期、按 seq 撤销、经核验账本投影及实际 CLI。新建 `debt.authorized` 则需扩事件闭集、`SHAPES`、角色表、写入口、撤销目标及投影，还要防止两种授权来源并存。**复用并非只加一个枚举值**：必须补严格形状、对象一致性、锁内唯一性和实际消费者。`src/codist/ledger_shapes.py:297`、`src/codist/ledger_shapes.py:394`、`src/codist/ledger_shapes.py:415`、`src/codist/ledger_core.py:93`、`src/codist/ledger_core.py:158`、`src/codist/ledger_core.py:1095`、`src/codist/grant.py:90`、`src/codist/grant.py:188`。

建议采用以下**新 kind 专用闭集**，不改变旧 grant 或旧收据的解释：

| 层 | 精确键、类型与约束 |
|---|---|
| 事件 `payload` | 恰为 `{object:object, reason:str, expires_at:str, authorization:str, scope:object}`。`reason` 去空白后非空；`expires_at` 为带偏移时刻；`authorization` 为真实的 `operator@<决定号或时点>:<理由>`。旧 kind 的可选 `scope` 不改。依据：`src/codist/ledger_shapes.py:300`、`src/codist/ledger_core.py:624`。 |
| 对象 | 每笔一个 AC。封套 `{kind:"ac", id:"AC-40", rev:48}`，payload 内 `{kind:"ac", id:"AC-40", revision:48}`；其余三笔替换 ID。`48` 表示**债务冻结 PRD 版本**，应从冻结 pin 取，不跟随清偿时的 PRD 升版。不用一把 `milestone:M10` 授权四笔，也不用未登记的 `kind:"debt"`。依据：`src/codist/ledger_core.py:583`、`src/codist/grant.py:41`、`src/codist/closure_debt.py:51`；`git --no-replace-objects show 9564fd399e6f770b59c4161051bd6eb611811ca0:docs/prd-contract-baseline.json` 的 pin 为 rev48。 |
| `scope` | 恰为 `{kind:str, debt:str, debt_sha256:str, from_due:str, due:str, target_milestone:str, receipt_sha256:str}`。`debt` 必须是原表规范键，例如 `docs/prd-contract-baseline.json#["AC-40","manual_fields"]`；两哈希均为 64 位小写十六进制；`from_due="2026-11-30"`，`due` 为冻结行已批准的日期，本批是 `2026-12-31`，`target_milestone="M10"`。禁止列表、通配符和额外字段。行哈希是规范 JSON 的哈希，**不是**文件字节哈希。依据：`src/codist/closure_debt.py:19`、`src/codist/closure_debt.py:47`、`src/codist/closure_debt.py:106`、`docs/prd-contract-baseline.json:159`。 |
| 授权文件与索引 | 授权文件保留 `{schema,debt,debt_sha256,reason,target_milestone,from_due,due}`，值均为字符串，schema 为 `codist/debt-extension@1`。先定稿文件，事件的 `scope.receipt_sha256` 钉其**原始字节**，索引的 `authorization:{path,sha256}` 指同一字节。消费后输出命中的 `grant_seq` 与事件哈希；**不把尚未生成的事件哈希写回授权文件**，避免循环哈希。索引条目的外层仍只容许 `authorization/disposition`；引用也应严格拒绝 `{path,sha256}` 之外的键，现有 `_proof_file` 只读取它用到的键。`src/codist/closure_debt.py:132`、`src/codist/closure_debt.py:141`、`src/codist/closure_debt.py:397`。 |

**签发、唯一性与撤销。** 操作员决定，supervisor 通过 `codist.grant record` 代录；worker、reviewer、validator 不能代写。四行现有 `reason` 引用同一历史决定，讨论确实批准了**单条、写理由、绑 M10**；共同出处不是四份可互换的票。必须能从决定核到本笔理由；档案不足就请操作员逐笔确认，不能由 worker 编造。撤销沿用 `codist.grant revoke --grant-id <十进制seq>`，不删原事件。`reqdiscuss/codist/2026-11-29-m10-release.md:334`、`docs/prd-contract-baseline.json:162`、`src/codist/grant.py:31`、`src/codist/grant.py:188`。

建议唯一键为 **`(scope.kind, debt)`**，不是收据文件名、理由或可变行哈希。在账本 append **同一把锁**里检查：同内容重试返回原 seq，不产生第二条；同债不同内容拒绝；已撤销的票不能通过再贴一张同债票复活。并发和直接调用 `Ledger.append` 都不能绕过。读端再独立拒绝重复、跨债引用、封套和 payload 对象不一致。`GrantCli.record` 现在直接 append；`GrantCli.list` 的冲突按对象分组，且未撤销但已过期的记录也可进入分组，不能代替这项唯一约束。`src/codist/grant.py:145`、`src/codist/grant.py:158`、`src/codist/ledger_store.py:258`、`src/codist/ledger_store.py:268`。

**`_authorization` 的消费顺序。** 先按冻结原行核 `_receipt`，必须真有 `old`，不可用现行新增行冒充冻结行；再在同一份 `verified_events()` 上按 `check_at` 投影，唯一定位 grant。精确比较两层对象、scope 全字段、顶层 `reason`、授权来源格式、文件 SHA；核写权、撤销、涉及本票的历史撤销歧义，以及 `grant.at <= check_at < expires_at`。`project_grants` 处理撤销和未来事件，**不负责判过期**，过期边界见 `GrantCli.list`。授权成功只填授权证据；仍须 `_disposition` 成功，才把该笔从 `blocked` 改为 `cleared`。`src/codist/closure_debt.py:148`、`src/codist/closure_debt.py:337`、`src/codist/closure_debt.py:360`、`src/codist/grant.py:90`、`src/codist/grant.py:166`。

**时间和失败码。** `--now` 是算到期的日期，不是授权时钟。目前 CLI **没有 `--at`**，调用 `check` 时传实际 UTC 墙钟；库调用省略 `check_at` 则只按本地日过滤，不能以此证明小时级授权有效。建议增加仅用于只读重放的显式带偏移 `--at`；同一 instant 同一结论，无偏移、未来签发或等于到期时刻都不得放行。正式提交必须用受信宿主时钟，不能选择历史 `--at` 复活已撤销授权。对账总出口仍为 `0/2`。建议缺票或缺字段用 `E_FIELD_MISSING`，类型错 `E_TYPE_MISMATCH`，哈希、对象、日期或有效区间不符 `E_FIELD_OUT_OF_RANGE`，角色错 `E_CAPABILITY`，重复用 `E_GRANT_CONFLICT`，撤销歧义沿用 `E_GRANT_REVOKE_AMBIGUOUS`；不要让现有外层 `except ValueError` 把所有结构化错误覆盖成“缺字段”。`src/codist/closure_debt.py:364`、`src/codist/closure_debt.py:402`、`src/codist/closure_debt.py:416`、`src/codist/grant.py:173`、`src/codist/ledger_core.py:189`。

**二、四笔急债：四笔都不能豁免**

| 债 | 原判据与最短诚实修法 |
|---|---|
| AC-40 | 首次接入、规则块含版本和 digest、要求用户确认且未确认不开工。已有“不确认拒绝”和“确认后写入”测试；核实它是否也覆盖 **skill 真实提示/不开工**。若不能自动覆盖这部分，保留原步骤，明确人工为何必要、谁判、何时判；不可拿注入函数成功代替交互。`prd/PRD-0001.md:3014`、`tests/test_rules_injection.py:109`、`tests/test_rules_injection.py:118`。 |
| AC-43 | 纯表格、无代码围栏、六档状态。可直接复用定向 `ReportShape` 判据，必要时补“包含要求的表头”与“没有非表正文”的差别。`plan --write` 只能在隔离夹具准备阶段运行，不能塞进只读 `command`。没有理由为了保留 `manual` 编一个 `why`。`prd/PRD-0001.md:3044`、`tests/test_plan_report.py:175`、`src/codist/closure_model.py:639`。 |
| AC-46 | 只存在 `CLAUDE.md`、选对文件、不创建 `AGENTS.md`、重复注入仍一份、doctor 说明文件及依据。优先复用选择、注入、幂等测试；缺哪条就补哪条，尤其不要省掉 doctor 的可观察输出。`prd/PRD-0001.md:3082`、`tests/test_rules_injection.py:69`、`tests/test_rules_injection.py:131`。 |
| AC-47 | 五片一路由、200/50 行上限、不复制契约正文、一次只加载一片。已有专项清单、行限、单片说明与正文检查；把这些绑定进 verify。若要证明的是**实际加载行为**，说明文字不能代替运行观察，须另补轨迹或保留有理由的人工部分。`prd/PRD-0001.md:3095`、`tests/test_skills_inventory.py:60`、`tests/test_skills_inventory.py:79`、`tests/test_skills_inventory.py:84`。 |

这里清的是 **`manual_fields` 契约债**，不是断言四项产品功能都坏了。反过来，产品有测试也不能自动修好已注册的 PRD。保留 manual 的最小形状改动是给 `verify` 补三个真实非空字符串；`verify.due` 是人工何时判，不是再改债表的 `due`。替换为命令或 cases 时，须保留原 criterion 和步骤的全部义务。`src/codist/closure_model.py:625`、`src/codist/closure_model.py:678`、`src/codist/closure_debt.py:186`。

**退基线与注册。** 实际路径是 `docs/prd-contract-baseline.json`，不是 `prd/prd-contract-baseline.json`。外部获批 PRD 修订应一次修改四个 verify、升新 revision、重新 confirm；从基线只退 `(AC-40|43|46|47, manual_fields)` 四行，保留其他规则和 due，并把 `prd.{id,revision,hash}` 重钉到候选。旧 pin 会报 `E_PRD_BASELINE_PIN`，修好仍留行会报 `E_PRD_BASELINE_STALE`。注册拒同版改写，核 sources 覆盖与锚点单调性，并把锁内同一份候选字节交评审门。清偿端另核**最新注册 pin＝磁盘正本＝基线 pin**、唯一 AC、真实 REQ 回指及无形状违规，四行不能共用一份 disposition。`docs/prd-contract-baseline.json:159`、`:180`、`:201`、`:208`、`:376`；`src/codist/prd_contract_baseline.py:160`、`src/codist/prd_contract_baseline.py:198`、`src/codist/prd.py:475`、`src/codist/prd.py:490`、`src/codist/closure_debt.py:175`。

**评审依赖不是一条串行链。** REQ-197 的授权实现与 PRD 候选起草可并行；授权不是 PRD 注册的前置，**有效的逐笔授权和已注册的修正版**才是最终 `cleared` 的两个硬前置。还要区分：

- **一般注册门与首图门不同。** REQ-187 切点前一般注册沿用旧规则，合法占位可能登记；无论切点，首张钉该 PRD 的图必须有同版、绑定正文字节、覆盖当版**全部** REQ/AC 的独立 `review@2`，delta 或占位不算。PRD scope 从候选自身计算，不是报告自报；不能说“只改四条，就只审四条”。`prd/PRD-0001.md:2311`、`src/codist/prd.py:408`、`src/codist/prd.py:422`、`src/codist/review_placeholder.py:413`。
- **REQ-207～209 是正常自动生产真报告的前置，不是 REQ-197 schema 的前置。** 三条归 M10B：实际只读执行并验答、宿主逐项验覆盖、独立性与失败在生产端和消费端都可复核。rev52 用过**该版一次性**独立外审，不是 rev53 或三张旧图的通行证。新的一次性路径是否获准：**不确定，不能假定**。没有新授权或合规执行面，就停在“候选待审”，不能手填覆盖。`docs/plan.milestones.json:275`、`prd/PRD-0001.md:35`、`prd/PRD-0001.md:2534`、`prd/PRD-0001.md:2545`、`prd/PRD-0001.md:2556`、`dispatch/M10/investigation-doc-review.md:15`。

**REQ-185 不是替代路线。** 合规豁免要有第一把 `nature_review` grant、独立 `review.received` 与原件、`discipline_only` 且无未解 P0/P1、第二把绑定最终决定的操作员 waiver grant、`evidence.waived`、宿主同树复跑；制品、finding、报告、断言、复跑摘要与快照均需匹配，不能跳断言。这里四个缺字段都是真缺陷；而且 `prd` 没有可豁免表码，这些行无完整 waiver artifact，`E_PRD_BASELINE_OVERDUE` 明列不可豁免，现有现场豁免只接受能宿主实跑的 drawing。**四笔全部不能豁免，也不能普通裁决。** `src/codist/evidence_waiver.py:17`、`src/codist/evidence_waiver.py:199`、`src/codist/evidence_waiver.py:223`、`src/codist/evidence_waiver.py:239`、`src/codist/closure_debt.py:272`、`src/codist/closure_debt.py:297`。

**三、三条评审债：原版本仍可取，不必重开图纸**

三笔都是 `target_milestone=M10A`，所以在 **2026-12-02** 已进入对账；不是说 12 月 30/31 日已经过了。它们不在冻结的 46 条历史占位中：对 `FROZEN_REV` 的 `reviews/REVIEW-DEBT.json` 执行 `git grep`，三个图号均无匹配。`src/codist/closure_debt.py:128`、`src/codist/closure_debt.py:329`。

| kind / id / rev | due / status | 最小真实清偿 |
|---|---|---|
| drawing / DRW-0048 / 1 | 2026-12-31 / `placeholder` | 当前正本 rev12。对归档 **rev1** 补图纸级独立 `@2`，走 `superseded` 绑定；任务代码评审与 PRD rev51 评审都不是这张图的评审。`reviews/REVIEW-DEBT.json:992`、`drawings/DRW-0048.md:17`、`drawings/archive/DRW-0048.rev1.md:16`。 |
| drawing / DRW-0049 / 20 | 2026-12-30 / `placeholder` | 当前正本就是 rev20。对**当前 rev20 字节**补图纸级独立 `@2`，走 `verified`；四份任务评审不可拼成图纸评审。`reviews/REVIEW-DEBT.json:1005`、`drawings/DRW-0049.md:30`、`src/codist/review_debt.py:773`。 |
| drawing / DRW-0057 / 1 | 2026-12-31 / `placeholder` | 当前正本 rev12。对归档 **rev1** 补图纸级独立 `@2`；候选外审 r1/r2 可作输入，但能否逐项绑定注册字节、scope 和执行证据**不确定**，不能直接改名交付。`reviews/REVIEW-DEBT.json:1044`、`drawings/DRW-0057.md:38`、`drawings/archive/DRW-0057.rev1.md:37`。 |

本次把三份归档 Markdown 的机器块按仓库口径去 `confirmation` 后重算，均与债行及 `.revN.json` 快照中的 `drawing_hash` 相等，依次为 `c9b98655…`、`8e486536…`、`79431c24…`；另用 `Get-FileHash` 核了 Markdown 原始字节，依次为 `d0a35746…`、`fa05c0e6…`、`be000b4e…`。**机器块哈希和评审输入字节哈希不是同一个字段。** 这证明有材料可以补审，不证明评审已经发生。`src/codist/declarations.py:110`、`drawings/DRW-0048.rev1.json:1`、`drawings/DRW-0049.rev20.json:1`、`drawings/DRW-0057.rev1.json:1`。

**现场检查建议：** 保留原行，不删占位历史文件；外部审核完成后只更新对应行 `status=reviewed` 与证据引用，不改 artifact、due、归属。`_clearance` 在已有成功收据校验之后，用原债身份、原 artifact 哈希、现行行、同一 `check_at` 的已验证注册事件，调用单行 retro 判定；要求 `findings=[]` 且 binding 为 `verified/superseded`。不能只看 `binding_of()`、`status`、文件存在或整表 exit 0。对有归档的 superseded 图，额外将**实际送审归档**的字节摘要与独立执行收据对上：旧 retro 分支对历史字节只验哈希形状。`src/codist/closure_debt.py:227`、`src/codist/review_debt.py:689`、`src/codist/review_debt.py:826`、`src/codist/review_debt.py:844`、`src/codist/review_debt.py:923`。

两个容易误判的边界：

- retro 的 `fail` 也可表示“确实审过”，**不表示制品通过**。保持原门语义：单列“已补审”和“可放行”；未关闭 findings 仍走原门和债务流程，不能借 `reviewed` 一并清掉，也不能反向改写历史注册。`src/codist/review_debt.py:835`、`prd/PRD-0001.md:2311`。
- 三行都是冻结后新增。若同时删现行行和索引，`before ∪ after` 可能根本枚举不到该笔；整表覆盖又是按 drawing **ID**，不保证这一个 rev。七笔验收必须从**独立固定的修前输入**核这三个 `(kind,id,rev,hash)` 均存在、有处置；不能在验收时从已被修改的活表重新生成预期集合。当前三行也缺 REQ-188 要求的原始 `code`，不能事后填码给自己裁决。`src/codist/closure_debt.py:329`、`src/codist/review_debt.py:1040`、`src/codist/gate_adjudication.py:117`。

**四、六类非 PRD 债：底层能力与清偿接线分开算**

**六类现在都没有接入普通 `cleared`。** 已接的只有 PRD 和 `run_debt`；后者不在这六类里。下面是建议的只读检查，不是现有交付。每个分支都应从原债生成检查键，先核成功源收据，再现场验证；不让收据指定任意命令，不创建新的消账写入口。`src/codist/closure_debt.py:227`、`src/codist/closure_debt.py:243`。

| 表 | 可复用事实 → 单笔通过条件 |
|---|---|
| layers | 已有真实导入扫描和不看 allowlist 的 `forbidden_imports`。绑定注册 ARCH 与原 `(from,to)`；例外已退，扫描完整，该边不存在或按已批准的现行层约束确实合法。不能靠删模块声明或放宽层边消债。`src/codist/arch_layers.py:283`、`src/codist/arch_layers.py:322`。 |
| clock | 已有逐文件 AST 扫描。绑定原 `(path,line)` 和原调用，例外已退；同一调用挪一行仍须拒绝。路径失踪、重命名或解析失败不能当“零命中”，须能说明原调用去向。`src/codist/closure_debt.py:84`、`src/codist/arch_clock.py:36`。 |
| ratchet | 已有注册锚点、逐路径实测及额度投影。绑定 path、原债是什么超限、合法锚点；若清的是超限例外，就证明实测已回到无该例外也合格的范围。有效 headroom、抬 baseline 或只把 due 去掉，都不等于清偿。`src/codist/arch_ratchet.py:91`、`src/codist/arch_ratchet.py:229`。 |
| capability | 已有逐项 `claimed_by` 解析。绑定原 capability，独立确认实际能力及合法 REQ/AC 回指，或已注册图纸 task 的 `produces/infrastructure`；不要把删整行、邻项 claim 或对空列表调用检查当成功。`src/codist/checklist.py:628`、`src/codist/checklist.py:720`。 |
| manual | 已有 `manual_status(root,ac_id,…,today)`。要求同 AC 的有效 `verified`、`by/at/evidence` 可核，并复核证据属于本笔；不能拿 PRD 的 `manual_fields` 修复代替人工事实。原门**任何状态**在 `due < today` 时都拒绝；晚补无法按原门通过就报告阻塞，不在适配器里换日期。`src/codist/checklist.py:1162`、`src/codist/checklist.py:1199`。 |
| review | 已有单行 retro 判定，但还未接清偿；用上一节的原版本、真实 `@2`、scope、pins 和执行证据。冻结的 46 行只核格式及原样保留，不进补审队列。`src/codist/review_debt.py:844`、`src/codist/closure_debt.py:346`。 |

**五、AC-223 回归与四禁区**

现有四个用例**都不必放松**。`test_prd_check_green_at_close` 要保留“PRD 绿、整个对账仍可 exit 2”；`test_each_due_debt_disposed` 中的其他表仍是伪凭证夹具，新增 verifier 后仍应逐个 `blocked`；`test_batch_due_shift_rejected` 的冻结 due 比较不能删；`test_four_urgent_debts_require_separate_settlement` 现有夹具没有真 grant，即使四笔已得到 `disposition_status=cleared`，总状态也必须仍是 `blocked`。**另起真账本正例**，不要把这四个红控改绿。另一个测试第 454 行断言的是“仓库尚无此契约”的旧诊断，实施后可改成精确断言“本笔缺匹配的已验证 grant”及错误码；保留原 `blocked/cleared` 双状态断言。这是换失效诊断、**不换验收判据**。`tests/test_m10_debt.py:229`、`tests/test_m10_debt.py:253`、`tests/test_m10_debt.py:295`、`tests/test_m10_debt.py:309`、`tests/test_m10_debt.py:444`。

必增反例与正例：

- **授权边界：** 四文件自签、一个 grant 给四笔、对 AC 错规则、错冻结哈希、只匹配现行哈希、错封套、错角色、同债两 grant、撤销歧义、未来事件、无时区、`check_at == expires_at`；并发重复写和低层 append 也测。至少一个正例从真 `grant record` 经 `verified_events` 到真消费者，而非 mock `_authorization`。`src/codist/closure_debt.py:141`、`src/codist/grant.py:90`、`src/codist/ledger_store.py:268`。
- **清偿边界：** 只给授权、只退基线、修邻 AC、未注册新稿、注册后磁盘漂移、删 REQ 回指、复用文件、普通裁决、以 waiver 替真契约缺陷，均拒。正例逐次补齐四笔，只改变对应一笔；撤其中一票也只让该笔转红。`src/codist/closure_debt.py:175`、`src/codist/closure_debt.py:186`、`src/codist/closure_debt.py:295`、`tests/test_m10_debt.py:354`。
- **评审边界：** 后继版代原版、任务代码评审代图审、空答卷、仅 probe、手填覆盖、`status=reviewed` 无原件、漏一笔、删除行与索引、改动第 46 条历史占位；另测 `fail` 不得被投影为制品 pass。最终真仓收据应同时显示**四笔 `urgent=cleared`、三笔原版本已处置、46 行未动、`prd_check_exit=0`、总 exit 0**。`src/codist/review_debt.py:835`、`src/codist/closure_debt.py:331`、`src/codist/closure_debt.py:414`、`tests/test_m10_debt.py:279`。

`operator.override` 只授权其明确对象与动作，不是四个 grant、PRD 代签、独立评审或批量清债。删断言、删 AC 步骤、跳过七笔之一属于**收窄验收**；免 P2、调整 REQ-39 上限、翻已有 ADR/层边/技术选型、二次 argue，均不得夹带。督导不代写代码、测试或评审正文。按项目待办对照，本图覆盖的是逐笔证据与接线，不重做 M2 制品闭包；文档执行面归 M10B，PRD 修订归另行授权，不改 M10A 历史。`prd/PRD-0001.md:2213`、`src/codist/supervisor_authority.py:344`、`docs/M2-INPUT-GAPS.md:97`、`docs/M2-EXECUTABILITY-DESIGN.md:368`、`docs/M2-DESIGN-REVIEW.md:54`、`docs/HANDOFF_TWO_MACHINES.md:8`。

**建议的任务拆分与施工顺序**

行数按物理行。默认 400；`closure_debt.py` 已冻结 **428**，历史授权上限 **450**，不是当前自动有 22 行余额。`ledger_shapes.py`、`ledger_store.py`、`ledger_core.py`、`review_debt.py` 的 rev67 基线分别为 **605、423、1102、1985**。优先等量抽取或减行，不压行规避门；需增长或新增生产模块先取得合法额度/模块准入。下列新文件名是建议写集，不是已注册 EP；既有 CLI 按引用接线，不伪称本图创建。`src/codist/arch_review.py:275`、`arch/ARCH-0001.md:8`、`arch/ratchet.json:26`、`arch/ratchet.json:94`、`arch/ratchet.json:102`、`arch/ratchet.json:162`、`src/codist/arch_ratchet.py:243`。

| 顺序 / 边界 | 职责、写集与预算 | EP / wiring、必测与交付 |
|---|---|---|
| T1 · repair | 定义授权闭集及锁内唯一性。`src/codist/debt_extension.py` 新建 ≤160 行；`src/codist/ledger_shapes.py` ≤605、`src/codist/ledger_store.py` ≤423；`tests/test_debt_extension_contract.py` ≤240。角色表不改。 | 既有 `codist.grant record/list/revoke` → `Ledger.append` → 新 kind。交付 golden payload、错角色/对象/多键/重复/并发/撤销与旧 kind 兼容收据。 |
| T2 · repair，依赖 T1 | 授权消费、可信时刻、错误码。`src/codist/debt_extension.py` 累计 ≤240；`src/codist/closure_debt.py` 目标 ≤428；`tests/test_debt_extension_consumption.py` ≤300；`tests/test_m10_debt.py` 仅替换失效诊断。 | `closure_debt.main → check → _reconcile → _authorization`。交付真 grant 红绿、跨债/过期/撤销红控，以及“授权成功但未清偿”收据。 |
| T3 · repair，可与 T1 并行 | 接 review 单笔检查。`src/codist/closure_review_debt.py` 新建 ≤180；`src/codist/review_debt.py` 如需公开纯接口，守 ≤1985；`tests/test_closure_review_debt.py` ≤300。`src/codist/closure_debt.py` 的共享接线串行合入，守 ≤428。 | `_clearance → 单行 retro → 同时点注册索引/执行收据`。交付 verified 与 superseded 两条真消费链、三笔固定预期、漏行和错版反例；不改全局 retro 语义。 |
| T4 · 其余五表，非七笔最短路径 | `src/codist/closure_exception_checks.py` 新建 ≤280；`tests/test_closure_exception_checks.py` ≤350；共用 T3 分派点。没有原债事实绑定的分支保持拒绝。 | 每表做“原对象仍红 → 真修后绿 → 修邻项仍红”；验证不写仓、不调用任意收据命令。可独立验收，**不拿五表设计代替七笔实证**。 |
| 外部 A · M10B / 操作员 | REQ-207～209 正常文档执行面留 M10B，本 repair **零写集**。如另批一次性独立外审，决定须点名候选、范围、有效期与证据，不复用 rev52 批准。 | 真实只读执行 → 同次答卷 → 宿主逐项覆盖 → 消费端复核；四份报告均不得以 probe 代审。`prd/PRD-0001.md:2534`、`docs/plan.milestones.json:275`。 |
| 外部 B · PRD 权限 | 单独授权后，若下一版仍为 53：`prd/PRD-0001.md`、`docs/prd-contract-baseline.json`、`reviews/PRD-0001.rev53.review.json`；由注册器产生 `prd/PRD-0001.rev53.json`、`prd/REGISTRY.json` 与事件。版本被占则重新定版、重审。**不进 repair 写集。** | `prd confirm/check/register → _verify_prd`。交付逐 AC 等价性对照、四行精确退账、最新 pin 与全范围评审；有可执行形式的 AC 提交定向运行收据。`src/codist/prd.py:490`、`src/codist/prd_registry.py:99`。 |
| T5 · 单笔签发、补审与最终验收 | 具权人员落四个 grant；补 `reviews/DRW-0048.rev1.review.json`、`reviews/DRW-0049.rev20.review.json`、`reviews/DRW-0057.rev1.review.json`，只更新 `reviews/REVIEW-DEBT.json` 对应三行。索引 `docs/closure/debt-dispositions/M10A.json`；同目录按七个固定 stem `ac40/ac43/ac46/ac47/drw0048r1/drw0049r20/drw0057r1` 各交 `*.disposition.json`、`*.clearance.json`、`*.source.json`，仅四个 AC 另交 `*.authorization.json`。 | `grant` 与文档评审分别出证 → `closure_debt --milestone M10A --now 2026-12-02`。交付七笔逐项结果、实际核验时刻、事件 seq/哈希、定向回归和只读复跑收据。缺任何外部前件即保留对应 `blocked`，不补写历史收口。 |