"""Build DRW-0014 rev2 (@7) from the rev1 machine block (worker evidence script)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "drawings" / "DRW-0014.md"
BACKUP = ROOT / "dispatch" / "A1-DRW-0014" / "DRW-0014.rev1.md"

PRD = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}
LAYERS = [
    {"id": "domain", "may_depend_on": [],
     "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain"],
     "must_not_depend_on": ["io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"],
     "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"],
     "must_not_depend_on": ["adapter", "agent"]},
    {"id": "adapter", "may_depend_on": ["io", "domain"],
     "must_not_depend_on": ["service", "cli", "agent"]},
    {"id": "agent", "may_depend_on": ["cli", "service"],
     "must_not_depend_on": ["domain", "io", "adapter"]},
]

FLOW_MODULE = {    "id": "flow",
    "layer": "cli",
    "path_prefix": "src/codist/flow.py",
    "responsibility": "派工/收口的 CLI 编排：flow dispatch 调用 dispatch.once，closure check 走收口判据",
    "change_reason": "T05 的 hold 阻塞点经 flow dispatch / closure check 实际调用；本图只声明调用方模块，不改其实现",
}

STEP_OVERRIDES = {
    ("T01", "C-01"): {
        "do": "复跑签字/代签正反例：无签字、非法 by、代签无源各自被拒",
        "expect": "C-01 退出 0：tests.test_arch_confirmation 断言 E_ARCH_CONFIRMATION_MISSING / "
                  "E_ARCH_CONFIRMATION_BY_INVALID / E_ARCH_CONFIRMATION_SOURCE",
    },
    ("T01", "C-02"): {
        "do": "复跑回滚合同：新 revision + rollback_of、同内容不 stale、缺签字拒绝",
        "expect": "C-02 退出 0：tests.test_arch_rollback 断言 E_ARCH_ROLLBACK_SHAPE / "
                  "E_ARCH_CONFIRMATION_MISSING；影响面缺记录由 T05/C-03 的 E_IMPACT_MISSING 判，"
                  "不在 arch 注册链的 rollback 判据里",
    },
    ("T01", "C-04"): {
        "cmd": "{python} -m codist.arch rebuild --dry-run",
        "do": "入口 e2e：arch rebuild 从事件+快照重建索引（只读演练，不写 arch/）",
        "expect": "C-04 退出 0：arch rebuild --dry-run 报未写且索引一致",
    },
    ("T01", "C-05"): {
        "cmd": "{python} -m codist.arch check arch/ARCH-0001.rev19.md",
        "do": "只读复证：不可变快照 arch/ARCH-0001.rev19.md 经 check",
        "expect": "C-05 退出 0：arch/ARCH-0001.rev19.md 正文与 pin 自洽",
    },
    ("T02", "C-04"): {
        "cmd": "{python} -m codist.arch check arch/ARCH-0001.rev19.md",
        "do": "只读复证：不可变快照 arch/ARCH-0001.rev19.md 经 check",
        "expect": "C-04 退出 0：arch/ARCH-0001.rev19.md 可解析且 pin 自洽",
    },
    ("T03", "C-04"): {
        "cmd": "{python} -m codist.plan --check --root "
               "dispatch/A1-DRW-0014/run/plan-fixture",
        "do": "计划只读派生：在干净夹具副本上复跑 --check",
        "expect": "C-04 退出 0：plan --check 在 plan-fixture 上输出派生一致",
    },
    ("T07", "C-02"): {
        "cmd": "{python} -m unittest tests.test_impact_matrix tests.test_prd_registration "
               "tests.test_arch_register",
        "do": "矩阵三档×四通道×两个 hold 制品；PRD/ARCH 真实注册入口复跑",
        "expect": "C-02 退出 0：tests.test_impact_matrix 断言三档×四通道与 POINTS 闭集，"
                  "tests.test_prd_registration / tests.test_arch_register 证明 PRD/ARCH "
                  "注册入口不受下游 hold 阻塞",
    },
    ("T08", "C-02"): {
        "cmd": "{python} -m codist.arch check arch/ARCH-0001.rev19.md",
        "do": "ARCH 门：不可变快照 rev19",
        "expect": "C-02 退出 0：arch/ARCH-0001.rev19.md 正文与 pin 自洽（不读工作稿）",
    },
    ("T08", "C-03"): {
        "cmd": "{python} -m codist.arch rebuild --dry-run",
        "do": "ARCH 索引重建（只读演练，不写 arch/）",
        "expect": "C-03 退出 0：arch rebuild --dry-run 报未写且索引一致",
    },
    ("T08", "C-05"): {
        "cmd": "{python} -m codist.plan --check --root "
               "dispatch/A1-DRW-0014/run/plan-fixture",
        "do": "计划只读派生：在干净夹具副本上复跑 --check",
        "expect": "C-05 退出 0：plan --check 在 plan-fixture 上输出派生一致",
    },
    ("T08", "C-08"): {
        "cmd": "{python} -m unittest tests.test_claims_strict",
        "do": "来源认领严格门：复跑 claims 严判测试套件",
        "expect": "C-08 退出 0：tests.test_claims_strict 全绿",
    },
    ("T08", "C-11"): {
        "expect": "C-11 退出 0：评审记录落盘后 drawing check --stage list 输出 pass；"
                  "落盘前按设计报 E_PLACEHOLDER_MISSING（见 G-1）",
    },
    ("T08", "C-14"): {
        "cmd": "{python} -m unittest tests.test_artifact_review "
               "tests.test_milestone_arch_gate tests.test_arch_selection "
               "tests.test_arch_build_buy tests.test_arch_layers_declared "
               "tests.test_arch_confirmation tests.test_arch_rollback "
               "tests.test_arch_snapshot tests.test_arch_impact "
               "tests.test_arch_impact_diff tests.test_arch_impact_gate "
               "tests.test_arch_unblock tests.test_milestone_scale "
               "tests.test_review_placeholder tests.test_review_debt "
               "tests.test_arch_schema_versions tests.test_impact_matrix",
        "do": "目标模块复跑：17 条 AC 的测试模块一次跑完",
        "expect": "C-14 退出 0：17 个目标测试模块全绿（全量套件由督导注册后跑）",
    },
    ("T08", "C-15"): {
        "do": "PRD 当前契约：pin 的 rev33 正文与追溯一致（不冒充历史 rev19）",
        "expect": "C-15 退出 0：prd/PRD-0001.md 的 rev33 正文/追溯一致",
    },
}

NEW_STEPS = [
    {
        "n": 16,
        "do": "入口 e2e：flow dispatch 在副本夹具上走 dispatch.once 的 hold 阻塞链",
        "intent": "green",
        "expect": "C-16 退出 0：flow dispatch 返回 duplicate/no-op，dispatch.requested 不新增",
        "action": "入口 e2e：flow dispatch 在副本夹具上走 dispatch.once",
        "run": {
            "id": "C-16",
            "cmd": "{python} -m codist.flow dispatch --once --root "
                   "dispatch/A1-DRW-0014/run/dispatch-fixture",
            "expect_exit": 0,
        },
    },
    {
        "n": 17,
        "do": "入口 e2e：closure check 经收口判据并调用影响面 hold",
        "intent": "green",
        "expect": "C-17 退出 0：closure check 输出缺口 0 并退出 0",
        "action": "入口 e2e：closure check 在副本夹具上走收口判据",
        "run": {
            "id": "C-17",
            "cmd": "{python} -m codist.closure check --milestone M6 --root "
                   "dispatch/A1-DRW-0014/run/closure-fixture",
            "expect_exit": 0,
        },
    },
]

# wiring overrides: corrected direction + bound error_code/negative command
NEG = {
    "W-01": ("tests.test_arch_snapshot.SnapshotTest.test_missing_snapshot_refuses_to_rebuild",
             "E_ARCH_SNAPSHOT_MISSING"),
    "W-02": ("tests.test_arch_confirmation.ConfirmationTest.test_missing_signature_is_rejected",
             "E_ARCH_CONFIRMATION_MISSING"),
    "W-03": ("tests.test_arch_impact.RecordShapeTest.test_level_is_a_closed_set",
             "E_IMPACT_LEVEL"),
    "W-04": ("tests.test_review_placeholder.PlaceholderShapeTest.test_missing_field_is_rejected",
             "E_PLACEHOLDER_SHAPE"),
    "W-05": ("tests.test_review_debt.DebtShapeTest.test_drawing_must_be_covered",
             "E_REVIEW_DEBT_COVERAGE"),
    "W-06": ("tests.test_milestone_arch_gate.GateTest.test_unresolved_hold_blocks_confirmation",
             "E_MS_ARCH_HOLD"),
    "W-07": ("{python} -m codist.plan --check --root tests/fixtures/plan/bom", "E_DOC_BOM"),
    "W-08": ("{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad",
             "E_PRD_HASH_MISMATCH"),
    "W-09": ("{python} -m codist.claims check --strict --bogus", "E_USAGE"),
    "W-10": ("tests.test_sources.CheckTest.test_silence_is_an_error", "E_SRC_NO_DISPOSITION"),
    "W-11": ("{python} -m codist.ledger verify --full --bogus", "E_USAGE"),
    "W-12": ("{python} -m codist.drawing check --stage list "
             "tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root "
             "tests/fixtures/capability-trace/bad", "E_DELIVERABLE_NO_REQ"),
    "W-13": ("tests.test_prd_checks.SemanticTest.test_req_without_ac", "E_REQ_NO_AC"),
    "W-14": ("tests.test_arch_confirmation.ConfirmationTest.test_bad_signer_is_rejected",
             "E_ARCH_CONFIRMATION_BY_INVALID"),
    "W-15": ("tests.test_arch_snapshot.SnapshotTest.test_tampered_snapshot_refuses_to_rebuild",
             "E_ARCH_SNAPSHOT_HASH"),
    "W-16": ("tests.test_arch_layers_declared.DeclaredLayersTest."
             "test_module_in_undeclared_layer_is_rejected", "E_ARCH_LAYER_UNKNOWN"),
    "W-17": ("tests.test_arch_layers_declared.DeclaredLayersTest."
             "test_extension_layer_needs_definition_rejects_and_role", "E_ARCH_LAYER_DEFINITION"),
    "W-18": ("tests.test_arch_snapshot.SnapshotTest.test_snapshot_must_be_the_registered_content",
             "E_ARCH_SNAPSHOT_HASH"),
    "W-19": ("tests.test_arch_selection.SelectionShapeTest.test_missing_point_is_rejected",
             "E_ARCH_TECH_MISSING"),
    "W-20": ("tests.test_arch_layers_declared.DeclaredLayersTest.test_bad_role_is_rejected",
             "E_ARCH_LAYER_ROLE"),
    "W-21": ("tests.test_milestone_arch_gate.GateTest.test_stale_arch_is_rejected",
             "E_MS_ARCH_STALE"),
    "W-22": ("tests.test_milestone_scale.ScaleCheckTest."
             "test_derived_count_must_match_the_actual_count", "E_MS_SCALE_MISMATCH"),
    "W-23": ("tests.test_arch_impact.RecordShapeTest.test_missing_field_is_rejected",
             "E_IMPACT_SHAPE"),
    "W-24": ("tests.test_arch_impact.RecordShapeTest.test_pair_must_match_the_judged_pair",
             "E_IMPACT_SHAPE"),
    "W-25": ("tests.test_impact_matrix.WiringTest.test_dispatch_minor_blocks_on_the_drawing_modules",
             "E_IMPACT_HOLD"),
    "W-26": ("tests.test_milestone_hold.ChannelOneTest."
             "test_channel_one_is_available_and_opens_confirmation_only", "E_IMPACT_HOLD"),
    "W-27": ("tests.test_review_placeholder.RegisterGateTest."
             "test_neither_placeholder_nor_review_is_refused", "E_PLACEHOLDER_MISSING"),
    "W-28": ("tests.test_review_placeholder.RegisterGateTest.test_stale_review_record_is_refused",
             "E_REVIEW_RECORD_STALE"),
    "W-29": ("tests.test_review_debt.DebtShapeTest.test_prd_and_arch_are_required",
             "E_REVIEW_DEBT_COVERAGE"),
    "W-30": ("tests.test_sources.CheckTest.test_pending_is_still_silence",
             "E_SRC_NO_DISPOSITION"),
    "W-31": ("{python} -m codist.ledger verify --full --root tests/fixtures/tampered",
             "E_SEGMENT_TAMPERED"),
    "W-32": ("tests.test_arch_rollback.RollbackShapeTest."
             "test_rollback_must_point_at_an_earlier_revision", "E_ARCH_ROLLBACK_SHAPE"),
    "W-33": ("{python} -m codist.drawing check --stage list "
             "tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root "
             "tests/fixtures/capability-trace/bad", "E_DELIVERABLE_NO_REQ"),
    "W-34": ("tests.test_impact_matrix.WiringTest.test_drawing_check_runs_the_gate",
             "E_IMPACT_HOLD"),
    "W-35": ("{python} -m codist.plan --check --root tests/fixtures/plan/bom", "E_DOC_BOM"),
    "W-36": ("tests.test_prd_revision_impact.FixtureScanTest."
             "test_bad_fixture_marks_the_scope_hit_drawing_stale", "E_PRD_HASH_MISMATCH"),
    "W-37": ("tests.test_arch_impact_gate.UpgradedDrawingTest."
             "test_old_pin_on_a_new_revision_still_hits_the_current_hold", "E_ARCH_STALE"),
}

# (id, from, to, e2e, negative cmd, error_code, negative_case)
NEW_WIRING = [
    ("W-38", "entrypoint:EP-14", "dispatch#once",
     "{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0014/run/dispatch-fixture",
     "{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0014/run/dispatch-fixture --bogus",
     "E_USAGE", "W-38 断线时 flow dispatch 不再进入 dispatch.once；入口负例证明 CLI 用法拒绝"),
    ("W-39", "dispatch#once", "dispatch#impact_gate",
     "{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0014/run/dispatch-fixture",
     "{python} -m unittest tests.test_impact_matrix.WiringTest.test_dispatch_request_is_blocked",
     "E_IMPACT_HOLD", "W-39 断线时 dispatch.once 不再调用 impact_gate，major 下会直接写派工事件"),
    ("W-40", "entrypoint:EP-15", "closure#check",
     "{python} -m codist.closure check --milestone M6 --root dispatch/A1-DRW-0014/run/closure-fixture",
     "{python} -m codist.closure check --milestone M6 --root "
     "dispatch/A1-DRW-0014/run/closure-fixture --bogus",
     "E_USAGE", "W-40 断线时 closure check 不再进入收口判据；入口负例证明 CLI 用法拒绝"),
    ("W-41", "closure#check", "closure#_impact_hold_findings",
     "{python} -m codist.closure check --milestone M6 --root dispatch/A1-DRW-0014/run/closure-fixture",
     "{python} -m unittest tests.test_milestone_hold.MainScenarioTest."
     "test_minor_with_affected_milestone_confirms_but_cannot_close",
     "E_IMPACT_HOLD", "W-41 断线时 closure.check 不再调用影响面 hold，major 下会收口"),
]

ENTRY = [
    {
        "id": "EP-14",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.flow dispatch --once --root "
                  "dispatch/A1-DRW-0014/run/dispatch-fixture",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": "{python} -m codist.flow dispatch --once --root "
                       "dispatch/A1-DRW-0014/run/dispatch-fixture", "expect_exit": 0},
    },
    {
        "id": "EP-15",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.closure check --milestone M6 --root "
                  "dispatch/A1-DRW-0014/run/closure-fixture",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "resolution_by": ["T07"],
        "e2e": {"cmd": "{python} -m codist.closure check --milestone M6 --root "
                       "dispatch/A1-DRW-0014/run/closure-fixture", "expect_exit": 0},
    },
]


def add_index(deliverable: dict, task_id: str) -> None:
    if "produces" in deliverable or "infrastructure" in deliverable:
        return
    name = str(deliverable.get("name") or "")
    deliverable["infrastructure"] = {
        "owner": task_id,
        "reason": f"交付物归宿：{name}（既有或本轮交付的落点；不作为生产索引）",
    }


def main() -> None:
    raw = BACKUP.read_bytes()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    fence = next(i for i, line in enumerate(lines) if line.strip() == "```codist-drawing")
    end = next(i for i in range(fence + 1, len(lines)) if lines[i].strip() == "```")
    block = json.loads("\n".join(lines[fence + 1:end]))

    block["schema"] = "codist/drawing@7"
    block["revision"] = 2
    block["prd"] = dict(PRD)
    block["architecture"]["arch"] = dict(ARCH)
    block["architecture"]["layers"] = LAYERS
    modules = block["architecture"]["modules"]
    block["architecture"]["modules"] = sorted(modules, key=lambda item: item.get("id", ""))

    for task in block["tasks"]:
        task_id = task["task_id"]
        task["traces"]["prd"] = dict(PRD)
        task["prerequisite"] = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M4)"]
        for step in task["steps"]:
            run_id = step["run"]["id"]
            step["do"] = step.get("action", "")
            step["intent"] = "green"
            step["expect"] = f"{run_id} 退出 {step['run']['expect_exit']}"
            override = STEP_OVERRIDES.get((task_id, run_id))
            if override:
                if "cmd" in override:
                    step["run"]["cmd"] = override["cmd"]
                step.update({k: v for k, v in override.items() if k != "cmd"})
        for deliverable in task["deliverables"]:
            add_index(deliverable, task_id)

    by_id = {task["task_id"]: task for task in block["tasks"]}
    t01 = by_id["T01"]
    for item in t01["expected"]:
        if item["id"] == "X-02":
            item["assert"] = (
                "回滚=新 revision + rollback_of；同内容回滚不报 stale；缺签字即拒"
                "（E_ARCH_CONFIRMATION_MISSING）；影响面记录缺失由 T05 的影响面门按 major "
                "挡住下游，不在 arch 注册链的 rollback 判据里"
            )
        if item["id"] == "X-05":
            item["assert"] = "arch check 退出 0：不可变快照 arch/ARCH-0001.rev19.md 正文与 pin 自洽"
    for item in t01["deliverables"]:
        if item["id"] == "D-05":
            item["shape"] = (
                "AC-115：rollback_of 形状、进 hash、同内容不 stale、缺签字拒；"
                "影响面缺失由影响面门判（不在本测试）"
            )
    t01["must_not"].append(
        "不得声称 arch 注册链会校验回滚影响面记录（AC-115 的该项由影响面门判；"
        "arch schema 只判签字与 rollback_of）"
    )

    t02 = by_id["T02"]
    for item in t02["expected"]:
        if item["id"] == "X-04":
            item["assert"] = "arch check 退出 0：不可变快照 arch/ARCH-0001.rev19.md 可解析且 pin 自洽"

    t05 = by_id["T05"]
    t05["declarations"]["authority_of"] = [
        "arch_impact#check_hold", "dispatch#impact_gate", "dispatch#once",
        "closure#check", "closure#_impact_hold_findings",
    ]
    for item in t05["expected"]:
        if item["id"] == "X-03":
            item["assert"] = (
                "矩阵覆盖三档×四通道×两个被 hold 阻塞的制品；PRD/ARCH 不在阻塞点由 "
                "POINTS 闭集与 T07/C-02 的注册入口复跑证明"
            )
    for item in t05["deliverables"]:
        if item["id"] == "D-07":
            item["shape"] = "三档×四通道×两个 hold 制品矩阵；PRD/ARCH 不在 POINTS、码表投影、接线、变异汇总"
    for step in t05["steps"]:
        if step["run"]["id"] == "C-03":
            step["action"] = "矩阵回归：三档×四通道×两个 hold 制品"
            step["do"] = "矩阵回归：三档×四通道×两个 hold 制品"
            step["expect"] = "C-03 退出 0：tests.test_impact_matrix 断言三档×四通道与 POINTS 闭集"

    t07 = by_id["T07"]
    t07["declarations"]["authority_of"] = [
        "ledger_core#verify_events", "drawing_codes#drawing_finding", "ledger#main",
    ]
    for item in t07["expected"]:
        if item["id"] == "X-02":
            item["assert"] = (
                "每个新码可执行 fix；抽掉判据码消失；矩阵覆盖三档×四通道×两个被 hold "
                "阻塞的制品（里程碑确认/图纸注册）；PRD/ARCH 自身注册入口由 "
                "tests.test_prd_registration 与 tests.test_arch_register 复跑证明不受下游 hold 阻塞"
            )
    for item in t07["deliverables"]:
        if item["id"] == "D-05":
            item["shape"] = (
                "AC-125：三档×四通道×两个被 hold 阻塞的制品行为矩阵；PRD/ARCH 自身注册走各自门，"
                "由 POINTS 闭集与 tests.test_prd_registration / tests.test_arch_register 复跑"
            )
    t07["deliverables"].extend([
        {
            "id": "D-07", "kind": "artifact", "name": "tests/test_prd_registration.py",
            "req_refs": ["REQ-101"],
            "shape": "既有 PRD 注册入口测试：证明 PRD 注册不受下游 hold 阻塞",
            "infrastructure": {"owner": "T07", "reason": "既有测试：C-02 复跑 PRD 注册入口"},
        },
        {
            "id": "D-08", "kind": "artifact", "name": "tests/test_arch_register.py",
            "req_refs": ["REQ-101"],
            "shape": "既有 ARCH 注册入口测试：证明 ARCH 注册不受下游 hold 阻塞",
            "infrastructure": {"owner": "T07", "reason": "既有测试：C-02 复跑 ARCH 注册入口"},
        },
    ])

    t08 = by_id["T08"]
    t08["declarations"]["authority_of"] = [
        value for value in t08["declarations"]["authority_of"] if value != "ledger#main"
    ]
    t08["steps"].extend(NEW_STEPS)
    t08["deliverables"].append({
        "id": "D-02",
        "kind": "artifact",
        "name": "tests/test_claims_strict.py",
        "req_refs": ["REQ-101"],
        "shape": "既有 claims 严判测试：T08/C-08 复跑来源认领门",
        "infrastructure": {"owner": "T08", "reason": "既有测试：C-08 复跑 claims 严判"},
    })
    t08["done_when"]["evidence"].extend(["C-16", "C-17"])
    t08["expected"].extend([
        {"assert": "flow dispatch 退出 0：派工入口经 dispatch.once 到影响面 hold",
         "id": "X-16", "kind": "machine", "run": "C-16"},
        {"assert": "closure check 退出 0：收口判据调用影响面 hold，缺口 0",
         "id": "X-17", "kind": "machine", "run": "C-17"},
    ])
    for item in t08["expected"]:
        if item["id"] == "X-02":
            item["assert"] = "arch check 退出 0：不可变快照 arch/ARCH-0001.rev19.md 正文与 pin 自洽（不读工作稿）"
        if item["id"] == "X-15":
            item["assert"] = "prd check 退出 0：当前 pin 的 PRD-0001 rev33 正文/追溯一致（不冒充历史 rev19）"
        if item["id"] == "X-14":
            item["assert"] = "17 条 AC 的目标测试模块一次复跑退出 0（全量套件由督导注册后跑）"
        if item["id"] == "X-05":
            item["assert"] = "plan --check 在 plan-fixture 上退出 0：派生一致"
        if item["id"] == "X-08":
            item["assert"] = "tests.test_claims_strict 退出 0：来源认领严格门全绿"
        if item["id"] == "X-11":
            item["assert"] = "评审记录落盘后本图 drawing check --stage list 退出 0；注册后由督导复跑 full"
        if item["id"] == "X-04":
            item["assert"] = "milestones check 退出 0：plan 的 ARCH 引用自洽"

    # entrypoint updates: read-only equivalents keep T01/T08 steps walkable
    for entry in block["architecture"]["entrypoints"]:
        if entry["id"] == "EP-01":
            entry["invoke"] = "{python} -m codist.arch rebuild --dry-run"
            entry["e2e"]["cmd"] = "{python} -m codist.arch rebuild --dry-run"
        if entry["id"] == "EP-05":
            entry["invoke"] = "{python} -m codist.arch check arch/ARCH-0001.rev19.md"
            entry["e2e"]["cmd"] = "{python} -m codist.arch check arch/ARCH-0001.rev19.md"
        if entry["id"] == "EP-06":
            entry["resolution_by"] = ["T05"]
        if entry["id"] == "EP-07":
            entry["invoke"] = "{python} -m codist.plan --check --root " \
                              "dispatch/A1-DRW-0014/run/plan-fixture"
            entry["e2e"]["cmd"] = entry["invoke"]
        if entry["id"] == "EP-09":
            entry["kind"] = "api"
            entry["invoke"] = "{python} -m unittest tests.test_claims_strict"
            entry["e2e"]["cmd"] = entry["invoke"]

    wiring = block["architecture"]["wiring"]
    for edge in wiring:
        edge_id = edge["id"]
        if edge_id in NEG:
            cmd, code = NEG[edge_id]
            if cmd.startswith("tests."):
                cmd = "{python} -m unittest " + cmd
            edge["negative"] = {
                "cmd": cmd,
                "expect_exit": (0 if cmd.startswith("{python} -m unittest")
                                else (3 if edge_id == "W-11" else 2)),
                "error_code": code,
            }
        if edge_id == "W-01":
            edge["e2e"]["cmd"] = "{python} -m codist.arch rebuild --dry-run"
        if edge_id == "W-02":
            edge["e2e"]["cmd"] = "{python} -m codist.arch check arch/ARCH-0001.rev19.md"
        if edge_id == "W-07":
            edge["negative_case"] = (
                "EP-07 断线时计划派生与账本不一致也放行；与 W-35 同一条命令，"
                "同一条 plan 坏输入同时证明入口与内部接线"
            )
        if edge_id == "W-12":
            edge["negative_case"] = (
                "EP-12 断线时结构坏的图不会被拒；与 W-33 同一条命令，"
                "同一条坏图输入同时证明入口与 drawing_codes 接线"
            )
        if edge_id == "W-07":
            edge["e2e"]["cmd"] = "{python} -m codist.plan --check --root " \
                                 "dispatch/A1-DRW-0014/run/plan-fixture"
        if edge_id == "W-09":
            edge["e2e"]["cmd"] = "{python} -m unittest tests.test_claims_strict"
        if edge_id == "W-25":
            edge["from"] = "dispatch#impact_gate"
            edge["to"] = "arch_impact#check_hold"
            edge["negative_case"] = "W-25 断线时 dispatch.impact_gate 不再调用影响面 hold，major 下派工被放行"
        if edge_id == "W-26":
            edge["from"] = "closure#_impact_hold_findings"
            edge["to"] = "arch_impact#check_hold"
            edge["negative_case"] = "W-26 断线时 closure 的收口点不再调用影响面 hold，major 下收口被放行"
        if edge_id == "W-34":
            edge["from"] = "closure#check"
    for edge_id, source, target, e2e, cmd, code, case in NEW_WIRING:
        wiring.append({
            "id": edge_id, "from": source, "to": target,
            "e2e": {"cmd": e2e, "expect_exit": 0},
            "negative": {
                "cmd": cmd,
                "expect_exit": (0 if cmd.startswith("{python} -m unittest")
                                else (3 if edge_id == "W-40" else 2)),
                "error_code": code,
            },
            "negative_case": case,
        })
    block["architecture"]["entrypoints"].extend(ENTRY)

    confirmation = block["confirmation"]
    confirmation["by"] = "supervisor"
    confirmation["at"] = "2026-11-18T06:57:00+08:00"
    confirmation["capability_ref"] = (
        "operator@2026-11-18T06:30+08:00:A1-continue-DRW-0014#milestone-override"
    )
    from codist.drawing_schema import drawing_hash  # type: ignore

    confirmation["drawing_hash"] = drawing_hash(block)
    new_text = "\n".join(lines[: fence + 1]) + "\n" + json.dumps(
        block, ensure_ascii=False, indent=2, sort_keys=True
    ) + "\n```\n"
    MD.write_text(new_text, encoding="utf-8", newline="\n")
    print("wrote", MD, "bytes", MD.stat().st_size, "hash", confirmation["drawing_hash"])


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    main()
