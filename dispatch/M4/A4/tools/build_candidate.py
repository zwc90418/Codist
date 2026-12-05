"""A4 候选图纸生成器：`dispatch/M4/A4/DRW-0014.candidate.md`（codist/drawing@6）。

只写候选与 `dispatch/M4/A4/**`；不碰账本、不碰 `drawings/`、不碰已注册产物。
重复运行会按当前内容重算 `confirmation.drawing_hash`，正文说明保持同一口径。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import entry_authority  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

PRD = {
    "id": "PRD-0001",
    "rev": 19,
    "hash": "8cca728b31a0fecb08fd4f937350571430bb69eb4e004ed33e2e774d5b55ea41",
}
ARCH_PIN = {
    "arch_id": "ARCH-0001",
    "revision": 4,
    "hash": "14a5004f16b1823f39a6639d379a67d1697aa3755af0d1b0f3d02124044422a0",
}
PRD_REF = dict(PRD)
CAPABILITY = "operator@2026-11-06T00:35+08:00:authorize-M4-close#delegate-sign"
HANDOVER_REF = "dispatch/M4/A4/prompt.md#3"
CANDIDATE = "dispatch/M4/A4/DRW-0014.candidate.md"

SCOPE_REQS = ["REQ-72"] + [f"REQ-{n}" for n in range(91, 102)]
SCOPE_ACS = ["AC-91"] + [f"AC-{n}" for n in range(110, 126)]

# --------------------------------------------------------------------------- #
# 模块（id → component / layer / path_prefix / 职责）
# --------------------------------------------------------------------------- #

MODULES = [
    ("arch_schema", "spec-arch", "domain", "src/codist/arch_schema.py",
     "arch@3 机器块结构：11 个设计点、造/买七键、confirmation（代签来源）、rollback_of"),
    ("arch_model", "spec-arch", "domain", "src/codist/arch_model.py",
     "模块落在 ARCH 自己声明的层集合里（不再读全局常量）"),
    ("arch_layers", "spec-arch", "domain", "src/codist/arch_layers.py",
     "层对象数组（role/definition/depends_on/rejects）与扩展层判定"),
    ("arch_snapshot", "spec-arch", "io", "src/codist/arch_snapshot.py",
     "ARCH 内容快照、快照 sha256 校验与 arch/REGISTRY.json 重建"),
    ("arch", "gates", "cli", "src/codist/arch.py",
     "ARCH CLI：check / register / rebuild 的接线与退出码"),
    ("milestones", "gates", "service", "src/codist/milestones.py",
     "里程碑确认的 ARCH 门（注册/签字/hash 最新/hold）与规模提示"),
    ("plan_model", "plan", "domain", "src/codist/plan_model.py",
     "计划的纯派生（任务状态、里程碑行、依赖解析）"),
    ("plan", "plan", "cli", "src/codist/plan.py",
     "计划 CLI：--check / --stdout，只读派生"),
    ("arch_impact", "spec-arch", "service", "src/codist/arch_impact.py",
     "impact@1 记录、确定性 diff、四个阻塞点的单一 hold 判定与四条通道"),
    ("impact", "gates", "cli", "src/codist/impact.py",
     "影响面 CLI：status / diff / record / check"),
    ("dispatch", "dispatch", "service", "src/codist/dispatch.py",
     "派工请求的 hold 阻塞点（major 全挡；minor 只挡受影响目标）"),
    ("closure", "closure", "service", "src/codist/closure.py",
     "里程碑收口的 hold 阻塞点与证据收集"),
    ("review_placeholder", "review", "service", "src/codist/review_placeholder.py",
     "placeholder@1 形状、注册门 helper、固定提示词与唤醒"),
    ("review_debt", "review", "service", "src/codist/review_debt.py",
     "reviews/REVIEW-DEBT.json 的形状/引用/覆盖三判据"),
    ("prd", "gates", "cli", "src/codist/prd.py",
     "PRD 注册门（含评审占位门）与 CLI"),
    ("ledger_core", "ledger", "domain", "src/codist/ledger_core.py",
     "事件封套与 payload 形状校验（含 arch.registered / milestones.confirmed 新形状）"),
    ("drawing_codes", "spec-drawing", "domain", "src/codist/drawing_codes.py",
     "图纸/A​RCH 码表闭集：M4.2 新增码与 fix"),
    ("prd_revision", "spec-prd", "service", "src/codist/prd_revision.py",
     "PRD 升版影响面七类与 ARCH 过期的只读报告"),
    ("claims", "spec-sources", "cli", "src/codist/claims.py",
     "CLI: claims check --strict（来源认领一致性）"),
    ("sources", "spec-sources", "cli", "src/codist/sources.py",
     "CLI: sources check（锚点覆盖门禁）"),
    ("ledger", "ledger", "cli", "src/codist/ledger.py",
     "CLI: ledger verify --full（账本链自检）"),
    ("drawing", "gates", "cli", "src/codist/drawing.py",
     "图纸 CLI：check 的六项检查器接线与注册门"),
]

# 跨图重复声明 → 本图接收移交（模块 → 承接任务）
HANDOVER = {
    "arch_schema": "T01",
    "arch_model": "T02",
    "arch_layers": "T02",
    "arch": "T01",
    "milestones": "T03",
    "plan_model": "T03",
    "plan": "T03",
    "arch_impact": "T04",
    "impact": "T04",
    "prd_revision": "T04",
    "dispatch": "T05",
    "closure": "T05",
    "prd": "T06",
    "ledger_core": "T07",
    "drawing_codes": "T07",
    "claims": "T08",
    "sources": "T08",
}

LAYERS = [
    {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": ["service", "io", "cli"],
    },
    {
        "id": "service",
        "may_depend_on": ["domain"],
        "must_not_depend_on": ["cli"],
    },
    {
        "id": "io",
        "may_depend_on": ["domain"],
        "must_not_depend_on": ["service", "cli"],
    },
    {
        "id": "cli",
        "may_depend_on": ["service", "domain", "io"],
        "must_not_depend_on": [],
    },
]


def module_entries() -> list[dict]:
    # drawing@6 的 modules[] 是键闭集 {id, layer, path_prefix, responsibility, change_reason}：
    # ARCH 的 component 不在图纸字段里（`drawing_schema._SPECS["modules"]`），
    # 组件归属见正文 §2 的模块表（逐条与 ARCH rev4 对账）。
    return [
        {
            "id": module_id,
            "layer": layer,
            "path_prefix": path_prefix,
            "responsibility": responsibility,
            "change_reason": "M4.2 设计链契约：A2 已交付，本图以 baseline 复核并收归本图（handover）",
        }
        for module_id, component, layer, path_prefix, responsibility in MODULES
    ]


def handover_entries() -> list[dict]:
    return [
        {
            "module": module,
            "to_drawing": "DRW-0014",
            "to_task": task,
            "capability_ref": HANDOVER_REF,
        }
        for module, task in HANDOVER.items()
    ]


# --------------------------------------------------------------------------- #
# 入口（4 个新 CLI 面；e2e 必须与 invoke 同签名）
# --------------------------------------------------------------------------- #

ENTRYPOINTS = [
    {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "auth": "none",
        "invoke": "{python} -m codist.arch rebuild",
        "e2e": {"cmd": "{python} -m codist.arch rebuild", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T04",
        "auth": "none",
        "invoke": "{python} -m codist.impact status",
        "e2e": {"cmd": "{python} -m codist.impact status", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T06",
        "auth": "none",
        "invoke": "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json",
        "e2e": {
            "cmd": "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json",
            "expect_exit": 0,
        },
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T06",
        "auth": "none",
        "invoke": "{python} -m codist.review_debt check",
        "e2e": {"cmd": "{python} -m codist.review_debt check", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T01",
        "auth": "none",
        "invoke": "{python} -m codist.arch check arch/ARCH-0001.md",
        "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T03",
        "auth": "none",
        "invoke": "{python} -m codist.milestones check",
        "e2e": {"cmd": "{python} -m codist.milestones check", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T03",
        "auth": "none",
        "invoke": "{python} -m codist.plan --check",
        "e2e": {"cmd": "{python} -m codist.plan --check", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-08",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.prd_revision scan",
        "e2e": {"cmd": "{python} -m codist.prd_revision scan", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-09",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.claims check --strict",
        "e2e": {"cmd": "{python} -m codist.claims check --strict", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-10",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.sources check",
        "e2e": {"cmd": "{python} -m codist.sources check", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-11",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.ledger verify --full",
        "e2e": {"cmd": "{python} -m codist.ledger verify --full", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-12",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.drawing check --stage list drawings/DRW-0014.md",
        "e2e": {
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0014.md",
            "expect_exit": 0,
        },
        "limits": {"timeout_s": 60},
    },
    {
        "id": "EP-13",
        "kind": "cli",
        "created_by": "T08",
        "auth": "none",
        "invoke": "{python} -m codist.prd check prd/PRD-0001.md",
        "e2e": {"cmd": "{python} -m codist.prd check prd/PRD-0001.md", "expect_exit": 0},
        "limits": {"timeout_s": 60},
    },
]


def wiring_entries() -> list[dict]:
    """入口 → 模块 → 模块的有向链（无环）；``e2e`` 真跑、``negative`` 断言失败模式。

    ``negative`` 用“证明反例被拒”的测试，而不是用法错（``--bogus``）——后者在
    断线时也退同样的码，证明不了接线（DRW-0013 干跑缺口 1 的教训）。
    """
    edges = [
        # 入口 → 模块（每个新 CLI 面一条；e2e 与 invoke 同签名）
        ("W-01", "entrypoint:EP-01", "arch#main", "{python} -m codist.arch rebuild",
         "{python} -m unittest tests.test_arch_snapshot",
         "EP-01 断线时 ARCH 索引重建不再核快照，缺快照/篡改也放行"),
        ("W-02", "entrypoint:EP-05", "arch#main",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_confirmation",
         "EP-05 断线时已注册 ARCH 的正文/pin 自洽不再被校验"),
        ("W-03", "entrypoint:EP-02", "impact#main", "{python} -m codist.impact status",
         "{python} -m unittest tests.test_arch_impact",
         "EP-02 断线时影响面状态不可查询，缺记录也看不出 major"),
        ("W-04", "entrypoint:EP-03", "review_placeholder#main",
         "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json",
         "{python} -m unittest tests.test_review_placeholder",
         "EP-03 断线时占位提示词返回不到当前会话"),
        ("W-05", "entrypoint:EP-04", "review_debt#check",
         "{python} -m codist.review_debt check",
         "{python} -m unittest tests.test_review_debt",
         "EP-04 断线时债务清单的覆盖判据失效"),
        ("W-06", "entrypoint:EP-06", "milestones#main",
         "{python} -m codist.milestones check",
         "{python} -m unittest tests.test_milestone_arch_gate",
         "EP-06 断线时里程碑的 ARCH 门不再判"),
        ("W-07", "entrypoint:EP-07", "plan#main", "{python} -m codist.plan --check",
         "{python} -m unittest tests.test_plan",
         "EP-07 断线时计划派生与账本不一致也放行"),
        ("W-08", "entrypoint:EP-08", "prd_revision#main",
         "{python} -m codist.prd_revision scan",
         "{python} -m unittest tests.test_prd_revision_impact",
         "EP-08 断线时不报 PRD 升版影响面与 ARCH 过期"),
        ("W-09", "entrypoint:EP-09", "claims#main",
         "{python} -m codist.claims check --strict",
         "{python} -m unittest tests.test_claims_strict",
         "EP-09 断线时来源认领严格门不再判"),
        ("W-10", "entrypoint:EP-10", "sources#main",
         "{python} -m codist.sources check",
         "{python} -m unittest tests.test_sources",
         "EP-10 断线时锚点覆盖不足仍放行"),
        ("W-11", "entrypoint:EP-11", "ledger#main",
         "{python} -m codist.ledger verify --full",
         "{python} -m unittest tests.test_ledger",
         "EP-11 断线时账本链篡改不被发现"),
        ("W-12", "entrypoint:EP-12", "drawing#check_file",
         "{python} -m codist.drawing check --stage list drawings/DRW-0014.md",
         "{python} -m codist.drawing check --stage list "
         "tests/fixtures/capability-trace/bad/drawings/DRW-9001.md "
         "--root tests/fixtures/capability-trace/bad",
         "EP-12 断线时结构坏的图不会被拒（该反例退 2 并点名 E_ 码）"),
        ("W-13", "entrypoint:EP-13", "prd#main",
         "{python} -m codist.prd check prd/PRD-0001.md",
         "{python} -m unittest tests.test_prd_checks",
         "EP-13 断线时 PRD 正文/追溯一致性不再校验"),
        # 模块 → 模块（语义边；每条的 from/to 都是本图 authority 符号）
        ("W-14", "arch#main", "arch_schema#check_confirmation",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_confirmation",
         "W-14 断线时无签字/非法代签的 ARCH 可注册"),
        ("W-15", "arch#main", "arch_snapshot#rebuild",
         "{python} -m codist.arch rebuild",
         "{python} -m unittest tests.test_arch_snapshot",
         "W-15 断线时快照缺失/篡改仍能重建索引"),
        ("W-16", "arch#main", "arch_model#check",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_layers_declared",
         "W-16 断线时模块可落在未声明的层里"),
        ("W-17", "arch#main", "arch_layers#check",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_layers_declared",
         "W-17 断线时层声明缺 domain/delivery 也放行"),
        ("W-18", "arch_snapshot#rebuild", "arch_schema#parse",
         "{python} -m codist.arch rebuild",
         "{python} -m unittest tests.test_arch_snapshot",
         "W-18 断线时快照正文无法按注册口径解析也放行"),
        ("W-19", "arch_model#check", "arch_schema#finding",
         "{python} -m codist.arch check dispatch/M4/A2/ARCH-0001.rev4.md",
         "{python} -m unittest tests.test_arch_selection",
         "W-19 断线时结构缺项不产生 finding"),
        ("W-20", "arch_layers#check", "arch_model#check",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_layers_declared",
         "W-20 断线时扩展层上的模块归属失效"),
        ("W-21", "milestones#main", "arch_impact#check_hold",
         "{python} -m codist.milestones check",
         "{python} -m unittest tests.test_milestone_arch_gate",
         "W-21 断线时 hold 未解除的里程碑确认被放行"),
        ("W-22", "milestones#main", "plan_model#plan_document",
         "{python} -m codist.milestones check",
         "{python} -m unittest tests.test_milestone_scale",
         "W-22 断线时规模提示与计划内容不一致也放行"),
        ("W-23", "impact#main", "arch_impact#status",
         "{python} -m codist.impact status",
         "{python} -m unittest tests.test_arch_impact",
         "W-23 断线时记录缺段/成对身份不符仍给出等级"),
        ("W-24", "arch_impact#status", "arch_schema#parse",
         "{python} -m codist.impact status",
         "{python} -m unittest tests.test_arch_impact",
         "W-24 断线时记录无法按 ARCH 身份解析也给出等级"),
        ("W-25", "arch_impact#check_hold", "dispatch#impact_gate",
         "{python} -m codist.impact status",
         "{python} -m unittest tests.test_arch_impact_gate",
         "W-25 断线时 major 下的派工请求被放行"),
        ("W-26", "dispatch#impact_gate", "closure#impact_hold",
         "{python} -m codist.impact status",
         "{python} -m unittest tests.test_impact_matrix",
         "W-26 断线时 major 下的里程碑收口被放行"),
        ("W-27", "prd#main", "prd#review_gate",
         "{python} -m codist.prd check prd/PRD-0001.md",
         "{python} -m unittest tests.test_review_placeholder",
         "W-27 断线时 PRD 注册的评审占位门失效"),
        ("W-28", "prd#review_gate", "review_placeholder#require_record",
         "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json",
         "{python} -m unittest tests.test_review_placeholder",
         "W-28 断线时缺占位/评审记录的 PRD 仍可注册"),
        ("W-29", "review_placeholder#require_record", "review_debt#check",
         "{python} -m codist.review_debt check",
         "{python} -m unittest tests.test_review_debt",
         "W-29 断线时债务清单缺覆盖不报"),
        ("W-30", "claims#main", "sources#main",
         "{python} -m codist.claims check --strict",
         "{python} -m unittest tests.test_claims_strict",
         "W-30 断线时来源认领不再以锚点覆盖为前提"),
        ("W-31", "ledger#main", "ledger_core#verify_events",
         "{python} -m codist.ledger verify --full",
         "{python} -m unittest tests.test_ledger",
         "W-31 断线时事件封套/payload 校验被绕过"),
        ("W-32", "ledger_core#verify_events", "arch_schema#parse",
         "{python} -m codist.arch check arch/ARCH-0001.md",
         "{python} -m unittest tests.test_arch_schema_versions",
         "W-32 断线时 payload 形状不符的 arch.registered 被接受"),
        ("W-33", "drawing#check_file", "drawing_codes#drawing_finding",
         "{python} -m codist.drawing check --stage list drawings/DRW-0014.md",
         "{python} -m codist.drawing check --stage list "
         "tests/fixtures/capability-trace/bad/drawings/DRW-9001.md "
         "--root tests/fixtures/capability-trace/bad",
         "W-33 断线时结构错没有码与 fix（该反例退 2 并点名 E_ 码）"),
        ("W-34", "closure#impact_hold", "drawing_codes#drawing_finding",
         "{python} -m codist.review_debt check",
         "{python} -m unittest tests.test_impact_matrix",
         "W-34 断线时 hold 码没有可执行 fix"),
        ("W-35", "plan#main", "plan_model#plan_document",
         "{python} -m codist.plan --check",
         "{python} -m unittest tests.test_plan",
         "W-35 断线时计划派生与账本不一致也放行"),
        ("W-36", "prd_revision#main", "prd_revision#scan_impact",
         "{python} -m codist.prd_revision scan",
         "{python} -m unittest tests.test_prd_revision_impact",
         "W-36 断线时 scan 不报七类影响面"),
        ("W-37", "prd_revision#scan_impact", "arch_schema#parse",
         "{python} -m codist.prd_revision scan",
         "{python} -m unittest tests.test_prd_revision_impact",
         "W-37 断线时不报 ARCH pin 过期"),
    ]
    negative_exit = {"W-12": 2, "W-33": 2}
    return [
        {
            "id": edge_id,
            "from": source,
            "to": target,
            "negative_case": negative_case,
            "e2e": {"cmd": e2e_cmd, "expect_exit": 0},
            "negative": {"cmd": negative_cmd, "expect_exit": negative_exit.get(edge_id, 0)},
        }
        for edge_id, source, target, e2e_cmd, negative_cmd, negative_case in edges
    ]


# --------------------------------------------------------------------------- #
# 任务
# --------------------------------------------------------------------------- #


def deliverable(item_id: str, kind: str, name: str, req: list[str], shape: str) -> dict:
    return {"id": item_id, "kind": kind, "name": name, "req_refs": req, "shape": shape}


def materialized(path: str) -> dict:
    return {"path": path, "reason": "A2 已交付，本任务以 baseline 复核；不是本轮 created/modified"}


def step(number: int, action: str, run_id: str, cmd: str, code: int = 0) -> dict:
    return {
        "n": number,
        "action": action,
        "run": {"id": run_id, "cmd": cmd, "expect_exit": code},
    }


def expected(item_id: str, run_id: str, assertion: str) -> dict:
    return {"id": item_id, "kind": "machine", "run": run_id, "assert": assertion}


def task(
    task_id: str,
    title: str,
    kind: str,
    depends_on: list[str],
    req_refs: list[str],
    ac_refs: list[str],
    steps: list[dict],
    expected_items: list[dict],
    deliverables: list[dict],
    declarations: dict,
    must_not: list[str],
    fail: list[str],
) -> dict:
    evidence = [step["run"]["id"] for step in steps]
    return {
        "task_id": task_id,
        "title": title,
        "kind": kind,
        "depends_on": depends_on,
        "prerequisite": ["prd_registered(PRD-0001,19)", "milestone_confirmed(M4)"],
        "steps": steps,
        "touches": [],
        "traces": {"prd": PRD_REF, "req_refs": req_refs, "ac_refs": ac_refs},
        "deliverables": deliverables,
        "expected": expected_items,
        "done_when": {"evidence": evidence, "fail": fail},
        "must_not": must_not,
        "declarations": declarations,
    }


def build_tasks() -> list[dict]:
    unity = "不得改实现（baseline 复核既有行为，不改 A2 已交付的源码与测试）"
    baseline_decl = "不得把 A2 已交付的文件声称为本任务 created/modified"
    old_drawing = "不得用旧图/旧 revision 冒充本图证据"

    t01 = task(
        "T01",
        "ARCH 契约：签字、回滚、内容快照",
        "baseline",
        [],
        ["REQ-95", "REQ-96"],
        ["AC-114", "AC-115", "AC-116"],
        [
            step(1, "签字/代签正反例", "C-01", "{python} -m unittest tests.test_arch_confirmation"),
            step(2, "回滚以新 revision + rollback_of 表达", "C-02",
                 "{python} -m unittest tests.test_arch_rollback"),
            step(3, "内容快照与离线重建（缺快照即拒）", "C-03",
                 "{python} -m unittest tests.test_arch_snapshot"),
            step(4, "入口 e2e：arch rebuild 从事件+快照重建索引", "C-04",
                 "{python} -m codist.arch rebuild"),
            step(5, "只读复证：已注册 ARCH rev4 正文经 check", "C-05",
                 "{python} -m codist.arch check arch/ARCH-0001.md"),
        ],
        [
            expected("X-01", "C-01", "无签字/非法代签/代签无来源各自被拒；改签字不改变 arch_hash"),
            expected("X-02", "C-02", "回滚=新 revision + rollback_of；同内容回滚不报 stale；缺签字/影响面即拒"),
            expected("X-03", "C-03", "只凭事件+快照离线重建；快照缺失或篡改拒绝重建而不是猜"),
            expected("X-04", "C-04", "rebuild 退出 0：ARCH 索引与事件+快照一致"),
            expected("X-05", "C-05", "arch check 退出 0：已注册 rev4 正文可解析且 pin 自洽"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/arch_schema.py", ["REQ-95"],
                        "confirmation{by,at,capability_ref,reason} 形状与代签来源；签字不进 arch_hash"),
            deliverable("D-02", "artifact", "src/codist/arch_snapshot.py", ["REQ-96"],
                        "整份正文快照、snapshot{path,sha256} 校验、REGISTRY 重建、legacy 区分"),
            deliverable("D-03", "artifact", "src/codist/arch.py", ["REQ-96"],
                        "ARCH CLI 接线：check / register / rebuild 的退出码与 findings 输出"),
            deliverable("D-04", "artifact", "tests/test_arch_confirmation.py", ["REQ-95"],
                        "AC-114 的正反例与变异：无签字、非法 by、代签无源、签字不进 hash"),
            deliverable("D-05", "artifact", "tests/test_arch_rollback.py", ["REQ-96"],
                        "AC-115：rollback_of 形状、进 hash、同内容不 stale、缺签字/影响面拒"),
            deliverable("D-06", "artifact", "tests/test_arch_snapshot.py", ["REQ-96"],
                        "AC-116：重建、缺快照拒、篡改拒、legacy、孤儿只报不删"),
            deliverable("D-07", "receipt", "dispatch/DRW-0014/T01/receipt.md", ["REQ-95", "REQ-96"],
                        "A5 逐条复跑 receipt：命令、退出码、时间"),
        ],
        {
            "authority_of": ["arch#main", "arch_schema#check_confirmation",
                             "arch_schema#parse", "arch_snapshot#rebuild"],
            "materialized": [
                materialized("src/codist/arch_schema.py"),
                materialized("src/codist/arch_snapshot.py"),
                materialized("src/codist/arch.py"),
                materialized("tests/test_arch_confirmation.py"),
                materialized("tests/test_arch_rollback.py"),
                materialized("tests/test_arch_snapshot.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T01/receipt.md",
                         "reason": "A5 逐条复跑后生成；本图只声明交付物"}],
        },
        [unity, baseline_decl, old_drawing,
         "不得把 confirmation.reason 写进 drawing 机器块（drawing@6 的 confirmation 是键闭集）"],
        ["只改 confirmation 就宣称内容变了", "缺快照仍放行 rebuild", "回滚复用事件类型或原地改内容"],
    )

    t02 = task(
        "T02",
        "技术选型、造/买、层声明",
        "baseline",
        ["T01"],
        ["REQ-92", "REQ-93", "REQ-94"],
        ["AC-111", "AC-112", "AC-113"],
        [
            step(1, "11 个设计点：决定或 na+理由", "C-01",
                 "{python} -m unittest tests.test_arch_selection"),
            step(2, "造/买七键与被否方案", "C-02",
                 "{python} -m unittest tests.test_arch_build_buy"),
            step(3, "层集合由项目声明，模块落未声明层即拒", "C-03",
                 "{python} -m unittest tests.test_arch_layers_declared"),
            step(4, "只读复证：ARCH rev4 候选经 check", "C-04",
                 "{python} -m codist.arch check dispatch/M4/A2/ARCH-0001.rev4.md"),
        ],
        [
            expected("X-01", "C-01", "缺项/na 无理由/未知或重复 point 被拒；11 项齐全样例通过"),
            expected("X-02", "C-02", "七键逐个缺即拒；完整造/买记录通过"),
            expected("X-03", "C-03", "模块落在未声明层即拒；声明扩展层后按声明判"),
            expected("X-04", "C-04", "arch check 退出 0：M4.2 候选 rev4 的选型/造买/层声明形状自洽"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/arch_model.py",
                        ["REQ-94"], "模块只按 ARCH 声明的层集合判；常量只作 legacy 兜底"),
            deliverable("D-02", "artifact", "src/codist/arch_layers.py",
                        ["REQ-94"], "层对象数组 role/definition/depends_on/rejects 与扩展层"),
            deliverable("D-03", "artifact", "tests/test_arch_selection.py",
                        ["REQ-92"], "AC-111：缺项、na 无理由、未知点、重复点、注册链、变异"),
            deliverable("D-04", "artifact", "tests/test_arch_build_buy.py",
                        ["REQ-93"], "AC-112：七键逐个缺、options 空、未知键、注册链、变异"),
            deliverable("D-05", "artifact", "tests/test_arch_layers_declared.py",
                        ["REQ-94"], "AC-113：未声明层、扩展层、缺 rejects/definition、@2 兼容"),
            deliverable("D-06", "receipt", "dispatch/DRW-0014/T02/receipt.md",
                        ["REQ-92", "REQ-93", "REQ-94"], "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["arch_model#check", "arch_layers#check", "arch_schema#finding"],
            "materialized": [
                materialized("src/codist/arch_model.py"),
                materialized("src/codist/arch_layers.py"),
                materialized("tests/test_arch_selection.py"),
                materialized("tests/test_arch_build_buy.py"),
                materialized("tests/test_arch_layers_declared.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T02/receipt.md", "reason": "A5 生成"}],
        },
        [unity, baseline_decl, old_drawing, "不得让未声明层/模块通过注册"],
        ["把技术选型判成“写点字就算”", "整批层改成只写 id", "被否方案删除"],
    )

    t03 = task(
        "T03",
        "里程碑 ARCH 门与规模提示",
        "baseline",
        ["T02"],
        ["REQ-91", "REQ-99"],
        ["AC-110", "AC-121"],
        [
            step(1, "里程碑确认的三条 ARCH 拒因", "C-01",
                 "{python} -m unittest tests.test_milestone_arch_gate"),
            step(2, "规模提示推导与依据", "C-02",
                 "{python} -m unittest tests.test_milestone_scale"),
            step(3, "计划门：arch 引用 + scale_hint 形状", "C-03",
                 "{python} -m codist.milestones check"),
            step(4, "只读派生：plan --check", "C-04", "{python} -m codist.plan --check"),
        ],
        [
            expected("X-01", "C-01", "无已注册 ARCH/pin 过期/未解除 hold 各自被拒并给码"),
            expected("X-02", "C-02", "X% 或目标个数推出个数并记依据；X% 不是硬指标"),
            expected("X-03", "C-03", "milestones check 退出 0：plan rev10 的 arch 引用与规模提示自洽"),
            expected("X-04", "C-04", "plan --check 退出 0：计划与账本派生一致"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/milestones.py",
                        ["REQ-91", "REQ-99"],
                        "arch_gate（注册/签字/hash 最新/hold）与 check_scale/derive_count"),
            deliverable("D-02", "artifact", "src/codist/plan_model.py",
                        ["REQ-99"], "计划纯派生：任务状态、里程碑行、依赖解析"),
            deliverable("D-03", "artifact", "tests/test_milestone_arch_gate.py",
                        ["REQ-91"], "AC-110：未注册/hash/stale/未签/代签无源/hold/接线/变异"),
            deliverable("D-04", "artifact", "tests/test_milestone_scale.py",
                        ["REQ-99"], "AC-121：推导、X% 不是硬指标、缺依据、不一致、变异"),
            deliverable("D-05", "receipt", "dispatch/DRW-0014/T03/receipt.md",
                        ["REQ-91", "REQ-99"], "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["milestones#main", "plan#main", "plan_model#plan_document"],
            "materialized": [
                materialized("src/codist/milestones.py"),
                materialized("src/codist/plan_model.py"),
                materialized("tests/test_milestone_arch_gate.py"),
                materialized("tests/test_milestone_scale.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T03/receipt.md", "reason": "A5 生成"}],
        },
        [unity, baseline_decl, old_drawing, "不得把 X% 当成每个里程碑的硬指标"],
        ["缺 ARCH 仍确认里程碑", "缺依据仍推导个数", "把 hold 判定绕过"],
    )

    t04 = task(
        "T04",
        "影响面记录与确定性 diff",
        "baseline",
        ["T03"],
        ["REQ-97"],
        ["AC-117", "AC-118"],
        [
            step(1, "成对记录、最新生效、缺记录按 major", "C-01",
                 "{python} -m unittest tests.test_arch_impact"),
            step(2, "确定性 diff 候选集与 evidence 绑定", "C-02",
                 "{python} -m unittest tests.test_arch_impact_diff"),
            step(3, "只读状态：impact status", "C-03", "{python} -m codist.impact status"),
        ],
        [
            expected("X-01", "C-01", "(prd_rev,arch_rev) 成对、最新一条生效；缺记录 major；非法等级拒"),
            expected("X-02", "C-02", "候选集由确定性 diff 算出；人可加宽不能删；篡改即拒"),
            expected("X-03", "C-03", "impact status 退出 0：给出当前对的等级与 hold 状态"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/arch_impact.py", ["REQ-97"],
                        "impact@1 记录形状、成对/最新、确定性 diff 与 evidence 校验"),
            deliverable("D-02", "artifact", "src/codist/impact.py", ["REQ-97"],
                        "影响面 CLI：status / diff / record / check"),
            deliverable("D-03", "artifact", "tests/test_arch_impact.py", ["REQ-97"],
                        "AC-117：形状/等级/成对/最新/重复 revision/坏文件/缺记录 major/变异"),
            deliverable("D-04", "artifact", "tests/test_arch_impact_diff.py", ["REQ-97"],
                        "AC-118：确定性、增删换层、受影响图、加宽/删减、篡改、变异"),
            deliverable("D-05", "receipt", "dispatch/DRW-0014/T04/receipt.md", ["REQ-97"],
                        "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["impact#main", "arch_impact#status"],
            "materialized": [
                materialized("src/codist/arch_impact.py"),
                materialized("src/codist/impact.py"),
                materialized("tests/test_arch_impact.py"),
                materialized("tests/test_arch_impact_diff.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T04/receipt.md", "reason": "A5 生成"}],
        },
        [unity, baseline_decl, old_drawing, "不得让记录缺段时按 none 放行"],
        ["用 diff 摘要冒充可复核内容", "同一对叠加多条", "手写 diff 覆盖候选集"],
    )

    t05 = task(
        "T05",
        "影响面处置、四通道、复验债务与四个阻塞点",
        "baseline",
        ["T04"],
        ["REQ-98"],
        ["AC-119", "AC-120"],
        [
            step(1, "三档 × 四个阻塞点；已完工豁免/重开恢复", "C-01",
                 "{python} -m unittest tests.test_arch_impact_gate"),
            step(2, "四条通道与独立任务只放行自身", "C-02",
                 "{python} -m unittest tests.test_arch_unblock"),
            step(3, "矩阵回归：三档 × 四通道 × 制品类型", "C-03",
                 "{python} -m unittest tests.test_impact_matrix"),
            step(4, "只读状态：impact status", "C-04", "{python} -m codist.impact status"),
        ],
        [
            expected("X-01", "C-01", "三档 × 四点正反例；已完工图豁免、重开后恢复阻塞"),
            expected("X-02", "C-02", "四条通道各自可解除；独立任务只放行自身；越权通道拒"),
            expected("X-03", "C-03", "矩阵覆盖三档 × 四通道 × 四制品类型，接线与码表投影"),
            expected("X-04", "C-04", "impact status 退出 0：hold 状态可查询"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/arch_impact.py", ["REQ-98"],
                        "check_hold 单一判定面、四条通道、授权、复验债务与只读 status"),
            deliverable("D-02", "artifact", "src/codist/drawing_arch_pin.py", ["REQ-98"],
                        "stale 三条件与图纸注册的 hold/占位/复验债务门（ARCH rev4 未登记该模块）"),
            deliverable("D-03", "artifact", "src/codist/dispatch.py", ["REQ-98"],
                        "派工请求阻塞点：major 全挡；minor 只挡受影响目标；读账本失败 fail-closed"),
            deliverable("D-04", "artifact", "src/codist/closure.py", ["REQ-98"],
                        "里程碑收口阻塞点：证据收集之前判 hold；读账本失败退 2"),
            deliverable("D-05", "artifact", "tests/test_arch_impact_gate.py", ["REQ-98"],
                        "AC-119：三档 × 四点、已完工豁免、复验债务、升版旧 pin、重放、变异"),
            deliverable("D-06", "artifact", "tests/test_arch_unblock.py", ["REQ-98"],
                        "AC-120：四条通道、回滚内容核验、授权过期、无时钟、越权、变异"),
            deliverable("D-07", "artifact", "tests/test_impact_matrix.py", ["REQ-98"],
                        "3×4×4 矩阵、PRD/ARCH 不在阻塞点、码表投影、接线、变异汇总"),
            deliverable("D-08", "receipt", "dispatch/DRW-0014/T05/receipt.md", ["REQ-98"],
                        "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["arch_impact#check_hold", "dispatch#impact_gate",
                             "closure#impact_hold"],
            "materialized": [
                materialized("src/codist/arch_impact.py"),
                materialized("src/codist/drawing_arch_pin.py"),
                materialized("src/codist/dispatch.py"),
                materialized("src/codist/closure.py"),
                materialized("tests/test_arch_impact_gate.py"),
                materialized("tests/test_arch_unblock.py"),
                materialized("tests/test_impact_matrix.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T05/receipt.md", "reason": "A5 生成"}],
        },
        [unity, baseline_decl, old_drawing,
         "不得把 bootstrap 或 grace 当成第四条通道以外的豁免",
         "不得在 ARCH rev4 里凭空加模块来容纳 drawing_arch_pin"],
        ["major 下放行未授权派工", "独立任务清除全局 hold", "已完工图豁免但不记复验债务"],
    )

    t06 = task(
        "T06",
        "评审占位、历史债务、制品评审（REQ-72）",
        "build",
        ["T05"],
        ["REQ-72", "REQ-100"],
        ["AC-91", "AC-122", "AC-123"],
        [
            step(1, "制品评审：覆盖、PRD operator 确认、四个注册门", "C-01",
                 "{python} -m unittest tests.test_artifact_review"),
            step(2, "占位或评审记录二者必居其一；提示词返回当前会话", "C-02",
                 "{python} -m unittest tests.test_review_placeholder"),
            step(3, "历史债务清单可枚举条数、owner、到期", "C-03",
                 "{python} -m unittest tests.test_review_debt"),
            step(4, "入口 e2e：show 打出固定提示词", "C-04",
                 "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json"),
            step(5, "入口 e2e：债务清单形状/引用/覆盖", "C-05",
                 "{python} -m codist.review_debt check"),
        ],
        [
            expected("X-01", "C-01", "每份已注册制品有评审证据；PRD 每版 operator 确认；四个注册门缺记录即拒"),
            expected("X-02", "C-02", "占位形状合法、提示词逐字节等于模板；二者都缺即拒"),
            expected("X-03", "C-03", "债务条数可枚举，owner/due/reason 齐全；缺覆盖即拒"),
            expected("X-04", "C-04", "show 退出 0：占位合法并打印固定提示词"),
            expected("X-05", "C-05", "review_debt check 退出 0：清单覆盖全部已注册图纸（含本图登记后）"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/review_placeholder.py",
                        ["REQ-72", "REQ-100"],
                        "placeholder@1 形状、require_record、固定提示词、show/check/wake"),
            deliverable("D-02", "artifact", "src/codist/review_debt.py",
                        ["REQ-72", "REQ-100"],
                        "REVIEW-DEBT.json 的形状/引用/覆盖三判据与 list/check"),
            deliverable("D-03", "artifact", "src/codist/prd.py", ["REQ-72"],
                        "PRD 注册的评审占位门（生效点之后）"),
            deliverable("D-04", "artifact", "tests/test_artifact_review.py", ["REQ-72"],
                        "AC-91：制品评审证据覆盖、PRD 每版 operator 确认、四个注册门缺记录即拒"),
            deliverable("D-05", "artifact", "tests/test_review_placeholder.py", ["REQ-100"],
                        "AC-122：占位形状、固定提示词、二者之一、陈旧评审、CLI、wake、变异"),
            deliverable("D-06", "artifact", "tests/test_review_debt.py", ["REQ-100"],
                        "AC-123：真实清单自洽、覆盖、未知、形状、历史 revision、变异"),
            deliverable("D-07", "receipt", "dispatch/DRW-0014/T06/receipt.md",
                        ["REQ-72", "REQ-100"], "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["prd#review_gate", "review_placeholder#main",
                             "review_placeholder#require_record", "review_debt#check"],
            "materialized": [
                materialized("src/codist/review_placeholder.py"),
                materialized("src/codist/review_debt.py"),
                materialized("src/codist/prd.py"),
                materialized("tests/test_review_placeholder.py"),
                materialized("tests/test_review_debt.py"),
            ],
            "created": [
                {"path": "tests/test_artifact_review.py",
                 "reason": "AC-91 的 verify 目标本轮新建（A2 未交付）"},
                {"path": "dispatch/DRW-0014/T06/receipt.md", "reason": "A5 生成"},
            ],
        },
        ["不得把占位写成“已评审”", "不得新增 DSH 发送或新开 DSH 会话", old_drawing,
         "不得把 A2 已交付的 review_placeholder/review_debt 声称为 created"],
        ["占位把评审质量也说成已判", "债务清单删条目冒充清账", "缺占位仍注册"],
    )

    t07 = task(
        "T07",
        "契约版本化、码表与矩阵",
        "baseline",
        ["T06"],
        ["REQ-101"],
        ["AC-124", "AC-125"],
        [
            step(1, "新 schema 版本与 payload 形状；旧版只读兼容", "C-01",
                 "{python} -m unittest tests.test_arch_schema_versions"),
            step(2, "每个新码带 fix；变异测试；三档×四通道×制品矩阵", "C-02",
                 "{python} -m unittest tests.test_impact_matrix"),
        ],
        [
            expected("X-01", "C-01", "arch@3/plan-milestones@2/impact@1/placeholder@1 形状生效；旧版只读兼容"),
            expected("X-02", "C-02", "每个新码可执行 fix；抽掉判据码消失；矩阵覆盖三档×四通道×制品类型"),
        ],
        [
            deliverable("D-01", "artifact", "src/codist/arch_schema.py", ["REQ-101"],
                        "arch@3 必填集与只读兼容边界；schema 版本门"),
            deliverable("D-02", "artifact", "src/codist/ledger_core.py", ["REQ-101"],
                        "arch.registered / milestones.confirmed 的新 payload 形状与旧事件兼容"),
            deliverable("D-03", "artifact", "src/codist/drawing_codes.py", ["REQ-101"],
                        "M4.2 新码进闭集，每码带可执行 fix"),
            deliverable("D-04", "artifact", "tests/test_arch_schema_versions.py", ["REQ-101"],
                        "AC-124：四个版本、只读兼容、真实 rev3、payload 新旧兼容、事件闭集不变"),
            deliverable("D-05", "artifact", "tests/test_impact_matrix.py", ["REQ-101"],
                        "AC-125：3×4×4 矩阵、码表投影、接线、变异汇总"),
            deliverable("D-06", "receipt", "dispatch/DRW-0014/T07/receipt.md", ["REQ-101"],
                        "A5 逐条复跑 receipt"),
        ],
        {
            "authority_of": ["ledger_core#verify_events", "drawing_codes#drawing_finding"],
            "materialized": [
                materialized("src/codist/arch_schema.py"),
                materialized("src/codist/ledger_core.py"),
                materialized("src/codist/drawing_codes.py"),
                materialized("tests/test_arch_schema_versions.py"),
                materialized("tests/test_impact_matrix.py"),
            ],
            "created": [{"path": "dispatch/DRW-0014/T07/receipt.md", "reason": "A5 生成"}],
        },
        [unity, baseline_decl, old_drawing, "不得原地改旧 schema 语义", "不得新增无 fix 的码"],
        ["新码没有 fix", "旧版本出现新字段仍放行", "变异测试只测到包装函数"],
    )

    t08 = task(
        "T08",
        "集成门禁与离线复跑",
        "integration",
        ["T01", "T02", "T03", "T04", "T05", "T06", "T07"],
        ["REQ-101"],
        ["AC-125"],
        [
            step(1, "矩阵回归（AC-125 复跑，主证明在 T07）", "C-01",
                 "{python} -m unittest tests.test_impact_matrix"),
            step(2, "ARCH 门：已注册 rev4 正文", "C-02",
                 "{python} -m codist.arch check arch/ARCH-0001.md"),
            step(3, "ARCH 索引重建（EP-01 e2e）", "C-03", "{python} -m codist.arch rebuild"),
            step(4, "里程碑门：arch 引用 + 规模提示", "C-04", "{python} -m codist.milestones check"),
            step(5, "计划只读派生", "C-05", "{python} -m codist.plan --check"),
            step(6, "影响面只读状态（EP-02 e2e）", "C-06", "{python} -m codist.impact status"),
            step(7, "PRD 升版影响面只读扫描", "C-07", "{python} -m codist.prd_revision scan"),
            step(8, "来源认领严格门", "C-08", "{python} -m codist.claims check --strict"),
            step(9, "锚点覆盖门禁", "C-09", "{python} -m codist.sources check"),
            step(10, "账本链全量自检", "C-10", "{python} -m codist.ledger verify --full"),
            step(11, "本图注册前校验（stage list）", "C-11",
                 "{python} -m codist.drawing check --stage list drawings/DRW-0014.md"),
            step(12, "占位提示词可返回当前会话（EP-03 e2e）", "C-12",
                 "{python} -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json"),
            step(13, "评审债务清单（EP-04 e2e；需 REVIEW-DEBT 已登记本图）", "C-13",
                 "{python} -m codist.review_debt check"),
            step(14, "整轮离线复跑", "C-14", "{python} -m unittest discover -s tests -t ."),
            step(15, "PRD 正文与追溯一致性（EP-13 e2e）", "C-15",
                 "{python} -m codist.prd check prd/PRD-0001.md"),
        ],
        [
            expected("X-01", "C-01", "AC-125 矩阵复跑退出 0（覆盖性收口，不新增独占认领）"),
            expected("X-02", "C-02", "arch check 退出 0：已注册 ARCH rev4 正文与 pin 自洽"),
            expected("X-03", "C-03", "arch rebuild 退出 0：索引与事件+快照一致"),
            expected("X-04", "C-04", "milestones check 退出 0：plan rev10 的 arch 引用自洽"),
            expected("X-05", "C-05", "plan --check 退出 0"),
            expected("X-06", "C-06", "impact status 退出 0：等级与 hold 可查询"),
            expected("X-07", "C-07", "prd_revision scan 退出 0：无未处置影响面"),
            expected("X-08", "C-08", "claims check --strict 退出 0"),
            expected("X-09", "C-09", "sources check 退出 0"),
            expected("X-10", "C-10", "ledger verify --full 退出 0"),
            expected("X-11", "C-11", "本图 stage list 退出 0（注册后由督导复跑 full）"),
            expected("X-12", "C-12", "show 退出 0：提示词返回当前会话"),
            expected("X-13", "C-13", "review_debt check 退出 0：清单覆盖全部已注册图纸"),
            expected("X-14", "C-14", "全量 unittest discover 退出 0：整轮离线可复跑"),
            expected("X-15", "C-15", "prd check 退出 0：PRD rev19 正文/追溯一致"),
        ],
        [
            deliverable("D-01", "receipt", "dispatch/DRW-0014/T08/receipt.md", ["REQ-101"],
                        "集成收据：13 条命令的退出码、副本账本 173、真实账本 172 未动"),
        ],
        {
            "authority_of": ["prd#main", "claims#main", "sources#main", "ledger#main",
                             "drawing#check_file", "prd_revision#main",
                             "prd_revision#scan_impact"],
            "created": [{"path": "dispatch/DRW-0014/T08/receipt.md", "reason": "A5 集成复跑后生成"}],
        },
        ["不得用 --help/裸模块冒充内容断言", old_drawing,
         "不得把副本演练写成真实账本已 +1", "不得跳过 review_debt 的覆盖判据"],
        ["只跑 discover 就宣称集成过", "把真实账本写成 173", "用旧图 stage list 冒充本图"],
    )

    return [t01, t02, t03, t04, t05, t06, t07, t08]


# --------------------------------------------------------------------------- #
# 机器块与正文
# --------------------------------------------------------------------------- #


def build_block() -> dict:
    tasks = build_tasks()
    wiring = wiring_entries()
    owners: dict[str, str] = {}
    for item in tasks:
        for symbol in item["declarations"].get("authority_of", []):
            owners[symbol] = item["task_id"]
    entrypoints = []
    for entry in ENTRYPOINTS:
        prepared = dict(entry)
        symbols = entry_authority.chain(entry["id"], wiring)
        resolved = entry_authority.ordered_owners(symbols, owners, entry["created_by"])
        if resolved:
            prepared["resolution_by"] = resolved
        entrypoints.append(prepared)
    block = {
        "schema": "codist/drawing@6",
        "drawing_id": "DRW-0014",
        "revision": 1,
        "title": "M4 设计链架构门与评审占位（追溯合同）",
        "milestone": "M4",
        "prd": PRD,
        "scope": {"req_refs": SCOPE_REQS, "ac_refs": SCOPE_ACS},
        "entry": "T01",
        "architecture": {
            "arch": ARCH_PIN,
            "ceilings": {"file_lines": 2000, "method_lines": 220, "type_members": 20},
            "layers": LAYERS,
            "modules": module_entries(),
            "forbidden_edges": [
                {"from": "domain", "to": "service",
                 "reason": "纯判定层不得编排服务层（影响面/里程碑/收口）"},
                {"from": "domain", "to": "io",
                 "reason": "纯判定层不得读写账本、快照或产物"},
                {"from": "domain", "to": "cli",
                 "reason": "纯判定层不得依赖入口"},
                {"from": "service", "to": "cli",
                 "reason": "服务层不得依赖入口（CLI 只做 argparse 与退出码）"},
            ],
            "entrypoints": entrypoints,
            "wiring": wiring,
        },
        "tasks": tasks,
        "forbidden": [
            ".git/**", "prd/**", "drawings/**", "arch/**", "ledger/**",
            "reqdiscuss/**", "reviews/**",
        ],
        "handover": handover_entries(),
        "confirmation": {
            "by": "supervisor",
            "at": "2026-11-06T03:40:00+08:00",
            "capability_ref": CAPABILITY,
        },
    }
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    return block


PROSE = """# DRW-0014 M4 设计链架构门与评审占位

> 本稿是 `DRW-0014` rev1 候选（`codist/drawing@6`，M4，PRD-0001 rev19，ARCH-0001 rev4）。
> 只覆盖 REQ-72、REQ-91…101 与 AC-91、AC-110…125。注册由督导做；本文件是**候选**，
> 不是 `drawings/DRW-0014.md`。
>
> **本图是 M4.2 已交付实现的追溯合同；任务以 baseline 复核，收据由 A5 生成。**
> A2 已经交付了 `src/codist/**` 与 16 个 AC 测试模块；本图不把那些文件声称为本轮
> `created`，只在 `declarations.materialized` 里如实登记“A2 已交付，本任务以 baseline 复核”。
> 本轮真正新建的只有 `tests/test_artifact_review.py`（AC-91 的 verify 目标，A2 缺失）与
> `dispatch/DRW-0014/T0x/receipt.md`（A5 生成）。

## 1 边界与待办对照

| 项 | 本图处置 |
|---|---|
| REQ-91 里程碑确认必须引用已注册且已签字的 ARCH | T03（`milestones.arch_gate`） |
| REQ-92 ARCH 技术选型 11 个设计点 | T02（`arch_schema.check_technology`） |
| REQ-93 造/买与开源复用七键 | T02（`arch_schema.check_build_buy`） |
| REQ-94 层集合由项目声明 | T02（`arch_layers.check` / `arch_model.check`） |
| REQ-95 ARCH 签字与代签来源 | T01（`arch_schema.check_confirmation`） |
| REQ-96 内容快照、回滚、内容 hash 判 stale | T01（`arch_snapshot` / `arch rollback`） |
| REQ-97 影响面记录、成对、确定性 diff | T04（`arch_impact` / `impact`） |
| REQ-98 三档处置、四个阻塞点、四条通道、复验债务 | T05（`arch_impact.check_hold` 在四处接线） |
| REQ-99 里程碑双输入与规模提示 | T03（`milestones.check_scale`） |
| REQ-100 评审占位与历史债务 | T06（`review_placeholder` / `review_debt`） |
| REQ-101 契约版本化、码+fix+变异、3×4×4 矩阵 | T07（`arch@3`/`plan-milestones@2`/`impact@1`/`placeholder@1`） |
| REQ-72 制品评审 | T06（AC-91 的评审证据覆盖与四个注册门） |
| 自动生成架构 / 好坏判定 / 评审机器化（17 码、accepted） | **不做**：归 M5；本图只做到可枚举占位与债务 |
| 新事件类型 / 改 PRD / 改 ARCH rev4 | **不做**：回滚复用 `arch.registered`；本图只 pin 已注册 rev4 |

本图 8 个任务里 T01–T05、T07 是 `baseline`（A2 已交付行为的复核），T06 是 `build`
（本轮唯一新建测试 `tests/test_artifact_review.py` 补 AC-91），T08 是 `integration`
（13 条门禁命令 + PRD 一致性 + 全量离线复跑）。17 条 AC 逐条落在 `traces.ac_refs`，没有一条靠“其他测试顺带”。

## 2 声明诚实性（本轮最容易翻车的地方）

- **A2 已交付的源码与测试**：一律 `declarations.materialized`，理由写“A2 已交付，本任务以
  baseline 复核”。`created` 只用于本图/A5 真正新建的 8 份 `dispatch/DRW-0014/T0x/receipt.md`
  与 `tests/test_artifact_review.py`。
- **baseline 任务的 `must_not`** 都含“不得改实现”，且交付物不含 `kind: command`
  （`E_BASELINE_MUST_NOT`）。
- **`done_when.evidence`** 列的是本任务每条 `steps[].run.id`（`C-xx`），machine 断言逐条绑到
  这些 run；`X-xx` 是断言编号，不是 run 编号，所以 evidence 不列 `X-xx`（校验器要求
  evidence 覆盖 machine 断言的 run）。
- **`drawing_arch_pin.py`**：T05 的真实交付物，但 **ARCH rev4 的 `modules[]` 没有登记它**
  （ARCH rev4 只增不删，本轮不能改 ARCH）。因此它**不**出现在 `architecture.modules[]`
  ——否则会报 `E_ARCH_MODULE_UNKNOWN`。这是一条 ARCH 缺口，登记进报告由 M5 / ARCH rev5 处理，
  本图不伪造模块归属，也不把它的层写成别的模块。

### 2.1 模块 ↔ ARCH rev4 组件/层（逐条对账）

`drawing@6` 的 `architecture.modules[]` 只允许 `{id,layer,path_prefix,responsibility,change_reason}`
（没有 `component` 字段，见 `drawing_schema._SPECS["modules"]`）。组件归属按 ARCH rev4 逐条对账：

| 模块 | ARCH 组件 | ARCH 层 | path_prefix |
|---|---|---|---|
__MODULE_TABLE__

除 `drawing_arch_pin`（不在 ARCH rev4 的 `modules[]`，见上）外，其余 22 个模块 id 与层
都能在 `arch/ARCH-0001.md` 的声明集合里找到；`architecture.layers[]` 只列本图用到的
domain / service / io / cli 四层。

## 3 AC 覆盖表（17 条，逐条真实认领）

| AC | 任务 | verify 目标（本图 step） |
|---|---|---|
| AC-91 | T06 | C-01 `unittest tests.test_artifact_review`（本轮新建） |
| AC-110 | T03 | C-01 `unittest tests.test_milestone_arch_gate` |
| AC-111 | T02 | C-01 `unittest tests.test_arch_selection` |
| AC-112 | T02 | C-02 `unittest tests.test_arch_build_buy` |
| AC-113 | T02 | C-03 `unittest tests.test_arch_layers_declared` |
| AC-114 | T01 | C-01 `unittest tests.test_arch_confirmation` |
| AC-115 | T01 | C-02 `unittest tests.test_arch_rollback` |
| AC-116 | T01 | C-03 `unittest tests.test_arch_snapshot` |
| AC-117 | T04 | C-01 `unittest tests.test_arch_impact` |
| AC-118 | T04 | C-02 `unittest tests.test_arch_impact_diff` |
| AC-119 | T05 | C-01 `unittest tests.test_arch_impact_gate` |
| AC-120 | T05 | C-02 `unittest tests.test_arch_unblock` |
| AC-121 | T03 | C-02 `unittest tests.test_milestone_scale` |
| AC-122 | T06 | C-02 `unittest tests.test_review_placeholder` |
| AC-123 | T06 | C-03 `unittest tests.test_review_debt` |
| AC-124 | T07 | C-01 `unittest tests.test_arch_schema_versions` |
| AC-125 | T07 | C-02 `unittest tests.test_impact_matrix`；T08/C-01 复跑（覆盖性收口） |

T08 不独占任何 AC：它只复跑 AC-125 的矩阵命令作为整轮收口（`traces.ac_refs` 只有 AC-125，
主证明仍在 T07）。

## 4 与派工单（`dispatch/M4/A4/prompt.md`）的差异（逐条可核）

1. **`confirmation.reason` 不写进机器块**：`drawing@6` 的 `confirmation` 是键闭集
   `{by,at,drawing_hash,capability_ref}`（`drawing_schema.check_structure` 对 `reason` 报
   `E_FIELD_UNKNOWN`）。`reason` 是 `arch@3` 才有的字段。本图把代签理由写进
   `capability_ref` 的授权串、正文与报告；**没有**改校验器去接受它。
2. **`drawing_arch_pin.py` 不在 `architecture.modules[]`**：ARCH rev4 没登记该模块（见 §2）。
   T05 仍如实把它列为交付物；这是 ARCH 侧的缺口，由报告交给督导。
3. **`review_debt check`（T06/C-05、T08/C-13）依赖注册时同步登记债务**：本图注册后
   `reviews/REVIEW-DEBT.json` 必须新增 `DRW-0014 rev1` 一条（否则
   `E_REVIEW_DEBT_COVERAGE`），`tests/test_review_debt.py` 的“12 张图”计数也要相应改成 13。
   这两处是**注册动作**，不在本图施工范围；报告 §5 给了精确命令。
4. **T08 的 `unittest discover` 是新增步骤**：派工单只列了门禁命令；本图把“整轮离线可复跑”
   （ROADMAP 判据 6）写成一条真实 step，避免“集成任务只跑几条 CLI”。
5. **模块数比派工单的“5 新增 + 15 改动”更小**：本图只声明任务实际涉及的 22 个源码模块；
   `drawing_arch_pin` 因 ARCH 缺口不声明，`_ledger_recover`/`review_record` 等未涉及的不列。

## 5 判据到码（不新增码）

本图不新增图纸码；A2 的 39 个新码已在 `drawing_codes` 闭集与 `docs/DRAWING-CODES.md` 里。
本图只消费：`E_ARCH_PIN_UNKNOWN` / `E_ARCH_PIN_HASH` / `E_ARCH_MODULE_UNKNOWN` /
`E_ARCH_LAYER_UNKNOWN` / `E_ARCH_STALE` / `E_IMPACT_*` / `E_PLACEHOLDER_*` /
`E_REVIEW_RECORD_STALE` / `E_REVIEW_DEBT_*` / `E_MS_ARCH_*` / `E_MS_SCALE_*`。

## 6 干跑与注册前验证

- 干跑记录：`dispatch/DRW-0014/dry-run.md`（含缺口与逐条处置；注册门会按
  `E_DRY_RUN_MISSING` / `E_DRY_RUN_OPEN` 判）。
- 副本演练：把本候选复制为 `$tmp/drawings/DRW-0014.md`，在临时副本里
  `drawing check --stage list` 与 `--stage full`；真实账本不动。命令、退出码、副本账本
  173 与真实 172 见 `dispatch/M4/A4/report.md` / `logs/`。
- 注册前置（督导）：`reviews/DRW-0014.rev1.placeholder.json`（本图候选 hash）+
  `reviews/REVIEW-DEBT.json` 增一条 + `tests/test_review_debt.py` 计数 12 → 13。

<!-- codist-drawing:begin -->
```codist-drawing
%s
```
<!-- codist-drawing:end -->
"""


def main() -> int:
    block = build_block()
    table = "\n".join(
        f"| `{module_id}` | {component} | {layer} | `{path_prefix}` |"
        for module_id, component, layer, path_prefix, _responsibility in MODULES
    )
    text = (PROSE.replace("__MODULE_TABLE__", table)
            % json.dumps(block, ensure_ascii=False, indent=2, sort_keys=True))
    target = Path("dispatch/M4/A4/DRW-0014.candidate.md")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {target} ({len(text)} bytes)")
    print(f"drawing_hash={drawing_hash(block)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
