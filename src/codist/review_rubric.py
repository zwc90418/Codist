"""四类**制品**评审的固定题面与固定码（REQ-132…REQ-136 / DRW-0016 T10+T11）。

``code`` 是第五个评审 type（AC-152/c2），但它复用同一份 ``codist/review@2`` 契约、
没有新的题面段：代码评审的逐题判定归 M9，本模块不替它编造题面。

**唯一码表**是 :data:`RULES`：评审域码只在本文档定义一次，``review_checks`` 与任何
消费方都从这里取（不另写一份）。每个码都带**可执行的** ``fix``：补什么、跑哪条命令。

四份题面各自固定问法、固定 id、固定码与证据要求：

- PRD baseline **六问**（:data:`PRD_BASELINE_QUESTIONS`）：锚点误读 / 未澄清写入 /
  隐含遗漏 / 该合该拆或重复 / 前后矛盾 / 不可验证。六问缺一问即拒；每条 finding 的
  ``evidence`` 必须解析到**锚点**（``<project>/<doc>#NN``）或 **REQ**；声称遗漏但不在
  机器候选集里 → 降级 P2（记债，不判红）。
- PRD **delta**（:data:`PRD_DELTA_LEVELS` / :data:`PRD_DELTA_EXITS`）：机器先算五档，
  再按档位校验合法出口；缺 ``diff`` 段、档位与机器值不符、出口与档位不匹配、删除
  REQ 缺 ``drawing``/``code``/``arch`` 三处下游处置，任一即拒。
- ARCH **双线**（:data:`ARCH_LINES`）：macro / micro 独立判；``coverage.lines`` 两条都
  必须逐条判；机器先给遗漏候选，评审逐条判级；``fundamental`` 必须 ``fail`` + P0 +
  ``fundamental: true`` + operator 决策，**禁止降成 P2 债**。
- 里程碑 **四反模式**（:data:`MILESTONE_PATTERNS`）：不该一起实现 / 顺序反了 / 无递进 /
  导致返工；``to_state`` 必须能被收口证明（只读评估，不跑收口命令）；delta 必须给结构化
  ``drawing_advice[]``；插入/重排要给理由、重写 ``after``、下游重确认。
- 图纸 **四问**（:data:`DRAWING_QUESTIONS`）：遵循 milestone/ARCH、需求真解决且接线可验证、
  逐 AC 可验证性（weak/unverifiable 必须给替代验证）、任务划分合理；``ac_verdicts`` 覆盖
  全部 AC；无实现沙箱（N4）只判声明完整性与可解析性，**不得要求 AST/运行证据**；
  存量 ``@6`` 图记债不回溯判红。

本模块是 domain 层纯判定：不读盘、不写盘、不取墙钟。档位/候选集/可证性这些**机器事实**
由 ``review_checks`` 收集后作为参数传入（或由调用方直接传夹具），判定本身只在这里做一次。

判定返回固定结构::

    {"ok": bool, "code": str, "findings": [...], "payload": {...}}

``ok`` 只在「没有 ``severity == "block"`` 的 finding」时为真；``P2`` 是被降级的债，
不参与 ``ok``。findings 的每条都带 ``code``/``severity``/``path``/``message``/``fix``。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from . import review_schema

#: 题面版本与报告契约里的 ``input.rubric`` 同一个常量（不另写一份）。
RUBRIC = review_schema.RUBRIC

#: findings 的分级闭集（与 ``codist/review@2`` 一致）；``block`` 是题面拒绝级。
SEVERITIES = ("P0", "P1", "P2", "P3", "block")
#: 被判为“降级债”的码：不参与 ``ok``，但必须带 owner/到期（由债模块消费）。
DOWNGRADED_CODES = frozenset({
    "E_RUBRIC_OMISSION_UNGROUNDED",
    "E_RUBRIC_DRAWING_LEGACY",
})
#: ARCH 的根本性结论码：必须 ``fail``，禁止降成 P2。
FUNDAMENTAL_CODE = "E_RUBRIC_ARCH_FUNDAMENTAL"


@dataclass(frozen=True, slots=True)
class Rule:
    """一个评审域码：固定标题 + 可执行 fix。"""

    code: str
    title: str
    fix: str


# --------------------------------------------------------------------------- #
# 码表：评审域码只在这里定义一次
# --------------------------------------------------------------------------- #

_RULES: tuple[Rule, ...] = (
    # PRD baseline 六问
    Rule(
        "E_RUBRIC_PRD_ANCHOR",
        "锚点被误读",
        "回到该锚点原文重读：在 reqdiscuss 里改判定（或改 REQ statement）后重注册 "
        "`py -m codist.prd check prd/PRD-0001.md`；finding 必须点名锚点或 REQ",
    ),
    Rule(
        "E_RUBRIC_PRD_UNCLARIFIED",
        "讨论里没澄清就写进需求",
        "把该 REQ 退回未决：在锚点下补讨论记录与判定后重注册；未澄清的取舍不得进 PRD",
    ),
    Rule(
        "E_RUBRIC_PRD_OMITTED",
        "锚点之间理所应当却被遗漏的需求",
        "在该锚点下新增 REQ（或改 coverage 判定为 no_prd 并写理由）后重注册 "
        "`py -m codist.prd check prd/PRD-0001.md`；候选集是机器下限",
    ),
    Rule(
        "E_RUBRIC_PRD_MERGE",
        "该合并/拆分/去重的需求",
        "在 PRD 里合并/拆分/去重对应 REQ（一条需求一个 req_id）后重注册 "
        "`py -m codist.prd check prd/PRD-0001.md`",
    ),
    Rule(
        "E_RUBRIC_PRD_CONTRADICTION",
        "前后矛盾",
        "指定哪条为准，改另一条 REQ 的 statement（或删掉）后重注册；两处说法只能留一处",
    ),
    Rule(
        "E_RUBRIC_PRD_UNVERIFIABLE",
        "空泛到不可工程化/不可验证",
        "给该 REQ 补可机器判的 AC（cases 形态，c1…cN 各一条只读命令）或删掉该 REQ；"
        "「显著降低」这类措辞不得注册",
    ),
    # 题面结构
    Rule(
        "E_RUBRIC_QUESTION_MISSING",
        "固定题面缺一问",
        "在报告 rubric.questions 里按题面 id 逐条补 verdict 与证据；缺一题不得放行",
    ),
    Rule(
        "E_RUBRIC_ANSWER_SHAPE",
        "题面答案形状不合法",
        "verdict 只能是 clear|finding；finding 必须对应报告里同码的 finding",
    ),
    Rule(
        "E_RUBRIC_ANSWER_UNBOUND",
        "题面判为 finding 但报告里没有同码 finding",
        "补一条同码 finding（带 evidence）或把 verdict 改成 clear；判级与 finding 只能有一处",
    ),
    Rule(
        "E_RUBRIC_EVIDENCE_MISSING",
        "finding/答案没有可解析证据",
        "给每条 finding 与每问补 evidence：锚点 `<project>/<doc>#NN` 或 `REQ-<n>`"
        "（图纸题面可另用 `AC-<n>` / `<DRW>-<n>/T<nn>`）；只写结论不算证据",
    ),
    Rule(
        "E_RUBRIC_OMISSION_UNGROUNDED",
        "声称遗漏但机器候选集里没有",
        "候选集是机器算出的下限：集外缺口只能记 P2 债（owner + 到期）并补锚点证据；"
        "不得凭模型编造遗漏判红",
    ),
    Rule(
        "E_RUBRIC_SCOPE",
        "题面与评审类型/模式不匹配",
        "PRD 首版走 baseline（mode=baseline），有已注册上一版走 delta（mode=delta）；"
        "用对题面再判，档位/模式由机器算",
    ),
    Rule(
        "E_RUBRIC_FACTS_UNREADABLE",
        "机器事实读不了（档位/候选集算不出）",
        "先修注册表/账本/计划文件（`py -m codist.plan --check`、`py -m codist.drawing "
        "registry rebuild --check`）：读不到事实就判不了档位与候选集，不得放行",
    ),
    # PRD delta
    Rule(
        "E_RUBRIC_DELTA_DIFF_MISSING",
        "delta 报告缺 diff 段",
        "在 rubric.delta.diff 写 §diff：requirements/acceptance 的 added/removed/changed；"
        "delta 只审 diff，不重审全文",
    ),
    Rule(
        "E_RUBRIC_DELTA_DIFF_SHAPE",
        "diff 段形状不合法",
        "diff 只能是 {anchors,requirements,acceptance} 对象，每段只允许 added/removed/"
        "changed；added/removed 是 REQ id 字符串数组，changed 每条是 {id,...} 对象。"
        "形状坏了按输入错误拒，不得过滤后继续",
    ),
    Rule(
        "E_RUBRIC_DELTA_LEVEL",
        "档位声明与机器值不符",
        "用机器算出的档位重写 rubric.delta.level（五档：仅架构完成/里程碑已确认/"
        "已出图未开工/已开工/已完工），档位只从账本与注册事实算",
    ),
    Rule(
        "E_RUBRIC_DELTA_EXIT",
        "出口与档位/影响面不匹配",
        "按 receipt §3 的档位-出口对照表补合法出口：架构改→arch_amend、里程碑→"
        "milestone_adjust、图纸→drawing_revise、已完工代码→conflict_first（最高优先级）",
    ),
    Rule(
        "E_RUBRIC_DELTA_DISPOSITION",
        "删除/废除 REQ 缺三处下游处置",
        "对每个删除/废除的 REQ 写 rubric.delta.dispositions[REQ]={drawing,code,arch} 三条"
        "非空处置，缺一条即拒",
    ),
    # ARCH
    Rule(
        "E_RUBRIC_ARCH_LINE_MISSING",
        "ARCH 双线缺一条或该线没逐条判",
        "coverage.lines 必须同时有 macro 与 micro：各写 conclusion、固定关注点与可解析"
        "evidence；双线独立判，缺一不得出结论",
    ),
    Rule(
        "E_RUBRIC_ARCH_SINGLE_CONCLUSION",
        "双线结论不一致却给单一结论",
        "双线不一致时写 rubric.lines_disagreement（macro/micro 两条结论 + operator 裁决），"
        "不得只给一个结论；两线一致时报告 conclusion 必须与之一致",
    ),
    Rule(
        "E_RUBRIC_ARCH_CANDIDATE_UNJUDGED",
        "机器候选集里的缺口未逐条判级",
        "对 rubric 候选集（REQ 无组件/组件无层/技术项缺决定/入口无生产者）每条给 "
        "rubric.omissions[] 一条判级（P0–P3 + 可解析 evidence）；未判级即拒",
    ),
    Rule(
        "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED",
        "架构根本性不成立被降级",
        "fundamental 必须 conclusion=fail + finding severity P0 + fundamental:true + "
        "rubric.operator_decision；只能 operator 决策，禁止降成 P2 债",
    ),
    Rule(
        "E_RUBRIC_ARCH_FUNDAMENTAL",
        "架构根本性不成立（fundamental）",
        "这是「架构根本性不成立」的固定码：必须 conclusion=fail、severity=P0、"
        "finding 带 fundamental:true，并写 rubric.operator_decision；只能 operator "
        "决策，任何 P2/P3 债或 pass-with-notes 都不成立",
    ),
    # 里程碑
    Rule(
        "E_RUBRIC_MILESTONE_BUNDLED",
        "不该一起实现的里程碑被放在一起",
        "拆成两个里程碑（各自可独立收口）后重跑 `py -m codist.plan --check`；"
        "hit 时必须在 findings 里带本码",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_ORDER",
        "明确的先后顺序反了",
        "按依赖重排里程碑/任务并重写 after 边，重跑 `py -m codist.plan --check`；"
        "hit 时必须在 findings 里带本码",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_NO_PROGRESS",
        "没有递进逻辑导致架构散",
        "给每个里程碑写清“收口后多出什么可验证能力”，无递进的合并或删除；"
        "hit 时必须在 findings 里带本码",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_REWORK",
        "会导致返工或大量无效工作",
        "先补清前置里程碑/依赖再排后一个，避免同批文件被反复改；hit 时必须在 "
        "findings 里带本码",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_PATTERN_CODE",
        "反模式判级与 findings 码不一致",
        "hit=true 必须在 findings 里出现该反模式的固定码；hit=false 不得出现该码；"
        "判级与 finding 只留一处",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_TO_STATE",
        "to_state 不能被收口证明",
        "用只读覆盖评估（closure_model.l0_closure，不跑 `codist.closure check`）补图纸 "
        "scope.req_refs 与任务 traces.ac_refs，或把 to_state 改成可证状态",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_ADVICE",
        "delta 缺结构化 drawing_advice",
        "补 rubric.drawing_advice[]：每条 {drawing,task,action,reason}，reason 写"
        "“图纸被动升版的最小改动”",
    ),
    Rule(
        "E_RUBRIC_MILESTONE_INSERT",
        "插入/重排缺理由、after 重写或下游重确认",
        "每个插入/重排写 reason、重写 after 边、列 downstream_reconfirmed；下游有图时"
        "落 impact 记录（arch/impacts/）",
    ),
    # 图纸
    Rule(
        "E_RUBRIC_DRAWING_ARCH",
        "图纸违背当前 milestone 或 ARCH",
        "改图纸 architecture.modules/layers 对齐当前 ARCH（或先改 ARCH 再升版图纸），"
        "重跑 `py -m codist.drawing check drawings/<id>.md --stage list`",
    ),
    Rule(
        "E_RUBRIC_DRAWING_SOLVES",
        "任务需求能否真正解决/接线层未验证",
        "给题目 2 的答案写 wiring：用真实入口（entrypoint invoke/e2e 或测试目标）说明"
        "接线层怎么验证",
    ),
    Rule(
        "E_RUBRIC_DRAWING_AC",
        "逐 AC 可验证性有缺口",
        "rubric.ac_verdicts 覆盖 scope 里每条 AC；weak/unverifiable 必须给 alternative"
        "（替代验证：命令/文件/人工 why+judge+due）",
    ),
    Rule(
        "E_RUBRIC_DRAWING_AC_UNCOVERED",
        "AC 未被 ac_verdicts 覆盖",
        "为每条缺失的 AC 补一条 verdict（strong|weak|unverifiable）与证据",
    ),
    Rule(
        "E_RUBRIC_DRAWING_AC_ALTERNATIVE",
        "weak/unverifiable 没有替代验证",
        "补 alternative：可执行命令、可复核文件、或 manual 三件套（why/judge/due）；"
        "不得为过门删掉替代验证",
    ),
    Rule(
        "E_RUBRIC_DRAWING_AC_VERDICT",
        "ac_verdicts 的 verdict 不在闭集",
        "verdict 只能是 strong|weak|unverifiable；判不了就写 unverifiable 并给替代验证",
    ),
    Rule(
        "E_RUBRIC_DRAWING_N4_EVIDENCE",
        "无实现沙箱却要求 AST/运行证据",
        "N4 下只判声明完整性与可解析性：删掉 findings 里的 requires=ast|runtime 与"
        "「AST 解析/运行证据」要求，改成声明/契约可核的判据",
    ),
    Rule(
        "E_RUBRIC_DRAWING_TASKS",
        "任务划分（顺序/预算）未判",
        "给题目 4 的答案写 tasks（任务 id 顺序）与预算判据；顺序与单任务预算不合理即判红",
    ),
    Rule(
        "E_RUBRIC_DRAWING_LEGACY",
        "存量 @6 图纸记债",
        "存量 @6 图只记债（owner + 到期），不回溯判红；升到 @7 后按四问重判",
    ),
)

RULES: dict[str, Rule] = {rule.code: rule for rule in _RULES}
#: 评审域码闭集；``review_checks``/CLI 从这里取，不另写码表。
RUBRIC_CODES = frozenset(RULES)
assert len(RULES) == len(_RULES), "评审域码表有重复码"
assert all(rule.fix.strip() for rule in RULES.values()), "每个码都必须带可执行 fix"
assert all(code.startswith("E_RUBRIC_") for code in RULES), "评审域码前缀固定 E_RUBRIC_"


# --------------------------------------------------------------------------- #
# 题面
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class Question:
    """一道固定题面：稳定 id + 固定码 + 证据要求。"""

    id: str
    code: str
    title: str
    evidence: tuple[str, ...] = ("anchor", "req")
    fix: str = ""


def _question(
    identifier: str, code: str, title: str,
    evidence: tuple[str, ...] = ("anchor", "req"),
) -> Question:
    if code not in RULES:
        raise ValueError(f"题面码未登记：{code}")
    return Question(identifier, code, title, evidence, RULES[code].fix)


#: PRD baseline 六问（REQ-132）。顺序即题面顺序，id 一旦判定不得改。
PRD_BASELINE_QUESTIONS: tuple[Question, ...] = (
    _question("prd-baseline#1", "E_RUBRIC_PRD_ANCHOR", "锚点是否被正确理解"),
    _question("prd-baseline#2", "E_RUBRIC_PRD_UNCLARIFIED", "讨论里没澄清就被写进需求"),
    _question("prd-baseline#3", "E_RUBRIC_PRD_OMITTED", "锚点之间理所应当却被遗漏的需求"),
    _question("prd-baseline#4", "E_RUBRIC_PRD_MERGE", "该合并/拆分/去重的需求"),
    _question("prd-baseline#5", "E_RUBRIC_PRD_CONTRADICTION", "前后矛盾"),
    _question("prd-baseline#6", "E_RUBRIC_PRD_UNVERIFIABLE", "空泛到不可工程化/不可验证"),
)

#: PRD delta 五档（REQ-133）：从账本事实算，不接受报告自证。
PRD_DELTA_LEVELS: tuple[str, ...] = (
    "仅架构完成", "里程碑已确认", "已出图未开工", "已开工", "已完工",
)
#: 报告里允许的两种写法（REQ-133 原文把第一档写成“仅架构”）。
_LEVEL_ALIASES = {"仅架构": "仅架构完成", "架构完成": "仅架构完成"}

#: 合法出口闭集。
PRD_DELTA_EXITS: tuple[str, ...] = (
    "arch_amend", "milestone_adjust", "drawing_revise", "conflict_first",
)
#: 出口的中文说明（只用于文案，不参与判定）。
EXIT_LABELS = {
    "arch_amend": "只能改架构",
    "milestone_adjust": "必须调里程碑",
    "drawing_revise": "图纸升版",
    "conflict_first": "最高优先级解决冲突",
}
#: 每一档**至少**要有的出口（档位地板）：下游已经推进到这一步，不能只改上游。
LEVEL_FLOOR: dict[str, tuple[str, ...]] = {
    "仅架构完成": (),
    "里程碑已确认": (),
    "已出图未开工": ("drawing_revise",),
    "已开工": ("milestone_adjust", "drawing_revise"),
    "已完工": ("conflict_first", "milestone_adjust", "drawing_revise"),
}
#: 每一档**允许**出现的出口：低档位不能声称动了还不存在的下游。
LEVEL_ALLOWED: dict[str, tuple[str, ...]] = {
    "仅架构完成": ("arch_amend",),
    "里程碑已确认": ("arch_amend", "milestone_adjust"),
    "已出图未开工": ("arch_amend", "milestone_adjust", "drawing_revise"),
    "已开工": ("arch_amend", "milestone_adjust", "drawing_revise"),
    "已完工": PRD_DELTA_EXITS,
}
#: 删除/废除 REQ 的三处下游处置（REQ-133）。
PRD_DELTA_DISPOSITIONS: tuple[str, ...] = ("drawing", "code", "arch")

#: ARCH 双线闭集（REQ-134）。
ARCH_LINES: tuple[str, ...] = ("macro", "micro")
#: 每条线必须逐条判的固定关注点。
ARCH_LINE_FOCUS: dict[str, tuple[str, ...]] = {
    "macro": ("technology", "build_buy", "structure"),
    "micro": ("components", "layers", "lifecycle", "dependencies"),
}
#: 机器先算的四类遗漏候选（REQ-134）。
ARCH_CANDIDATE_KINDS: tuple[str, ...] = (
    "req_without_component",
    "component_without_layer",
    "tech_without_decision",
    "entrypoint_without_producer",
)
ARCH_CANDIDATE_LABELS = {
    "req_without_component": "REQ 无组件承载",
    "component_without_layer": "组件无层归属",
    "tech_without_decision": "技术项缺决定",
    "entrypoint_without_producer": "入口无生产者",
}

#: 里程碑 baseline 四反模式（REQ-135）。
MILESTONE_PATTERNS: tuple[Question, ...] = (
    _question("milestone-pattern#1", "E_RUBRIC_MILESTONE_BUNDLED", "不该一起实现的放在一起"),
    _question("milestone-pattern#2", "E_RUBRIC_MILESTONE_ORDER", "明确的先后顺序反了"),
    _question("milestone-pattern#3", "E_RUBRIC_MILESTONE_NO_PROGRESS", "没有递进逻辑导致架构散"),
    _question("milestone-pattern#4", "E_RUBRIC_MILESTONE_REWORK", "会导致返工或大量无效工作"),
)

#: 图纸四问（REQ-136）。
DRAWING_QUESTIONS: tuple[Question, ...] = (
    _question(
        "drawing-four#1", "E_RUBRIC_DRAWING_ARCH",
        "是否遵循当前 milestone 与 ARCH（不得违背或可能导致架构崩塌）",
        ("ac", "task", "anchor", "req"),
    ),
    _question(
        "drawing-four#2", "E_RUBRIC_DRAWING_SOLVES",
        "任务需求能否真正解决、接线层怎么验证",
        ("ac", "task", "anchor", "req"),
    ),
    _question(
        "drawing-four#3", "E_RUBRIC_DRAWING_AC",
        "每条 AC 的验证是否可靠、判不了时是否给替代验证",
        ("ac", "task", "anchor", "req"),
    ),
    _question(
        "drawing-four#4", "E_RUBRIC_DRAWING_TASKS",
        "任务划分（顺序、单任务预算）是否合理",
        ("ac", "task", "anchor", "req"),
    ),
)
#: 图纸 AC 判级闭集（REQ-136）。
AC_VERDICTS: tuple[str, ...] = ("strong", "weak", "unverifiable")
#: 要求实现沙箱才算数的证据标记（N4 下必须拒）。
SANDBOX_MARKERS = ("ast", "runtime", "运行证据", "ast 解析", "运行结果")


# --------------------------------------------------------------------------- #
# 证据解析（一处实现；review_checks 复用，不写第二份）
# --------------------------------------------------------------------------- #

_ANCHOR = re.compile(r"[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+#[0-9]+\Z")
_REQ = re.compile(r"REQ-[0-9]{2,}\Z")
_AC = re.compile(r"AC-[0-9]{2,}\Z")
_TASK = re.compile(r"[A-Z]{2,}-[0-9]{4,}/T[0-9]{2,}\Z")
#: 四种引用 → 解析结果里的字段名。
_KINDS = {
    "anchor": "anchors",
    "req": "req_refs",
    "ac": "ac_refs",
    "task": "tasks",
}
_KIND_PATTERNS = {"anchor": _ANCHOR, "req": _REQ, "ac": _AC, "task": _TASK}
#: 证据种类的展示名（文案用，不改判定）。
_KIND_LABELS = {"anchor": "锚点", "req": "REQ", "ac": "AC", "task": "task"}


def parse_evidence(items: Any) -> dict[str, list[str]]:
    """把证据项解析成锚点/REQ/AC/task 四类引用；认不出的进 ``invalid``。

    证据项是字符串（``codist/2026-11-11-m6-review#07`` / ``REQ-132`` /
    ``AC-157`` / ``DRW-0016/T10``）；空串、对象、未知格式都算不可核。
    """
    refs: dict[str, list[str]] = {field: [] for field in _KINDS.values()}
    refs["invalid"] = []
    values = items if isinstance(items, (list, tuple)) else ([items] if items else [])
    for item in values:
        if not isinstance(item, str) or not item.strip():
            refs["invalid"].append(repr(item))
            continue
        text = item.strip()
        for kind, field in _KINDS.items():
            if _KIND_PATTERNS[kind].fullmatch(text) and text not in refs[field]:
                refs[field].append(text)
                break
        else:
            refs["invalid"].append(text)
    return refs


def is_req_id(value: Any) -> bool:
    """``REQ-<n>`` 的稳定判据（候选集/处置都用它，不另写正则）。"""
    return isinstance(value, str) and _REQ.fullmatch(value.strip()) is not None


def evidence_kinds(refs: Mapping[str, list[str]]) -> set[str]:
    """解析结果里实际命中的证据种类（``anchor``/``req``/``ac``/``task``）。"""
    return {
        kind for kind, field in _KINDS.items() if refs.get(field)
    }


def _has_kind(refs: Mapping[str, list[str]], allowed: Iterable[str]) -> bool:
    return bool(evidence_kinds(refs) & set(allowed))


def _no_invalid(refs: Mapping[str, list[str]]) -> bool:
    return not refs.get("invalid")


# --------------------------------------------------------------------------- #
# 判定骨架
# --------------------------------------------------------------------------- #


def finding(
    code: str, path: str, message: str, *, severity: str = "block",
) -> dict[str, str]:
    """构造一条评审域 finding；码必须来自 :data:`RULES`，并带上该码的可执行 fix。"""
    rule = RULES.get(code)
    if rule is None:
        raise ValueError(f"review_rubric 不许返回未登记的码：{code}")
    if severity not in SEVERITIES:
        raise ValueError(f"severity 必须是 {SEVERITIES} 之一：{severity!r}")
    return {
        "code": code,
        "severity": severity,
        "path": path,
        "message": message,
        "fix": rule.fix,
    }


def _result(
    findings: list[dict[str, str]], payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    blocking = [item for item in findings if item["severity"] == "block"]
    return {
        "ok": not blocking,
        "code": blocking[0]["code"] if blocking else "",
        "findings": findings,
        "payload": dict(payload or {}),
    }


def _report_value(report: Any) -> Mapping[str, Any]:
    return report if isinstance(report, Mapping) else {}


def _rubric_section(report: Any) -> Mapping[str, Any]:
    value = _report_value(report).get("rubric")
    return value if isinstance(value, Mapping) else {}


def _answers(report: Any) -> Mapping[str, Any]:
    value = _rubric_section(report).get("questions")
    return value if isinstance(value, Mapping) else {}


def _report_findings(report: Any) -> list[Mapping[str, Any]]:
    value = _report_value(report).get("findings")
    return [item for item in value if isinstance(item, Mapping)] if isinstance(value, list) else []


def _scope_gate(report: Any, expected_type: str, expected_mode: str | None) -> list[dict[str, str]]:
    """题面只判它对应的 type/mode；用错题面直接拒（不静默按别的模式判）。"""
    value = _report_value(report)
    problems: list[dict[str, str]] = []
    actual_type = value.get("type")
    if actual_type != expected_type:
        problems.append(finding(
            "E_RUBRIC_SCOPE", "/type",
            f"这份题面只判 type={expected_type}，报告是 {actual_type!r}；"
            "题面与制品类型必须一一对应",
        ))
    if expected_mode is not None:
        actual_mode = value.get("mode")
        if actual_mode != expected_mode:
            problems.append(finding(
                "E_RUBRIC_SCOPE", "/mode",
                f"这份题面只判 mode={expected_mode}，报告是 {actual_mode!r}；"
                "首版走 baseline、有已注册上一版走 delta，模式由机器算",
            ))
    return problems


def check_evidence(
    findings_list: list[dict[str, str]],
    path: str,
    evidence: Any,
    allowed: Iterable[str] = ("anchor", "req"),
) -> None:
    refs = parse_evidence(evidence)
    if not _has_kind(refs, allowed):
        findings_list.append(finding(
            "E_RUBRIC_EVIDENCE_MISSING", path,
            f"证据 {evidence!r} 解析不到 "
            f"{'/'.join(_KIND_LABELS[kind] for kind in sorted(set(allowed)))}："
            "只写结论不算证据",
        ))
    elif not _no_invalid(refs):
        findings_list.append(finding(
            "E_RUBRIC_EVIDENCE_MISSING", path,
            f"证据里有认不出的项 {refs['invalid']}：只能写锚点/REQ/AC/task 引用",
        ))


def _check_question(
    answers: Mapping[str, Any],
    question: Question,
    findings_list: list[dict[str, str]],
    *,
    path_prefix: str = "/rubric/questions",
) -> Mapping[str, Any] | None:
    """逐题检查：在、verdict 合法、证据可解析；返回答案对象（缺失时 ``None``）。"""
    answer = answers.get(question.id)
    path = f"{path_prefix}/{question.id}"
    if not isinstance(answer, Mapping):
        findings_list.append(finding(
            "E_RUBRIC_QUESTION_MISSING", path,
            f"缺题面 {question.id}（{question.title}）：固定码 {question.code}，"
            f"证据要求 {'/'.join(question.evidence)}；缺一题不得放行",
        ))
        return None
    verdict = answer.get("verdict")
    if verdict not in ("clear", "finding"):
        findings_list.append(finding(
            "E_RUBRIC_ANSWER_SHAPE", f"{path}/verdict",
            f"{question.id} 的 verdict={verdict!r}：只能是 clear|finding；"
            f"有问题写 finding 并给固定码 {question.code}",
        ))
    check_evidence(
        findings_list, f"{path}/evidence", answer.get("evidence"), question.evidence,
    )
    return answer


def _check_findings_evidence(
    report: Any,
    findings_list: list[dict[str, str]],
    allowed: Iterable[str] = ("anchor", "req"),
) -> list[Mapping[str, Any]]:
    """报告里每条 finding 都要有可解析证据；返回 findings 列表供后续判级。"""
    items = _report_findings(report)
    for index, item in enumerate(items):
        check_evidence(
            findings_list, f"/findings/{index}/evidence",
            item.get("evidence"), allowed,
        )
    return items


# --------------------------------------------------------------------------- #
# PRD baseline 六问（REQ-132 / AC-157）
# --------------------------------------------------------------------------- #


def prd_baseline(report: Any, omissions: Iterable[Any] = ()) -> dict[str, Any]:
    """PRD 首版全量评审：六问缺一即拒；finding 无锚点/REQ 证据即拒；伪遗漏降级。

    ``omissions`` 是**机器候选集**（锚点→该有却没有的 REQ）。候选集是下限：
    评审声称的遗漏不在里面 → ``E_RUBRIC_OMISSION_UNGROUNDED``（P2 债，不判红）；
    在候选集里的遗漏就是真缺口，由报告自己的 finding 承载严重级。
    """
    findings_list: list[dict[str, str]] = _scope_gate(report, "prd", "baseline")
    answers = _answers(report)
    codes_by_question = {question.code for question in PRD_BASELINE_QUESTIONS}
    for question in PRD_BASELINE_QUESTIONS:
        answer = _check_question(answers, question, findings_list)
        if answer is not None:
            verdict = answer.get("verdict")
            if verdict == "finding" and not any(
                item.get("code") == question.code for item in _report_findings(report)
            ):
                findings_list.append(finding(
                    "E_RUBRIC_ANSWER_UNBOUND", f"/rubric/questions/{question.id}/verdict",
                    f"{question.id} 判为 finding，但报告 findings 里没有 {question.code}："
                    "判级与 finding 只能有一处，补 finding 或改 verdict",
                ))
    items = _check_findings_evidence(report, findings_list)
    candidates = _candidate_reqs(omissions)
    grounded: list[str] = []
    downgraded: list[str] = []
    for index, item in enumerate(items):
        if item.get("code") != "E_RUBRIC_PRD_OMITTED":
            continue
        subject = item.get("subject")
        if not isinstance(subject, str) or not subject.strip():
            findings_list.append(finding(
                "E_RUBRIC_EVIDENCE_MISSING", f"/findings/{index}/subject",
                "声称遗漏却没写 subject（缺的是哪个 REQ）：对不上机器候选集，"
                "只能降级为 P2 债",
            ))
            continue
        subject = subject.strip()
        if subject in candidates:
            grounded.append(subject)
            continue
        downgraded.append(subject)
        findings_list.append(finding(
            "E_RUBRIC_OMISSION_UNGROUNDED", f"/findings/{index}/subject",
            f"声称遗漏 {subject}，但机器候选集 {sorted(candidates)} 里没有："
            "候选集是机器下限，集外缺口只能记 P2 债（owner + 到期），不判红",
            severity="P2",
        ))
    payload = {
        "questions": [question.id for question in PRD_BASELINE_QUESTIONS],
        "codes": sorted(codes_by_question),
        "candidates": sorted(candidates),
        "grounded": sorted(grounded),
        "downgraded": sorted(downgraded),
    }
    return _result(findings_list, payload)


def _candidate_reqs(omissions: Iterable[Any]) -> set[str]:
    """候选集 → REQ id 集合；接受 ``REQ-140`` 字符串或 ``{"req": ...}`` 对象。"""
    result: set[str] = set()
    for item in omissions or ():
        value = item.get("req") if isinstance(item, Mapping) else item
        if isinstance(value, str) and _REQ.fullmatch(value.strip()):
            result.add(value.strip())
    return result


# --------------------------------------------------------------------------- #
# PRD delta：五档与出口（REQ-133 / AC-158）
# --------------------------------------------------------------------------- #


def delta_level(stage: str) -> str:
    """把 ``review_model`` 的六档 stage 折成 PRD delta 的五档。

    ``无架构`` 没有可算的下游档位 → ``""``（该走 baseline，不产生 delta 出口）。
    """
    if stage in _LEVEL_ALIASES:
        stage = _LEVEL_ALIASES[stage]
    return stage if stage in PRD_DELTA_LEVELS else ""


def required_exits(level: str, impact: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    """该档位 + 影响面下**必须**出现的出口（档位地板 ∪ 影响面）；顺序稳定。"""
    value = impact if isinstance(impact, Mapping) else {}
    ordered: list[str] = []

    def add(name: str) -> None:
        if name not in ordered:
            ordered.append(name)

    if value.get("implemented_code"):
        add("conflict_first")
    if value.get("arch"):
        add("arch_amend")
    if value.get("milestones"):
        add("milestone_adjust")
    if value.get("drawings"):
        add("drawing_revise")
    for name in LEVEL_FLOOR.get(level, ()):
        add(name)
    return tuple(ordered)


#: diff 段的三个分段与每段允许的键（形状只在下面一处判）。
DIFF_SECTIONS = ("anchors", "requirements", "acceptance")
DIFF_KEYS = ("added", "removed", "changed")


def parse_diff(diff: Any) -> tuple[dict[str, list[str]], list[dict[str, str]]]:
    """严格解析 diff 段：返回 ``(解析结果, findings)``。

    ``diff`` 必须是 ``{anchors,requirements,acceptance}`` 对象；每段只允许
    ``added/removed/changed``。``added/removed`` 是 REQ id 字符串数组，
    ``changed`` 每条是带 REQ id 的对象。**任何形状错误都拒**，不静默过滤——
    否则 ``removed=[{"id": ...}]`` 能绕开“删除 REQ 三处处置”。
    """
    problems: list[dict[str, str]] = []
    parsed: dict[str, list[str]] = {"added": [], "removed": [], "changed": []}
    if not isinstance(diff, Mapping):
        problems.append(finding(
            "E_RUBRIC_DELTA_DIFF_SHAPE", "/rubric/delta/diff",
            f"diff 必须是对象（分段 {list(DIFF_SECTIONS)}），实际 "
            f"{type(diff).__name__}",
        ))
        return parsed, problems
    unknown = sorted(set(diff) - set(DIFF_SECTIONS))
    if unknown:
        problems.append(finding(
            "E_RUBRIC_DELTA_DIFF_SHAPE", "/rubric/delta/diff",
            f"diff 出现未登记分段 {unknown}：闭集是 {list(DIFF_SECTIONS)}；"
            "不认识的分段不得被忽略",
        ))
    for section in DIFF_SECTIONS:
        if section not in diff:
            continue
        value = diff[section]
        path = f"/rubric/delta/diff/{section}"
        if not isinstance(value, Mapping):
            problems.append(finding(
                "E_RUBRIC_DELTA_DIFF_SHAPE", path,
                f"diff.{section} 必须是对象（{list(DIFF_KEYS)}）",
            ))
            continue
        extra = sorted(set(value) - set(DIFF_KEYS))
        if extra:
            problems.append(finding(
                "E_RUBRIC_DELTA_DIFF_SHAPE", path,
                f"diff.{section} 出现未登记键 {extra}：闭集是 {list(DIFF_KEYS)}",
            ))
        for key in ("added", "removed"):
            if key not in value:
                continue
            items = value[key]
            # 显式 null 不是“没写这段”：字段存在就必须是数组（JSON 里 null 是值）。
            if not isinstance(items, list):
                problems.append(finding(
                    "E_RUBRIC_DELTA_DIFF_SHAPE", f"{path}/{key}",
                    f"diff.{section}.{key} 必须是 REQ id 字符串数组，实际 "
                    f"{items!r}：显式 null 不能当没有变更",
                ))
                continue
            for item in items:
                if not is_req_id(item):
                    problems.append(finding(
                        "E_RUBRIC_DELTA_DIFF_SHAPE", f"{path}/{key}",
                        f"diff.{section}.{key} 含非 REQ id 项 {item!r}："
                        "不能靠错误形状把变更洗成空",
                    ))
                    continue
                parsed[key].append(item.strip())
        if "changed" not in value:
            continue
        changed = value["changed"]
        if not isinstance(changed, list):
            problems.append(finding(
                "E_RUBRIC_DELTA_DIFF_SHAPE", f"{path}/changed",
                f"diff 的 changed 必须是对象数组（每条带 REQ id），实际 {changed!r}："
                "显式 null 不能当没有变更",
            ))
            continue
        for row in changed:
            identifier = row.get("id") if isinstance(row, Mapping) else None
            if not is_req_id(identifier):
                problems.append(finding(
                    "E_RUBRIC_DELTA_DIFF_SHAPE", f"{path}/changed",
                    f"changed 条目 {row!r} 缺合法 REQ id：改了什么必须点名 REQ",
                ))
                continue
            parsed["changed"].append(identifier.strip())
    return parsed, problems


def diff_requirements(diff: Any) -> tuple[list[str], list[str], list[str]]:
    """``(added, removed, changed)`` 的 REQ id（供调用方取影响面）。

    形状问题由 :func:`parse_diff` 负责报；这里只返回解析成功的部分，**不把**
    “形状坏了”当成“没有变更”的判定依据（判定在 :func:`prd_delta`）。
    """
    parsed, _problems = parse_diff(diff)
    return parsed["added"], parsed["removed"], parsed["changed"]


def prd_delta(
    report: Any, *, level: str, impact: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """PRD 升版评审：缺 diff / 档位不符 / 出口不匹配 / 删除缺三处处置，任一即拒。

    ``level`` 是**机器算出的档位**（``review_checks.prd_delta_level``）；报告里的
    ``rubric.delta.level`` 只是被核对的声明。
    """
    findings_list: list[dict[str, str]] = _scope_gate(report, "prd", "delta")
    delta = _rubric_section(report).get("delta")
    if not isinstance(delta, Mapping):
        findings_list.append(finding(
            "E_RUBRIC_DELTA_DIFF_MISSING", "/rubric/delta",
            "delta 评审缺 diff 段：升版只看 diff（锚点→REQ 的增删改）与影响面，"
            "没有 diff 不得出结论",
        ))
        return _result(findings_list)
    diff = delta.get("diff")
    if not isinstance(diff, Mapping) or not diff:
        findings_list.append(finding(
            "E_RUBRIC_DELTA_DIFF_MISSING", "/rubric/delta/diff",
            "delta 报告缺 diff 段（requirements/acceptance 的 added/removed/changed）："
            "delta 只审 diff，不许拿全文重审冒充",
        ))
    parsed, diff_problems = (
        parse_diff(diff) if isinstance(diff, Mapping) else
        ({"added": [], "removed": [], "changed": []}, [])
    )
    findings_list.extend(diff_problems)
    added, removed, changed = (
        parsed["added"], parsed["removed"], parsed["changed"],
    )
    # 档位：机器值 vs 报告声明。
    canonical = delta_level(level)
    if not canonical or canonical != level:
        findings_list.append(finding(
            "E_RUBRIC_DELTA_LEVEL", "/rubric/delta/level",
            f"机器算出的档位 {level!r} 不在五档闭集 {PRD_DELTA_LEVELS} 里："
            "无架构时没有可算的档位，PRD 首版走 baseline",
        ))
    declared_level = delta.get("level")
    declared = (
        _LEVEL_ALIASES.get(declared_level, declared_level)
        if isinstance(declared_level, str) else None
    )
    if not isinstance(declared_level, str) or not declared_level.strip():
        findings_list.append(finding(
            "E_RUBRIC_DELTA_LEVEL", "/rubric/delta/level",
            f"delta 报告必须声明档位（机器值 {level!r}）：五档是 {PRD_DELTA_LEVELS}",
        ))
    elif declared != canonical:
        findings_list.append(finding(
            "E_RUBRIC_DELTA_LEVEL", "/rubric/delta/level",
            f"报告声明档位 {declared_level!r}，账本事实是 {level!r}："
            "档位由机器从注册事实与账本算，报告不能自证",
        ))
    # 出口：闭集、档位允许、该有的都要有。
    exits_value = delta.get("exits")
    if exits_value is None:
        exits_value = []
    if not isinstance(exits_value, list):
        findings_list.append(finding(
            "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits",
            f"exits 必须是数组（闭集 {PRD_DELTA_EXITS}），实际 {exits_value!r}",
        ))
        exits_value = []
    exits = [item for item in exits_value if isinstance(item, str)]
    for extra in [item for item in exits_value if not isinstance(item, str)]:
        findings_list.append(finding(
            "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits",
            f"出口 {extra!r} 不是字符串：出口只能是 {PRD_DELTA_EXITS} 之一",
        ))
    allowed = LEVEL_ALLOWED.get(canonical, ())
    for name in exits:
        if name not in PRD_DELTA_EXITS:
            findings_list.append(finding(
                "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits",
                f"未知出口 {name!r}：闭集是 {PRD_DELTA_EXITS}",
            ))
        elif name not in allowed:
            findings_list.append(finding(
                "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits",
                f"档位 {level!r} 不允许出口 {name!r}：该档只允许 {allowed}；"
                f"{name} 要等下游真的推进到那一步",
            ))
    for name in required_exits(canonical, impact):
        if name not in exits:
            findings_list.append(finding(
                "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits",
                f"档位 {level!r}{'（已完工代码受影响）' if name == 'conflict_first' else ''}"
                f"必须给出口 {name}（{EXIT_LABELS[name]}）：影响面是 {dict(impact or {})}，"
                "缺它即视为只想改上游",
            ))
    if canonical == "已完工" and exits and exits[0] != "conflict_first":
        findings_list.append(finding(
            "E_RUBRIC_DELTA_EXIT", "/rubric/delta/exits/0",
            f"已完工的代码受影响时 conflict_first（{EXIT_LABELS['conflict_first']}）"
            f"必须排第一，实际第一个是 {exits[0]!r}",
        ))
    # 删除/废除 REQ：三处下游处置，缺一处即拒。
    dispositions = delta.get("dispositions")
    dispositions = dispositions if isinstance(dispositions, Mapping) else {}
    for req in removed:
        entry = dispositions.get(req)
        if not isinstance(entry, Mapping):
            findings_list.append(finding(
                "E_RUBRIC_DELTA_DISPOSITION", f"/rubric/delta/dispositions/{req}",
                f"删除/废除 {req} 必须给三处下游处置 "
                f"{list(PRD_DELTA_DISPOSITIONS)}：现在一条都没有",
            ))
            continue
        missing = [
            key for key in PRD_DELTA_DISPOSITIONS
            if not isinstance(entry.get(key), str) or not entry.get(key, "").strip()
        ]
        if missing:
            findings_list.append(finding(
                "E_RUBRIC_DELTA_DISPOSITION", f"/rubric/delta/dispositions/{req}",
                f"删除/废除 {req} 缺下游处置 {missing}：图纸/已实现代码/ARCH 组件"
                "三处都要回答，缺一处即拒",
            ))
        affected = (impact or {}).get("drawing_for_req", {}).get(req) if isinstance(impact, Mapping) else None
        if affected:
            drawing_value = str(entry.get("drawing") or "")
            if not any(drawing in drawing_value for drawing in affected):
                findings_list.append(finding(
                    "E_RUBRIC_DELTA_DISPOSITION", f"/rubric/delta/dispositions/{req}/drawing",
                    f"{req} 被已注册图纸 {affected} 引用，drawing 处置必须点名其中一张"
                    f"（实际 {drawing_value!r}）：删 REQ 不能绕开真实下游",
                ))
    payload = {
        "level": level,
        "required_exits": list(required_exits(canonical, impact)),
        "allowed_exits": list(allowed),
        "exits": exits,
        "added": added,
        "removed": removed,
        "changed": changed,
        "impact": dict(impact or {}),
    }
    return _result(findings_list, payload)


# --------------------------------------------------------------------------- #
# ARCH 双线（REQ-134 / AC-159）
# --------------------------------------------------------------------------- #


def _check_line(
    report: Any, line: str, findings_list: list[dict[str, str]],
) -> str | None:
    """单线判定（macro/micro 各自独立入口）：在、结论合法、关注点逐条、证据可解析。"""
    coverage = _report_value(report).get("coverage")
    lines = coverage.get("lines") if isinstance(coverage, Mapping) else None
    value = lines.get(line) if isinstance(lines, Mapping) else None
    path = f"/coverage/lines/{line}"
    if not isinstance(value, Mapping):
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", path,
            f"ARCH 双线缺 {line} 线：coverage.lines 必须同时有 macro 与 micro，"
            "双线独立判、缺一不得出结论（AC-159/c1）",
        ))
        return None
    conclusion = value.get("conclusion")
    if conclusion not in review_schema.CONCLUSIONS:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", f"{path}/conclusion",
            f"{line} 线的 conclusion={conclusion!r}：只能是 "
            f"{review_schema.CONCLUSIONS}",
        ))
    focus = value.get("focus")
    focus_items = (
        [item for item in focus if isinstance(item, str)] if isinstance(focus, list) else []
    )
    missing_focus = [item for item in ARCH_LINE_FOCUS[line] if item not in focus_items]
    if missing_focus:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", f"{path}/focus",
            f"{line} 线没逐条判固定关注点 {missing_focus}（该线关注 "
            f"{ARCH_LINE_FOCUS[line]}）：只判一侧不算双线",
        ))
    check_evidence(findings_list, f"{path}/evidence", value.get("evidence"))
    return conclusion if isinstance(conclusion, str) else None


def arch_macro(report: Any) -> dict[str, Any]:
    """ARCH macro 线独立判定（技术选型/标准库框架/重复造轮子/整体结构）。"""
    findings_list: list[dict[str, str]] = _scope_gate(report, "arch", None)
    conclusion = _check_line(report, "macro", findings_list)
    return _result(findings_list, {"line": "macro", "conclusion": conclusion})


def arch_micro(report: Any) -> dict[str, Any]:
    """ARCH micro 线独立判定（组件/模块/分层/生命周期/依赖方向）。"""
    findings_list: list[dict[str, str]] = _scope_gate(report, "arch", None)
    conclusion = _check_line(report, "micro", findings_list)
    return _result(findings_list, {"line": "micro", "conclusion": conclusion})


def _check_disagreement(
    report: Any, macro: str | None, micro: str | None,
    findings_list: list[dict[str, str]],
) -> None:
    """双线一致时报告结论必须一致；不一致时必须有 operator 裁决记录。"""
    value = _report_value(report)
    conclusion = value.get("conclusion")
    record = _rubric_section(report).get("lines_disagreement")
    if macro != micro:
        if not isinstance(record, Mapping):
            findings_list.append(finding(
                "E_RUBRIC_ARCH_SINGLE_CONCLUSION", "/rubric/lines_disagreement",
                f"macro={macro!r} 与 micro={micro!r} 结论不一致，却只给了单一结论 "
                f"{conclusion!r}：写 rubric.lines_disagreement"
                "（两条结论 + operator 裁决）再出结论（AC-159/c2）",
            ))
            return
        for key in ("macro", "micro", "decided_by", "resolution"):
            if not isinstance(record.get(key), str) or not record.get(key, "").strip():
                findings_list.append(finding(
                    "E_RUBRIC_ARCH_SINGLE_CONCLUSION", f"/rubric/lines_disagreement/{key}",
                    f"双线不一致的裁决记录缺 {key}：必须写清两条结论、谁裁决（operator）"
                    "与怎么解决",
                ))
        if record.get("decided_by") != "operator":
            findings_list.append(finding(
                "E_RUBRIC_ARCH_SINGLE_CONCLUSION", "/rubric/lines_disagreement/decided_by",
                f"双线不一致的裁决者必须是 operator，实际 {record.get('decided_by')!r}："
                "评审者不能自己拍板",
            ))
        return
    if macro is not None and conclusion != macro:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_SINGLE_CONCLUSION", "/conclusion",
            f"双线结论都是 {macro!r}，报告 conclusion 却是 {conclusion!r}："
            "单一结论必须与双线一致（不得只判一侧）",
        ))


def _check_fundamental(
    report: Any, findings_list: list[dict[str, str]],
) -> bool:
    """fundamental：必须 fail + P0 + fundamental:true + operator 决策，禁止 P2 债。"""
    value = _report_value(report)
    fundamental = _rubric_section(report).get("fundamental")
    flagged = [
        item for item in _report_findings(report)
        if item.get("fundamental") is True or item.get("code") == FUNDAMENTAL_CODE
    ]
    if not fundamental and not flagged:
        return False
    path = "/rubric/fundamental"
    if value.get("conclusion") != "fail":
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", path,
            f"架构根本性不成立必须 conclusion=fail，实际 {value.get('conclusion')!r}："
            "禁止把 fundamental 做成 pass-with-notes 或 P2 债；只能 operator 决策"
            "（AC-159/c4）",
        ))
        return True
    downgraded = [item for item in flagged if item.get("severity") != "P0"]
    if not flagged or downgraded:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/findings",
            "fundamental 必须有一条 severity=P0 且 fundamental:true 的 finding："
            "降成 P2/P3 债就是绕开「只能 operator 决策」的出口",
        ))
    # ``fundamental:true`` 是合同的一项，不能靠固定码蒙混：码对了但布尔缺/false 也拒。
    unmarked = [item for item in flagged if item.get("fundamental") is not True]
    if unmarked:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/findings",
            "fundamental finding 必须显式写 ``fundamental: true``"
            "（缺字段或 false 都不成立）：四项强制合同缺一不可（AC-159/c4）",
        ))
    decision = _rubric_section(report).get("operator_decision")
    if not isinstance(decision, str) or not decision.strip():
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/rubric/operator_decision",
            "fundamental 只能由 operator 决策：补 rubric.operator_decision"
            "（谁、依据、结论），评审者不能自行降级或放行",
        ))
    return True


def _check_arch_candidates(
    report: Any, candidates: Iterable[Any], findings_list: list[dict[str, str]],
) -> tuple[list[str], list[str]]:
    """候选集逐条判级；集外声称 → P2 降级。返回 (已判, 降级)。"""
    expected: dict[tuple[str, str], Mapping[str, Any]] = {}
    for item in candidates or ():
        if not isinstance(item, Mapping):
            continue
        kind, subject = item.get("kind"), item.get("subject")
        if isinstance(kind, str) and isinstance(subject, str):
            expected[(kind, subject)] = item
    judged_value = _rubric_section(report).get("omissions")
    judged = [item for item in judged_value if isinstance(item, Mapping)] if isinstance(judged_value, list) else []
    by_key: dict[tuple[str, str], Mapping[str, Any]] = {}
    for item in judged:
        key = (item.get("kind"), item.get("subject"))
        by_key.setdefault(key, item)  # type: ignore[arg-type]
    judged_keys: list[str] = []
    for (kind, subject), candidate in sorted(expected.items()):
        entry = by_key.get((kind, subject))
        if entry is None:
            findings_list.append(finding(
                "E_RUBRIC_ARCH_CANDIDATE_UNJUDGED", f"/rubric/omissions/{subject}",
                f"机器候选集的缺口（{ARCH_CANDIDATE_LABELS.get(kind, kind)}）：{subject} "
                f"未逐条判级（{candidate.get('detail', '')}）；禁止凭模型编造遗漏，"
                "候选集必须逐条给 P0–P3（AC-159/c3）",
            ))
            continue
        severity = entry.get("severity")
        if severity not in review_schema.SEVERITIES:
            findings_list.append(finding(
                "E_RUBRIC_ARCH_CANDIDATE_UNJUDGED", f"/rubric/omissions/{subject}/severity",
                f"候选 {subject} 的判级 {severity!r} 不在 {review_schema.SEVERITIES}："
                "每条候选都要给 P0–P3",
            ))
        check_evidence(
            findings_list, f"/rubric/omissions/{subject}/evidence", entry.get("evidence"),
        )
        judged_keys.append(subject)
    downgraded: list[str] = []
    for item in judged:
        key = (item.get("kind"), item.get("subject"))
        if key in expected:
            continue
        subject = str(item.get("subject"))
        downgraded.append(subject)
        findings_list.append(finding(
            "E_RUBRIC_OMISSION_UNGROUNDED", f"/rubric/omissions/{subject}",
            f"声称遗漏 {subject}（{item.get('kind')!r}）不在机器候选集 "
            f"{sorted(expected)}：候选集是下限，集外只能记 P2 债",
            severity="P2",
        ))
    return sorted(judged_keys), sorted(downgraded)


def arch_review(report: Any, candidates: Iterable[Any] = ()) -> dict[str, Any]:
    """ARCH 评审合成：双线 coverage + 双线结论 + 候选集逐条判级 + fundamental。

    ``candidates`` 是机器先算的遗漏候选（见 ``review_checks.arch_omission_candidates``）；
    每条都要在 ``rubric.omissions`` 里有判级。
    """
    findings_list: list[dict[str, str]] = _scope_gate(report, "arch", None)
    expected = [item for item in candidates or ()]
    macro = _check_line(report, "macro", findings_list)
    micro = _check_line(report, "micro", findings_list)
    _check_disagreement(report, macro, micro, findings_list)
    judged, downgraded = _check_arch_candidates(report, expected, findings_list)
    fundamental = _check_fundamental(report, findings_list)
    payload = {
        "lines": {"macro": macro, "micro": micro},
        "candidates": sorted(
            f"{item.get('kind')}::{item.get('subject')}"
            for item in expected if isinstance(item, Mapping)
        ),
        "judged": judged,
        "downgraded": downgraded,
        "fundamental": fundamental,
    }
    return _result(findings_list, payload)


# --------------------------------------------------------------------------- #
# 里程碑四反模式与 delta（REQ-135 / AC-160）
# --------------------------------------------------------------------------- #


def _patterns(report: Any) -> Mapping[str, Any]:
    value = _rubric_section(report).get("milestone")
    patterns = value.get("patterns") if isinstance(value, Mapping) else None
    return patterns if isinstance(patterns, Mapping) else {}


def milestone_baseline(report: Any) -> dict[str, Any]:
    """里程碑 baseline：四反模式逐条判；命中必须有对应码，未命中不得出现该码。"""
    findings_list: list[dict[str, str]] = _scope_gate(report, "milestones", "baseline")
    patterns = _patterns(report)
    items = _report_findings(report)
    hit: list[str] = []
    for pattern in MILESTONE_PATTERNS:
        entry = patterns.get(pattern.id)
        if not isinstance(entry, Mapping):
            findings_list.append(finding(
                "E_RUBRIC_QUESTION_MISSING", f"/rubric/milestone/patterns/{pattern.id}",
                f"缺反模式 {pattern.id}（{pattern.title}）：固定码 {pattern.code}，"
                "四类反模式缺一条不得放行",
            ))
            continue
        flagged = entry.get("hit")
        if not isinstance(flagged, bool):
            findings_list.append(finding(
                "E_RUBRIC_ANSWER_SHAPE", f"/rubric/milestone/patterns/{pattern.id}/hit",
                f"{pattern.id} 的 hit={flagged!r}：只能是 true|false",
            ))
            continue
        check_evidence(
            findings_list, f"/rubric/milestone/patterns/{pattern.id}/evidence",
            entry.get("evidence"),
        )
        matched = [item for item in items if item.get("code") == pattern.code]
        if flagged and not matched:
            findings_list.append(finding(
                "E_RUBRIC_MILESTONE_PATTERN_CODE", f"/rubric/milestone/patterns/{pattern.id}",
                f"命中反模式 {pattern.id}（{pattern.title}），但 findings 里没有固定码 "
                f"{pattern.code}：命中却无码等于没判（AC-160/c4）",
            ))
        elif flagged:
            hit.append(pattern.id)
        elif matched:
            findings_list.append(finding(
                "E_RUBRIC_MILESTONE_PATTERN_CODE", f"/rubric/milestone/patterns/{pattern.id}",
                f"未命中反模式 {pattern.id}，findings 里却出现 {pattern.code}："
                "判级与 finding 只能有一处",
            ))
    return _result(findings_list, {"patterns": [p.id for p in MILESTONE_PATTERNS], "hit": hit})


def _milestone_delta_section(report: Any) -> Mapping[str, Any]:
    value = _rubric_section(report).get("milestone")
    delta = value.get("delta") if isinstance(value, Mapping) else None
    return delta if isinstance(delta, Mapping) else {}


def _delta_advice(delta: Mapping[str, Any], findings_list: list[dict[str, str]]) -> list[str]:
    advice = delta.get("drawing_advice")
    advice = advice if isinstance(advice, list) else []
    if not advice:
        findings_list.append(finding(
            "E_RUBRIC_MILESTONE_ADVICE", "/rubric/milestone/delta/drawing_advice",
            "里程碑 delta 必须给结构化 drawing_advice[]（drawing/task/action/reason）："
            "这是“图纸被动升版的最小改动”（AC-160/c2）",
        ))
        return []
    labels: list[str] = []
    for index, item in enumerate(advice):
        path = f"/rubric/milestone/delta/drawing_advice/{index}"
        if not isinstance(item, Mapping):
            findings_list.append(finding(
                "E_RUBRIC_MILESTONE_ADVICE", path, "drawing_advice 的每条必须是对象",
            ))
            continue
        missing = [
            key for key in ("drawing", "task", "action", "reason")
            if not isinstance(item.get(key), str) or not item.get(key, "").strip()
        ]
        if missing:
            findings_list.append(finding(
                "E_RUBRIC_MILESTONE_ADVICE", path,
                f"drawing_advice 缺 {missing}：图 id / task / 动作 / 理由四项都要写，"
                "理由要写清最小改动",
            ))
            continue
        labels.append(f"{item['drawing']}/{item['task']}:{item['action']}")
    return labels


def _delta_inserts(
    delta: Mapping[str, Any], downstream_drawings: Iterable[str],
    findings_list: list[dict[str, str]],
) -> list[str]:
    inserted = delta.get("inserted")
    inserted = inserted if isinstance(inserted, list) else []
    reordered = delta.get("reordered")
    reordered = reordered if isinstance(reordered, list) else []
    downstream = [item for item in downstream_drawings or () if isinstance(item, str)]
    done: list[str] = []
    for kind, entries in (("inserted", inserted), ("reordered", reordered)):
        for index, item in enumerate(entries):
            path = f"/rubric/milestone/delta/{kind}/{index}"
            if not isinstance(item, Mapping):
                findings_list.append(finding(
                    "E_RUBRIC_MILESTONE_INSERT", path, f"{kind} 的每条必须是对象",
                ))
                continue
            missing: list[str] = []
            if not isinstance(item.get("id"), str) or not item.get("id", "").strip():
                missing.append("id")
            if not isinstance(item.get("reason"), str) or not item.get("reason", "").strip():
                missing.append("reason")
            after = item.get("after")
            if not isinstance(after, list) or any(not isinstance(edge, str) for edge in after):
                missing.append("after")
            reconfirmed = item.get("downstream_reconfirmed")
            if not isinstance(reconfirmed, list) or not reconfirmed:
                missing.append("downstream_reconfirmed")
            if missing:
                findings_list.append(finding(
                    "E_RUBRIC_MILESTONE_INSERT", path,
                    f"{kind} {item.get('id')!r} 缺 {missing}：插入/重排必须给理由、"
                    "重写 after 边、列下游重确认（AC-160/c3）",
                ))
                continue
            if downstream and not item.get("impact_record"):
                findings_list.append(finding(
                    "E_RUBRIC_MILESTONE_INSERT", f"{path}/impact_record",
                    f"{kind} {item.get('id')!r} 的下游有图纸 {downstream}："
                    "必须落 impact 记录（arch/impacts/），否则下游重确认不可核",
                ))
                continue
            done.append(str(item.get("id")))
    return done


def milestone_delta(
    report: Any, *, provable: bool, gaps: Iterable[Any] = (),
    downstream_drawings: Iterable[str] = (),
) -> dict[str, Any]:
    """里程碑 delta：to_state 可证性 + drawing_advice + 插入/重排的合法路径。

    ``provable`` / ``gaps`` 由 ``review_checks.milestone_to_state`` 用
    :func:`codist.closure_model.l0_closure` **只读**算出（绝不跑 ``codist.closure check``）。
    """
    findings_list: list[dict[str, str]] = _scope_gate(report, "milestones", "delta")
    gap_items = [item for item in gaps or ()]
    delta = _milestone_delta_section(report)
    to_state = delta.get("to_state")
    if not isinstance(to_state, str) or not to_state.strip():
        findings_list.append(finding(
            "E_RUBRIC_MILESTONE_TO_STATE", "/rubric/milestone/delta/to_state",
            "delta 必须写 to_state（要收口成什么），且它要能被收口证明",
        ))
    if not provable:
        detail = "；".join(
            str(item.get("detail")) for item in gap_items if isinstance(item, Mapping)
        ) or "没有可证的覆盖事实"
        findings_list.append(finding(
            "E_RUBRIC_MILESTONE_TO_STATE", "/rubric/milestone/delta/to_state",
            f"to_state {to_state!r} 不能被收口证明：{detail}；"
            "只读评估（closure_model.l0_closure）算出的 gap 必须清零，"
            "写不出来就当缺口报（AC-160/c1）",
        ))
    advice = _delta_advice(delta, findings_list)
    inserted = _delta_inserts(delta, downstream_drawings, findings_list)
    payload = {
        "to_state": to_state,
        "provable": provable,
        "gap_count": len([item for item in gap_items if isinstance(item, Mapping)]),
        "drawing_advice": advice,
        "inserted": inserted,
    }
    return _result(findings_list, payload)


# --------------------------------------------------------------------------- #
# 图纸四问与逐 AC 可验证性（REQ-136 / AC-161）
# --------------------------------------------------------------------------- #


_DRAWING_CONTRACT = re.compile(r"codist/drawing@(?P<version>[0-9]+)\Z")


def drawing_schema_version(drawing: Any) -> int:
    """**原图契约**版本（``codist/drawing@N``）；认不出返回 0。

    注册产物是 ``codist/drawing-json@1``（不含原图契约版本，见
    ``src/codist/drawing.py`` 的注释）：把产物格式误当成契约版本会让 @7 图错误享受
    “存量 @6 记债”豁免。这里只认 ``codist/drawing@N``，其余一律 0（调用方
    fail-closed）。
    """
    value = drawing.get("schema") if isinstance(drawing, Mapping) else None
    if not isinstance(value, str):
        return 0
    match = _DRAWING_CONTRACT.fullmatch(value.strip())
    return int(match.group("version")) if match else 0


def _check_arch_conformance(
    drawing: Any, arch: Any, findings_list: list[dict[str, str]],
) -> None:
    """图纸声明的模块/分层必须落在当前 ARCH 的模块/层集合里。"""
    architecture = drawing.get("architecture") if isinstance(drawing, Mapping) else None
    architecture = architecture if isinstance(architecture, Mapping) else {}
    modules = [
        item for item in architecture.get("modules") or [] if isinstance(item, Mapping)
    ]
    arch_modules = {
        item.get("id"): item for item in (arch or {}).get("modules") or []
        if isinstance(item, Mapping) and isinstance(item.get("id"), str)
    }
    arch_layers = {
        item.get("id") for item in (arch or {}).get("layers") or []
        if isinstance(item, Mapping) and isinstance(item.get("id"), str)
    }
    if modules and not arch_modules and isinstance(arch, Mapping):
        findings_list.append(finding(
            "E_RUBRIC_DRAWING_ARCH", "/architecture/modules",
            "当前 ARCH 没声明任何模块：图纸的模块/分层无从对齐，先补 ARCH 再评审",
        ))
        return
    for index, module in enumerate(modules):
        name = module.get("id")
        if isinstance(name, str) and arch_modules and name not in arch_modules:
            findings_list.append(finding(
                "E_RUBRIC_DRAWING_ARCH", f"/architecture/modules/{index}",
                f"模块 {name!r} 不在当前 ARCH 的模块表里（{sorted(arch_modules)}）："
                "图纸不得自造 ARCH 没声明的模块（AC-161/c4）",
            ))
            continue
        layer = module.get("layer")
        if isinstance(layer, str) and arch_layers and layer not in arch_layers:
            findings_list.append(finding(
                "E_RUBRIC_DRAWING_ARCH", f"/architecture/modules/{index}/layer",
                f"模块 {name!r} 的分层 {layer!r} 不在当前 ARCH 的层集合里"
                f"（{sorted(arch_layers)}）：违背分层就是架构崩塌的前兆",
            ))
            continue
        # 层名合法还不够：必须与 ARCH 给该模块的层归属一致（层名存在但归属错也是违背）。
        authoritative = arch_modules.get(name) if isinstance(name, str) else None
        if isinstance(layer, str) and isinstance(authoritative, Mapping):
            expected_layer = authoritative.get("layer")
            if isinstance(expected_layer, str) and layer != expected_layer:
                findings_list.append(finding(
                    "E_RUBRIC_DRAWING_ARCH", f"/architecture/modules/{index}/layer",
                    f"模块 {name!r} 在图纸里归到 {layer!r}，ARCH 里归到 "
                    f"{expected_layer!r}：层归属必须与 ARCH 一致（AC-161/c4）",
                ))
        declared_component = module.get("component")
        expected_component = (
            authoritative.get("component") if isinstance(authoritative, Mapping) else None
        )
        if (
            isinstance(declared_component, str)
            and isinstance(expected_component, str)
            and declared_component != expected_component
        ):
            findings_list.append(finding(
                "E_RUBRIC_DRAWING_ARCH", f"/architecture/modules/{index}/component",
                f"模块 {name!r} 在图纸里归到组件 {declared_component!r}，ARCH 里归到 "
                f"{expected_component!r}：组件归属必须与 ARCH 一致（AC-161/c4）",
            ))


def _check_ac_verdicts(
    report: Any, ac_refs: Iterable[str], findings_list: list[dict[str, str]],
) -> tuple[list[str], list[str]]:
    expected = [item for item in ac_refs or () if isinstance(item, str)]
    value = _rubric_section(report).get("ac_verdicts")
    verdicts = value if isinstance(value, Mapping) else {}
    covered: list[str] = []
    alternatives: list[str] = []
    for ac in expected:
        entry = verdicts.get(ac)
        if not isinstance(entry, Mapping):
            findings_list.append(finding(
                "E_RUBRIC_DRAWING_AC_UNCOVERED", f"/rubric/ac_verdicts/{ac}",
                f"AC {ac} 没有被 ac_verdicts 覆盖：scope 里的每条 AC 都要逐条判"
                "（AC-161/c1）",
            ))
            continue
        verdict = entry.get("verdict")
        if verdict not in AC_VERDICTS:
            findings_list.append(finding(
                "E_RUBRIC_DRAWING_AC_VERDICT", f"/rubric/ac_verdicts/{ac}/verdict",
                f"{ac} 的 verdict={verdict!r}：闭集是 {AC_VERDICTS}",
            ))
            continue
        check_evidence(
            findings_list, f"/rubric/ac_verdicts/{ac}/evidence", entry.get("evidence"),
            ("ac", "task", "anchor", "req"),
        )
        covered.append(ac)
        if verdict in ("weak", "unverifiable"):
            alternative = entry.get("alternative")
            if not isinstance(alternative, str) or not alternative.strip():
                findings_list.append(finding(
                    "E_RUBRIC_DRAWING_AC_ALTERNATIVE", f"/rubric/ac_verdicts/{ac}/alternative",
                    f"AC {ac} 判为 {verdict}：必须给替代验证方式（命令/文件/人工 "
                    "why+judge+due），判不了也要说清怎么判（AC-161/c2）",
                ))
            else:
                alternatives.append(ac)
    return covered, alternatives


def _n4_findings(report: Any) -> list[str]:
    """N4（无实现沙箱）：显式 requires 标记或“AST/运行证据”措辞都算越界。"""
    grabbed: list[str] = []
    for index, item in enumerate(_report_findings(report)):
        requires = item.get("requires")
        if isinstance(requires, str) and requires.lower() in ("ast", "runtime"):
            grabbed.append(f"/findings/{index}/requires:{requires}")
            continue
        message = item.get("message")
        text = message.lower() if isinstance(message, str) else ""
        hits = [marker for marker in SANDBOX_MARKERS if marker in text]
        if hits:
            grabbed.append(f"/findings/{index}/message:{','.join(hits)}")
    for question_id, answer in _answers(report).items():
        requires = answer.get("requires") if isinstance(answer, Mapping) else None
        if isinstance(requires, str) and requires.lower() in ("ast", "runtime"):
            grabbed.append(f"/rubric/questions/{question_id}/requires:{requires}")
    return grabbed


def drawing_four(
    report: Any,
    drawing: Any = None,
    *,
    ac_refs: Iterable[str] = (),
    sandbox: bool = False,
    arch: Any = None,
) -> dict[str, Any]:
    """图纸四问：声明完整性、逐 AC 覆盖、替代验证、N4 边界、ARCH 对齐、@6 记债。

    ``sandbox=False``（N4）时**只判声明完整性与可解析性**：findings 里出现
    ``requires=ast|runtime`` 或“AST 解析/运行证据”措辞即拒——不得要求运行证据。
    存量 ``@6`` 图：只记 P2 债（owner + 到期），不回溯判红。``drawing`` 必须是
    **原图契约块**（``codist/drawing@N``）：传注册产物（``codist/drawing-json@1``）
    时版本不可确定，按 ``E_RUBRIC_FACTS_UNREADABLE`` fail-closed，不享受存量豁免。
    """
    findings_list: list[dict[str, str]] = _scope_gate(report, "drawing", None)
    version = drawing_schema_version(drawing) if drawing is not None else 0
    supplied = drawing is not None
    legacy = False
    if supplied and version == 0:
        findings_list.append(finding(
            "E_RUBRIC_FACTS_UNREADABLE", "/schema",
            "图纸契约版本不可确定：只认原图契约 `codist/drawing@N`；注册产物 "
            "`codist/drawing-json@1` 不含原图版本，不得据此享受 @6 存量豁免。"
            "请传原图机器块",
        ))
    elif supplied:
        legacy = version < 7
    answers = _answers(report)
    findings_by_code = {
        item.get("code") for item in _report_findings(report)
    }
    for question in DRAWING_QUESTIONS:
        answer = _check_question(answers, question, findings_list)
        if answer is None:
            continue
        if (
            answer.get("verdict") == "finding"
            and question.code not in findings_by_code
        ):
            findings_list.append(finding(
                "E_RUBRIC_ANSWER_UNBOUND",
                f"/rubric/questions/{question.id}/verdict",
                f"{question.id} 判为 finding，但报告 findings 里没有 {question.code}："
                "判级与 finding 只能有一处（补 finding 或改 verdict）",
            ))
        if question.id == "drawing-four#2":
            wiring = answer.get("wiring")
            if not isinstance(wiring, str) or not wiring.strip():
                findings_list.append(finding(
                    "E_RUBRIC_DRAWING_SOLVES", "/rubric/questions/drawing-four#2/wiring",
                    "题 2 只答了“需求能解决”，没写接线层怎么验证：补 wiring"
                    "（entrypoint invoke/e2e 或真实测试目标）（AC-161/c5）",
                ))
        if question.id == "drawing-four#4":
            tasks = answer.get("tasks")
            if not isinstance(tasks, list) or not tasks:
                findings_list.append(finding(
                    "E_RUBRIC_DRAWING_TASKS", "/rubric/questions/drawing-four#4/tasks",
                    "题 4 没判任务划分：补 tasks（任务 id 顺序）与单任务预算判据",
                ))
    covered, alternatives = _check_ac_verdicts(report, ac_refs, findings_list)
    if drawing is not None and arch is not None:
        _check_arch_conformance(drawing, arch, findings_list)
    n4 = [] if sandbox else _n4_findings(report)
    for marker in n4:
        findings_list.append(finding(
            "E_RUBRIC_DRAWING_N4_EVIDENCE", marker.split(":", 1)[0],
            f"无实现沙箱（N4）却要求 AST/运行证据（{marker}）：只判声明完整性与"
            "可解析性，不得要求 AST 或运行证据（AC-161/c3）",
        ))
    if legacy:
        findings_list = [
            dict(item, severity="P2") if item["severity"] == "block" else item
            for item in findings_list
        ]
        findings_list.append(finding(
            "E_RUBRIC_DRAWING_LEGACY", "/schema",
            f"图纸契约是 @{version}（生效点是 @7）：存量图只记债不回溯判红，"
            "升版后按四问重判",
            severity="P2",
        ))
    payload = {
        "questions": [question.id for question in DRAWING_QUESTIONS],
        "ac_refs": [item for item in ac_refs or () if isinstance(item, str)],
        "covered": covered,
        "alternatives": alternatives,
        "sandbox": sandbox,
        "legacy": bool(legacy),
        "n4": n4,
    }
    return _result(findings_list, payload)
