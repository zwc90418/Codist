# 操作员授权记录（M10A）

本文件只记「操作员当时说了什么」与督导据此构造的授权串，不改 PRD/ARCH 权威。
机器可读的授权事实仍落在账本（`grant.recorded`）与各回执里。

## 2026-11-30T08:09+08:00 · M10A T02 两项授权

**操作员原话（逐字）**：

> 授权不是通过提示词？授权串我不知道怎么输入,我同意授权

**语境**：督导在上一轮报告中说明 T02 卡在两点，并请操作员二选一（A 批准棘轮增长 / B 改设计）并给出 `historical_close@1` 的授权串。操作员据此**同意授权**，并说明授权以提示词形式给出、无需手写授权串。

**因此认定的授权范围**（督导据本条构造 `capability_ref`）：

1. **历史图销账**：允许对 `dispatch/M9/historical-close/manifest.json`（`sha256 05004e42c968ae5d1ac97c3dce34bc912a4f343b4de025aac5fda2419f428b09`，21 张图）使用一次真实 `historical_close@1` 授权并逐项关图。
   `capability_ref = operator@2026-11-30T08:09+08:00:m10a-historical-close`
2. **棘轮增长**：同意为 M10A 的越线模块批准一次性增长额度（`drawing.py`、`closure.py`、`ledger_shapes.py`、`worker.py`）。具体登记方式（ARCH 修订或等价机制）由督导按仓规执行。
   `capability_ref = operator@2026-11-30T08:09+08:00:m10a-ratchet-growth`

**边界**（督导不得据此扩张）：不缩 REQ-178 的其余禁区；不豁免 P2；不改 REQ-39 的长期上限设定；授权只覆盖上面两项，且每条授权都必须绑定其证据（清单字节 / 实测行数）。

## 2026-11-30T08:18+08:00 · 棘轮额度量化为「单文件 ≤ +50%」，并由督导逐例裁量

**操作员原话（逐字）**：

> 明确是记录授权你对所有文件最多50%的上限根据实际情况由你批准，但需要注意不要滥用明显应该新起文件的你最好拦住，至于升一次 ARCH 版本并重走登记 + 影响面记录，根据实际情况你有权安排优先或者按你的建议走，继续无人值守

**因此认定的授权范围**（本条把上一条第 2 项的「一次性额度」量化为可执行判据）：

1. **增长上限**：对 R1 基线内的任一文件，允许其行数增长 **≤ 基线的 +50%**；超过 +50% 的必须新起文件，不得继续在旧文件里堆。
2. **裁量权在督导**：每条增长由督导按「该模块的变更理由是否单一、拆分是否真的减少跨目录修改」逐例批准或拒绝（R16）；**不得滥用**——若某一簇逻辑明显应独立成新文件（如新的检查族、新的检查器、新的输出格式），督导**必须拦下并要求新起文件**，而不是给旧文件加额度。
3. **落地时机由督导排**：ARCH 升版 + 重走登记 + 影响面记录（冲击锥）何时做、是否先做，督导可按施工顺序自主决定；本授权不规定先后。
4. `capability_ref = operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct`

**督导自设的更严边界**（防止「50% 一把梭」）：

- +50% 是**上限不是目标**：每次批准都要在 `dispatch/M10/status.md` 写明「文件、原行数、现行数、批准理由、为何不拆」。
- 单次派工里**只准长一个模块**；同一次派工不得同时给两个以上越线模块加额度。
- 新增的独立检查族/独立输出器一律**新起文件**，即使旧文件仍在 +50% 以内。
- 该授权不改变 `arch/ratchet.json` 的机制要求：落地仍须 ARCH 基线登记，`arch_ratchet.check_repository` 仍须「工作区基线 sha == 账本标记」才绿。

## 2026-11-30T18:05+08:00：督导派工链缺陷调查与修复授权

操作员原文（2026-11-30，本会话）：

> 督导的4层原因我认为需要调查一下，如果有必要升PRD的代价也要解决这个问题，另外你到第二张图收口就停下，后面我希望必须解决督导你遇到问题

记录解读（督导代述，供后续引用）：

1. **调查对象**：常驻督导（`codist.supervisor run`）无法承担自动派工的四层原因——D7/D12 沙箱临时目录与 TEMP、`code_bundle` 无调用方、`propose_pending` 重放停摆、D11 缺显式重派入口。
2. **授权范围**：为消除这四层原因，**如确有必要可以升 PRD**（即新增/修改 REQ/AC 并重走登记与影响面），代价由操作员承担。这是对"PRD 只能操作员改"这条禁区的一次**具体授权**，只覆盖"让督导派工链可用"这一目的，不覆盖收窄范围、放弃 P2、调整 REQ-39 上限。
3. **节奏**：第二张图（DRW-0049 / AC-210）收口后**停止出图**；之后的工作重心是解决督导自身的问题，不是继续铺 M10A 其余三张图。
4. 已据此停掉 DRW-0050/0051/0053 三条出图线（提示书保留，随时可续），并把 DRW-0052 压着不派。

## 2026-11-30T20:05+08:00：追加需求——验收缺陷触发的重开闭环

操作员原文（本会话，选择方案 B 时追加）：

> 现在先按你给的B也就是第一个方案做，但是要新增一个需求就是用户可以提出实际场景验收有问题要求重新开已关闭的图纸修复相关问题，这条链路要能通还要简便

解读与授权（督导代述）：

1. **新增一条需求**（下一轮 PRD 升版时落地）：操作员在实际场景验收发现已收口图纸的问题时，能提出「重开这张图 + 修这个问题」，链路必须**跑通且简便**。
2. 这条需求属于**产品行为**（对已收口图纸的重开闭环），不借实现修复顺手引入；按禁区纪律，落地时要有自己的 REQ/AC 与验收用例。
3. 本轮（方案 B）**不升 PRD**：该需求先以草案形式停在 `dispatch/M10/parked-requirements.md`，与「清单生产者 / 暂停后恢复」一起进下一轮全量 PRD 评审。

## 2026-11-30T21:10+08:00：督导交接（第二班 → 第三班）与授权承继

操作员原文（本会话，逐字）：

> 鉴于你的对话轮次来到了103轮，请你交接督导给你新建的DSH会话，还是先讲明你任期内做过的、要做的、踩过的坑、目前的情况、以及无人值守授权转授还有最终要的是督导、已经关闭图的重开重修和你目前建议的时机和方案，让它先给你确认理解无误后你直接让它开始继续按照进度向前推进

记录解读（督导代述，供后续引用）：

1. **交接对象**：新建的 DSH 会话接任督导；交班条件是它先复述理解、经前任核对，再由前任下「按进度推进」的指令。
2. **授权承继**：2026-11-30 各条授权（08:09 历史关图 + 棘轮增长、08:18 单文件 ≤+50% 与 ARCH 节奏、18:05 督导派工链调查与必要 PRD 升版、20:05 重开闭环新需求）**随督导职责一并转授**给接班会话，范围不变、四禁区不变。
3. 新增 capability_ref 前缀：`operator@2026-11-30T21:10+08:00:m10-unattended-succession#<object>`；M10A 既有对象可沿用 `operator@2026-11-30:m10a-unattended#<object>`。
4. **不转授**（四禁区原样保留）：① 无操作员授权串的 PRD 代签；② 删/翻 ADR、层、层边、技术选型；③ 收窄范围、豁免 P2、改 REQ-39 上限（**含「验收缺陷是否另立重开预算」**）；④ 二次 `argue` → `BLOCK_VERDICT_CONFLICT`。
5. 交接书：`dispatch/M10/HANDOFF-SUPERVISOR-r2.md`；接班复述：`dispatch/M10/successor-ack-r2.md`。

## 2026-12-01T00:10+08:00：夜间无人值守代决授权（第三班）

操作员原文（本会话，逐字）：

> 夜间我需要你进行无人值守，在无人值守阶段除了四禁区事件外你都可以代决，未遭遇四禁区事件或硬件环境等问题时不得停下，优先考虑自愈，所有文档你都可以代签，棘轮审批你代我审批，需要注意的是，同一个任务修2次以上，同样问题没修好或者问题数量不收敛，你需要查看是否代码质量问题，如果是代码质量问题继续修，如果不是启动一个codex 6.2 astra思考强度high的调查 wokrer（简称调查worker）调查为什么会这样，并给你提供最优根治方案的参考，你综合所有信息后可以调整修理方案提高修理效率。在代决事件中如果遇到复杂，你那不准的也可以启动调查worker来协助调查给意见，帮助你决策准确，如果你有其他问题现在问我，如果没有的话不需要做其他动作，告诉我你明白了即可

督导就三处禁区边界当场请示，操作员三答（逐字／选项）：

1. **禁区③「验收缺陷是否另立重开预算」** → 选择「单独计预算，上限 3 次，逐次记账」。
   即：验收缺陷触发的返修**独立计数**，不占 REQ-39 每任务 3 次；独立预算自身上限同为 3 次，每次重开写事件留痕（`task.activated` 的 reason 里写明「acceptance-defect reopen <n>/3」）。
2. **禁区①「PRD 代签」** → 自定义答复逐字：「包含截止目前已经讨论清楚的需求，不包括你后来遇到的认为应该增删改的需求」。
   即：**截至 2026-12-01T00:10 已讨论清楚的需求**（含 `dispatch/M10/parked-requirements.md` 里的三条：已收口图重开重修、清单生产者 REQ-159 域、暂停后恢复 REQ-174 域）可由督导代签并注册；督导**后来**认为应增／删／改的需求不在授权内，必须先问操作员。
3. **停机边界** → 选择「只有本机、磁盘、DSH 服务、账本不可写才停」。
   通道瞬断、astra 启动失败、模型临时不可用、工具报错一律属自愈范围（有界重试 2–3 次、间隔 20–30 秒；仍失败则起调查 worker 定位，不静默降级）。

**因此认定的授权范围**：

1. **代决**：四禁区以外的事项（派工、验收、重开、关图、排期、文档代签、修订顺序）由督导直接决断并记账，不停机等确认。
2. **PRD 代签**：范围见上条第 2 项；注册与联签一律带授权串。
3. **棘轮审批**：督导代操作员逐例批准／拒绝单文件 ≤ +50% 的增长（沿用 08:18 判据：上限不是目标、单次派工只长一个模块、明显该新起文件的必须拦下）；ARCH 升版 + 重走登记 + 影响面（`impact@2`）的时机由督导排。
4. `capability_ref` 前缀：`operator@2026-12-01T00:10+08:00:m10-night-unattended#<object>`。
5. **收敛纪律**（操作员明示的施工方法，非建议）：同一任务修 **≥2 次**仍不收敛、同类问题没修好、或问题数量不降时，先判「是否代码质量问题」——是则继续修；不是则起 `gpt-6.2-astra` + `reasoning_effort=high` 的**调查 worker**（提示书写明「只调查、不改代码、给最优根治方案与证据」），督导综合其结论后调整修理方案。

**仍不转授**（四禁区剩余部分，与 21:10 条一致）：② 删／翻 ADR、层、层边、技术选型；③ 之外的收窄范围与豁免 P2；④ 二次 `argue` → `BLOCK_VERDICT_CONFLICT`。①③ 的具体边界以本条三答为准。

## 2026-12-01T02:27+08:00：M8 冻结里程碑的 operator.override（backlog P）

操作员原文（本会话，逐字）：

> 就按这个实施

**语境**：督导报告 DRW-0055（评审通道支持非 code 类型）已通过 `drawing check --stage list`，但注册被 `E_MILESTONE_NOT_READY /milestone: M8：该里程碑已收口（冻结），要改先 operator.override 并重新收口` 拒绝；并说明换成 M10B 会因 `REQ-167` 属 M8 而 `E_TRACE_OUT_OF_SCOPE`，且 PRD rev52 的注册正卡在这条修复上（环）。督导给出两条路径并推荐第 1 条：**给 M8 一条 `operator.override`**（理由：backlog P 是 REQ-167 的实现缺陷、属 M8 范围，影响面仅评审通道的类型路由，不改既有行为）。

**因此认定的授权范围**：

1. 允许向账本写一条 `operator.override`，`scope = {"drawing_id": "DRW-0055", "revision": 1}`，用于在已收口的 M8 上注册这张修复图；
2. `reason` 须写明"backlog P 是 REQ-167 的实现缺陷、属 M8 范围；影响面仅评审通道的类型路由，不改既有行为"；
3. `capability_ref = operator@2026-12-01T02:27+08:00:m8-override-drw0055`；
4. **边界**：本授权只覆盖 DRW-0055 rev1 的注册，不覆盖修改 M8 的既有图、不放宽 `arch check` 的棘轮判据、不改 `review_channel.py` 的 1402 行固定锚（P 的改法仍须净增 0）。

## 2026-12-01T08:15+08:00：A 方案（backlog Q 的新需求与一次性外审）

操作员原文（本会话，逐字）：

> 我批准并授权A方案

**语境**：督导报告独立调查 `dispatch/M10/investigation-doc-review.md` 的结论——`review run` 的退出码 0 只表示报告发布成功；文档类评审的正文不进通道（`src/codist/review.py:813`、`src/codist/review.py:987`）；PRD 注册门按项核对 coverage，而 rev52 有 206 REQ / 232 AC，把这些 ID 抄进 coverage 不是评审；并给出三条路径请操作员选。被批准的 A 方案是督导原表述：

> 批准新 REQ（我按调查建议拟文本，M10B），并批准一次「独立外审的启动安排」——因为存在自锁（新 REQ 要进 PRD，PRD 注册又要 Q），这是唯一能同时解开两头的路径。

**因此认定的授权范围**：

1. 允许新增三条需求 `REQ-207`/`REQ-208`/`REQ-209`（对应 `AC-233`/`AC-234`/`AC-235`），认领 backlog Q（文档类评审只探针不执行），归 **M10B**；文本以 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#02/#03/#04` 为准。
2. 允许把这三条并入**尚未注册**的 rev52：账本最大已注册版本仍是 rev51，`prd check` 要求 revision 必须是最大已注册版 + 1，故不另开 rev53；既有 202 REQ / 228 AC 一字不改。
3. 允许为本次 rev52 注册执行**一次**独立只读外审（`gpt-6.2-astra` / high / 只读，由督导运行），并把报告转写为 `reviews/PRD-0001.rev52.review.json`。这不是给空报告补字段、不豁免任何门禁：外审判 `fail` 就不得注册。该**启动安排**覆盖同一评审对象的复评轮次（r1 判 fail → 按清单改稿 → r2 复审），因为「修订后的字节不能沿用旧报告放行」；它不覆盖换对象、不覆盖跳过评审。
4. `capability_ref = operator@2026-12-01T08:15+08:00:m10b-doc-review-req`。
5. **边界**：本授权只覆盖上述三条新需求与本次 rev52 的一次外审；不放宽注册门、不取消 Q 的后续实现（REQ-207～209 的施工图另行开图）、不认领 backlog 里其它条目。


## 2026-12-01T13:39 操作员决定：AC-223 三类合规凭证所需契约前移进 M10A（A 方案）

**原话（选项原文）**：「A：前移 M10B 契约」——先注册 `evidence.waived` / `finding.adjudicated@2` 与逐笔清偿收据契约，T03 再按完整 AC-223 交付。多一轮图纸与施工，但 AC-223 完整。

**背景**：T03 两轮独立评审均 fail（P0=1/P1=6，P0=1/P1=4），调查 worker（`dispatch/DRW-0057/T03/investigation.md`）结论是"AC-223 的完整正向路径在当前契约下不可交付"，因为 REQ-185 的 `evidence.waived` 事件类型未登记、REQ-188 的 `finding.adjudicated@2` 未接通，而这两条按 plan rev36 排在 M10B。

**已执行**：plan rev37（`milestones.confirmed` seq 1535）把 REQ-185 / REQ-188 从 M10B 前移进 M10A，并把 ARCH pin 从 rev56 重钉到 rev59；M10A 12 条、M10B 10 条、209 条 REQ 全覆盖不变。

**未执行前不做的**：不缩减 AC-223 验收、不把未交付的正例写成已交付、不让 worker 继续弱化断言换绿。


## 2026-12-01T14:47 操作员决定：worker 通道改为 agy 第一

**原话**：「从下个任务开始worker优先级替换为agy第一，模型gemini4 neon,思考强度high，review不变」。

**落地**：`.codist/agents.json` 的 `worker.code` 改为
`agy / provider=google / model=gemini-4-neon-high / effort=high / priority=1`
与 `codex / model=gpt-6.2-sol / effort=high / priority=2`；
`review.code`、`review.prd` 保持原样（`gpt-6.2-astra` priority=1，`gemini-4-carbon` priority=2）。

**通道自检**：`agy --output-format text --model gemini-4-neon-high --effort high --mode plan --sandbox --print=<小提示>` 退出 0 并正常回话，通道可用。
worker 派工形态（写模式）：`agy --output-format stream-json --model gemini-4-neon-high --effort high --mode accept-edits --dangerously-skip-permissions --add-dir <仓库根> --print-timeout 7200s --print=<prompt>`。

**边界**：T05 已在 codex 上开工，不中途换通道；**从 T06 起**按新优先级派工。评审（含 T03 的 r3 复审）仍走 `gpt-6.2-astra`，不变。

## 2026-12-01T15:00 代决：T05 写权不足，rev4 新增 T08

- 依据：夜授权「除四禁区事件外都可以代决，优先自愈；所有文档可代签」。本条不触碰四禁区：不扩需求范围、不改 ADR/层级、不收窄范围、不豁免 P2。
- 代决内容：DRW-0057 以 `--reason repair` 升 rev4；新增 `kind=repair` 的 **T08**（承接 T05 因冻结而无法持有的写权：容差入口 `activation.py`、码表 `codes.py`、文档镜像 `docs/DRAWING-CODES.md`、`tests/test_gate_decoupling.py`、新建 `tests/test_m10_tolerance.py`）；T06 增交付物 D-34（`closure_debt.py`，AC-211 的真实豁免消费点）。
- 依据事实：T05 已被 `task.activated`（seq 1536）冻结、`accepted_freeze` 逐字不可改；`--reason scope` 要求真的增删 REQ/AC，加任务不算，故用 `repair`（唯一允许新增任务的理由，且只许 repair/fix-only）。
- worker 通道：按操作员 2026-12-01T14:47 指示，从 T08 起首发 agy（`gemini-4-neon-high`、effort high、`--mode accept-edits`），prompt 走 stdin。

## 2026-12-01T15:40 代决：T06 因写集/预算不可行改由 T09 承接；记 4 笔棘轮额度

- 依据：夜授权（除四禁区外代决、优先自愈、文档可代签）。
- 棘轮额度：凭账本 seq 1466 `grant.recorded`（`operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct`，`ratchet_headroom@1`，M10A，到期 2026-12-31，「单文件 ≤ +50%，督导逐例裁量」）为 `ledger_shapes`/`closure`/`drawing`/`closure_model` 记 4 笔 `ratchet.allocated`（seq 1548–1551），增量分别为 +40/+31/+32/+31，均低于 `max(from,400)+200` 上限。
- 图纸 rev5：新增 `kind=repair` 的 T09 承接 AC-211 全量交付；不新增/不删除 REQ、AC；T06 与其它任务一字未改。
- 理由留痕：T06 的写集缺 4 个契约测试与 `closure_model.py`，且其声明的净增预算（`closure ≤ +7`、`drawing ≤ +2`）在 `effective_line_limit` 余量为 0 时不可能成立；T06 已冻结，故按 `repair` 新增 T09。

## 2026-12-02T12:57 无人值守授权（含交接与继任授权）

**原话**：「现在开始无人值守，所有授权沿用上一次给你的授权。你的目标仍然是M10A收口，收口之后，将所有应该交接的信息交接给你新建的DSH会话，并移交督导，我对你的所有授权对新督导同样授权，将你踩过的坑告诉它，不要再踩，另外让它一定记住不得在没有碰到四禁区问题，或者复杂问题还没有派独立调查worker就停下来。下一任督导的目标是M10B收口」

**授权承接**

- 沿用 2026-12-02T00:10 夜授权：除四禁区事件外代决、优先自愈、所有文档代签、棘轮审批代签。
- 沿用 2026-12-01T13:39 A 方案：`evidence.waived` / `finding.adjudicated@2` 契约前移进 M10A。
- 沿用 2026-12-02T01:00 A 决定：AC-211 走树快照复跑，`mint_host_run` 同进程伪造单列记债。
- 四禁区不变：① PRD 超范围共签；② 删改 ADR/层级/层边/技术选型；③ 收窄范围、豁免 P2、改 REQ-39 上限；④ 第二次 `argue` → `BLOCK_VERDICT_CONFLICT`。

**本班目标**：M10A 收口 —— AC-211（T13 起）、AC-214（T07）、AC-223（T03 r3）、AC-224（T04），加 plan pin、关图、`closure confirm M10A`。

**收口后的动作（本班必做，不是可选）**

1. 写交接书（含踩坑清单、通道事实、未竟项、下一任的第一批动作）。
2. 新建 DSH 会话并把交接受权与目标告知新督导。
3. 新督导持同等授权，目标 M10B 收口；不得在未碰四禁区、且未为复杂问题派独立调查 worker 的情况下停下。

## 2026-12-02T23:43 操作员追加的收敛规则（长期有效）

> 原话：「如果一个任务修2次还没有收敛，且并不是worker代码质量问题，则必须开独立调查worker（codex），找根因，给根治方案，你参考调查worker的意见，按最优方案处理。」

执行口径：
1. 同一任务在同一处连续两轮修复后评审仍 fail，且不是 worker 执行质量（掉线、超时、没跑测试）造成 → 停止第三轮补丁，改派 codex gpt-6.2-astra / effort high / 只读独立调查。
2. 调查必须回答：根因、可根治判据、反例封闭性、是否会误杀合法路径、是否在现行 REQ/图纸范围内、行数/写集代价；给出最小实现要点。
3. 督导按调查结论执行；调查判 `unsound` 或给不出闭合判据时，才允许停机并列出可选路径与副作用。
4. 调查与修复的收据一律落 `dispatch/M10/` 或任务目录，不写 PRD/ARCH/账本。

## 2026-12-03T22:05 操作员定：A（提 amend_budget）+ 预期禁区统一预授权 + 棘轮豁免

**原话**：「按A走，还有没有预期会撞到禁区的我统一先授权，棘轮问题先豁免，留下todo以后要拆，再尽量不要停下了，有问题现在确定好」

**A 落地口径**：写一条 `operator.override`（`scope={drawing_id:"DRW-0056", revision:6, amend_budget:5}`），
把 DRW-0056 的有效 amend 预算从 3 提到 5（当前已用 4：rev2/3/4/5），使 rev6 的 `repair` amend 可通过预算门；
同时追认 rev5 为第 4 次 amend（B8 的历史遗留）。授权串 `operator@2026-12-03T22:05-05:00:m10b-a-amend-budget-5`。

**预期会撞禁区的事项，本条一并预授权（逐项列明，不夹带）**

| # | 事项 | 预授权边界 |
|---|---|---|
| 1 | REQ-39 amend 预算 | 仅 `DRW-0056`，`amend_budget` ≤ **6**；每次上调必须单独写 `operator.override` 并写明理由与已用次数。超出 6 需重新问 |
| 2 | 豁免 P2 | 仅限**收口前**产生、且属“文档/措辞/可读性”类、不影响判据的 P2；每条必须在 `review_debt` 留 `operator.override` 豁免事件与理由。凡涉及判据、行为、证据强度的 P2 一律不许豁免，只能修 |
| 3 | 收窄范围 | **不预授权**。如 T03 需要缩范围或改 AC 口径，一律停下来问 |
| 4 | 删改 ADR / 层级 / 层边 / 技术选型 | **不预授权**。ARCH 只允许“新增或改写模块条目、planned→existing”这类不删不加边不换技术的修订；要动 ADR/层/边/技术选型，先问 |
| 5 | 第二次 `argue` | **不预授权**（禁区④）。评审 P1 若被驳回两次，改派独立调查 worker，不再 argue |

**棘轮豁免（先豁免，留 TODO）**：T03 触碰 `src/codist/review.py`（2090/2090，余量 0）时**允许净增 ≤ +15 行**，
不再为“先搬函数腾额度”单独烧一轮；对应债务进 `docs/TODO.md`（owner=supervisor，到期 2026-12-17，动作＝把
`review.py` 的兼容层与注册门拆成 `review_compat.py`，届时按自然形态重定上限）。超 +15 仍要单独申请额度。

**不再停机的口径**：除上表第 3/4/5 项与“两次没收敛且非 worker 质量问题”的调查规则外，
其余环节（amend、重派、复跑、拒收、代签、收口、清偿）按最优方式自决，不再逐项回报等批准。

## 2026-12-04T14:52:24-05:00：M10B 无人值守与关图后交接继任

**操作员原话（逐字）**：

> 开启无人值守授权你进行无人值守，本图干净收口后由你新建一个DSH会话，模型选择还是step-5思考强度Xhigh，然后交接督导，并将无人值守权限交接，让新督导继续推进下一张图

**督导解读与边界**：

1. **无人值守**：沿用既有授权与四禁区，不停机等待非必要确认；当前图 `DRW-0059 rev2` 必须干净收口后再交接。
2. **交接动作**：由本班督导新建一个普通本地 DSH 根会话，显式选择 `provider=step`、`model=step-5`、`reasoningEffort=xhigh`，不新建替代服务器、不重启 DSH。
3. **授权转授**：无人值守权限随督导职责一并转授给继任会话，范围不变；四禁区不转授、不扩张。`capability_ref` 前缀记为 `operator@2026-12-04T14:52:24-05:00:m10b-unattended-succession#<object>`。
4. **交接纪律**：交接书须写清任期内事实、当前状态、踩过的坑、授权承继范围与下一张图的第一步；继任督导先从账本读回事实并复述，前任核对无误后再下「按进度推进」。
5. **下一张图**：由继任督导按 `codist next` 与账本事实继续推进，不预派、不跳过门禁。

## 2026-12-05T00:2x-05:00：临时评审与调查通道调整

**操作员原话（逐字）**：

> agy额度用光了，现在优先的review为astra，没有二级review，独立调查worker现在临时改为agy 模型为calude opus 5.5思考强度为high

**执行口径**：

1. `review.code` 与 `review.prd` 仅保留 codex `gpt-6.2-astra/high` priority=1；删除 agy `gemini-4-carbon` 二级评审。
2. 独立调查临时使用 agy `claude-opus-5-5-high`（`agy models` 核实的精确模型 ID），思考强度 high、只读；不再使用 Gemini 调查梯子。
3. 该条只调整评审/调查通道，不改变 worker 通道、验收标准、四禁区或无人值守授权范围。
4. capability_ref 前缀：`operator@2026-12-05T00:2x-05:00:m10-review-investigation-routing#<object>`。

## 2026-12-05T07:19-05:00：T06 硬止损方案选择 B（ARCH rev73 + 新图重构）

**操作员选择（逐字）**：「B：ARCH rev73 + 新图重构」。

**语境**：T06 正式累计 @2 出现新 P1（激活复位丢弃重开事件），督导动态复现成立；DRW-0059 amend 预算已用 3/3，不能 rev5。督导给出 A（新图同四文件 repair）与 B（ARCH rev73 拆独立恢复投影模块 + 新图）两方案，操作员选择 B。

**授权范围**：

1. 允许 ARCH rev73 新增 planned 域模块 `supervisor_recovery_projection`，只新增模块条目与 M10 target_state 登记；不改 layers、层间边、ADR、technology、PRD pin 或棘轮基线。
2. 允许新开 DRW-0061（M10B repair）承接 T06 的四文件写集与恢复投影重构；T06 在新图注册后 superseded 跳过。
3. 实现落盘后按事实转正（如后续 ARCH rev74）并重走登记/影响面；不豁免 P2、不改 REQ-39 上限。
4. capability_ref：`operator@2026-12-05T07:19-05:00:m10-t06-arch-refactor#ARCH-0001/rev73` 与 `operator@2026-12-05T07:19-05:00:m10-t06-arch-refactor#DRW-0061`。

## 2026-12-05T09:02-05:00：DRW-0061 新 P1 硬止损方案选择 A

**操作员选择（逐字）**：「A：新 DRW-0062 根治绑定（推荐）」。

**语境**：DRW-0061 累计 baseline @2 出现新 P1（裸任务激活后同图再激活覆盖任务成立绑定）与一条 P2（关闭测试夹具 actor 错误）。督导动态复现 P1，真实账本裸任务激活 0 条；已停止同模块补丁并呈交 A/B。

**授权范围**：

1. 允许新开 DRW-0062（M10B repair）承接该 P1/P2；DRW-0061/T01 在新图注册后 superseded 跳过。
2. 修复必须保存裸任务激活成立时的确切图纸激活绑定，不得收窄裸短标识语义、不得以 fail-closed 拒绝替代兼容。
3. ARCH rev73 暂不升版；DRW-0062 累计 @2 P0/P1=0 并受理后，再按事实登记 ARCH rev74，将 `supervisor_recovery_projection` 由 planned 转 existing。
4. capability_ref：`operator@2026-12-05T09:02-05:00:m10-drw0061-final-p1#DRW-0062`。

## 2026-12-05T10:09-05:00：DRW-0062 新 P1 硬止损方案选择 A

**操作员选择（逐字）**：「A：新 DRW-0063 通用绑定根治（推荐）」。

**语境**：DRW-0062 正式累计 baseline @2 出现 F-01/F-02/F-03 三条新 P1；督导动态复现三条全部成立，已停止同模块补丁链并呈交 A/B。

**授权范围**：

1. 允许新开 DRW-0063（M10B repair）通用修复上下文绑定；DRW-0062/T01 在新图注册后 superseded 跳过。
2. 只允许修改投影模块与两份恢复测试；不得收窄裸短标识语义，不得修改 PRD/ARCH、事件类型或冻结模块。
3. ARCH rev73 暂不升版；DRW-0063 累计 @2 P0/P1=0 并受理后，再按事实登记 ARCH rev74。
4. 若 DRW-0063 正式累计 @2 再出现新 P1，停止再开同模块补丁图，转操作员决定是否提前 M10C 收敛地基。
5. capability_ref：`operator@2026-12-05T10:09-05:00:m10-drw0062-final-p1#DRW-0063`。

## 2026-12-05T11:59-05:00：DRW-0063 新 P1 硬止损方案选择 A

**操作员选择（逐字）**：「A：提前 M10C 收敛地基（推荐）」。随后要求：「继续刚才卡住了」。

**语境**：DRW-0063 正式累计 baseline @2 出现 F-01（P1）：异图负向归属证据自身时间把 commit 从 t 推到 t+30；督导动态复现成立。DRW-0063 硬止损生效，不得再开 DRW-0064 同模块补丁图。

**授权范围**：

1. 允许提前进入 M10C「收敛地基」，先落实手动调查草稿 §05「任务谱系不收敛计数」与 §06「锁内单调 at + 单一可见账本」。
2. 允许据此形成 PRD rev53，仅新增/调整上述地基所需需求与验收；不自动采纳草稿其它章节，不修改已收口里程碑的既有需求正文。
3. DRW-0063/T01 保持挂起；待 M10C 地基新图注册并承接后，再按官方路径 superseded。
4. 若地基实施需要修改 REQ-02/REQ-87/REQ-179 的实现口径，须在新需求中写明取代/补充边界；历史账本不改写。
5. capability_ref：`operator@2026-12-05T11:59-05:00:m10-drw0063-final-p1#M10C-foundation`。

## 2026-12-05T12:13-05:00：agy 独立调查通道恢复

**操作员原话（逐字）**：「另外，独立调查worker的agy已经恢复，以后有需要可以使用」。

**执行口径**：后续确需独立调查时，可重新使用 agy / `claude-opus-5-5-high` / high / 只读；不再把该通道视为额度耗尽。评审仍只走 codex `gpt-6.2-astra/high`。capability_ref：`operator@2026-12-05T12:13-05:00:m10-investigation-agy-restored`。

## 2026-12-05T13:16-05:00：调查 worker 改用 Carbon high

**操作员原话（逐字）**：「调查worker起错了，用carbon high」。

**执行口径**：独立调查 worker 固定使用 agy / `gemini-4-carbon-high` / high / 只读；此前 Opus 调查通道安排自本条起停止使用。评审仍只走 codex `gpt-6.2-astra/high`，worker 主通道不变。capability_ref：`operator@2026-12-05T13:16-05:00:m10-investigation-carbon-high`。

## 2026-12-05T13:20-05:00：逐任务 GitHub 同步规则与交班复述要求

**操作员原话（逐字）**：「我已经补充了推远程github仓的督导规则，你查看一下，并且交班时也要让下一任知道这个规则」。

**督导核对与执行口径**：

1. 规则已写入 `docs/roles/SUPERVISOR.md` §5.1 与 §7：每个任务正式 `task.accepted` 后立即执行一次精确提交、push、向 `main` 开 PR 并合并；本地 `main` 与 `origin/main` 同一 SHA 后才可开下一任务；同步未完成不得收口。不得攒到里程碑收口，不得整包 `git add -A` 或夹带他方未提交改动。
2. 当前班与所有继任班均执行同一规则；授权随督导职责转授，范围不变，四禁区不转授、不扩张。capability_ref 前缀：`operator@2026-12-05T13:20-05:00:m10-github-sync-per-accepted-task#<object>`。
3. 交班书必须显式列出该规则与尚未完成的同步；继任者读账本后复述时必须包含该规则，前任核对无误后才下「按进度推进」。已同步写入 `docs/roles/SUPERVISOR.md` §9。
4. 旧换机清单中的「不再走 GitHub 私有仓推送」仅是当时的整机传输决策，不替代或取消本次逐任务同步；换机仍须遵守字节保真搬运要求。

## 2026-12-05T14:18-05:00：继续无人值守；agy 额度耗尽后的 Claude Code 调查后备

**操作员原话（逐字，三条连续消息）**：

> 你开始无人值守，另外调查worker如果agy的额度再次用尽，你可以直接起claude code，目前已经配置好供应商和key了，建议你现在测试一下，10B干净收口还是直接移交下一任督导

> 对了模型选fable 5-2 思考强度high

> 好像模型名称我说错了是fable 5.2

**执行口径**：

1. 无人值守继续，既有授权与四禁区边界不变。M10B 优先按门禁干净收口；只有碰四禁区、硬件/账本/DSH 服务不可用或复杂问题经独立调查仍无合规路径时才移交下一任督导，不为赶进度跳过教学、清债或 GitHub 同步。
2. 独立调查主通道仍为 agy / `gemini-4-carbon-high` / high / 只读。**仅当 agy 额度再次耗尽时**，允许直接起 Claude Code 作为只读调查后备；模型按本机 Claude Code 配置中的精确 ID `claude-fable-5-2`，思考强度 high。
3. 该后备只用于调查，不替换评审（仍仅 codex `gpt-6.2-astra/high`），也不替换施工 worker 主通道（codex `gpt-6.2-sol/high`）。供应商 base URL 与 key 继续只从 Claude Code 用户配置/环境读取，不得写进仓库配置、提示词、日志、账本或报告。
4. 当前先做真实只读探针，验证 CLI、模型、鉴权、工具限制、报告落盘与终态；验证结果另行记入状态。capability_ref：`operator@2026-12-05T14:18-05:00:m10-investigation-claude-code-fallback#<object>`。

## 2026-12-06T00:24-05:00：本轮调查结束后直接交接督导

**操作员原话（逐字）**：

> 这轮调查结束后你带上调查结论和前面的情况，和你督导需要交接的内容直接交接吧，这个对话轮次太多了，必须要交接了

**执行口径**：

1. 等 `dispatch/M10/investigation-t01-repair-recurrence.md` 完成后，不再继续本会话的 T01 修复或评审循环。
2. 新建普通本地 DSH 根会话，显式 `provider=step`、`model=step-5`、`reasoningEffort=xhigh`；不重启 DSH、不另起替代服务器。
3. 交接材料必须包含第二次调查结论、r1–r21  Chronology、当前账本/图纸/计划状态、未完成的 GitHub 同步、临时 worker 路由、评审/调查通道、四禁区与既有无人值守授权。
4. 授权随督导职责转授，范围不变；四禁区不转授、不扩张。capability_ref 前缀：`operator@2026-12-06T00:24-05:00:m10-supervisor-handoff#<object>`。
5. 继任督导先从账本与交接书读回事实并复述；前任核对无误后才发送「按进度推进」。

## 2026-12-06T00:54-05:00：调查 worker 首选 Carbon、次选 Fable 5.2；长修复链主动加调查

**操作员原话（逐字）**：

> 以后你的调查worker，首选agy的carbon次选calude的fable 5.2，除了同一个任务的多次修复外，修复轮数偏多时也要考虑多用调查，以免跑偏

**执行口径**：

1. **通道顺序长期有效**：独立调查 worker 首选 agy / `gemini-4-carbon-high` / high / 只读；agy 不可用、额度耗尽、启动失败或结论不足时，次选 Claude Code / `claude-fable-5-2` / high / 只读。Claude Code 不再仅以「agy 额度耗尽」为唯一启用条件，但仍只作调查后备，不替换施工 worker 或官方评审。
2. **长修复链主动调查**：除「同一任务修 ≥2 次仍不收敛且非 worker 代码质量」的既有强制调查规则外，累计修复轮数偏多、每轮仍有新同族 finding、问题数量不收敛或出现方案漂移迹象时，督导必须主动评估并增派独立调查；不得因为尚未触发旧规则而连续盲修。调查用于复核根因、闭环判据与方案边界，避免在错误方向上继续叠补丁。
3. **调查不改代码**：调查 worker 只读取证并给根治方案、反例封闭性、合法路径兼容性与写集/行数代价；督导综合结论后裁决并留痕。评审仍仅走 codex `gpt-6.2-astra/high`，官方 HostReview 的「方案 A 全绿后只跑一次」止损安排不变。
4. capability_ref 前缀：`operator@2026-12-06T00:54-05:00:m10-investigation-routing-and-drift-check#<object>`。

## 2026-12-06T01:18-05:00：T01 验收后停止，不继续 T02/M10B

**操作员原话（逐字）**：

> 这个任务修好accept就停止

**执行口径**：

1. 当前任务限定为 DRW-0064/T01；完成方案 A 补齐、全部门禁、唯一一次官方 HostReview 和正式 `task.accepted` 后停止本班推进。
2. `task.accepted` 后仍按既有强制规则立即完成 T01 精确提交、push、PR、merge 与本地 `main == origin/main` 核验；这是验收收口的一部分，不视为开启下一任务。
3. T01 accepted 与 GitHub 同步完成后，不派 DRW-0064/T02，不恢复 DRW-0059/T02/T03，不继续 M10B 收口，也不新建后续施工轮。若 T01 未 accepted，则继续按当前止损与调查纪律处理，不得提前停止。
4. capability_ref 前缀：`operator@2026-12-06T01:18-05:00:m10-stop-after-t01-accepted#<object>`。

## 2026-12-06T02:09-05:00：调查超时先看实际进展，不得草率截断

**操作员原话（逐字）**：

> 记录一下以后到时要看实际情况不要草率的直接退出截断

**执行口径**：

1. agy / Claude 等调查 worker 接近预设时限时，不得仅因计时到点就直接终止或截断最终响应。先检查会话 transcript、step 增长、工具调用、最后活动时间与是否已进入最终报告生成。
2. 若仍有实质进展、正在取证或正在生成最终正文，优先延长时限或继续等待，并保留完整日志；若题面过宽，拆成窄调查，不得用截断代替排错。
3. 只有确认停滞、无进展、通道故障或达到合理资源上限时才终止，并记录当时状态、最后 step、输出量与终止理由。等待仍按“受管后台 job + 结束回合等通知”，禁止回合内 sleep 轮询。
4. capability_ref 前缀：`operator@2026-12-06T02:09-05:00:m10-investigation-timeout-observe-before-stop#<object>`。

## 2026-12-06T05:05-05:00：批准修复 V3，先打通官方督导修复派工并逐任务同步 GitHub

**操作员原话（逐字）**：

> 好的，那现在很清晰了，就按你的这一版建议来执行，你先做到能够开督导进程派工执行修复，然后直接推仓合并，这一版V2方案你也移动到项目中，并且记录要求没有完成前的所有设计（包括讨论、PRD、Arc、里程碑以及图纸）必看，不要再次跑偏

**执行口径**：

1. **批准范围**：按本轮已确认的修正版 V3 推进到“官方督导进程可合法派发首张 fix-only 修复图”。V2 原文移入 `docs/REMEDIATION-PLAN-V2.md`；全套设计必读约束写入 `AGENTS.md`、`CLAUDE.md` 与 `docs/roles/SUPERVISOR.md`。
2. **PRD rev54 授权**：允许新增 `REQ-212/213/214` 与 `AC-238/239/240` 并归 M10C；REQ-212 首图只修 claims 普通路径 target 归一化崩溃，REQ-213 管 repair 派发准入与授权，REQ-214 管有界架构投影并仅在自身范围局部取代 REQ-160/AC-186 c2/c3。既有 REQ-160/AC-186 正文与 M8 归属不改。最终文本仍须经独立 review@2 全量评审后注册；本授权不豁免任何门禁。
3. **T01 冻结**：不自动恢复 DRW-0064/T01；只按交接书做 D-1～D-3 裁决。OP-01 仅在隔离 worktree 验证依赖闭包；找不到无 T01 依赖版本时停止并请示，不把未验收 `ledger_time_view` 并入主干。
4. **派工与停点**：首张修复图使用正常 `supervisor queue add --repair`，由官方督导自动派工；关图前必须停督导，验收检查关图后无越权 `dispatch.requested`。后续建设图走普通队列，不直接调用 `activation.activate()` 插队。
5. **GitHub**：每个任务正式 `task.accepted` 后立即按 `docs/roles/SUPERVISOR.md` §5.1 精确提交、push、开 PR、merge，并验证本地 `main == origin/main`；施工轮运行期间不写 Git。未完成同步不得开下一任务。
6. capability_ref 前缀：`operator@2026-12-06T05:05-05:00:m10-remediation-v3#<object>`。

## 2026-12-06T06:30-05:00：批准全量复审 F-02/F-04 最小修订与真实写集口径

**操作员原话（逐字）**：

> 两项都批准，另外规则要同步我的真实需求，我从来没有要求过固定写集，只有禁止写集，写集问题允许agent在最优情况下自由发挥

**执行口径**：

1. **F-02**：批准 DRW-0065/T01 将 `src/codist/claims.py` 纳入实际写集，使 claims CLI 的内置拒绝码与 fix 写入 stderr 首行；同步修订 REQ-212、AC-238、需求讨论、图纸与验收证据。strict/merged 行为仍只回归不改。
2. **F-04**：批准首次 repair 使用一次性受审 bootstrap：固定 `DRW-0065 rev1/T01 repair_round=1 purpose=one-time-repair-bootstrap`，按 adhoc state lock → `Ledger.locked()` 锁序，在锁内核验零在途、hold、pin/hash、依赖与租约后，以 supervisor actor 直接 append `drawing.activated`，`cause_seq` 绑定 override seq，`expected_head` 绑定物理头，不传外部 `at`。不提供通用 `--repair` 或 build 插队后门。
3. **脚本绑定**：最终脚本 `.tmp/remediation_v3_bootstrap.py` SHA-256 为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。相对操作员批准时看到的 `3c950165…aaf68c`，仅将固定 capability_ref 替换为本条独立前缀；其余门禁逻辑不变，9 个零事件/正例夹具复跑通过。
4. **真实写集规则**：只有禁止写集是硬边界；图纸/派工声明写集用于影响面、评审和实际变更对照，不得实现为允许列表。agent 可在禁写集内选择最优实现；超出声明写集须说明理由并更新实际写集证据，不得借此绕过 scope、权限或架构门。本规则同步写入 `AGENTS.md`、`CLAUDE.md` 与 `docs/roles/SUPERVISOR.md`。
5. capability_ref 前缀：`operator@2026-12-06T06:30-05:00:m10-remediation-v3-f02-f04#<object>`。

## 2026-12-06T08:2x-05:00：官方 code worker 单轮上限临时改为 3600 秒

**操作员原话（逐字）**：

> 这样你无视codist规则，在官方干跑实验时间上下这块120秒改为3600秒，只改这一个数字，其他什么都不要动，并且记录让后续知道

**执行口径**：

1. 仅把 `src/codist/worker_runtime.py` 中 `_ROUND_LIMITS_S` 的 `code` 值从 `120` 改为 `3600`；`requirements`、`arch`、`management` 保持 120，不改配置机制、测试、门禁或其他代码。
2. 这是操作员逐字授权的官方干跑实验值，不是全局可配置化的最终实现；B49 的全局可配置化仍归下一张图，默认值与兼容策略届时按该图设计确定。
3. 后续会话必须直到本授权被替代前保留 3600 秒实验值，不得擅自改回 120，也不得把它描述为已完成的配置化修复。
4. capability_ref 前缀：`operator@2026-12-06T08:2x-05:00:m10-code-worker-round-limit-3600-experiment#worker_runtime/code-round-limit`。

## 2026-12-06：后续收窄本次停点为 GitHub PR 后停止（原话时刻未单独记录）

**操作员原话（逐字）**：

> 你解决合法性确认能官方督导跑起来时pr到github然后就停下来

**执行口径**：

1. 本条取代本次修复 V3 合法化基线的“推仓合并”停点。完成合法性确认、DRW-0065 注册/激活准备并能启动官方督导合法派发 DRW-0065/T01 后，只执行精确 commit、push 并向 `main` 创建 GitHub PR。
2. 创建 PR 后立即停止：不合并 PR，不 pull/快进本地 `main`，不继续 T01 实现、验收、排空或关图，不自动恢复 DRW-0064/T01。
3. 本条只收窄本次执行停点，不改未来任务正式 accepted 后的默认同步规则，也不豁免任何注册、评审或授权门。

## 2026-12-06：后续干跑改用 agy neon（原话时刻未单独记录）

**操作员原话（逐字）**：

> 这样这轮修复后，干跑以后用agy的neon来干跑

**执行口径**：

1. 本轮两项干跑缺口修复完成后，后续 DRW-0065 干跑固定使用 `agy` / `gemini-4-neon-high`；该模型自带 high，不重复传不支持的 `--effort`。
2. 干跑仍是官方只读代码 worker：使用 agy 的 plan + terminal sandbox，并由宿主在运行前后核对真实仓库与临时工作区零写入；实读回执、材料覆盖、候选绑定和官方干跑记录门不得降低。
3. 首钉独立评审通道不变，仍为 `codex` / `gpt-6.2-astra` / high / 900 秒预算。
4. 先做最小真实探针确认 agy neon 能执行指定实读 helper 并产出可校验回执，再切换干跑执行器；不得把无工具执行的文本回答当干跑证据。

## 2026-12-06T19:36-05:00：V3 流程合规一次性合法化授权

**操作员原话（逐字）**：

> 流程合规上面的事情都豁免，但影响修复方案的事情不能退让

**执行口径**：

1. 操作员明确选择 A 方案：承认 PRD rev54 历史注册流程中 r4/r5 均为 delta、缺少同字节 baseline 的偏差，授权一条精确 scope 的一次性 `operator.override`，用于在 DRW-0065 注册前补做已注册 rev54 原字节的全量 baseline 合法化评审。
2. capability_ref 固定为 `operator@2026-12-06T19:36-05:00:v3-process-compliance-legalization#PRD-0001.rev54`；scope 固定包含 `kind=prd_review_legalization@1`、`prd_id=PRD-0001`、`revision=54`、`drawing_id=DRW-0065`、`drawing_revision=1`、`purpose=one-time-post-registration-baseline-review`。
3. 本授权只豁免流程顺序/模式偏差，不修改 PRD 内容，不豁免任何 P0/P1/P2，不降低证据强度。合法化 baseline 必须覆盖 214 REQ/240 AC 与 PRD 六问、绑定已注册 rev54 原字节，且零发现后才可继续 DRW-0065 注册。
4. 影响修复方案、任务边界、scope、行为或判据的发现不得豁免。首钉评审指出的干跑记录混淆 T01 worker 与督导/宿主职责必须修复并重跑官方干跑。
5. 本授权不改变“创建 GitHub PR 后停止”的停点，不授权合并 PR、继续 T01 或恢复 DRW-0064/T01。

## 2026-12-06T21:02-05:00：后续审查改用 agy Carbon

**操作员原话（逐字）**：

> 后续的审查交给agy carbon，不再是gpt astra了

**执行口径**：

1. 本条覆盖此前“首钉独立评审仍为 Codex gpt-6.2-astra”的安排。PRD rev54 一次性合法化 baseline 与 DRW-0065 rev1 首钉均使用 agy `gemini-4-carbon-high`；不传不支持的 `--effort`。
2. 官方干跑仍使用 agy `gemini-4-neon-high`，施工 worker 仍使用 Codex `gpt-6.2-sol/high` 为主、agy neon 为备。本条只改审查通道，不改施工或干跑通道。
3. 评审仍须满足原始 stream、request_hash、完整 argv、CLI promptLength、工具白名单、100% 实读回执、终答绑定、零写入、作者独立性与零发现门；不因换模型降低任何证据强度。
4. 本条不改变“创建 GitHub PR 后停止”的停点，不授权合并 PR、继续 T01 或恢复 DRW-0064/T01。

## 2026-12-07T05:53-05:00：督导交接、通道优先级与 Drive Review 自动审查闭环

**操作员原话（逐字节录）**：

> 交接你的督导给你自建的DSH新会话，权限、工作偏好都保持一致，将前序工作后续安排，以及之前的重要信息交接清楚，此外有一些调整是worker、review优先级的问题：worker:1.agy neo 2. codex gpt 6.2sol review:1.gpt6.2sol 2.agy carbon思考强度都是high。

> 还有就是过度工程问题务必都记录下来，如果做下一张图优先考虑修。

> 最终要的一条是，现在加入了新的skill 名字叫drive review，这个技能的逻辑是我在云端安排了自动巡检，每一个小时就会将仓内新的PR都去审一遍，然后报告会保存在谷歌云盘，这边要求督导每一个任务本地accepted后去推带时间的PR，先不合并，利用skill可以快速读有没有新的review文档，如果有那么看一下将需要修复的内容交给worker去修，如果有争议再判决，二次争议可以不停机记录。如果所有findings修完可以合并该PR。现在你先测试一下这个skill和相关的内容是否符合我的要求，同时让新督导读你的交接，给你汇报理解程度

**执行口径**：

1. 新建普通本地 DSH 根督导会话，必须加入 `F:\codist` 对应的 `codist` Workspace；显式使用 `provider=step`、`model=step-5`、`reasoningEffort=xhigh`，权限与工作偏好与前任一致。误建到未分组的会话作废，不承接督导职责。
2. 通道优先级改为：worker 第一 agy `gemini-4-neon-high` / high，第二 Codex `gpt-6.2-sol` / high；review 第一 Codex `gpt-6.2-sol` / high，第二 agy `gemini-4-carbon-high` / high。本条覆盖此前“不再派 Codex / review 只用 Carbon”的旧优先级。
3. 每个任务本地正式 `accepted` 后立即推送带时间戳的 PR，先不合并；通过 `drive-review` 技能查看 Google Drive `codistreviewplan` 的新报告。报告出现后，督导读取正文并把需修复 findings 派给 worker；争议按督导裁决，第二次争议不停机、记录理由后继续。
4. 只有全部 findings 修复并验证、报告 sha 与 PR 最新 commit 一致、CI/工作树干净且合并方式合规后，才合并该 PR。合并前留报告链接、sha、逐条判定与动作。
5. 现技能若与上述流程冲突，以本条为准；技能缺陷与过度工程项目必须记入 `docs/TODO.md`，下一张图优先处理。
6. 本班先完成技能测试与新督导只读交接复述；不裁决当前 `propose_pending`、不 accept、不合并 PR #3、不派工、不改生产代码/测试、不写 Git。capability_ref 前缀：`operator@2026-12-07T05:53-05:00:m10-supervisor-handoff-drive-review#<object>`。

## 2026-12-07T06:11:58-05:00：r6 租约交接、wake 自助处理与逐 PR 合并口径

**操作员原话（逐字）**：

> 1.你联系前任解决绑给你 2.你自行处理 3.我想问的是，如果PR #3经过审核可以合并了，而在这期间又提交了多个PR你能只合并PR#3吗？如果没问题的话，你提到的没提交的部分就可以根第一个任务accepted一起PR,我的理解对吗

**执行口径**：

1. 联系前任通过官方 handover/lease rotate 将督导租约绑到新任会话；不得手改租约文件。
2. 新任督导自行处理当前 `propose_pending` wake；处理不等同于 accept，也不授权合并 PR #3。
3. GitHub 可按单个 PR 独立合并；PR #3 满足自身审查、sha、CI/工作树与合并方式清单后可只合并 PR #3，其它 PR 保持 open。
4. PR #3 未包含的 T01 worker 改动、对应账本证据及配置/交接文档，可在首个任务正式 `accepted` 后按精确文件范围纳入该任务的时间戳 PR；不得把敏感原始日志或无关改动夹带进去。
5. capability_ref 前缀：`operator@2026-12-07T06:11:58-05:00:m10-r6-succession-wake-and-pr-flow#<object>`。

## 2026-12-07T06:31:14-05:00：云端 review 实测、findings 自助处置与记录后合并例外

**操作员原话（逐字）**：

> 刚才云端的review应该已经落盘你可以测试，然后如果有findings你根据真实情况判断是先修还是先继续下一步，当然如果调查有问题你也可以只记录但仍然合并，不过需要说明理由

**执行口径**：

1. 允许督导读取 Google Drive `codistreviewplan` 中 PR #3 报告正文，并按当前工作树、PR head、base main 与真实命令结果逐条核验 findings。
2. 督导根据证据决定先修、继续推进或记录后合并；记录后合并是明确例外授权，但必须写明每条 findings 的真伪、风险、理由与留痕，不把例外写成常规流程。
3. 本条不授权督导亲自写生产代码或测试；代码/测试修复仍走合法 worker/repair 路径。文档、配置、生成物与官方命令可按既有角色权限处置。
4. capability_ref 前缀：`operator@2026-12-07T06:31:14-05:00:m10-pr3-drive-review-verification#<object>`。

## 2026-12-07T06:51:33-05:00：修复轮降级派工与云端复核反馈随 PR 提交

**操作员原话（逐字）**：

> 修复轮，如果你无法走督导派工，你自己派也是可以的只要不影响后续督导继续派工就可以，另外，你每次提交PR时，如果你的判断是不一致的，需要将你复核云端审核的文档也在下次PR时提一并推送，这样云端就能知道你的反馈意见，你将这种方式写进督导的规则

**执行口径**：

1. 当前 PR #3 的 activation 生产回归不在 DRW-0065/T01 的合法写集内，官方督导不能直接把它派给 claims worker。操作员因此授权本轮使用独立会话降级派修；派工必须限定写集与证据，不得写督导运行时状态、队列、租约或活动 pin，也不得影响后续督导继续派工。
2. 降级派工不授权督导亲自写生产代码/测试；worker 不写 Git。督导保留独立复核、测试复跑、接受或拒绝修复成果的职责。
3. 今后督导判定与云端 review 不一致时，下一次向该 PR 推送修复必须一并提交并推送复核文档，并在 PR 正文指向，使云端下次审查能读取反馈。
4. 本条已写入 `docs/roles/SUPERVISOR.md` §3。capability_ref 前缀：`operator@2026-12-07T06:51:33-05:00:m10-pr3-repair-dispatch-and-review-feedback#<object>`。

## 2026-12-07T07:39-05:00：云端修复后不等复审，按本地计划继续；accepted 即 PR

**操作员原话（逐字）**：

> 你这套从原云端拉取review，然后整个改的这套流程做的非常好。下面的话最大的问题是你将云端的这个review处理完，并且PR以后，你要继续的去跑督导的程序，继续往下推，不要去等云端，也就是说呃，改完云端的以后，就直接推本地的按计划去推，每推一次accept就去PR。把这个也更新到规则里。并且你现在就这样做。

**执行口径**：

1. 已收到的云端 findings 仍须修复或裁决，并把复核文档随对应 PR 推送；完成推送后立即恢复官方 `codist.supervisor`，不等待下一份云端 review。
2. 每个任务正式 `task.accepted` 后立即按 `docs/roles/SUPERVISOR.md` §5.1 提交、push、开 PR 或更新对应 PR，不攒到里程碑收口。
3. 本地 accept 门不降：门禁、`review@2`、收据与督导复跑仍须全绿。报告尚未生成或尚未绑定当前 SHA 时，记录该事实后继续本地 accepted 与 PR；已有报告中的 P0/P1 未修仍不得 accept。
4. 不等待云端不等于免审合并；合并仍须报告 SHA 对齐、findings 关闭或明确裁决、CI/工作树干净及合并方式合规。
5. 规则已写入 `docs/roles/SUPERVISOR.md` §5.2，并同步修订 §9 交接复述规则。capability_ref 前缀：`operator@2026-12-07T07:39-05:00:m10-local-progress-without-cloud-wait#<object>`。

## 2026-12-07T07:47:01-05:00：worker 配置语法/适配器问题授权督导直接修复

**操作员原话（逐字）**：

> 如果worker的配置的语法格式有问题或者适配器有问题，我授权你直接改，确保能跑

**执行口径**：

1. 当 worker 通道配置语法或适配器问题阻断官方派工时，督导可直接做最小修复并跑通验证；范围限 `.codist/agents.json`、通道适配/启动包装及其直接测试，不扩张为任意产品代码修改权。
2. 修复必须保留现有安全、收据、隔离与证据门，记录根因、实际写集、测试/真实探针结果；不得用关闭校验或伪造终态换绿。
3. 当前已定位 agy 长提示词被 30,000 字符/Windows 命令行限制提前拒绝，独立修复 worker 已按既有降级派工启动；本条同时允许督导在其失败或需立即纠正时直接接管。
4. capability_ref 前缀：`operator@2026-12-07T07:47:01-05:00:m10-worker-config-adapter-direct-repair#<object>`。

## 2026-12-07T10:58:12-05:00：review 通知不得停摆；修完立即续推并恢复无人值守

**操作员原话（逐字）**：

> 云端审的通知到了以后你又停下来了，为了解决这个问题你要不然将skill的通知后面改掉，不得因本次决策中断推进任务，除非是你决议这么做的，如果你决定先中断当前任务，修完后务必重启推进任务。语言你再组织一下，另外你将修改好的skill打包放在G:\skill，我要在另一台机器用，下面请你改完skill后继续推进履行督导无人值守职责

**执行口径**：

1. 修改 `drive-review` 技能与 watcher 通知：收到报告不是停机指令，不得仅因本次审查决策结束回合或中断推进；只有督导明确决定暂停时才暂停，并记录暂停对象、原因与恢复条件。
2. 暂停后完成修复、裁决或 PR 推送，必须立即重启 `codist.supervisor`，按本地计划继续，不等下一份云端报告。合并门未过只阻断对应 PR 合并，不阻塞其他本地任务。
3. 将修改后的技能打包到 `G:\skill`，供另一台机器使用；技能与查询脚本不得依赖本机固定工作区路径。
4. 本条授权在技能修改完成后恢复无人值守推进；DRW-0065 已关图，后续按既有门禁恢复 DRW-0064/T01。accept、合并、证据与四禁区规则不因本条放宽。
5. capability_ref 前缀：`operator@2026-12-07T10:58:12-05:00:m10-review-notification-continue-and-resume#<object>`。

## 2026-12-07T13:09-05:00：T01 正式评审止损后选方案 B，非禁区尽量代决

**操作员原话（逐字）**：

> 选1，但注意你在，无人值守，以后非禁区问题尽量代决

**语境**：督导报告 T01 r2 正式 HostReview 为 fail（4 P1/2 P2），四条 P1 均命中已登记矩阵与调查 §9.3 止损条件，请操作员选择「方案 B 升图/拆任务」或「保持 T01 暂停」。操作员选择第 1 项。

**执行口径**：

1. 授权按方案 B 拆分 DRW-0064/T01 的后续交付，保留 REQ-210/211 与 AC-236/237 全范围；不缩范围、不免 P2、不改 REQ-39 上限。
2. 非四禁区事项由督导尽量代决，包括新图编号、任务边界、依赖、测试文件隔离、注册/退役顺序与评审包切分；不再逐项等待操作员确认。
3. 现有 24 路径 WIP、C-01–C-08、23×4 矩阵、B70 修复与正式 fail 报告保留为继承证据；旧 T01 不 accepted，改用官方 superseded/承接链退役。
4. 四禁区不变；若拆分必须改 PRD/ARCH 根本契约、缩范围、免 P2 或调整 REQ-39 上限，仍须单独取得操作员授权。
5. capability_ref 前缀：`operator@2026-12-07T13:09-05:00:m10-t01-plan-b-autonomous#<object>`。

## 2026-12-07T18:36-05:00：批准 DRW-0066 rev1 一次性提前写权移交例外

**操作员选择**：A（批准本图一次性例外）。

**语境**：独立复审指出新图 self-handover 在旧 DRW-0064 未收口时接管写权，与 REQ-73/AC-92 形成循环；操作员明确选择 A。

**授权范围**：

1. 仅允许 `DRW-0066 rev1` 在 `DRW-0064 rev3` 未收口时接管两图重复模块，用于 T11–T14 施工。
2. `capability_ref = operator@2026-12-07T18:36-05:00:drw0066-early-handover#DRW-0066/rev1`。
3. ownership 只对 scope=`{"kind":"early_handover@1","drawing_id":"DRW-0066","revision":1,"source_drawing_id":"DRW-0064"}` 的正式 operator.override 放行；其它图、其它 revision、错绑 scope 均不放行。
4. 旧图仍须在 T14 accepted 后按窄修复退役；不豁免任何评审 finding、不改 REQ-73/AC-92 文本、不放宽关图或 accepted 门。

## 2026-12-07T23:13:34-05:00：一次性修复、2machine-transfer 全量 PR 与双机交接授权

**操作员原话（逐字）**：

> 你等这次结论出来，你需要好好设计一个一次性能修复的方案然后再派工修，修好后直接全量推PR，这个PR的分支名称可以叫2machine transfer，这次的PR我要在另一台机器拉取完全不影响开发，所以务必保证本地仓=远程仓=将来拉取下来的仓，推送前再写一个交接的记录，尤其是关于drive review skill的用法、本轮的工作情况、安排、教训等等就跟你正常交接督导要交接的内容差不多，另外加上双机交接的一些意见、方法。如果这次修完之后仍然存在问题，那么也只能记录问题的情况下，继续推pr了

**执行口径**：

1. 允许督导依据 Carbon 调查调整修复路线；本包采用 `dispatch/M10/2machine-transfer-plan.md`，停止 DRW-0066/T11–T14 实施路线，但保留 REQ-210/211 与 AC-236/237 全范围。
2. 允许在 DRW-0064 rev3 上串行派 T01、T02 各一轮；本包只开一个 `2machine-transfer` PR，覆盖“每个 accepted 立即 PR”的常规定时同步规则，不覆盖 accept、review@2、Drive Review 合并门。
3. 修复后仍有非阻断问题时，记录事实、owner、到期/触发条件与证据后继续推 PR；不得伪造已修或绕过 P0/P1 合并门。
4. 推送前必须写双机交接记录；推送后必须验证本地分支、远端分支与全新 clone 的 HEAD/tree 一致。
5. 本授权不包含：手改/截断账本、追加 early-handover override、注册 DRW-0066、放宽安全/并发/时间不变量、豁免 P2、调整 REQ-39 上限。
6. `capability_ref = operator@2026-12-07T23:13:34-05:00:2machine-transfer-once#M10C`。

## 2026-12-07T23:18:39-05:00：收窄为只回归 DRW-0064 rev3、不继续任务

**操作员原话（逐字）**：

> 如果回DRW-0064 rev3，就只回就行不用继续任务了，将交接写好，PR就行了

**执行口径**：

1. 本包停止在 DRW-0064 rev3 的 `2machine-transfer` 分支回归状态；不派 T01、不派 T02、不 accept、不关图。
2. 已落账的 `terminal_resume(continue)` seq 2101 保留为历史授权，但不消费为 dispatch；不得伪造新的派工或验收事件。
3. 只完成交接记录、全量验证、精确提交、push 与 PR；第二机器从 PR 分支拉取后按交接文档接手。
4. `capability_ref = operator@2026-12-07T23:18:39-05:00:2machine-transfer-stop-at-rev3#M10C`。
