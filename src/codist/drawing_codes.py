"""图纸校验码闭集与 finding 构造。

码表见 ``docs/DRAWING-CODES.md`` §8；闭集的意义与 ``codes.py`` 相同：
校验器不许临时发明分类，新增码必须先改契约文档（R4、R6）。

``E_`` 是 block 码，``W_`` 是 warning 码（只提醒，不单独改变拒绝/放行口径；
CLI 只对 block findings 退 2，只有 warning 时退 0）。每个码都必须带可执行的
``fix``——点名加哪个字段、删哪条边、改成什么形状。
``tests/test_drawing_codes_have_fix.py`` 按 block / warning 两张表强制每个码都有
fix 且都在契约文档里。
"""

from __future__ import annotations

from .codes import Code

DRAWING_CODES: dict[str, Code] = {
    # §8.1 结构（9）
    "E_BLOCK_MISSING": Code("在正文后加恰好一个 ```codist-drawing 围栏，围栏内放 JSON 对象"),
    "E_BLOCK_DUPLICATE": Code("删掉多余围栏，只保留一个 codist-drawing 块"),
    "E_BLOCK_NOT_JSON": Code("按 JSON 语法修正：去掉注释与尾逗号，检查引号与括号配对"),
    "E_DOC_BOM": Code("以 UTF-8 无 BOM 重新保存文件"),
    "E_SCHEMA_UNKNOWN": Code('把 schema 改成 "codist/drawing@1"'),
    "E_FIELD_MISSING": Code("按 path 指向的位置补上该必填字段"),
    "E_FIELD_UNKNOWN": Code("删掉未定义字段，或改成正确字段名（常见：deps → depends_on）"),
    "E_TYPE_MISMATCH": Code("按 message 把该字段改成声明的类型（字符串 / 整数 / 数组 / 对象）"),
    "E_FIELD_OUT_OF_RANGE": Code("按 message 改正长度、条数或取值范围；删除多余项或补足最小条数"),
    "E_SCOPE_EMPTY": Code(
        "补 scope{req_refs:[...],ac_refs:[...]}，两侧都非空、不重复，列出本图负责的条目"
    ),
    # §8.2 标识（4）
    "E_ID_FORMAT": Code("改成 DRW-0001 / T01 / EP-01 / W-01 / ADR-001 / M1 形状"),
    "E_ID_DUPLICATE": Code("给重复的 id 重新编号，并同步 depends_on、wiring、created_by 等引用"),
    "E_REVISION_NOT_MONOTONIC": Code("把 revision 改成 drawings/REGISTRY.json 里最大 revision + 1"),
    "E_REVISION_REWRITTEN": Code("同 revision 的机器块已存在且哈希不同：恢复旧内容，或升 revision 后重签"),
    # §8.3 图（6）
    "E_DEPENDS_UNKNOWN": Code("把 depends_on 改成已存在的 task_id，或补上被依赖的那个任务"),
    "E_DEPENDS_CYCLE": Code("删一条依赖边打破环，并在 order_reason 写明为什么是这个顺序"),
    "E_ENTRY_UNREACHABLE": Code("让它依赖某个已连接任务，或删掉它；entry 必须是唯一无依赖任务"),
    "E_INTEGRATION_MULTIPLE": Code("只保留一个 kind:\"integration\"，其余改成 kind:\"build\""),
    "E_INTEGRATION_NOT_LAST": Code(
        "在集成任务的 depends_on 补齐所有其他 task_id，并在 steps 加入每个入口的 e2e 命令"
    ),
    "E_PRD_HASH_MISMATCH": Code(
        "重跑 codist prd register / check，把 registry、账本与产物里的 prd_hash 复制进 prd.hash"
    ),
    # §8.4 追溯（5）
    "E_TRACE_EMPTY": Code('补 traces{prd:{id,rev,hash},req_refs:[...],ac_refs:[...]}，至少 1 个 req + 1 个 ac'),
    "E_TRACE_UNKNOWN": Code("把引用改成 PRD 里存在的 REQ-xx / AC-xx，或先在 PRD 里补该条"),
    "E_TRACE_OUT_OF_SCOPE": Code("把该条加进 scope 对应数组，或留给负责它的里程碑图纸"),
    "E_TRACE_REQ_UNCOVERED": Code("加一个任务，或把该 REQ 挂到已有任务的 traces.req_refs 上"),
    "E_TRACE_AC_UNCOVERED": Code("加一个任务，或把该 AC 挂到已有任务的 traces.ac_refs 上"),
    # §8.5 架构（存量 8 + @6 ARCH pin 5）
    "E_ARCH_DECL_MISSING": Code("在 declarations 补上 message 点名的键，并按 §5 的表写全形状"),
    "E_ARCH_DECL_NA_NO_REASON": Code('补 reason：为什么该声明不适用；不接受 {"status":"na"} 空理由'),
    "E_ARCH_REF_UNKNOWN": Code("先在 layers / modules 里声明该 id，或把引用改成已存在的 id"),
    "E_LAYER_VIOLATION": Code("改调用方向，或改 layers 的 may_depend_on 并写 ADR 说明"),
    "E_CEILING_INVALID": Code(
        '填正整数：{"file_lines":400,"type_members":15,"method_lines":60}'
    ),
    "E_ORPHAN_AUTHORITY": Code("加一条 wiring 把调用方接到该 authority，或删掉这项能力"),
    "E_AUTHORITY_DUPLICATE": Code("只留一个任务声明该 authority，另一个改成消费方并删掉重复项"),
    "E_AUTHORITY_EMPTY": Code('补 declarations.authority_of:["模块id#符号"]，写清本任务交付的能力'),
    # §8.5 ARCH pin（REQ-82 / AC-101，@6 起）
    "E_ARCH_PIN_UNKNOWN": Code(
        "先 arch register 一份 ARCH，再把 architecture.arch 的 arch_id/revision "
        "改成账本里已有的 arch.registered 事件；缺 pin 或指向未注册版本一律不注册"
    ),
    "E_ARCH_PIN_HASH": Code(
        "pin.hash、arch.registered 事件的 arch_hash、arch/<id>.md 重算值必须三方一致；"
        "ARCH 正文改过就重新 arch register，图纸跟着重钉"
    ),
    "E_ARCH_STALE": Code(
        "该 ARCH 已升版：图纸升 revision，把 architecture.arch.revision/hash 重钉到"
        "最新已注册 revision"
    ),
    "E_ARCH_MODULE_UNKNOWN": Code(
        "把 architecture.modules[].id 改成 ARCH 里存在的模块 id，或先在 ARCH 里登记该模块"
    ),
    "E_ARCH_LAYER_UNKNOWN": Code(
        "把 layers[].id / modules[].layer 改成 ARCH 六层闭集 domain/service/io/cli/adapter/agent"
        " 里的层"
    ),
    # §8.6 接线（4）
    "E_WIRING_DANGLING": Code("改成已声明的 entrypoint:EP-xx 或 模块id#符号"),
    "E_WIRING_NO_E2E": Code('补 e2e{cmd,expect_exit}：真跑入口命令，不是单测'),
    "E_WIRING_NO_NEGATIVE": Code('补 negative{cmd,expect_exit}：畸形输入必须被拒绝'),
    "E_ENTRYPOINT_NO_E2E": Code("补 e2e{cmd,expect_exit}，cmd 与 invoke 一致"),
    # §8.7 步骤（6）
    "E_STEP_NON_CONTIGUOUS": Code("把 steps[].n 从 1 重排到 N，不留空号、不重复"),
    "E_STEP_NO_RUN": Code("补 run{id,cmd,expect_exit}；cmd 用 {python} -m ..."),
    "E_DONE_WHEN_NO_FAIL": Code('在 done_when.fail 写至少一条“看着绿但不算过”的反例断言'),
    "E_CMD_NOT_PORTABLE": Code("改成 {python} -m ... + 仓库相对 POSIX 路径，去掉盘符、绝对路径与 ~"),
    "E_RED_EXPECT_ZERO": Code(
        "把该步 run.expect_exit 改成 1（red 的收据是失败），或去掉 intent:red 改成绿灯步骤"
    ),
    "E_RED_NO_EXPECT": Code(
        '补 expect:"失败且原因匹配：<具体原因>"，说明红在哪、为什么不是测试自身写错'
    ),
    # §8.8 其他（2）
    "E_EVIDENCE_UNKNOWN": Code("把 done_when.evidence / produces.step 改成某个 step 的 run.id，或补上对应 run"),
    "E_FORBIDDEN_INVALID": Code('改成仓库相对 POSIX glob，如 ".git/**"，不要绝对路径或 ..'),
    # §8.9 确认与一致性（3）
    "E_CONFIRMATION_MISSING": Code(
        '补 confirmation{"by":"operator","at":"<UTC>","drawing_hash":"<当前重算值>"}'
    ),
    "E_CONFIRMATION_STALE": Code("机器块改过了：把 confirmation.drawing_hash 更新为重算值并重新确认"),
    "E_CONFIRMATION_BY_INVALID": Code(
        '改成 by:"operator"，或给 supervisor 补覆盖本图的 capability_ref'
    ),
    # §8.10 声明与版本（DRW-0002 / T01）
    "E_SCHEMA_UNSUPPORTED": Code(
        "把 schema 改成已登记版本：@1–@6 只读兼容，新图首次注册必须 @7；未知版本不猜"
    ),
    "E_DECL_UNKNOWN": Code(
        "删掉未登记的声明键，或按三件套（REQ/AC + 可复跑收据 + schema 版本升位）先登记它"
    ),
    "E_DECL_NOT_REGISTERED": Code(
        "补齐三件套：一条 REQ/AC、一条可复跑收据、一次 schema 版本升位"
    ),
    "E_REGISTRY_MISMATCH": Code(
        "以账本为准：删掉或重建 drawings/REGISTRY.json 的冲突条目，必要时恢复账本事件对应的内容"
    ),
    "E_CHECK_MISSING": Code(
        "首次注册必须 codist/drawing@7 且六项检查模块齐全；已注册的 @6 及以下只读兼容，"
        "不用于新注册；补齐 message 点名的模块或版本后重跑"
    ),
    # §8.11 属主（T02）
    "E_OWNER_UNKNOWN": Code(
        "给该路径派生属主：模块 path_prefix、模块测试、OWNERS 表或 created 声明"
    ),
    "E_OWNER_DUPLICATE": Code(
        "只保留一个属主：删掉重复的模块声明或 OWNERS 条目，或按 DEC-01 移交表让出"
    ),
    # §8.12 裁决（T03）
    "E_DECISION_INCOMPLETE": Code(
        "补全五段 gap / options / decision / owner / revisit；缺哪段补哪段"
    ),
    "E_DECISION_MISSING": Code(
        "给每个未被声明覆盖的缺口补一条 DEC-nn 记录，并让 decision_refs 指到它"
    ),
    "E_DECISION_REOPENED": Code(
        "不要重开已裁决的缺口：引用原 DEC-nn，或新开一个 id 并写明推翻条件"
    ),
    # §8.13 注册前八问（T04）
    "E_CHECKLIST_MISSING": Code(
        "按八问补答案：属主、错误码、顺序、幂等、锁、配置、确定性、证据"
    ),
    "E_CHECKLIST_DANGLING": Code(
        "把答案指到真实存在的 REQ/AC 或 DEC-nn；指不到就先补那条"
    ),
    "E_FIELD_NO_REQUIREMENT": Code(
        "给该必填字段补一条 REQ 认领，或删掉该字段"
    ),
    "E_PREREQUISITE_UNKNOWN": Code(
        "prerequisite 只能是 prd_registered / task_accepted / milestone_confirmed / package_installed"
    ),
    # §8.14 里程碑（T05）
    "E_MILESTONE_UNKNOWN": Code(
        "把 milestone 改成 docs/plan.milestones.json 里已确认的 id"
    ),
    "E_MILESTONE_NOT_READY": Code(
        "先收口前置里程碑，或按 DEC-10 的引导期例外登记收口器图"
    ),
    # §8.15 关系层与干跑（T07）
    "E_STEP_USES_LATER_ENTRYPOINT": Code(
        "把该步骤移到创建该入口的任务之后，或在 depends_on 补上创建者。签名按模块 + 子命令 + 旗标逐字比较；同一子命令不同旗标不是同一条边。"
    ),
    "E_ENTRY_CREATED_TWICE": Code(
        "一个入口只能有一个 created_by；把另一个改成消费方"
    ),
    "E_MODULE_UNREACHABLE": Code(
        "给该模块加一条 wiring，或删掉这个没有入口的模块"
    ),
    "E_DRY_RUN_MISSING": Code(
        "先写 dispatch/<图纸>/dry-run.md 再首次注册"
    ),
    "E_DRY_RUN_OPEN": Code(
        "把 dry-run.md 里每条缺口标成已处置（有落点或 DEC）"
    ),
    "E_BASELINE_MUST_NOT": Code(
        "baseline 任务的 must_not 必须写「不得改实现」"
    ),
    # §8.16 严判与自证（REQ-62 / REQ-69，@3 起）
    "E_DELIVERABLE_NO_REQ": Code(
        "给交付物补 req_refs:[\"REQ-xx\"]，或登记 infrastructure{owner,reason}；"
        "任务的 traces.req_refs 每条都要有交付物认领"
    ),
    "E_AC_NOT_EXECUTED": Code(
        "把 AC 的 verify.cmd 原样放进认领它的任务的某一 step.run.cmd；"
        "或把该 AC 从 traces.ac_refs 摘掉"
    ),
    "E_ENTRY_CREATOR_UNKNOWN": Code(
        "把 created_by 改成本图存在的 task_id，或补上创建该入口的任务"
    ),
    "E_ENTRY_CREATOR_NOT_AUTHORITY": Code(
        "把 created_by 改成 wiring.to 的 authority 属主，或在入口上声明 resolution_by 写清解析归属"
    ),
    "E_ENTRY_CROSS_AUTHORITY": Code(
        "把该入口的调用链收回到 created_by 的符号内，或在入口上声明 resolution_by 记录双属主"
    ),
    # §8.16 有序多跳解析链（REQ-90 / AC-109，@5 起）
    "E_RESOLUTION_ORDER": Code(
        "resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等："
        "按期望顺序重写数组，漏的补上、多的删掉、换序的改回来"
    ),
    "E_RESOLUTION_CHAIN": Code(
        "resolution_by 只能是本图真实 task_id、不重复、不含 created_by、不超过 8 跳，"
        "且入口可达链不得成环；先断开回边再声明"
    ),
    "E_STEP_CMD_UNRESOLVED": Code(
        "把步骤命令改成某入口的 invoke、已声明模块 path_prefix 下的模块，或 unittest 运行器；"
        "新增命令先登记入口或模块"
    ),
    "E_WIRING_UNWALKED": Code(
        "在创建者或其下游任务的步骤里跑该入口的 invoke，或删掉这条没人走的 wiring"
    ),
    "E_E2E_MISMATCH": Code(
        "把 e2e.cmd 改成与 invoke 同一个命令（可带 [-flag] 可选段）；"
        "或写 e2e.target=tests.x[.Case[.method]]、e2e.cmd 逐字节等于 "
        "{python} -m unittest <target>、e2e.covers=<invoke 指向的模块>；"
        "否则 e2e 证明不了入口本身"
    ),
    "W_E2E_COVERS_DECLARED": Code(
        "e2e 用 target + 逐字节规范 unittest 命令声明了它证明的模块；"
        "确认 covers 正是 invoke 指向的模块、且这条测试真的覆盖它；能同签名时优先同签名",
        severity="warn",
    ),
    # §8.16 引用既有入口（DRW-0005 rev5，@4 起）
    "E_ENTRY_REF_SELF": Code(
        "把 ref.drawing_id 改成别的已注册图纸；本图不能引用自己的入口"
    ),
    "E_ENTRY_REF_UNKNOWN_DRAWING": Code(
        "把 ref.drawing_id 改成 drawings/REGISTRY.json 里已注册的图，或先把被引用图注册"
    ),
    "E_ENTRY_REF_UNKNOWN_REVISION": Code(
        "把 ref.revision 改成该图已登记且产物可读的 revision；产物缺失先重跑被引用图的 check"
    ),
    "E_ENTRY_REF_UNKNOWN_ENTRY": Code(
        "把 ref.entrypoint 改成该 revision 图里真实存在的入口 id"
    ),
    "E_ENTRY_REF_CREATOR_UNKNOWN": Code(
        "先修被引用图：把该入口的 created_by（及字符串 resolution_by）改成原图里真实存在的 task_id"
    ),
    "E_ENTRY_REF_NO_DEPENDENCY": Code(
        "在本图 handover[] 写一条 to_drawing=<被引用图>，或让被引用图 handover[] 指向本图"
    ),
    "E_ENTRY_REF_CYCLE": Code(
        "缩短引用链，别让图之间互相引用；环上留一条自己创建的入口"
    ),
    "E_ENTRY_REF_CONFLICT": Code(
        "引用形式只写 {id,kind,ref,resolution_by,auth,limits,e2e}：删掉 created_by/invoke、"
        "按被引用入口的 kind 对齐、resolution_by 写成非空字符串数组"
    ),
    "E_ENTRY_REF_RESOLUTION": Code(
        "resolution_by 只写真实认领本入口 wiring.to 的本图 task_id：去掉重复与凑数、补上缺的属主任务"
    ),
    "E_ENTRY_RELABELED": Code(
        "消费既有命令不等于创建入口：把该入口改成 ref{drawing_id,revision,entrypoint}"
        "（创建者从原图读），或把该 CLI 模块声明进本图 architecture.modules、写一条 "
        "handover{module,to_drawing=本图} 接收该模块、补一条本图 wiring，或把步骤换成"
        "本图入口能解析的命令；同 CLI 家族（含同签名与不同子命令）+ created_by 是给"
        "既有入口换属主"
    ),
    # §8.16 产物闭包（REQ-71 / AC-90，@3 起）
    "E_ARTIFACT_UNPRODUCED": Code(
        "给该产物补显式 produces（deliverables[].produces）、入口声明或 authority 符号；"
        "显式 consumes 指向的产物必须找得到生产者"
    ),
    "E_CONSUME_OUTSIDE_DEPENDENCY": Code(
        "把生产者任务加进消费者的 depends_on（传递闭包内即可），或把消费它的步骤移到生产者之后"
    ),
    "E_STEP_CONSUMES_BEFORE_PRODUCE": Code(
        "把生产该产物的步骤移到消费步骤之前，或把 produces[].step 指到更早的 run.id"
    ),
    "E_ARTIFACT_UNUSED": Code(
        "让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；"
        "确实没有消费者时写 not_consumed{owner,reason} 显式豁免"
    ),
    "W_ARTIFACT_UNUSED_EXEMPT": Code(
        "豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed",
        severity="warn",
    ),
    "E_TRACE_WITHOUT_ARTIFACT": Code(
        "给 traces 里每条 REQ 找一条带 produces 且 req_refs 回指它的交付物；"
        "或把该 REQ 从 traces 摘掉"
    ),
    "W_ORDER_DECLARED_ONLY": Code(
        "给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），"
        "或在评审里说明为什么只能按声明排序",
        severity="warn",
    ),
    # §8.16.1 重开（REQ-74 / AC-93）
    "E_REOPEN_TASK_KIND": Code(
        "重开后只能新增 kind=repair / fix-only 的任务；build/integration 等"
        "要等重新收口后另开图或按 REQ-74 授权"
    ),
    "E_REOPEN_ACCEPTED_CHANGED": Code(
        "把已受理任务整体恢复为收口版本原样（traces / expected / done_when / steps / "
        "deliverables 都不能改）；repair 只能新增任务，不能改写或删除已受理任务"
    ),
    "E_REOPEN_OWNER_RECLAIM": Code(
        "不要把已移交模块重新声明为自有；要收回必须写新的 handover"
        "（to_drawing=本图）并留一条 operator.override"
        "（scope={drawing_id, module}，含 reason/capability_ref），只写图内 capability_ref 不算批准"
    ),
    # §8.18 变更与依赖（REQ-34/35/36/38/40）
    "E_REVISION_DROPS_ACCEPTED": Code(
        "把上一版已派发/已受理的任务原样留在新 revision 里：id、traces、expected、"
        "done_when.evidence 都不改；确实要删就另开一张图，别用升 revision 绕过冻结"
    ),
    "E_SCOPE_FROZEN": Code(
        "scope / milestone / 已派发任务的改动不能靠 amend 顺带完成：先把这些字段恢复成上一版，"
        "要改就由 operator 授权重开或另开图（amend 只允许 repair/fix-only 的新增任务）"
    ),
    "E_AMEND_OUT_OF_SCOPE": Code(
        "repair 新增任务的 traces 只能落在本图 scope 内；scope 缩减必须写全 "
        "scope_change.removed_refs 里每条的 ref/to/approved_by/at，"
        "且旧任务不得再认领已移出的条目"
    ),
    "E_DEPEND_UNKNOWN_DRAWING": Code(
        "把 DRW-xxxx/Txx 改成已注册图纸里真实存在的任务，或改用本图的 Txx；"
        "跨图依赖不能指向本图，也不能指向未注册的图/任务"
    ),
    "E_DEPEND_SKIPPED": Code(
        "把 depends_on 改成 skipped 任务的接手任务（superseded_by），或删掉这条边；"
        "superseded 不会复活，deferred 未 resume 前不是已清账的依赖；"
        "skip/resume 事件本身 fold 不了（复活 superseded、缺授权字段）也报这个码"
    ),
    # §8.19 设计链（M4.2：arch@3 / plan-milestones@2 / impact@1 / placeholder@1）
    "E_ARCH_TECH_MISSING": Code(
        "按 §2.1 的 11 个 point 补齐 technology：语言运行时/框架与库/开源复用/前后端与 API 边界/"
        "数据存储/部署拓扑/可扩展点/并发模型/安全边界/可观测性/配置方式"
    ),
    "E_ARCH_TECH_SHAPE": Code(
        '每项写 {point,decision,reason} 或 {point,na:true,reason}：point 取自闭集，'
        "reason 非空，na 只能 true 或省略"
    ),
    "E_ARCH_BUILD_BUY_MISSING": Code(
        "build_buy 必须是非空数组：每个自造/复用决策登记一行（能复用的不自行开发）"
    ),
    "E_ARCH_BUILD_BUY_SHAPE": Code(
        "每行恰好七个键 need/options/chosen/license/maintenance/exit_cost/rejected_reason，"
        "options 是非空数组，其余非空字符串"
    ),
    "E_ARCH_CONFIRMATION_MISSING": Code(
        'ARCH 机器块补 confirmation{by,at}：by 取 operator 或 supervisor，at 是带时区的 ISO-8601'
    ),
    "E_ARCH_CONFIRMATION_BY_INVALID": Code(
        'confirmation.by 只能是 "operator" 或 "supervisor"'
    ),
    "E_ARCH_CONFIRMATION_SOURCE": Code(
        "supervisor 代签必须写 capability_ref 与非空 reason：谁、凭什么、什么时候"
    ),
    "E_ARCH_ROLLBACK_SHAPE": Code(
        "rollback_of 写成小于本次 revision 的正整数（指向被回滚的 revision）；回滚是新 revision"
    ),
    "E_ARCH_LAYER_DEFINITION": Code(
        "@3 的每层写 {id,role,definition,depends_on,rejects}：定义非空、depends_on 只引用已声明层、"
        "rejects 至少一条反例"
    ),
    "E_ARCH_LAYER_ROLE": Code(
        "层集合至少要有一个 role=domain 与一个 role=delivery 的层；role 取自闭集"
    ),
    "E_ARCH_SNAPSHOT_MISSING": Code(
        "arch.registered 必须带 snapshot{path,sha256}，且 arch/<id>.rev<n>.md 存在；重新 arch register"
    ),
    "E_ARCH_SNAPSHOT_HASH": Code(
        "快照文件被改过或不是注册内容：恢复原字节，或按当前正文重新 arch register（不猜历史内容）"
    ),
    "E_ARCH_REVISION_REWRITTEN": Code(
        "同一 (arch_id, revision) 已注册且内容 hash 不同：改内容要升 revision，回退要写新 revision + rollback_of"
    ),
    "E_MS_ARCH_MISSING": Code(
        '里程碑草案补 arch{"id","rev","hash"}，指向已注册且已签字的 ARCH'
    ),
    "E_MS_ARCH_UNKNOWN": Code(
        "先 arch register 该 (arch_id, revision)，或把 arch.rev 改成账本里已注册的版本"
    ),
    "E_MS_ARCH_HASH": Code(
        "arch.hash 必须等于该 revision 的 arch_hash：从 arch/REGISTRY.json 复制，不要手写"
    ),
    "E_MS_ARCH_STALE": Code(
        "该 ARCH 已升版：把 arch.rev/hash 重钉到最新已注册 revision 并重新确认里程碑"
    ),
    "E_MS_ARCH_HOLD": Code(
        "当前 (prd,arch) 对有未解除的影响面 hold：走四条通道之一（新对/回滚/再升版/独立任务授权）再确认"
    ),
    "E_MS_SCHEMA_NOT_REGISTERABLE": Code(
        'confirm 只接受 codist/milestones@2：补 arch 与 scale_hint 后再 confirm'
    ),
    "E_MS_SCALE_MISSING": Code(
        "补 scale_hint{mode,derived_count,rationale}：平均进度 X% 或目标个数，写清推导依据"
    ),
    "E_MS_SCALE_SHAPE": Code(
        'percent 模式要 percent(1..100)+base:"req_ac_count"；target_count 模式要 target；'
        "na 模式只写 rationale"
    ),
    "E_MS_SCALE_MISMATCH": Code(
        "derived_count 必须由提示值推导得出，并等于实际里程碑个数"
    ),
    "E_IMPACT_SHAPE": Code(
        "按 impact@1 补字段：schema/pair/level/affected/evidence/rationale/decided_by/at/revision，"
        "supervisor 判定还要 capability_ref"
    ),
    "E_IMPACT_LEVEL": Code(
        'level 只能是 "none" / "minor" / "major"'
    ),
    "E_IMPACT_DUP_REVISION": Code(
        "同一 (prd_rev, arch_rev) 对里 revision 必须唯一：换一个更大的 revision"
    ),
    "E_IMPACT_EVIDENCE": Code(
        "用 codist.impact diff 重算并整条重写记录：diff_sha256 与记录里的 diff 必须由内容派生"
    ),
    "E_IMPACT_AFFECTED_NARROW": Code(
        "加宽 affected（候选集里的组件/模块/图一项都不能少）；段落级变化必须点名受影响里程碑"
    ),
    "E_IMPACT_AFFECTED_UNSORTED": Code(
        "affected.* 排序去重：同一语义只允许一种字节"
    ),
    "E_IMPACT_MISSING": Code(
        "补一条 arch/impacts/<prd>__<arch>.json 影响面记录；缺记录按 major 处理"
    ),
    "E_IMPACT_HOLD": Code(
        "影响面 hold 挡住本阻塞点：走四条通道之一，或等该对判定为非 major"
    ),
    "E_IMPACT_GRANT_SHAPE": Code(
        "独立任务授权补 grant_id/task/scope{drawings,milestones}/owner/capability_ref/at/"
        "expires_at/reason"
    ),
    "E_IMPACT_GRANT_EXPIRED": Code(
        "授权已过期：重新授权（过期授权不算放行）"
    ),
    "E_IMPACT_DEBT_MISSING": Code(
        "在 arch/impacts/REVERIFY-DEBT.json 为受影响且已完工的图纸补一条 owner + 到期的复验债务"
    ),
    "E_PLACEHOLDER_MISSING": Code(
        "写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录"
    ),
    "E_PLACEHOLDER_SHAPE": Code(
        "按 placeholder@1 重写占位：artifact{kind,id,rev,hash}、reason、target_milestone、"
        "固定模板 prompt、created_by、at"
    ),
    "E_PLACEHOLDER_CREATOR": Code(
        'created_by 只能是 "operator" 或 "supervisor"'
    ),
    "E_REVIEW_RECORD_STALE": Code(
        "评审记录的 artifact{kind,id,rev,hash} 与本次注册不一致：补本版本的评审或占位"
    ),
    "E_REVIEW_DEBT_SHAPE": Code(
        "按 codist/review-debt@1 修：items[] 每条带 artifact/status/owner/due/target_milestone/reason"
    ),
    "E_REVIEW_DEBT_UNKNOWN": Code(
        "债务条目指向的制品不存在：改成真实已注册的 (kind,id,rev)"
    ),
    "E_REVIEW_DEBT_COVERAGE": Code(
        "清账前不许删条目：每张已注册图、至少一条 PRD 与 ARCH 都要在债务清单里"
    ),
    # §8.20 运行断言与存量债务（M4.3）
    "E_MACHINE_RUN_NOT_ASSERTING": Code(
        "把该 run 换成能证明断言的命令：{python} -m unittest <测试> 或 "
        "{python} -m codist.<module> <子命令>；不要只跑 --help / -h / --version 或裸模块"
    ),
    "E_RUN_DEBT_EXPIRED": Code(
        "债务已到期：把该 run 改成可断言的检查器命令；确需延期的由 owner 重新评估并更新 "
        "drawings/RUN-DEBT.json 的 due，不许靠改 cmd 漂移继续放行"
    ),
    "E_RUN_DEBT_MALFORMED": Code(
        "按 codist/run-debt@1 修：schema/owner/due/items 齐全，每条带 "
        "drawing/rev/task/run/expected/cmd/reason/target_milestone，且 cmd 与图内实际 run 逐字一致"
    ),
    # §8.21 M5B 静态规则（REQ-117…123，@7 起）
    "E_STEP_INTENT": Code(
        "每一步补 do / intent=red 或 green / expect；red 的 run.expect_exit 必须非 0，"
        "expect 必须点名一条真实调用边（入口或 wiring 节点）；green 的 expect_exit 必须是 0，"
        "expect 必须落到可观察 token（路径/退出码/断言），反引号里不能只写 ok/maybe 这类词"
    ),
    "E_DELIVERABLE_INDEX": Code(
        "给交付物补 produces（kind+ref 指向本图 modules / authority_of / 入口）"
        "或 infrastructure{owner,reason}；kind=test 的 ref 只认 tests/ 归宿"
        "（存在的测试文件、本图 created 覆盖的 tests/ 路径或 dotted 目标），src/ 不算；"
        "空名、无名、指向不存在符号都拒"
    ),
    "E_CREATED_COVERAGE": Code(
        "给被引用的 src/、tests/ 路径补不晚于该任务的 declarations.created 覆盖，"
        "或在本图声明复用的既有文件/目录（仅在工作树中存在不算覆盖）；"
        "测试方法必须在文件里按 AST 真实存在"
        "（已 created 声明但尚未创建的文件留到实现阶段再验方法）"
    ),
    "E_TECH_SUBSET": Code(
        "图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 "
        "build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录"
    ),
    "E_WIRING_UNREACHABLE": Code(
        "每个声明节点都要能从某个入口经至少一条真实边到达，且每个入口至少一条出边；"
        "补上缺的 wiring 边或删掉没有入口的节点"
    ),
    "E_TRIGGER_UNKNOWN": Code(
        "touches 只写闭集词：errors/persistence/time/config/state/output/typing/"
        "contract/retire/concurrency；模块名不是触发器"
    ),
    "E_ARCH_REQ_UNREADABLE": Code(
        "未注册 ARCH 必须能读到钉住版本的 PRD 正文、且账本可验证：补 prd/<id>.md 或 "
        "prd/<id>.rev<rev>.json 并让 prd_hash 与 ARCH.prd.hash 一致，或先修好 ledger"
    ),
    "E_ARCH_PRD_MISMATCH": Code(
        "PRD 正文/快照的 prd_hash 必须等于 ARCH.prd.hash 与 prd/REGISTRY.json 的登记；"
        "先 prd register 钉住版本再 arch register/check"
    ),
    "W_ARCH_REQ_UNCOVERED": Code(
        "钉住的 PRD 里有 REQ 没有被任何组件的 req_refs 认领：在承载它的组件 req_refs "
        "里补上该 REQ，或在评审里说明为何无组件承载",
        severity="warn",
    ),
    # §8.22 M6 判据增量（@7 起）
    "E_STEP_RED_NOT_TEST": Code(
        "把 red 步改成真测试：run.cmd 用 {python} -m unittest <测试> 或 tests/ 探针，"
        "expect_exit 非 0，expect 点名 AssertionError / assert / self.assert / "
        "test_* 方法名之一；跑一次 CLI 看退出码不算红。"
        "本条只约束形式：命令里的目标是否存在由 E_CREATED_COVERAGE 与收口执行判"
    ),
    "E_WIRING_NO_NEGATIVE_CODE": Code(
        "给每条 wiring 的 negative 补 error_code：写这条负例真实返回、"
        "且在全仓错误码闭集（drawing / prd / ledger / closure）里的拒绝码；只判码在闭集里，"
        "不执行命令证明它真返回这个码"
    ),
    "E_WIRING_NEGATIVE_CODE_UNKNOWN": Code(
        "把 negative.error_code 改成全仓错误码闭集（drawing / prd / ledger / closure）里的码；"
        "闭集外的码不算绑定，先登记码或改回真实返回的码"
        "（只判码在闭集里，不执行命令证明它真返回这个码）"
    ),
    "W_WIRING_NEGATIVE_REUSED": Code(
        "两条 to 不同的 wiring 不要复用同一条 negative.cmd：换一条能区分这两条边的输入；"
        "确实只能共用时在 negative_case 里写「同一条命令」或 shared-by-design 说明理由",
        severity="warn",
    ),
    "E_AC_CASE_UNPROVEN": Code(
        "在证明该 case 的步骤 expect 里点名 `AC-xx/cN`（/ 或空格分隔，大小写不敏感）；"
        "每个 cases 型 AC 的每个 case 都要有本任务某一步点名。"
        "本条只判 expect 是否点名，该步是否真的执行这条 case 由收口执行与 E_AC_NOT_EXECUTED 判"
    ),
    "E_STEP_CASE_UNKNOWN": Code(
        "expect 里点名的 case 必须属于本任务 traces.ac_refs 认领的 AC 且真实存在；"
        "改成本任务认领的 case，或把该 AC 加进本任务 traces"
    ),
}

# 码表九组（存量 8.1–8.9 与 DRW-0002 的 8.10–8.15）；顺序即文档顺序。
_GROUPED_CODES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("8.1 结构", ("E_BLOCK_MISSING", "E_BLOCK_DUPLICATE", "E_BLOCK_NOT_JSON", "E_DOC_BOM",
                 "E_SCHEMA_UNKNOWN", "E_FIELD_MISSING", "E_FIELD_UNKNOWN", "E_TYPE_MISMATCH",
                 "E_FIELD_OUT_OF_RANGE", "E_SCOPE_EMPTY")),
    ("8.2 标识", ("E_ID_FORMAT", "E_ID_DUPLICATE", "E_REVISION_NOT_MONOTONIC",
                 "E_REVISION_REWRITTEN")),
    ("8.3 图", ("E_DEPENDS_UNKNOWN", "E_DEPENDS_CYCLE", "E_ENTRY_UNREACHABLE",
                "E_INTEGRATION_MULTIPLE", "E_INTEGRATION_NOT_LAST", "E_PRD_HASH_MISMATCH")),
    ("8.4 追溯", ("E_TRACE_EMPTY", "E_TRACE_UNKNOWN", "E_TRACE_OUT_OF_SCOPE",
                 "E_TRACE_REQ_UNCOVERED", "E_TRACE_AC_UNCOVERED")),
    ("8.5 架构", ("E_ARCH_DECL_MISSING", "E_ARCH_DECL_NA_NO_REASON", "E_ARCH_REF_UNKNOWN",
                 "E_LAYER_VIOLATION", "E_CEILING_INVALID", "E_ORPHAN_AUTHORITY",
                 "E_AUTHORITY_DUPLICATE", "E_AUTHORITY_EMPTY",
                 "E_ARCH_PIN_UNKNOWN", "E_ARCH_PIN_HASH", "E_ARCH_STALE",
                 "E_ARCH_MODULE_UNKNOWN", "E_ARCH_LAYER_UNKNOWN")),
    ("8.6 接线", ("E_WIRING_DANGLING", "E_WIRING_NO_E2E", "E_WIRING_NO_NEGATIVE",
                 "E_ENTRYPOINT_NO_E2E")),
    ("8.7 步骤", ("E_STEP_NON_CONTIGUOUS", "E_STEP_NO_RUN", "E_DONE_WHEN_NO_FAIL",
                 "E_CMD_NOT_PORTABLE", "E_RED_EXPECT_ZERO", "E_RED_NO_EXPECT")),
    ("8.8 其他", ("E_EVIDENCE_UNKNOWN", "E_FORBIDDEN_INVALID")),
    ("8.9 确认", ("E_CONFIRMATION_MISSING", "E_CONFIRMATION_STALE", "E_CONFIRMATION_BY_INVALID")),
    ("8.10 声明与版本", ("E_SCHEMA_UNSUPPORTED", "E_DECL_UNKNOWN", "E_DECL_NOT_REGISTERED",
                       "E_REGISTRY_MISMATCH", "E_CHECK_MISSING")),
    ("8.11 属主", ("E_OWNER_UNKNOWN", "E_OWNER_DUPLICATE")),
    ("8.12 裁决", ("E_DECISION_INCOMPLETE", "E_DECISION_MISSING", "E_DECISION_REOPENED")),
    ("8.13 八问", ("E_CHECKLIST_MISSING", "E_CHECKLIST_DANGLING", "E_FIELD_NO_REQUIREMENT",
                  "E_PREREQUISITE_UNKNOWN")),
    ("8.14 里程碑", ("E_MILESTONE_UNKNOWN", "E_MILESTONE_NOT_READY")),
    ("8.15 关系与干跑", ("E_STEP_USES_LATER_ENTRYPOINT", "E_ENTRY_CREATED_TWICE",
                       "E_MODULE_UNREACHABLE", "E_DRY_RUN_MISSING", "E_DRY_RUN_OPEN",
                       "E_BASELINE_MUST_NOT")),
    ("8.16 严判与自证", ("E_DELIVERABLE_NO_REQ", "E_AC_NOT_EXECUTED",
                       "E_ENTRY_CREATOR_UNKNOWN", "E_ENTRY_CREATOR_NOT_AUTHORITY",
                       "E_ENTRY_CROSS_AUTHORITY", "E_RESOLUTION_ORDER",
                       "E_RESOLUTION_CHAIN", "E_STEP_CMD_UNRESOLVED", "E_WIRING_UNWALKED",
                       "E_E2E_MISMATCH", "W_E2E_COVERS_DECLARED",
                       "E_ENTRY_REF_SELF", "E_ENTRY_REF_UNKNOWN_DRAWING",
                       "E_ENTRY_REF_UNKNOWN_REVISION", "E_ENTRY_REF_UNKNOWN_ENTRY",
                       "E_ENTRY_REF_CREATOR_UNKNOWN", "E_ENTRY_REF_NO_DEPENDENCY",
                       "E_ENTRY_REF_CYCLE", "E_ENTRY_REF_CONFLICT",
                       "E_ENTRY_REF_RESOLUTION", "E_ENTRY_RELABELED",
                       "E_ARTIFACT_UNPRODUCED",
                       "E_CONSUME_OUTSIDE_DEPENDENCY", "E_STEP_CONSUMES_BEFORE_PRODUCE",
                       "E_ARTIFACT_UNUSED", "W_ARTIFACT_UNUSED_EXEMPT",
                       "E_TRACE_WITHOUT_ARTIFACT", "W_ORDER_DECLARED_ONLY")),
    ("8.16.1 重开（REQ-74）", ("E_REOPEN_TASK_KIND", "E_REOPEN_ACCEPTED_CHANGED",
                              "E_REOPEN_OWNER_RECLAIM")),
    ("8.18 变更与依赖（REQ-34/35/36/38/40）",
     ("E_REVISION_DROPS_ACCEPTED", "E_SCOPE_FROZEN", "E_AMEND_OUT_OF_SCOPE",
      "E_DEPEND_UNKNOWN_DRAWING", "E_DEPEND_SKIPPED")),
    ("8.19 设计链（M4.2）",
     ("E_ARCH_TECH_MISSING", "E_ARCH_TECH_SHAPE",
      "E_ARCH_BUILD_BUY_MISSING", "E_ARCH_BUILD_BUY_SHAPE",
      "E_ARCH_CONFIRMATION_MISSING", "E_ARCH_CONFIRMATION_BY_INVALID",
      "E_ARCH_CONFIRMATION_SOURCE", "E_ARCH_ROLLBACK_SHAPE",
      "E_ARCH_LAYER_DEFINITION", "E_ARCH_LAYER_ROLE",
      "E_ARCH_SNAPSHOT_MISSING", "E_ARCH_SNAPSHOT_HASH", "E_ARCH_REVISION_REWRITTEN",
      "E_MS_ARCH_MISSING", "E_MS_ARCH_UNKNOWN", "E_MS_ARCH_HASH",
      "E_MS_ARCH_STALE", "E_MS_ARCH_HOLD", "E_MS_SCHEMA_NOT_REGISTERABLE",
      "E_MS_SCALE_MISSING", "E_MS_SCALE_SHAPE", "E_MS_SCALE_MISMATCH",
      "E_IMPACT_SHAPE", "E_IMPACT_LEVEL", "E_IMPACT_DUP_REVISION",
      "E_IMPACT_EVIDENCE", "E_IMPACT_AFFECTED_NARROW", "E_IMPACT_AFFECTED_UNSORTED",
      "E_IMPACT_MISSING", "E_IMPACT_HOLD", "E_IMPACT_GRANT_SHAPE",
      "E_IMPACT_GRANT_EXPIRED", "E_IMPACT_DEBT_MISSING",
      "E_PLACEHOLDER_MISSING", "E_PLACEHOLDER_SHAPE", "E_PLACEHOLDER_CREATOR",
      "E_REVIEW_RECORD_STALE",
      "E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_UNKNOWN", "E_REVIEW_DEBT_COVERAGE")),
    ("8.20 运行断言与存量债务（M4.3）",
     ("E_MACHINE_RUN_NOT_ASSERTING", "E_RUN_DEBT_EXPIRED", "E_RUN_DEBT_MALFORMED")),
    ("8.21 M5B 静态规则（REQ-117…123，@7 起）",
     ("E_STEP_INTENT", "E_DELIVERABLE_INDEX", "E_CREATED_COVERAGE",
      "E_TECH_SUBSET", "E_WIRING_UNREACHABLE", "E_TRIGGER_UNKNOWN",
      "E_ARCH_REQ_UNREADABLE", "E_ARCH_PRD_MISMATCH", "W_ARCH_REQ_UNCOVERED")),
    ("8.22 M6 判据增量（@7 起）",
     ("E_STEP_RED_NOT_TEST", "E_WIRING_NO_NEGATIVE_CODE",
      "E_WIRING_NEGATIVE_CODE_UNKNOWN", "W_WIRING_NEGATIVE_REUSED",
      "E_AC_CASE_UNPROVEN", "E_STEP_CASE_UNKNOWN")),
)
CODE_GROUPS: dict[str, str] = {
    code: group for group, codes in _GROUPED_CODES for code in codes
}
_OWNER_BY_GROUP = {
    "8.10 声明与版本": "T01",
    "8.11 属主": "T02",
    "8.12 裁决": "T03",
    "8.13 八问": "T04",
    "8.14 里程碑": "T05",
    "8.15 关系与干跑": "T07",
    "8.16 严判与自证": "DRW-0005",
    "8.16.1 重开（REQ-74）": "DRW-0004",
    "8.18 变更与依赖（REQ-34/35/36/38/40）": "DRW-0012",
    "8.19 设计链（M4.2）": "M4.2（A2）",
    "8.20 运行断言与存量债务（M4.3）": "M4.3（A3）",
    "8.21 M5B 静态规则（REQ-117…123，@7 起）": "DRW-0017/T01",
    "8.22 M6 判据增量（@7 起）": "M6（A+B）",
}
# 归属任务：存量码记交付它的那张图，本图新码记具体任务。
CODE_OWNERS: dict[str, str] = {
    code: _OWNER_BY_GROUP.get(group, "DRW-0001（存量）")
    for code, group in CODE_GROUPS.items()
}
# DRW-0012 的五个新码按交付它们的任务归属（DRW-0012 机器块 D-05）。
for _code, _task in (
    ("E_REVISION_DROPS_ACCEPTED", "T01"),
    ("E_SCOPE_FROZEN", "T04"),
    ("E_AMEND_OUT_OF_SCOPE", "T04"),
    ("E_DEPEND_UNKNOWN_DRAWING", "T03"),
    ("E_DEPEND_SKIPPED", "T05"),
):
    CODE_OWNERS[_code] = _task
# A5 新增的 @6 门（REQ-82 / AC-101）；它们服务 B1 的 M3 图纸，不属于某张存量图。
for _code in (
    "E_ARCH_PIN_UNKNOWN",
    "E_ARCH_PIN_HASH",
    "E_ARCH_STALE",
    "E_ARCH_MODULE_UNKNOWN",
    "E_ARCH_LAYER_UNKNOWN",
):
    CODE_OWNERS[_code] = "A5"

# 其他入口的终态码：不进 drawing_finding 的闭集，但本图一并登记进码表文档。
OTHER_CODES: dict[str, dict[str, str]] = {
    **{code: {"group": "8.5 架构", "owner": "C4", "fix": fix}
        for code, fix in {
            "E_ARCH_MODE": "声明 standard 或 minimal",
            "E_ARCH_MINIMAL_LIMIT": "minimal 最多三个组件、单部署、无并发；否则选 standard",
            "E_ARCH_MINIMAL_WAIVER": "填写 minimal 豁免与非空理由",
            "E_ARCH_BOUNDARY_MISSING": "为组件补一条边界反例",
            "E_ARCH_CLOCK_READ": "修复缺失源码；改用注入时钟或登记有效的限期例外",
            "E_ARCH_COMPONENT_UNKNOWN": "引用已声明的组件 ID",
            "E_ARCH_DRIVER": "声明至少一条驱动，按契约填写场景、优先级和预算",
            "E_ARCH_EVIDENCE_KIND": "为真实证据声明合法类型",
            "E_ARCH_EVIDENCE_MISSING": "声明至少一条带证据的现状断言",
            "E_ARCH_EVIDENCE_UNKNOWN": "引用仓库内实际存在的证据",
            "E_ARCH_GAP_INCOMPLETE": "写全差距的现状、目标、owner 与期限",
            "E_ARCH_GAP_MISSING": "声明现状与目标之间的差距",
            "E_ARCH_LAYER_IMPORT": "移除未获基线豁免的越层导入，改用已允许的依赖方向",
            "E_ARCH_LAYER_IMPORT_INPUT": "修复不可扫描的 Python 源码或越层允许清单格式",
            "E_ARCH_LAYER_IMPORT_OVERDUE": "移除到期例外对应的越层导入",
            "E_ARCH_MIGRATION_ORDER": "按原切片顺序和期限排列迁移步骤",
            "E_ARCH_MIGRATION_STEP": "写全迁移切片及连续步骤",
            "E_ARCH_MODULE": "补齐模块声明",
            "E_ARCH_MODULE_DUPLICATE": "每个源码模块只映射一次",
            "E_ARCH_MODULE_GHOST": "将 planned 模块列入目标态",
            "E_ARCH_MODULE_MISSING_FILE": "提供源码或将模块声明为 planned 并列入目标态",
            "E_ARCH_MODULE_STATUS": "声明 existing 或 planned",
            "E_ARCH_MODULE_UNMAPPED": "为漏项补 existing 映射",
            "E_ARCH_MODULE_UNREADABLE": "指向包含可读 src/codist Python 模块的工作区；不能用空目录核验模块映射",
            "E_ARCH_PLAN_ONLY_CLAIM": "以实现或物化产物证明现状，不引用计划代替",
            "E_ARCH_PRD_HASH": "钉到账本登记的 PRD 内容 hash",
            "E_ARCH_PRIORITY": "为架构驱动填写正整数优先级",
            "E_ARCH_RATCHET": "修复规模基线、源码或不完整的审批",
            "E_ARCH_RATCHET_GROWTH": "退回基线或提供足额授权",
            "E_ARCH_RATCHET_NEW": "移除新增违规或将新文件降到行数上限以内",
            "E_ARCH_TARGET_MISSING": "声明目标态及有效的模块和需求引用",
            "E_ARCH_TYPE": "按 ARCH 契约修正字段类型",
            "W_ARCH_BUDGET_UNCALIBRATED": "实测预算后记录校准结果",
            "W_ARCH_LAYER_IMPORT_STALE": "从越层允许清单删除源码中已不存在的导入边",
            "W_ARCH_RATCHET_APPROVED": "复核审批依据与行数上限",
            "W_ARCH_SCOPE_UNRESOLVED": "在钉住的 PRD 中确认层与模块契约对应的需求",
        }.items()
    },
    "E_ARCH_CLOCK_STRUCTURE": {"group": "8.5 架构", "owner": "C8-A",
        "fix": "恢复 clock.py 的核准字节和精确文件名，移除同名遮蔽条目。有意改动须同步更新 CLOCK_SEAL 并走评审",
    },
    "E_LEDGER_SCHEMA": {
        "group": "9.1 账本", "owner": "T09",
        "fix": "按 11 字段封套与 type 闭集修正事件；坏段先归档再修",
    },
    "E_PAYLOAD_TOO_LARGE": {
        "group": "9.1 账本", "owner": "T09",
        "fix": "把 payload 压到 4 KiB 以内，或拆成多条事件",
    },
    "E_PORT_PATH": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "改成仓库相对 POSIX 路径",
    },
    "E_PORT_HOSTNAME": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "主机名只放运行时配置，不进仓库",
    },
    "E_PORT_SECRET": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "删掉明文凭据，改用 DSH_HOME 下的凭据文件",
    },
    "E_PORT_EXEMPTION_EXPIRED": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "续期或删除该豁免；过期的条目不生效，被豁免的路径重新参与扫描",
    },
    "E_DOCTOR_MISSING": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "按 doctor 摘要补缺失项（解释器/包/布局/凭据）",
    },
    "E_ANCHOR_MISSING": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "恢复基线里的锚点，或按单调规则先改基线再重建",
    },
    "E_TERM_UNDEFINED": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "在 PRD 术语表定义该术语，或改掉这个词",
    },
    "E_TERM_NO_SOURCE": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "给术语定义补 source_refs 回指 reqdiscuss 锚点",
    },
    "E_AC_UNREACHABLE": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "把验收命令指向已存在的模块或测试文件；测试还没交付就先交付它",
    },
    "E_REQ_REF_UNKNOWN": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "把名字改成闭集里已有的，或先在闭集常量里登记",
    },
    "E_SCOPE_DRIFT": {
        "group": "9.4 越界", "owner": "T02",
        "fix": "把改动限制在声明覆盖的路径与行区间；越界改动要先改声明",
    },
    "E_SCOPE_DECL_INVALID": {
        "group": "9.4 越界", "owner": "T02",
        "fix": "按声明的形状修正：路径用仓库相对 POSIX、目录条目以 / 结尾、目标不得在禁区",
    },
}


def terminal_rows() -> dict[str, dict[str, str]]:
    """码表文档的全部行：drawing 闭集、其他入口终态码及历史收据码。"""
    rows = {
        code: {"group": CODE_GROUPS[code], "fix": code_spec.fix, "owner": CODE_OWNERS[code]}
        for code, code_spec in DRAWING_CODES.items()
    } | OTHER_CODES
    rows["E_ARCH_RATCHET_OVERDUE"] = {"group": "9.6 历史收据", "owner": "C4", "fix": "旧收据记录规模例外到期。复核当前规模时以审批行数上限为准"}
    return rows


def spec(code: str) -> Code:
    """取图纸码定义；闭集之外直接报错，不允许静默放过。"""
    try:
        return DRAWING_CODES[code]
    except KeyError as exc:  # pragma: no cover - 只在写错码名时触发
        raise KeyError(f"未登记的图纸校验码：{code}") from exc


def drawing_finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条图纸校验结果；字段顺序与 ``codes.finding`` 一致。"""
    code_spec = spec(code)
    return {
        "code": code,
        "severity": code_spec.severity,
        "path": path,
        "message": message,
    }


def is_blocking(findings: list[dict[str, str]]) -> bool:
    """这组 findings 里是否有 block 项；只有 warning 时不算拒绝。

    拒绝/放行只看 ``severity``，不看 code 前缀；``W_*`` 只是把“已豁免但必须
    让人看见”的事实留在输出里，不能把整张图拒掉。
    """
    return any(item.get("severity") == "block" for item in findings)
