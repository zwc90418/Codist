"""A2 施工辅助：条款级判定原型（先出统计与诊断，不写交付文件）。

判定不是把节级 verdict 复制到条款：每个条款先按来源形态（标题/表头/表格数据/
列表/规范句）与正文语义（规范/决策/背景/历史/索引）分类，再按 PRD source_refs
反查候选 REQ。节级旧判定只作为线索与 diff 统计，不作为结论。
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from codist import anchor_claims, claims_store

ROOT = Path(".")
PROJECT = ROOT / "reqdiscuss/codist"
OLD = json.loads((PROJECT / "claims.json").read_text(encoding="utf-8"))["claims"]
COVERAGE = json.loads((PROJECT / "coverage.json").read_text(encoding="utf-8"))["anchors"]
BLOCK = json.loads((ROOT / "prd/PRD-0001.rev17.json").read_text(encoding="utf-8"))["machine"]
REQ_IDS = [item["req_id"] for item in BLOCK["requirements"]]
REQ_STATEMENT = {item["req_id"]: item.get("statement", "") for item in BLOCK["requirements"]}
REVERSE: dict[str, list[str]] = defaultdict(list)
for item in BLOCK["requirements"]:
    for ref in item.get("source_refs") or []:
        REVERSE[ref].append(item["req_id"])

NORMATIVE = ("必须", "不得", "一律", "至少", "最多", "才算", "禁止", "不许", "只能")
DECISION = (
    "决定", "规则", "要求", "允许", "新增", "不新增", "改为", "改成", "只",
    "每", "所有", "统一", "需要", "应当", "一旦", "任何", "凡", "不设", "不进",
    "不入", "不回写", "不落盘", "不能", "不可", "只读", "只写", "仅", "至多",
    "≤", "≥", "增加", "删掉", "删除", "必须",
)
CONTEXT_LOOSE = (
    "现状", "理由", "原因", "背景", "收益", "影响", "变更", "日期", "历史", "原文",
    "事实", "核实", "案例", "样例", "示例", "当前", "今天", "2026-", "上一稿",
    "这一条", "这条", "这不是", "它是", "已定的部分", "建议", "编号", "归属",
    "重访", "缺口", "起因", "选项", "落点", "前提", "动机",
)
CONTEXT_STRICT = (
    "问题", "现象", "为什么", "说明", "记录", "证据", "参考", "注意", "本题",
    "本轮", "这次", "上一", "下一", "后续", "边界", "未决", "待定",
)
META_HEADERS = (
    ("日期", "变更"),
    ("项", "rev"),
    ("指标", "p50"),
    ("锚点", "落点"),
    ("现状", "计划"),
)
OUT_TITLE = (
    "背景", "原始诉求", "变更记录", "待确认", "明确不做", "不做与暂缓",
    "取舍与索引", "落点", "计数与影响", "裁决总表", "评审事实", "讨论结论",
)

# 节级覆盖：问题分析/历史决策/过程记录不是需求；条文在别节或已被后续需求取代。
SECTION_OVERRIDE: dict[str, dict] = {
    "codist/2026-10-21-repair#02": {"mode": "out", "reason": "缺口分析：描述入口/差集/分工/上限的缺失，需求在 #04–#06 与 REQ-38"},
    "codist/2026-10-21-scope-drift#02": {"mode": "out", "reason": "三把锁是问题分析，需求在 #03/#04/#08 与 REQ-35/36/39"},
    "codist/2026-10-21-repair#06": {"mode": "out", "reason": "未签署的提案；现行规则在 REQ-38/39，且与 REQ-34 的冻结规则冲突"},
    "codist/2026-10-21-scope-drift#06": {"mode": "out", "reason": "讨论修订意见，结论已并入 REQ-35"},
    "codist/2026-10-21-scope-drift#07": {"mode": "out", "reason": "讨论修订意见，结论已并入 REQ-35"},
    "codist/2026-10-21-rulings#12": {"mode": "out", "reason": "取舍讨论，结论已落入 REQ-30"},
    "codist/REQUIREMENTS.draft#15": {"mode": "out", "reason": "已定表是历史决策记录；对应需求见 REQ-01/05/20/37"},
    "codist/2026-10-22-drawing-refine#01": {"mode": "out", "reason": "结论摘要，具体需求在 REQ-43/REQ-81"},
    "codist/2026-11-04-multihop#02": {"mode": "prd", "target": "REQ-90"},
}
# 条款级覆盖：节内个别条款与节级结论不同，逐条给出理由。
CLAIM_OVERRIDE: dict[str, dict] = {
    # decisions#04：同一节裁决了七件事，分别落在不同 REQ。
    "codist/2026-10-21-decisions#04#c01": {"verdict": "prd", "target": "REQ-33",
        "note": "进度报告不保留快照时间行"},
    "codist/2026-10-21-decisions#04#c02": {"verdict": "out_of_scope",
        "reason": "元规则：AGENTS.md 不是需求源；其可执行部分由 REQ-29 的规则注入承载，不单列 REQ"},
    "codist/2026-10-21-decisions#04#c03": {"verdict": "prd", "target": "REQ-81",
        "note": "L2 双盲抽取纳入第一个里程碑"},
    "codist/2026-10-21-decisions#04#c04": {"verdict": "prd", "target": "REQ-28",
        "note": "undecided[] 进 PRD schema 并与账本集合严格相等"},
    "codist/2026-10-21-decisions#04#c05": {"verdict": "prd", "target": "REQ-33",
        "note": "进度报告放入第一个里程碑"},
    "codist/2026-10-21-decisions#04#c06": {"verdict": "prd", "target": "REQ-08",
        "note": "tick 2 s / 心跳 5 s 保持"},
    "codist/2026-10-21-decisions#04#c07": {"verdict": "prd", "target": "REQ-08",
        "note": "一个 tick 只推进一步"},
    # requirement-consistency：两条规则分别对应 REQ-52 / REQ-53。
    "codist/2026-10-22-requirement-consistency#02#c01": {"verdict": "prd", "target": "REQ-52"},
    "codist/2026-10-22-requirement-consistency#02#c02": {"verdict": "prd", "target": "REQ-53"},
    "codist/2026-10-22-requirement-consistency#03#c01": {"verdict": "prd", "target": "REQ-52",
        "note": "两条检查都只 warning，这里归到闭集规则一条"},
    "codist/2026-10-22-requirement-consistency#04#c01": {"verdict": "prd", "target": "REQ-52"},
    "codist/2026-10-22-requirement-consistency#04#c02": {"verdict": "prd", "target": "REQ-52"},
    "codist/2026-10-22-requirement-consistency#04#c03": {"verdict": "out_of_scope",
        "reason": "落点索引：一条条款同时点名 REQ-52 与 REQ-53，不能回指唯一 REQ"},
    # 被后续需求取代的历史条款。
    "codist/REQUIREMENTS.draft#11#c10": {"verdict": "out_of_scope",
        "reason": "被 REQ-49 取代：不引入启动器；解释器由 {python} 在运行时替换"},
    "codist/REQUIREMENTS.draft#11#c15": {"verdict": "out_of_scope",
        "reason": "被 REQ-49 取代：不搞 bin/codist 启动器，改用 pip install -e ."},
    "codist/REQUIREMENTS.draft#11#c12": {"verdict": "prd", "target": "REQ-55",
        "note": "DSH 端点不写死归 DSH 通道需求"},
    "codist/2026-10-21-repair#03#c01": {"verdict": "out_of_scope",
        "reason": "事实陈述：现有版本规则只到最大 revision+1 与同版本不可改，不是新需求"},
    "codist/2026-10-23-closure#20#c04": {"verdict": "out_of_scope",
        "reason": "被 #21 的写权裁决取代：写权只按模块 path_prefix + modules 声明，authority_of 只作引用"},
    "codist/2026-10-23-closure#21#c01": {"verdict": "out_of_scope",
        "reason": "缺口描述：AC-78 原文把符号也算写权来源；裁决在 #21#c03 与 REQ-61"},
    "codist/2026-10-23-closure#21#c02": {"verdict": "out_of_scope",
        "reason": "选项比较：不是需求；裁决在 #21#c03 与 REQ-61"},
    "codist/2026-10-23-closure#22#c01": {"verdict": "out_of_scope",
        "reason": "缺口描述：AC-02/AC-61 的延后问题；裁决在 #22#c03 与 REQ-56"},
    "codist/2026-10-23-closure#22#c02": {"verdict": "out_of_scope",
        "reason": "选项比较：不是需求；裁决在 #22#c03 与 REQ-56"},
    "codist/REQUIREMENTS.draft#18#c06": {"verdict": "out_of_scope",
        "reason": "被现行 REQ-19 取代：通道隔离只是建议，不强制"},
    "codist/REQUIREMENTS.draft#18#c07": {"verdict": "out_of_scope",
        "reason": "理由：默认 upheld 的取舍；规则在 #18#c04 与 #18#c08"},
    "codist/2026-10-21-supervisor#04#c05": {"verdict": "prd", "target": "REQ-19",
        "note": "争议流程有效；‘通道必须不同’部分被 REQ-19 的‘建议’取代"},
    "codist/2026-10-21-supervisor#04#c07": {"verdict": "prd", "target": "REQ-08",
        "note": "tick 2 s / 心跳 5 s 归 REQ-08"},
    "codist/2026-10-21-supervisor#04#c10": {"verdict": "prd", "target": "REQ-19",
        "note": "通道隔离不强制归 REQ-19 的建议口径"},
    "codist/REQUIREMENTS.draft#11#c10": {"verdict": "prd", "target": "REQ-05",
        "note": "启动器部分与 REQ-49 冲突；{python} 替换/CODIST_PYTHON/哈希只存占位符仍归 REQ-05，冲突留 PRD 修订"},
    "codist/2026-11-02-prd-validation#03#c08": {"verdict": "prd", "target": "REQ-72",
        "note": "评审 sidecar 的字段在 REQ-72 接管时必须保留"},
    "codist/2026-11-01-m2-executability#11#c01": {"verdict": "prd", "target": "REQ-72",
        "note": "制品评审的主节；标题 fallback，body_digest 绑定整节正文"},
    "codist/2026-11-04-multihop#02#c07": {"verdict": "out_of_scope",
        "reason": "任务边界：本轮只写 6 override + 6 validated + 1 重收口，不是产品需求"},
    # 在“评审事实/明确不做”节里真正带规范词的条款，逐条提升。
    "codist/2026-11-02-architecture#02#c04": {"verdict": "prd", "target": "REQ-83",
        "note": "没有代码/迁移证据的现状断言必须拒绝，是 REQ-83 的规范句"},
    "codist/2026-11-02-prd-validation#10#c05": {"verdict": "prd", "target": "REQ-76",
        "note": "不做一次性全量豁免，是 REQ-76 棘轮条款的反面表述"},
    "codist/2026-11-02-prd-validation#01#c09": {"verdict": "out_of_scope",
        "reason": "不属于 PRD 需求：仓库组织约定已由 AGENTS.md 承载，PRD 只写产品能力"},
    "codist/REQUIREMENTS.draft#19#c02": {"verdict": "prd", "target": "REQ-15",
        "note": "p0 分级与阻塞语义归 REQ-15"},
    "codist/REQUIREMENTS.draft#19#c03": {"verdict": "prd", "target": "REQ-15",
        "note": "p1 分级与阻塞语义归 REQ-15"},
    "codist/REQUIREMENTS.draft#19#c04": {"verdict": "prd", "target": "REQ-18",
        "note": "p2 的收口债务归 REQ-18"},
    "codist/REQUIREMENTS.draft#19#c05": {"verdict": "prd", "target": "REQ-18",
        "note": "p3 的归档/可选派工归 REQ-18"},
    "codist/REQUIREMENTS.draft#19#c06": {"verdict": "prd", "target": "REQ-15",
        "note": "四级 findings 的阻塞口径归 REQ-15"},
    "codist/REQUIREMENTS.draft#17#c09": {"verdict": "out_of_scope",
        "reason": "待确认问题：R4 的 drawing_fix 边界；结论已在 REQ-19 的争议流程与 REQ-38 的 repair 入口"},
    "codist/2026-10-23-closure#12#c04": {"verdict": "out_of_scope",
        "reason": "待确认项：凭据探测是否并入 doctor，结论见 #18#c05 与 REQ-59"},
    "codist/2026-10-23-closure#17#c03": {"verdict": "out_of_scope",
        "reason": "未决项：created_by 语义，结论见 #17#c05 与 REQ-58"},
    "codist/2026-10-23-closure#18#c03": {"verdict": "out_of_scope",
        "reason": "未决项：doctor 是否探测凭据，结论见 #18#c05 与 REQ-59"},
    "codist/2026-10-23-closure#16#c04": {"verdict": "out_of_scope",
        "reason": "历史事故记录，作为 REQ-60 的证据，不是需求"},
    "codist/FLOW.draft#02#c06": {"verdict": "out_of_scope",
        "reason": "历史对照：上一代把 blocked 也叫 BLOCKED，是错误做法；现行定义在 #02#c04 与 REQ-06"},
    "codist/FLOW.draft#06#c06": {"verdict": "out_of_scope",
        "reason": "被 REQ-39 取代：K 轮不收敛不再自动插 repair，而是 BLOCK_AMEND_BUDGET 阻塞"},
    "codist/FLOW.draft#09#c08": {"verdict": "out_of_scope",
        "reason": "被 REQ-38/39 取代：修复路径用 BLOCK_AMEND_BUDGET，不再自动插 repair"},
    "codist/FLOW.draft#10#c03": {"verdict": "out_of_scope",
        "reason": "旧 block 码 BLOCK_SCOPE_CHANGE，被 REQ-39 的 BLOCK_AMEND_BUDGET 取代"},
    "codist/DRAWING.draft#08#c07": {"verdict": "out_of_scope",
        "reason": "被 REQ-42 取代：prerequisite 只允许 prd_registered / task_accepted / milestone_confirmed"},
    "codist/FLOW.draft#15#c03": {"verdict": "out_of_scope",
        "reason": "被 REQ-06 修正：六个非终态各有出口，两个终态由进入条件保证"},
    "codist/FLOW.draft#01#c01": {"verdict": "prd", "target": "REQ-07",
        "note": "blocked 不是失败，归 REQ-07 的失败分档"},
    "codist/DRAWING.draft#09#c20": {"verdict": "prd", "target": "REQ-05",
        "note": "命令可移植性归 REQ-05，不归任务交付物字段"},
    "codist/2026-10-21-rule-injection#05#c04": {"verdict": "prd", "target": "REQ-29",
        "note": "注入失败阻塞开工，是 REQ-29 的规范句"},
    "codist/2026-10-23-closure#15#c06": {"verdict": "prd", "target": "REQ-60",
        "note": "REQ-60 的落点规则：锚点基线、retired[]"},
    "codist/REVIEW.draft#10#c11": {"verdict": "out_of_scope",
        "reason": "理由：为什么拿不准要判高；规则在 #10#c04 与 REQ-15"},
    "codist/2026-10-23-closure#04#c01": {"verdict": "out_of_scope",
        "reason": "历史现象：完成没有事实源；规则在 #04#c02 与 REQ-56"},
    "codist/REQUIREMENTS.draft#09#c16": {"verdict": "out_of_scope",
        "reason": "成本项暂缓，不属于 REQ-09 的已承诺范围"},
    "codist/2026-10-21-rulings#11#c01": {"verdict": "out_of_scope",
        "reason": "被 REQ-35 的 scope 变更裁决取代；已受理任务冻结归 REQ-34"},
    "codist/REQUIREMENTS.draft#04#c04": {"verdict": "out_of_scope",
        "reason": "被 skip.md#13 修正：六个非终态各有出口，两个终态由进入条件保证"},
    "codist/2026-10-21-progress-report#04#c07": {"verdict": "out_of_scope",
        "reason": "被 REQ-20 取代：plan.milestones.json 是校验器产物，不是人工维护输入"},
    "codist/REQUIREMENTS.draft#04#c08": {"verdict": "out_of_scope",
        "reason": "串联的附带收益是理由，不是需求"},
    "codist/2026-10-21-scope-drift#04#c01": {"verdict": "out_of_scope",
        "reason": "改现行图的代价分析是理由，需求在 #04#c03 与 REQ-36"},
    "codist/2026-10-21-scope-drift#03#c01": {"verdict": "prd", "target": "REQ-34",
        "note": "已受理任务 id/traces/断言/证据冻结归 REQ-34；#c02 的 scope 覆盖归 REQ-35"},
    "codist/2026-10-21-milestones#06#c03": {"verdict": "prd", "target": "REQ-20",
        "note": "milestone 必须来自已注册划分，是 REQ-20 的规范句"},
    "codist/2026-10-22-review-round2#03#c01": {"verdict": "out_of_scope",
        "reason": "理由：为什么 system.recovered 的作者是工具；规则在 #03#c03 与 REQ-48"},
    "codist/2026-10-22-review-round2#03#c02": {"verdict": "out_of_scope",
        "reason": "理由：下放会造成审计混账；规则在 #03#c03 与 REQ-48"},
    "codist/2026-10-22-review-round2#03#c04": {"verdict": "out_of_scope",
        "reason": "理由：可追责性没有损失；规则在 #03#c03 与 REQ-48"},
    "codist/2026-11-01-glossary#01#c02": {"verdict": "prd", "target": "REQ-41",
        "note": "glossary[] 进 PRD 机器块，是 REQ-41 的规范句"},
    # 待确认/过程问题不是需求：结论已在后续已确认节里定稿。
    "codist/2026-10-21-decisions#05#c01": {"verdict": "out_of_scope",
        "reason": "待确认问题：争议流程第二步由谁做，结论见 2026-10-21-supervisor#04 与 REQ-11"},
    "codist/2026-10-21-supervisor#05#c02": {"verdict": "out_of_scope",
        "reason": "待确认问题：判断落账粒度，结论由 REQ-11 的三层落账承载"},
    "codist/2026-10-21-traceability#05#c04": {"verdict": "out_of_scope",
        "reason": "待确认问题：能否接受语义误读，结论由 REQ-81 的独立抽取复核承载"},
    "codist/FLOW.draft#19#c01": {"verdict": "out_of_scope",
        "reason": "待确认问题：7 个 block 码是否漏场景，结论由 REQ-07 的闭集承载"},
    "codist/2026-11-04-multihop#02#c05": {"verdict": "out_of_scope",
        "reason": "任务边界：五张图升 @5 是执行动作，不是 REQ-90 的产品需求"},
    "codist/2026-11-04-multihop#02#c06": {"verdict": "out_of_scope",
        "reason": "任务边界：M2 重收口是执行动作，不是 REQ-90 的产品需求"},
}
# 代码表节：表头是元数据，数据行定义错误码闭集，全部回指 REQ-25。
CODE_TABLE_SECTIONS = {
    f"codist/DRAWING.draft#{index:02d}" for index in range(18, 27)
}


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\s，。；：、（）()\[\]`*_#|]", "", text)
    return {clean[i:i + 2] for i in range(len(clean) - 1)}


def target_score(text: str, req: str) -> float:
    a, b = bigrams(text), bigrams(REQ_STATEMENT.get(req, ""))
    if not a or not b:
        return 0.0
    return len(a & b) / math.sqrt(len(a) * len(b))


def old_entry(anchor: str) -> dict:
    for key, entry in OLD.items():
        if key.split("#c")[0] == anchor:
            return entry
    return {}


def resolve_old_target(anchor: str, seen: set[str] | None = None) -> str | None:
    seen = seen or set()
    if anchor in seen:
        return None
    seen.add(anchor)
    entry = old_entry(anchor)
    target = entry.get("target")
    if entry.get("verdict") == "prd" and isinstance(target, str) and target in REQ_STATEMENT:
        return target
    if entry.get("verdict") == "merged" and isinstance(target, str):
        return resolve_old_target(target.split("#c")[0], seen)
    return None


def is_out_title(title: str) -> bool:
    clean = re.sub(r"^\d+[.、\s]*", "", title).strip()
    if clean in OUT_TITLE:
        return True
    return any(clean.startswith(f"{word}：") or clean.startswith(f"{word} ")
               for word in OUT_TITLE)


def section_mode(anchor: str, title: str, old_verdict: str) -> str:
    override = SECTION_OVERRIDE.get(anchor)
    if override:
        return override["mode"]
    if is_out_title(title):
        return "out"
    if old_verdict == "merged":
        return "merged"
    if old_verdict == "out_of_scope":
        return "out"
    return "prd"


def is_meta_header(text: str) -> bool:
    return any(all(word in text for word in pair) for pair in META_HEADERS)


def context_start(text: str) -> bool:
    plain = text.strip()
    for word in CONTEXT_LOOSE:
        if plain.startswith(word):
            return True
    for word in CONTEXT_STRICT:
        if not plain.startswith(word):
            continue
        rest = plain[len(word):]
        if not rest or rest[0] in "：:，,。.；;（( ":
            return True
    return False


def clause_shapes(text: str) -> tuple[bool, bool]:
    """返回 (是否强背景, 是否强规范/决策)。"""
    plain = text.strip()
    return context_start(plain), any(word in plain for word in NORMATIVE) or plain.startswith(DECISION)


def choose_target(anchor: str, text: str) -> str | None:
    candidates = list(dict.fromkeys(REVERSE.get(anchor, [])))
    old_target = resolve_old_target(anchor)
    if old_target and old_target not in candidates:
        candidates.append(old_target)
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    old = old_entry(anchor).get("target")
    ranked = sorted(candidates, key=lambda req: (-target_score(text, req), req != old, req))
    return ranked[0]


def table_maps(body: list[tuple[int, str]]) -> tuple[set[int], dict[int, str], dict[int, str]]:
    header_lines: set[int] = set()
    row_header: dict[int, str] = {}
    origins: dict[int, str] = {}
    current: str | None = None
    for pos, (line, content) in enumerate(body):
        if anchor_claims.BULLET.match(content):
            origins[line] = "bullet"
        elif anchor_claims.TABLE.match(content):
            origins[line] = "table"
        else:
            origins[line] = "sentence"
        if anchor_claims.TABLE.match(content):
            nxt = body[pos + 1][1] if pos + 1 < len(body) else ""
            if "-" in nxt and set(nxt.replace("|", "").strip()) <= set("-: "):
                current = content
                header_lines.add(line)
            elif current is not None:
                row_header[line] = current
        else:
            current = None
    return header_lines, row_header, origins


def build() -> dict:
    documents = claims_store.document_claims(PROJECT)
    section_meta: dict[str, dict] = {}
    for path in sorted(PROJECT.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for index, section in enumerate(anchor_claims._sections(text), 1):
            anchor = f"codist/{path.stem}#{index:02d}"
            header_lines, row_header, origins = table_maps(section["body"])
            section_meta[anchor] = {
                "title": str(section["title"]), "line": section["line"],
                "header_lines": header_lines, "row_header": row_header,
                "origins": origins,
            }
    result: dict[str, dict] = {}
    diagnostics = {"promotions": [], "demotions": [], "no_target": [], "multi": []}
    for item in documents:
        anchor = item["anchor"]
        meta = section_meta[anchor]
        entry = OLD[item["id"]]
        old_verdict = entry.get("verdict")
        old_target = entry.get("target")
        mode = section_mode(anchor, meta["title"], old_verdict)
        text = item["text"]
        heading = bool(item.get("empty")) or item["line"] == meta["line"]
        header = item["line"] in meta["header_lines"]
        table_header = meta["row_header"].get(item["line"])
        table_row = table_header is not None
        context, strong = clause_shapes(text)
        plain = text.strip()
        decision_start = plain.startswith(DECISION)
        target = choose_target(anchor, text)
        verdict = "out_of_scope"
        reason = ""
        basis = "section"
        note = ""
        if heading:
            reason = "节标题，非规范条款"
            kind = "heading"
        elif header:
            reason = "表格表头，不承载独立判定"
            kind = "table_header"
        elif table_row and is_meta_header(table_header):
            reason = "统计/历史/索引表的数据行，不承载需求"
            kind = "table_row"
        elif mode == "prd":
            kind = "table_row" if table_row else meta["origins"].get(item["line"], "sentence")
            if table_row:
                # 已判定为 prd 的节里，非元数据表的数据行默认是规则行；不能因为
                # 行首是“事实/证据/原文”就降级为背景。
                verdict = "prd"
                basis = "clause"
            elif context and not decision_start:
                reason = "背景/理由/现状等叙述，不构成独立需求"
            else:
                verdict = "prd"
                basis = "clause"
        elif mode == "merged":
            kind = "table_row" if table_row else meta["origins"].get(item["line"], "sentence")
            code_table = anchor in CODE_TABLE_SECTIONS and table_row
            if code_table or (strong and target and (decision_start or not context)):
                verdict = "prd"
                basis = "clause"
                diagnostics["promotions"].append(item["id"])
            else:
                reason = f"并入 {entry.get('target')}，本节是讨论/索引，不是独立需求"
        else:  # out
            kind = "table_row" if table_row else meta["origins"].get(item["line"], "sentence")
            reason = COVERAGE.get(anchor, {}).get("reason") or "背景/过程记录，不构成需求"
            if strong and target and anchor not in SECTION_OVERRIDE and (decision_start or not context):
                verdict = "prd"
                basis = "clause"
                diagnostics["promotions"].append(item["id"])
        # 节级覆盖优先于上面的推断。
        section_override = SECTION_OVERRIDE.get(anchor)
        if section_override and "reason" in section_override and not heading and not header:
            if section_override["mode"] == "out":
                verdict, basis, reason = "out_of_scope", "section", section_override["reason"]
        claim_override = CLAIM_OVERRIDE.get(item["id"])
        if claim_override:
            verdict = claim_override["verdict"]
            basis = "clause"
            target = claim_override.get("target") if verdict == "prd" else None
            reason = claim_override.get("reason", "")
            note = claim_override.get("note", "")
        if verdict == "prd" and not target:
            diagnostics["no_target"].append(item["id"])
            verdict = "out_of_scope"
            reason = "规范条款但找不到可回指的 REQ；按历史讨论处理"
        if verdict == "out_of_scope" and not reason:
            reason = COVERAGE.get(anchor, {}).get("reason") or "不构成独立需求"
        if old_verdict != verdict or (verdict == "prd" and old_target != target):
            diagnostics["demotions"].append((item["id"], old_verdict, old_target, verdict, target))
        if len(REVERSE.get(anchor, [])) > 1 and verdict == "prd":
            diagnostics["multi"].append((item["id"], REVERSE[anchor], target, target_score(text, target)))
        out = {
            "verdict": verdict,
            "digest": item["digest"],
            "full_digest": item.get("full_digest", ""),
            "section_digest": item.get("section_digest", ""),
            "anchor": anchor,
            "basis": basis,
            "kind": kind,
            "text": text,
        }
        if verdict == "prd":
            out["target"] = target
            if note:
                out["note"] = note
        else:
            out["reason"] = reason
        if kind == "heading":
            out["body_digest"] = item.get("body_digest", "")
        result[item["id"]] = out
    # 标题单条节：若该节是某 REQ 的唯一来源，标题本身就是该节唯一结论。
    claimed = Counter(entry["target"] for entry in result.values() if entry["verdict"] == "prd")
    for req in REQ_IDS:
        if claimed.get(req):
            continue
        for anchor, refs in REVERSE.items():
            if req not in refs:
                continue
            ids = [key for key in result if key.split("#c")[0] == anchor]
            if len(ids) != 1 or not result[ids[0]]["text"]:
                continue
            key = ids[0]
            if result[key]["verdict"] == "out_of_scope" and old_entry(anchor).get("verdict") == "prd":
                result[key] = {
                    "verdict": "prd", "target": req, "digest": result[key]["digest"],
                    "full_digest": result[key].get("full_digest", ""),
                    "section_digest": result[key].get("section_digest", ""),
                    "anchor": anchor, "basis": "clause", "kind": "heading",
                    "body_digest": result[key].get("body_digest", ""),
                    "text": result[key]["text"],
                    "note": "节内没有三类可判条款；标题作节级判定，body_digest 绑定整节正文",
                }
                claimed[req] += 1
                break
    return {"claims": result, "diagnostics": diagnostics}


def write_proposed(built: dict) -> dict:
    claims = built["claims"]
    verdicts = Counter(entry["verdict"] for entry in claims.values())
    basis = Counter(entry["basis"] for entry in claims.values())
    kinds = Counter(entry.get("kind", "unknown") for entry in claims.values())
    changed_verdict = 0
    changed_target = 0
    promoted = 0
    promoted_merged = 0
    promoted_out = 0
    demoted = 0
    remapped = 0
    for key, entry in claims.items():
        old = OLD[key]
        if old.get("verdict") != entry["verdict"]:
            changed_verdict += 1
        if old.get("verdict") == "prd" and entry["verdict"] == "prd" and old.get("target") != entry.get("target"):
            changed_target += 1
            remapped += 1
        if old.get("verdict") != "prd" and entry["verdict"] == "prd":
            promoted += 1
            if old.get("verdict") == "merged":
                promoted_merged += 1
            elif old.get("verdict") == "out_of_scope":
                promoted_out += 1
        if old.get("verdict") == "prd" and entry["verdict"] != "prd":
            demoted += 1
    per_req = Counter(entry["target"] for entry in claims.values() if entry["verdict"] == "prd")
    stats = {
        "documents": len(list(PROJECT.glob("*.md"))),
        "clauses": len(claims),
        "verdicts": {
            "prd": verdicts.get("prd", 0),
            "to_prd": verdicts.get("to_prd", 0),
            "out_of_scope": verdicts.get("out_of_scope", 0),
            "undecided": verdicts.get("undecided", 0),
        },
        "basis": {"clause": basis.get("clause", 0), "section": basis.get("section", 0)},
        "kinds": dict(sorted(kinds.items())),
        "changed_vs_old": {
            "verdict_changed": changed_verdict,
            "target_changed": changed_target,
            "promoted_to_prd": promoted,
            "promoted_from_merged": promoted_merged,
            "promoted_from_out": promoted_out,
            "demoted_prd_to_out": demoted,
            "remapped_prd_target": remapped,
        },
        "per_requirement": {
            "claimed": len(per_req),
            "unclaimed": [req for req in REQ_IDS if not per_req.get(req)],
            "min": min(per_req.values()) if per_req else 0,
            "max": max(per_req.values()) if per_req else 0,
            "zero": [req for req in REQ_IDS if not per_req.get(req)],
        },
    }
    review_notes = [
        "标题单条节：delivery#05、drawing-refine#10、review-round2#05、m2-executability#10、m2-executability#11 "
        "没有三类可判条款（正文是整段叙述），为维持 REQ-32/46/50/71/72 覆盖保留为 prd，"
        "并用 body_digest 绑定整节正文；督导可复核或改为拆节。",
        "REQUIREMENTS#11#c15 的“入口零安装/启动器”被 REQ-49（pip install -e .、不搞启动器）取代，判 out_of_scope；"
        "同节 #c10 的 {python} 替换/CODIST_PYTHON/哈希占位符仍归 REQ-05，但与 REQ-49 的启动器裁决冲突，留 PRD 修订。",
        "requirement-consistency#04#c03 一条条款同时点名 REQ-52 与 REQ-53，按“一个条款只回指唯一 REQ”判 out_of_scope（落点索引）。",
        "prd-validation#01#c09 的“需求讨论文档统一放 reqdiscuss/<项目名>/”是仓库组织约定，已由 AGENTS.md 承载；判 out_of_scope，不属于 PRD 产品需求。",
        "prd-validation#03#c08 的“REQ-72 接管时保留 sidecar 字段”判 prd→REQ-72；它原先被“计数与影响”节整体排除。",
        "closure#20#c04 的“authority_of 符号授予写权”被 #21 的写权裁决取代，判 out_of_scope；不要把它当成 REQ-61 的有效条款。",
        "decisions#04 六条 prd 分别回指 REQ-33/81/28/33/08/08；#c02 的“AGENTS.md 不是源”是元规则，判 out_of_scope，"
        "其可执行部分由 REQ-29 的规则注入承载，不单列 REQ。",
    ]
    document = {
        "schema": claims_store.SCHEMA_V2,
        "project": "reqdiscuss/codist",
        "prd": {"path": "prd/PRD-0001.md", "revision": 17, "req_count": len(REQ_IDS)},
        "method": {
            "splitter": "codist.anchor_claims.split（##–####，列表项/表格数据行/含规范词的句子；标题单条节保留结构占位）",
            "id": "<anchor>#c<NN>：节内序号，不含行号；摘要绑定正文",
            "digest": "sha256(text.strip())[:16]（只去首尾空白，不折叠内部空白/大小写）",
            "verdicts": ["prd", "to_prd", "out_of_scope", "undecided"],
            "target": "prd/to_prd 回指唯一一条真实 REQ；out_of_scope 写理由",
        },
        "stats": stats,
        "review_notes": review_notes,
        "claims": claims,
    }
    path = ROOT / "dispatch/M3/A2/claims.proposed.json"
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
    return stats


def main() -> None:
    built = build()
    stats = write_proposed(built)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    claims = built["claims"]
    print("promotions", len(built["diagnostics"]["promotions"]))
    print("no_target", len(built["diagnostics"]["no_target"]))
    print("multi", len(built["diagnostics"]["multi"]))
    print("changed", len(built["diagnostics"]["demotions"]))
    Path("dispatch/M3/A2/tools/prototype.json").write_text(
        json.dumps(built, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
