"""M10 PRD rev48：新增 REQ-183…REQ-201 与 AC-209…AC-227（19 组）。

输入：`reqdiscuss/codist/2026-11-29-m10-release.md` v2（22 锚点全判定）。
只追加机器块与版本记录，既有 182 REQ / 208 AC 逐字不改；然后写 rev48 占位并重签。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist import prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
MD = ROOT / "prd/PRD-0001.md"
ANCHOR = "codist/2026-11-29-m10-release#"

# (REQ 号, 锚点章号, 测试模块, [(case 描述, 方法名)])
SPECS: list[tuple[str, str, str, str, list[tuple[str, str]]]] = [
    (
        "REQ-183", "02", "tests.test_m10_fastlane", "Fastlane", [
            ("未授权或授权已过期时拒绝且不起草", "test_unauthorized_rejected"),
            ("机器影响等级为 major 或触及 REQ-178 四禁区时退回完整链路并给原因码", "test_major_returns_to_full_chain"),
            ("影响面评审有 P0/P1 时不注册且账本无注册事件", "test_p0_p1_blocks_registration"),
            ("批量注册中途失败时账本没有任何半截事件", "test_batch_is_atomic"),
            ("注册后下一 tick 派 fastlane 任务、原图在任务边界让出、fastlane 收口后恢复原图一次", "test_queue_jumps_then_restores"),
            ("退役保留 req_id 并把锚点改判 out_of_scope，仍有未关图引用时退役被拒", "test_retire_not_delete"),
        ],
    ),
    (
        "REQ-184", "03", "tests.test_m10_ratchet", "Ratchet", [
            ("额度内增长不报 E_ARCH_RATCHET_GROWTH 且账本有 ratchet.allocated 事件", "test_allocated_inside_headroom"),
            ("单文件超 50% 且没有单次人工授权时拒绝", "test_over_half_requires_single_grant"),
            ("超 100% 即使有授权也拒绝", "test_hundred_percent_is_hard_cap"),
            ("授权到期或撤销后未结算的分配失效并重新变红", "test_expired_allocation_turns_red"),
            ("arch headroom 输出的权威行数与实际 splitlines 计数一致", "test_headroom_is_authoritative"),
            ("改 .codist/agents.json 的 arch.line_limit 后摘要打印新值且已登记基线不判红", "test_line_limit_config_takes_effect"),
            ("非法 line_limit（负数或非整数）启动即拒并给 fix", "test_invalid_line_limit_rejected"),
        ],
    ),
    (
        "REQ-185", "04", "tests.test_m10_waiver", "Waiver", [
            ("未经性质评审的缺口授权无效", "test_waiver_requires_nature_review"),
            ("结论为 affects_project 时授权写入被拒", "test_affects_project_cannot_be_waived"),
            ("当前绿门为红时即使有 discipline_only 结论也不关图", "test_green_gate_still_required"),
            ("豁免绑定 finding hash，缺口内容变化后豁免失效", "test_waiver_bound_to_finding_hash"),
            ("收口报告三栏分立，豁免项不计入 verified", "test_report_has_three_columns"),
            ("evidence.waived 带 expires_at 时写入被拒", "test_waiver_has_no_expiry"),
        ],
    ),
    (
        "REQ-186", "05", "tests.test_m10_close_basis", "CloseBasis", [
            ("basis 缺省时行为与今天逐字相同，历史 drawing.closed 事件不受影响", "test_default_basis_unchanged"),
            ("historical_pre_ledger 的五条判据任一不满足时拒关", "test_historical_preconditions"),
            ("superseded_chain 的终点未受理、链断或成环时拒关", "test_superseded_chain_rejected"),
            ("关图事件带完整 basis，报告按三种依据分栏", "test_basis_recorded_and_reported"),
            ("historical_pre_ledger 关图不产生任何 task 或 dispatch 事件", "test_no_task_events_invented"),
            ("basis 不使 ledger verify --full 被绕过", "test_ledger_verify_still_catches_tamper"),
        ],
    ),
    (
        "REQ-187", "06", "tests.test_m10_doc_review", "DocReview", [
            ("四类文档各有一例经宿主桥产出真实评审记录（fake 通道离线可跑）", "test_four_doc_types_reviewed"),
            ("有 P0/P1 时拒注册，P2/P3 落债后放行", "test_findings_severity_gate"),
            ("评审记录与制品哈希不符时拒注册", "test_hash_mismatch_rejected"),
            ("生效点之后的占位注册被拒，之前的 46 条占位不产生阻塞", "test_activation_point_and_stock_exempt"),
            ("文档评审请求落 dispatch/REVIEW-<artifact>/ 且按 type 分流到 --artifact", "test_request_dir_and_argv_branch"),
            ("review run 对文档类型输出 independent 与逐条 lens 结论", "test_doc_lenses_independent"),
        ],
    ),
    (
        "REQ-188", "07", "tests.test_m10_adjudication", "Adjudication", [
            ("裁决后同一哈希可注册且原 finding 仍可见", "test_adjudication_unblocks_same_hash"),
            ("制品改一个字节后裁决失效", "test_adjudication_bound_to_hash"),
            ("不可裁决码写入即被拒", "test_unadjudicable_codes_rejected"),
            ("gate_wrong 裁决必生成门禁缺陷待办", "test_gate_wrong_creates_todo"),
            ("既有 finding.adjudicated 事件继续按评审裁决消费且账本校验通过", "test_legacy_events_still_valid"),
        ],
    ),
    (
        "REQ-189", "08", "tests.test_m10_design_dispatch", "DesignDispatch", [
            ("从 PRD 已注册起 fake worker 与 fake 评审离线跑通 arch→milestones→drawing→dispatch，每阶段各有一条对应 worker_type 的 dispatch.requested", "test_stage_dispatch_offline"),
            ("PRD 草稿没有 operator 授权串时不注册", "test_prd_requires_authorization_string"),
            ("评审有 P0/P1 时退回对应 worker 修稿而不注册", "test_p0_p1_returns_to_worker"),
            ("设计派工不产生 DRW/T 形状的 target 也不改活动图 pin", "test_adhoc_target_only"),
        ],
    ),
    (
        "REQ-190", "09", "tests.test_m10_redispatch", "Redispatch", [
            ("已收口里程碑中的激活任务可以用 --dispatch-target 显式重派", "test_explicit_redispatch"),
            ("已关图、已受理或写集变化的任务拒绝重派", "test_redispatch_guards"),
            ("无路可派的任务可以如实记 BLOCK_NO_ROUTE", "test_block_no_route"),
            ("--dispatch-target 与 --target 同时出现时拒绝并指出二选一", "test_flags_mutually_exclusive"),
        ],
    ),
    (
        "REQ-191", "10", "tests.test_m10_envelope", "Envelope", [
            ("每个 CLI 入口的拒绝输出都含非空 fix", "test_every_cli_has_fix"),
            ("fix 质量门对空话模板报错", "test_fix_quality_gate"),
            ("拆分后的子码各有独立 fix", "test_split_codes_have_own_fix"),
        ],
    ),
    (
        "REQ-192", "11", "tests.test_m10_preflight", "Preflight", [
            ("坏环境下 doctor --preflight 对每项报出对应码与 fix", "test_preflight_reports_each_item"),
            ("预检失败时不起通道且不扣尝试次数", "test_preflight_blocks_channel"),
        ],
    ),
    (
        "REQ-193", "12", "tests.test_m10_rituals", "Rituals", [
            ("drawing amend --apply 搬正本并补两条激活，旧三步清单不再需要", "test_amend_apply"),
            ("账本拒收未来时间的 --at", "test_future_event_rejected"),
            ("rebind --dry-run 输出三类清单、--apply 只处理机械重算类", "test_rebind_three_classes"),
            ("drawing check 不再注册、supervisor wait 缺 timeout 时有界", "test_check_no_side_effect"),
        ],
    ),
    (
        "REQ-194", "13", "tests.test_m10_teaching", "Teaching", [
            ("teaching stats 对 fixture 日志的汇总确定且可复跑", "test_stats_deterministic"),
            ("Top 码没有作战卡也没有 fix 升级时教学门报缺口", "test_teaching_gate_reports_gap"),
            ("worker_prompt 渲染结果含本阶段 Top 坑段落", "test_prompt_injects_top_codes"),
        ],
    ),
    (
        "REQ-195", "14", "tests.test_m10_gate_consistency", "GateConsistency", [
            ("受理时把规则版本钉进 task.accepted.basis", "test_acceptance_pins_basis"),
            ("收口按 policy_id 选纯判定函数并输出历史与当前两栏", "test_closure_two_columns"),
            ("红绿配对单位是同任务同断言的一次修前红加一次修后绿", "test_pairing_unit"),
            ("负例在编写期阻断", "test_negative_blocks_at_authoring"),
            ("replay-basis 过渡件删除后收口仍然判得出", "test_replay_basis_retired"),
        ],
    ),
    (
        "REQ-196", "15", "tests.test_m10_runtime", "RuntimeDefects", [
            ("同一棵树两次收口摘要逐字相等", "test_digest_reproducible"),
            ("测试不得读 ledger 与 drawings 正本，隔离门拦住状态依赖用例", "test_test_isolation_gate"),
            ("stage=close 的唤醒包给出真实关图命令与真实缺口，不再硬编码 REQ-169", "test_close_packet_not_hardcoded"),
            ("doctor 能诊断评审通道 TLS 并给绕行路径", "test_tls_diagnosed_not_fixed"),
        ],
    ),
    (
        "REQ-197", "16", "tests.test_m10_debt", "DebtClearance", [
            ("prd check 在 M10 收口日退出 0", "test_prd_check_green_at_close"),
            ("每条到期债要么有清偿证据要么有豁免或裁决事件", "test_each_due_debt_disposed"),
            ("批量把 due 整体后移会被拒", "test_batch_due_shift_rejected"),
        ],
    ),
    (
        "REQ-198", "18", "tests.test_m10_hygiene", "Hygiene", [
            ("LICENSE 与 CHANGELOG 存在且 README 含 doctor --preflight 快速上手", "test_release_files_present"),
            ("PROGRESS 生成器把已收口里程碑写成已收口", "test_progress_recognizes_closed"),
            ("仓根没有 .tmp-* 与 .log 残留且临时产物落 run/", "test_root_clean"),
        ],
    ),
    (
        "REQ-199", "19", "tests.test_m10_inbox", "Inbox", [
            ("每类待决事项各有一例出现在收件箱，且带背景、选项、后果与确认命令", "test_inbox_lists_each_kind"),
            ("执行确认命令后该项从收件箱消失且账本有对应事件", "test_confirm_removes_item"),
        ],
    ),
    (
        "REQ-200", "20", "tests.test_m10_interview", "Interview", [
            ("样例访谈脚本产出的讨论记录能通过 sources check 的结构检查", "test_interview_output_passes_sources"),
            ("缺验收句或缺不做理由的小节会被回问", "test_missing_parts_are_asked_back"),
        ],
    ),
    (
        "REQ-201", "22", "tests.test_m10_grant", "Grant", [
            ("四类 scope.kind 各能 record、list、revoke 一次且事件形状合法", "test_record_list_revoke"),
            ("过期授权被 list 标出且依赖它的分配重新变红", "test_expiry_listed_and_allocation_invalid"),
            ("同一对象重复 record 未 revoke 时 list 报冲突并给 fix", "test_duplicate_grant_conflict"),
            ("没有 capability-ref 时拒绝写入", "test_capability_ref_required"),
        ],
    ),
]

REQ_STATEMENTS = {
    "REQ-183": "简易修订通道：操作员授权一次 grant.recorded{scope.kind=fastlane@1}（写明新增/修改/退役的 REQ 与一句话动机；单对象、有到期、不跨次复用；至多 3 条 REQ 且只在本里程碑内有效）。督导一次产出绑定哈希的变更包（讨论记录追加节 + PRD 增量 + 可空的 ARCH 增量 + 图纸），经宿主评审桥跑一次三透镜影响面评审（非授权集 REQ 冲突 / 架构破坏 / 可施工性；候选集机器先算，评审只能加宽）。准入：机器影响等级 none 或 minor、不触 REQ-178 四条硬禁区；通过后 PRD/ARCH/图纸在一次事务里批量注册并激活，任何一步失败整体不落。省掉逐文档评审与代签，保留 schema/哈希/覆盖回指/账本完整性门禁，冲突走 REQ-188。退役不删 REQ：保留 req_id、AC 标 retired、讨论锚点改判 out_of_scope 并写理由，仍有未关图引用时拒绝。注册后按 REQ-173 压栈到队首，当前图在任务边界让出、fastlane 图收口后恢复原图一次；新增或修改的 REQ 归当前活动里程碑，改已收口里程碑的 REQ 记复验债（REQ-98），不重开该里程碑。",
    "REQ-184": "棘轮增长额度：操作员常设授权 grant.recorded{scope.kind=ratchet_headroom@1}（写明适用范围或到期）；督导可在单文件至多 +50% 的额度内自行分配并落 ratchet.allocated{file,base,from,to,task,reason}，不升 ARCH 正文。百分比基数是该项目配置的单文件硬限：.codist/agents.json 的 arch.line_limit（默认 400，运行时加载、校验并输出生效摘要，R13），改配置只影响之后的判定与新增量，已登记基线不按新限重算。同一文件超 50% 须单次人工授权（单文件、单次），封顶 100%，超 100% 即使有授权也拒。新模块可临时挂进既有层记 arch.module.provisional，不许借机新增层或换层，里程碑收口时一次性并入 ARCH。已超硬限的文件每用一次额度都登记拆分债（owner + 到期里程碑）。里程碑收口时把已分配额度冻结成新基线，每里程碑最多一次 ARCH 升版。",
    "REQ-185": "证据缺失的性质评审与豁免：操作员授权一次性质评审，对象是一条已列名的收口缺口（finding hash）；评审只调查该缺失仅是工程纪律问题（discipline_only）还是确实影响项目（affects_project）。评审输入由机器准备：缺口原文、对应任务受理记录与收据、当前树上的现行绿门与 PRD AC 复跑结果（复跑由宿主执行，不信历史输出），评审不得自取范围外材料。affects_project 不可豁免；不可豁免清单为现行绿门或 PRD AC 失败、永久负例失效或拒绝码错误、断言被跳过或删除、未解 P0/P1、证据造假或不可读、缺有权替代事件或继任未受理、账本与签名与权限完整性问题。discipline_only 可授权豁免且是永久结论：新增事件 evidence.waived{artifact,finding_hash,conclusion,review_id,decided_by,capability_ref}，没有 expires_at；不复用强制 expires_at 的 review.waived。R1 的「例外必须有 owner 和到期日」只约束限额类例外，证据豁免是对已发生事实的性质判定，必须绑定 finding hash，缺口内容一变即失效。收口报告分 verified / closed_with_waiver / blocked 三栏，豁免项单列评审 id、决策人、原因与授权 seq 并进入收口 digest，不改写原始 finding 也不冒充 verified。本节与 REQ-195 落地后删除 docs/closure/replay-basis/M9.json。",
    "REQ-186": "图纸终态：drawing.closed 增可选 basis 字段，basis.kind 是闭集且决定收口依据。accepted_task = 收口任务 task.accepted（缺省即它，历史 25 条事件一字不改）；superseded_chain = 收口任务 skipped(superseded) 且 superseded_by 终点已 task.accepted 且链不环不断；historical_pre_ledger = 五条全满足：图已注册、该图 task 与 dispatch 事件数为 0、所属里程碑已 milestone.closed、不在最近一次 drawing.reopened 之后、有操作员 capability_ref。收口报告里 verified 只由 accepted_task 产生，另两种进 closed_with_waiver 并单列 basis，不计入 verified。不补任何 task/dispatch 事件（补造等于伪造，违反 REQ-185 的不可豁免清单）；不把这类图标 task.skipped（交付物其实在，标跳过是另一种撒谎）。存量处置是一次操作员授权后逐张关图，不重跑任何门禁、不改任何历史事件；收口后照常冻结，需要再动时走 drawing.reopened。",
    "REQ-187": "文档类评审统一走宿主评审桥：复用 REQ-182 的请求/回执协议，type ∈ {code,prd,arch,milestones,drawing}，由督导进程拉起评审，通道、模型、rubric 仍由 agents.json 与固定 rubric 决定，报告只读并绑制品哈希。新增三处：请求形状加 artifact（仓库相对 POSIX 路径）；桥按 type 分流（code 走 --task，文档类走 --artifact）；文档评审的投递目录约定为 dispatch/REVIEW-<artifact>/，复用整条桥而不新造目录体系；四类文档各配一套真透镜。注册门改为：四类文档注册前必须有绑定同一哈希的评审记录且无未关闭 P0/P1，P2/P3 可带入评审债；新门从本节 REQ 与配套 ARCH rev 注册成功之后生效（@N 生效点），不追溯已注册制品。存量豁免按注册时序：生效点之前注册的制品，其占位债保留原样、不计入阻塞、不重审（46 条 data 一条不动），代价是它们永远显示为未独立评审、不能冒充 verified。落地时登记一条 REQ 声明 REQ-100 的占位放行被取代（REQ-100 原文保留并标 superseded_by），不让两条 REQ 同时有效。",
    "REQ-188": "门禁与评审冲突的裁决：扩展既有 finding.adjudicated 的 payload（只加可选字段，事件版本仍 v1，历史事件一字不改，将来动必填面才按 R12 升 v2），不新开 adjudication.recorded。新增可选 source ∈ {review,gate}（缺省 review）；source=gate 时用 code（如 E_ARCH_RATCHET_GROWTH）代替 fid，ruling ∈ {gate_wrong,review_wrong}；绑定 artifact{kind,id,rev,hash}，只对这一个哈希生效、不继承到下一版。注册门、关图门、收口门在汇总 findings 后用一个纯函数折叠裁决，被裁决条目在报告里单列「已裁决」且不删除原 finding。防永久绕过：每条 gate_wrong 裁决自动生成门禁缺陷待办（owner + 到期），每条 review_wrong 计入 rubric 校准样本，同一门禁码被裁决 3 次以上在简报里升级提示。不可裁决清单：账本完整性与 CAS、哈希绑定本身、认证与 capability、REQ-178 四禁区。",
    "REQ-189": "督导按阶段自动派设计类 worker：常驻督导在 prd/arch/milestones/drawing 阶段按 route 自动派对应类型的 worker（requirements/arch/management）产出草稿，草稿交 REQ-187 的文档评审、清 P0/P1 后再进入注册。走既有 adhoc 通道（REQ-181 的 target=\"adhoc/<标识>\"，自带 worker_type/artifact_kind/只读与写权门），不新造 dispatch 种类、不产生 DRW/T 形状的 target、不改活动图 pin，避免波及 wake/reconcile/budget/brief 四处。PRD 是需求权威：督导只派 requirements worker 起草并给一屏摘要，注册必须有 operator 授权串（^operator@[^:\\s]+:\\S.*$，与 REQ-178① 同一判据）；ARCH、里程碑、图纸在评审通过且有常设授权时由督导代签。设计阶段 worker 同样受软预算、熔断、在途对账约束（REQ-172/176/179），不另造机制。本节端到端证据以 fake worker 与 fake 评审的离线链路为准（真实全链验证在 0.1.1 的样例项目）。",
    "REQ-190": "已收口里程碑中未受理任务的显式重派：worker run 增 --dispatch-target <DRW>/<T> 显式路由，校验任务已激活、图纸未关、写集不变，由督导发起并记账；它与既有的 --target（与 codist.next 对账的断言）互斥，同时给出即拒（E_FIELD_OUT_OF_RANGE）并指出二选一。task.blocked 的闭集增 BLOCK_NO_ROUTE，并计入可重派清单与简报，使「无路可派」能在账本里如实记录而不是永远停在 CURRENT。",
    "REQ-191": "教学一：所有拒绝都带可执行的补救（错误封套）。每条 finding 与异常都输出 {code,message,fix,cmd?,doc?,retryable}，所有 CLI 的文本与 JSON 两种输出都带上，并用消费者测试证明每个入口确实带 fix（R6、R15）。fix 质量门：fix 必须含一条可执行命令或点名具体字段与取值，禁用空话模板；一码多因的拆成子码（E_SUPERVISOR_WAKE_INVALID、E_FIELD_OUT_OF_RANGE 先拆）。docs/TROUBLESHOOT.md 以 E_ 码为键、由码表生成、不手抄，WORKER.md 的按里程碑流水账逐步迁入。码表口径先统一（当前 v1 的 309 与 Code( 定义数 215、注册表并集 268 口径不一致），只补 fix 与生成，不重构码表。",
    "REQ-192": "教学二：一条预检命令挡住环境坑。codist.doctor --preflight worker|supervisor 检查：解释器 ≥3.12 且有 tzdata；仓外临时目录可写；codex 需要的 Git 工作树；评审模型名与 agents.json 一致；遗留唤醒包；图纸正文与注册 revision 是否漂移以及活动图 pin 是否齐；账本有无未来时间事件；写集文件的棘轮余量（读 REQ-184 的配置值，不读常量）。派工器先跑预检，不过就不起通道，并给出逐项 fix；worker 的 TEMP/TMP 由派工器自动指到仓外可写目录，不靠提示词提醒。",
    "REQ-193": "教学三：把靠人记的仪式改成命令或拒绝。drawing amend --apply 把候选稿搬进正本并按当前时刻补任务级与图级两条激活（AGENTS.md 的三步清单退役）；账本写入拒收未来时间的 --at（容差几秒）；codist rebind 按三类处置：机械重算（PRD pin 哈希、PROGRESS 重生成、E_DRY_RUN_OPEN 开关收口）由 --apply 直接做，需重跑（E_REVIEW_RECORD_STALE、E_PLACEHOLDER_MISSING、E_CONFIRMATION_STALE、E_ARCH_STALE）一律不执行只落豁免待办，判不了的列清单让人拍板，存量坚决不重跑；E_LEDGER_BUSY 在 CLI 内有界重试，agy 启动 EOF 按 channel_startup_transient 有界重试 2–3 次；supervisor run 启动时归档遗留唤醒包，supervisor wait 缺 --timeout-s 时拒绝或有界缺省；codist.drawing check 去掉通过即注册的副作用，注册只走显式命令，并同步改 next 提示语与 AGENTS.md 第一步。",
    "REQ-194": "教学四：撞墙遥测闭环与按阶段提示包。codist teaching stats 按码汇总各轮 gates.log 的非零调用并输出本里程碑 Top 码；教学门禁从「有增量文档就行」改为上一里程碑 Top-5 码各有作战卡条目或 fix 升级，且 wall_hits 不得上升（持平需给理由）；wall_hits 的口径与基线写进 docs/teaching/<M>.json（M9=2、M8=2），否则不得上升判不了。worker_prompt 渲染时自动注入本阶段 Top 坑（码 + fix）、写集棘轮余量与环境变量导出，作战卡内容来自统计不靠手写；督导规矩从 AGENTS.md 正文迁入 skills/codist-supervisor 与预检。",
    "REQ-195": "门禁一致性正解（BACKLOG A1–A4、A6）：A1 受理时把规则版本钉进 task.accepted.basis；A2 收口按 policy_id 选纯判定函数并输出历史与当前两栏；A3 红绿配对单位改为「同任务、同断言的一次修前红 + 一次修后绿」；A4 负例在编写期阻断；A6 删除 replay-basis 过渡件。REQ-185 的豁免只处理 A1–A4 落地后仍然剩下的纪律性缺口，A1–A4 能机器判的不得用豁免代替。",
    "REQ-196": "运行期缺陷清偿（BACKLOG D1–D12 与 G 表）：evidence_digest 的历史比对键不得含随机路径或输出哈希（D10），同一棵树两次收口摘要逐字相等；读真实仓状态的用例成批清除并加用例隔离门，测试不得读 ledger/ 与 drawings/ 正本（D9）；stage=close 的唤醒包不再硬编码 missing_projection: REQ-169，改为给出真实的关图命令与真实缺口（无人值守关图随样例项目顺延，不在本里程碑承诺）；D6（评审通道 TLS UnknownIssuer）只由 doctor 诊断并给绕行路径，不承诺修好；其余 DACL 只读面、worker 全仓扫描假阳、inflight 陈旧残留、超时按套件规模、review run --at 缺省、已受理图不能升版逐条按 BACKLOG 修或记档。0.1.0 收口时除已记档顺延项外无已知 P1 运行期缺陷，顺延项在收口报告里点名理由与承接里程碑。",
    "REQ-197": "到期债务清偿：0.1.0 收口时，到期债每条要么真实清偿（补判据、补评审、补证据），要么经 REQ-185 性质评审豁免或 REQ-188 裁决；不许用批量顺延到期日过关。先把「真会翻红」与「只是记账」分开：prd-contract-baseline 的 4 条 manual_fields 债 due 2026-11-30（prd check --now 12-01 退出 2、2027-01-01 为 53 条）与 arch 三张例外表的 due 会由 E_PRD_BASELINE_OVERDUE、E_ARCH_*_OVERDUE 报红；reviews/REVIEW-DEBT.json 的 46 条占位只是记账到期（due 只校验日期格式、从不与 now 比较），按 REQ-187 的注册时序豁免、不改数据不重跑。11-30 那 4 条按操作员授权单条顺延到 M10 收口并写理由、绑 M10，里程碑内真实清偿。",
    "REQ-198": "发布卫生：M9 收口成果入 Git（按「M9 收口 / 账本 / src+tests / dispatch 证据」分 4 个小提交，M10 出图前完成）；补 LICENSE、CHANGELOG 与 README 快速上手（安装、doctor --preflight、样例项目一条命令起跑——样例项目本身顺延，命令先留占位）；仓根 .tmp-* 与 .log 一次清理，临时产物一律落 run/ 并忽略，run/t05-tmp-* 的拒绝访问目录清掉；docs/PROGRESS.md 生成器要认识已收口里程碑（现状仍写 M1 当前实施）；重写整篇乱码的 dispatch/M9/GATE-CONSISTENCY/README.md，并对账停在 M7B 的 docs/TODO.md。",
    "REQ-199": "面向非专业用户的人话进度与决策收件箱：codist inbox 把所有待人工决定的事项汇成一个列表（fastlane 授权、棘轮二次升额、证据豁免、门禁/评审裁决、PRD 确认），每项写清一句话背景、选项与督导推荐、不决定的后果、一条可复制的确认命令；简报 dispatch/briefs/ 末尾附收件箱摘要并适配手机一屏。它列的五类事项由 REQ-183/184/185/188/189 产生，所以排在这些之后。",
    "REQ-200": "需求访谈引导：提供一个多轮选择题式的需求访谈 skill，产出符合本仓格式的讨论记录——每节一条需求、显式「不做/暂缓」及理由、每条需求一个可观察的验收句；访谈结束后直接进 sources check，未判定锚点列成问题清单回问用户；缺验收句或缺不做理由的小节会被回问。",
    "REQ-201": "统一的授权命令：codist grant record|list|revoke 一处定义授权的形状与生命周期。record 写 grant.recorded{object,reason,expires_at,authorization,scope{kind,...}}（形状沿用 ledger_shapes 现有定义，不新造事件），authorization 沿用 ^operator@[^:\\s]+:\\S.*$，scope.kind 是闭集（fastlane@1 / ratchet_headroom@1 / historical_close@1 / …）；list 按 kind、是否过期、目标对象筛选并输出可复制结果；revoke 写 grant.revoked 并把依赖该授权的未结算分配标失效（与 REQ-184 的到期判据联动）；所有写操作要求 capability-ref 并以 supervisor 角色落账（grant.recorded 的允许角色只有 supervisor）。六类授权的消费者是 REQ-183/184/185/186/188/199；没有统一入口时 operator.override 式的旁路会重演（46 条无判据、无到期）。",
}


def build_entries() -> tuple[list[dict], list[dict]]:
    requirements: list[dict] = []
    acceptance: list[dict] = []
    for index, (req_id, section, module, cls, cases) in enumerate(SPECS):
        ac_id = f"AC-{209 + index}"
        criteria = "；".join(f"{case_id} {desc}" for case_id, (desc, _) in zip([f"c{i + 1}" for i in range(len(cases))], cases))
        requirements.append({
            "req_id": req_id,
            "statement": REQ_STATEMENTS[req_id],
            "origin": "user",
            "source_refs": [f"{ANCHOR}{section}"],
            "acceptance": [ac_id],
        })
        acceptance.append({
            "ac_id": ac_id,
            "criterion": criteria,
            "verify": {
                "kind": "cases",
                "cases": [
                    {
                        "id": f"c{position + 1}",
                        "cmd": f"{{python}} -m unittest {module}.{cls}.{method}",
                        "expect_exit": 0,
                    }
                    for position, (_, method) in enumerate(cases)
                ],
            },
        })
    return requirements, acceptance


def splice(block: dict, requirements: list[dict], acceptance: list[dict]) -> str:
    text = MD.read_text(encoding="utf-8")
    block = dict(block)
    block["requirements"] = block["requirements"] + requirements
    block["acceptance"] = block["acceptance"] + acceptance
    block["revision"] = 48
    payload = json.dumps(block, ensure_ascii=False, indent=2)
    pattern = re.compile(r"```codist-prd\n.*?\n```", re.S)
    if not pattern.search(text):
        raise SystemExit("找不到 codist-prd 围栏")
    return pattern.sub(lambda _: "```codist-prd\n" + payload + "\n```", text, count=1)


def main() -> None:
    block, problems = prd.read_document(MD)
    if problems or block is None:
        raise SystemExit(f"PRD 读不出：{problems[:2]}")
    if block["revision"] != 47:
        raise SystemExit(f"预期 revision=47，实际 {block['revision']}")
    requirements, acceptance = build_entries()
    new_text = splice(block, requirements, acceptance)
    MD.write_text(new_text, encoding="utf-8", newline="\n")
    fresh, _ = prd.read_document(MD)
    print(f"写入 rev{fresh['revision']}：{len(fresh['requirements'])} REQ / {len(fresh['acceptance'])} AC")
    print("prd_hash", prd_hash(fresh))


if __name__ == "__main__":
    main()
