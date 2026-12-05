"""Build DRW-0004 rev6 (@7) from the registered rev5 block.

Writes a candidate markdown file; the caller copies it over drawings/DRW-0004.md
after the probe is clean. All changes are explicit here so the diff is reviewable.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "drawings" / "DRW-0004.md"
TARGET = ROOT / "dispatch" / "A1-DRW-0004" / "candidate.md"
PRD_REV = 33
PRD_HASH = "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
ARCH_PIN = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}


def load_block() -> dict:
    text = SOURCE.read_text(encoding="utf-8")
    start = text.index("```codist-drawing")
    end = text.index("```", start + len("```codist-drawing"))
    return json.loads(text[start + len("```codist-drawing"):end])


def block_to_markdown(block: dict) -> str:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# DRW-0004 图生命周期\n\n```codist-drawing\n{body}\n```\n"


def step(n: int, do: str, expect: str, run_id: str, cmd: str, exit_code: int = 0) -> dict:
    return {
        "n": n,
        "do": do,
        "intent": "green",
        "expect": expect,
        "action": do,
        "run": {"id": run_id, "cmd": cmd, "expect_exit": exit_code},
    }


def expected(item_id: str, run: str, text: str) -> dict:
    return {"id": item_id, "kind": "machine", "run": run, "assert": text}


def deliverable(item_id: str, name: str, shape: str, req_refs: list[str], owner: str, reason: str) -> dict:
    return {
        "id": item_id,
        "kind": "artifact",
        "name": name,
        "shape": shape,
        "req_refs": req_refs,
        "infrastructure": {"owner": owner, "reason": reason},
    }


def wiring(edge_id: str, source: str, target: str, case: str, e2e: dict, negative: dict) -> dict:
    return {
        "id": edge_id,
        "from": source,
        "to": target,
        "negative_case": case,
        "e2e": e2e,
        "negative": negative,
    }


def main() -> int:
    block = load_block()

    block["schema"] = "codist/drawing@7"
    block["revision"] = 6
    block["prd"] = {"hash": PRD_HASH, "id": "PRD-0001", "rev": PRD_REV}

    architecture = block["architecture"]
    architecture["arch"] = copy.deepcopy(ARCH_PIN)
    architecture["layers"] = [
        {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli"]},
        {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["io", "cli"]},
        {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli"]},
        {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": []},
    ]

    layers = {
        "plan_model": "domain",
        "drawing": "cli",
        "ledger_core": "domain",
        "drawing_codes": "domain",
        "prd": "cli",
        "milestones": "service",
        "plan": "cli",
    }
    for module in architecture["modules"]:
        module["layer"] = layers[module["id"]]

    # ---------------- wiring (F-01) ----------------
    architecture["wiring"] = [
        wiring(
            "W-01", "entrypoint:EP-01", "drawing#main",
            "缺 PRD 的 root 上 check 退 2 并报 E_TRACE_UNKNOWN；同一条命令同时证明 EP-01→drawing#main 与 drawing#main→plan_model#load_prd 两段",
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md", "expect_exit": 0},
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md --root tests/fixtures/close-cycle",
             "expect_exit": 2, "error_code": "E_TRACE_UNKNOWN"},
        ),
        wiring(
            "W-02", "drawing#main", "ledger_core#validate_payload",
            "drawing.closed/reopened 的 payload 必须过账本 payload 门；缺字段时 validate_payload 拒收并点名缺失键",
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_event_payload_shapes.PerTypeShapeTest.test_missing_required_key_code_is_segment_tampered",
             "expect_exit": 0, "error_code": "E_SEGMENT_TAMPERED"},
        ),
        wiring(
            "W-03", "drawing#main", "drawing_codes#Code",
            "重开后加 build 任务必须由 E_REOPEN_TASK_KIND 拒绝，拒绝带码与 fix，不是自由文本",
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_drawing_reopen.ReopenBoundaryTest.test_reopened_drawing_rejects_a_new_build_task",
             "expect_exit": 0, "error_code": "E_REOPEN_TASK_KIND"},
        ),
        wiring(
            "W-04", "drawing#main", "plan_model#load_prd",
            "读不到 prd/PRD-0001.md 时 drawing check 退 2 并报 E_TRACE_UNKNOWN，证明 drawing 的 PRD 载入段真实可达",
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md", "expect_exit": 0},
            {"cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0004.md --root tests/fixtures/close-cycle",
             "expect_exit": 2, "error_code": "E_TRACE_UNKNOWN"},
        ),
        wiring(
            "W-05", "entrypoint:EP-02", "prd#main",
            "半账本上 prd check 退 2、stderr 首行 E_SEGMENT_TAMPERED，且不改写产物",
            {"cmd": "{python} -m codist.prd check prd/PRD-0001.md", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_cli_exit.CliExitTest.test_half_ledger_commands_have_coded_refusal",
             "expect_exit": 0, "error_code": "E_SEGMENT_TAMPERED"},
        ),
        wiring(
            "W-06", "entrypoint:EP-03", "milestones#main",
            "半账本上 milestones confirm/check 退 2、stderr 首行 E_SEGMENT_TAMPERED，不写新产物",
            {"cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_milestones_confirm.CheckCommandTest.test_half_ledger_is_a_coded_refusal",
             "expect_exit": 0, "error_code": "E_SEGMENT_TAMPERED"},
        ),
        wiring(
            "W-07", "entrypoint:EP-04", "plan#main",
            "PROGRESS.md 带 BOM 时 plan --check 退 2、首行 E_DOC_BOM，坏编码不被当成未过期",
            {"cmd": "{python} -m codist.plan --stdout", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_plan_report.CodeFenceProbe.test_c2_bom_is_rejected_with_e_doc_bom",
             "expect_exit": 0, "error_code": "E_DOC_BOM"},
        ),
        wiring(
            "W-08", "entrypoint:EP-06", "drawing#close_drawing",
            "对未注册/已被改写的块收口退 2 并报 E_SCOPE_FROZEN，账本不落事件",
            {"cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
             "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_drawing_close_cli.CloseCliTest.test_close_unregistered_drawing_exits_two_with_code",
             "expect_exit": 0, "error_code": "E_SCOPE_FROZEN"},
        ),
        wiring(
            "W-09", "entrypoint:EP-07", "drawing#reopen_drawing",
            "未收口/未匹配 revision 的图重开退 2 并报 E_SCOPE_FROZEN，不写 drawing.reopened",
            {"cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle",
             "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_drawing_close_cli.ReopenCliTest.test_reopen_requires_closed_state_and_exits_two",
             "expect_exit": 0, "error_code": "E_SCOPE_FROZEN"},
        ),
        wiring(
            "W-10", "entrypoint:EP-05", "milestones#main",
            "milestones check 必须读账本取上游 pin；半账本退 2、首行 E_SEGMENT_TAMPERED，不绕过账本看工作稿",
            {"cmd": "{python} -m codist.milestones check", "expect_exit": 0},
            {"cmd": "{python} -m unittest tests.test_cli_exit.CliExitTest.test_milestones_check_reads_the_registered_pin",
             "expect_exit": 0, "error_code": "E_SEGMENT_TAMPERED"},
        ),
    ]

    tasks = block["tasks"]

    # ---------------- T01 (F-02) ----------------
    t01 = tasks[0]
    t01["prerequisite"] = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M2)"]
    t01["deliverables"] = [
        deliverable(
            "D-01", "src/codist/plan_model.py",
            "按 drawing_id+task_id 读事件；task_state 从 pending 到 accepted 可重放",
            ["REQ-73"], "T01", "T01 修改既有 plan_model（任务终态 fold），不新建模块",
        ),
        deliverable(
            "D-02", "tests/test_ownership.py",
            "同一模块两图声明且无移交 → E_OWNER_DUPLICATE",
            ["REQ-73"], "T01", "既有属主冲突回归测试，T01 只复跑",
        ),
    ]
    t01["steps"] = [
        step(1, "fold 与跨图任务号", "C-01 退出 0：tests.test_task_state_fold 断言 accepted 终态可重放且同号任务按 drawing_id 区分",
             "C-01", "{python} -m unittest tests.test_task_state_fold"),
        step(2, "执行 AC-92 的验收命令：收口任务未完成即声明移交被拒、收口后冻结",
             "C-06 退出 0：tests.test_drawing_lifecycle 的 test_close_then_reopen、test_closed_drawing_rejects_new_revision、test_closed_drawing_rejects_dispatch_before_runner 与 test_legacy_accepted_without_drawing_id_allows_close 断言收口、冻结、拒派工与旧格式受理",
             "C-06", "{python} -m unittest tests.test_drawing_lifecycle"),
        step(3, "补重复属主断言：同一模块两图声明且无移交仍报 E_OWNER_DUPLICATE",
             "C-15 退出 0：tests.test_ownership 的 test_cross_drawing_duplicate_module_without_handover_is_a_conflict 断言 E_OWNER_DUPLICATE",
             "C-15", "{python} -m unittest tests.test_ownership"),
        step(4, "补移交/属主变化与收口后拒派工的真断言：收口任务未受理不能收口/移交、收口后 dispatch.once 拒派工、承接图注册后属主改指",
             "C-16 退出 0：ac92_probe 断言收口任务未受理时 close 被拒且 owner_of 仍判 E_OWNER_DUPLICATE、补 task.accepted（含旧格式无 drawing_id）后 handover 生效、收口后 dispatch.once 退 E_SCOPE_FROZEN 且 runner 未跑/无 dispatch.requested、改源码常量前后 owner_of 不变",
             "C-16", "{python} -m unittest discover -s dispatch/A1-DRW-0004/tools -t dispatch/A1-DRW-0004/tools -p ac92_probe.py"),
    ]
    t01["expected"] = [
        expected("X-01", "C-01", "C-01 退出 0"),
        expected("X-02", "C-06", "C-06 退出 0：AC-92 指定测试（收口/冻结）"),
        expected("X-03", "C-15", "C-15 退出 0：无移交的双声明仍报 E_OWNER_DUPLICATE"),
        expected("X-04", "C-16", "C-16 退出 0：移交改变属主、收口后新 revision 被 E_SCOPE_FROZEN 拒绝"),
    ]
    t01["done_when"] = {
        "evidence": ["C-01", "C-06", "C-15", "C-16"],
        "fail": ["收口后仍可派工", "重开无授权"],
    }
    t01["traces"] = {
        "prd": {"hash": PRD_HASH, "id": "PRD-0001", "rev": PRD_REV},
        "req_refs": ["REQ-73"],
        "ac_refs": ["AC-92"],
    }
    t01["declarations"]["created"] = [
        {"path": "tests/test_task_state_fold.py", "reason": "模块测试按前缀派生"},
        {"path": "tests/test_drawing_lifecycle.py", "reason": "AC-92 收据由 T01 与 T03 共用"},
    ]

    # ---------------- T03 ----------------
    t03 = tasks[1]
    t03["prerequisite"] = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M2)"]
    t03["deliverables"] = [
        deliverable(
            "D-01", "src/codist/drawing.py",
            "收口事件 drawing.closed（reason/scope/capability_ref/写权去向）；收口后拒派工；close/reopen 子命令；重开只加 repair/fix-only 且需 reason/批准人/capability_ref/范围",
            ["REQ-73", "REQ-74", "REQ-39"], "T03", "T03 修改既有 drawing 入口，不新建模块",
        ),
        deliverable(
            "D-02", "src/codist/ledger_core.py",
            "drawing.closed/reopened 事件闭集与能力表", ["REQ-73", "REQ-74"],
            "T03", "T03 修改既有 ledger_core 的事件闭集与能力表",
        ),
        deliverable(
            "D-03", "src/codist/drawing_codes.py",
            "冻结/重开错误码与 fix", ["REQ-73", "REQ-74"],
            "T03", "T03 修改既有 drawing_codes 的码表与 fix",
        ),
        deliverable(
            "D-04", "tests/test_drawing_reopen.py",
            "重开边界：build 拒、repair/fix-only 过、已受理不可改、写权回收", ["REQ-74"],
            "T03", "既有重开边界回归测试，T03 只复跑",
        ),
        deliverable(
            "D-05", "tests/test_drawing_close_cli.py",
            "close/reopen CLI 的事件、幂等、预算与退出码", ["REQ-73", "REQ-74", "REQ-39"],
            "T03", "既有 close/reopen CLI 回归测试，T03 只复跑",
        ),
        deliverable(
            "D-06", "src/codist/dispatch.py",
            "已收口图的派工门：runner 之前按 drawing.closed/reopened 拒派工（E_SCOPE_FROZEN）",
            ["REQ-73"], "T03", "T03 在既有 dispatch 入口加收口门；模块属 ARCH 的 dispatch（service）",
        ),
        deliverable(
            "D-07", "src/codist/ownership.py",
            "移交门：只有里程碑已收口或收口任务已受理的声明图才能移交写权；损坏账本 fail-closed",
            ["REQ-73"], "T03", "T03 在既有 ownership 属主派生面加移交门；模块属 ARCH 的 ownership",
        ),
        deliverable(
            "D-08", "src/codist/scope_drift.py",
            "越界检查把目标 root 传给 owner_of；全局属主冲突转成阻断 finding",
            ["REQ-73"], "T03", "T03 在既有 scope_drift 消费者面传 root；模块属 ARCH 的 scope_drift",
        ),
    ]
    t03["steps"] = [
        step(1, "收口与重开", "C-01 退出 0：tests.test_drawing_lifecycle 断言 close/reopen 事件与冻结判定",
             "C-01", "{python} -m unittest tests.test_drawing_lifecycle"),
        step(2, "执行 AC-93 的验收命令：无授权重开被拒、重开只加 repair/fix",
             "C-07 退出 0：tests.test_drawing_reopen 的 ReopenBoundaryTest 断言 E_REOPEN_TASK_KIND 与已受理任务不可改",
             "C-07", "{python} -m unittest tests.test_drawing_reopen"),
        step(3, "收口/重开 CLI 的事件形状、幂等、预算与退出码",
             "C-08 退出 0：tests.test_drawing_close_cli 断言 drawing.closed/reopened 事件、幂等与重开预算，重复调用不追加事件",
             "C-08", "{python} -m unittest tests.test_drawing_close_cli"),
    ]
    t03["expected"] = [
        expected("X-01", "C-01", "C-01 退出 0"),
        expected("X-02", "C-08", "C-08 退出 0：close/reopen CLI 幂等与预算拒绝"),
        expected("X-03", "C-07", "C-07 退出 0：AC-93 重开边界（build 拒、repair/fix-only 过）"),
    ]
    t03["done_when"] = {
        "evidence": ["C-01", "C-07", "C-08"],
        "fail": ["收口后仍可派工", "重开无授权"],
    }
    t03["traces"] = {
        "prd": {"hash": PRD_HASH, "id": "PRD-0001", "rev": PRD_REV},
        "req_refs": ["REQ-73", "REQ-74", "REQ-39"],
        "ac_refs": ["AC-92", "AC-93", "AC-55"],
    }
    t03["declarations"]["created"] = [
        {"path": "tests/test_drawing_lifecycle.py", "reason": "AC-92 收据由 T01 与 T03 共用"},
        {"path": "tests/test_drawing_reopen.py", "reason": "AC-93 重开边界测试"},
        {"path": "tests/test_drawing_close_cli.py", "reason": "close/reopen CLI 收据"},
    ]
    t03["declarations"]["authority_of"] = [
        "drawing#main",
        "ledger_core#validate_payload",
        "drawing_codes#Code",
        "drawing#close_drawing",
        "drawing#reopen_drawing",
    ]

    # ---------------- T04 (F-03) ----------------
    t04 = tasks[2]
    t04["prerequisite"] = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M2)"]
    t04["deliverables"] = [
        deliverable(
            "D-01", "src/codist/prd.py",
            "内置码拒绝写 stderr 首行；expect_code 未声明只判退出码", ["REQ-75"],
            "T04", "T04 修改既有 prd 入口的码首行契约",
        ),
        deliverable(
            "D-02", "src/codist/milestones.py",
            "同 prd 的码首行契约", ["REQ-75"],
            "T04", "T04 修改既有 milestones 入口的码首行契约",
        ),
        deliverable(
            "D-03", "src/codist/plan.py",
            "同 prd 的码首行契约", ["REQ-75"],
            "T04", "T04 修改既有 plan 入口的码首行契约",
        ),
        deliverable(
            "D-04", "tests/test_cli_exit.py",
            "四入口在半账本上退 2 且 stderr 首行带码，拒绝不改写产物", ["REQ-75"],
            "T04", "既有半账本退出码回归测试，T04 只复跑",
        ),
        deliverable(
            "D-05", "src/codist/closure.py",
            "证据复跑采集 stderr 首行码；expect_code 声明随 AC/证据进入判定",
            ["REQ-75"], "T04", "T04 在既有 closure 证据面接 expect_code；模块属 ARCH 的 closure（service）",
        ),
        deliverable(
            "D-06", "src/codist/closure_model.py",
            "L1 判定与收据比较 expect_code；未声明码记 code_undeclared",
            ["REQ-75"], "T04", "T04 在既有 closure_model 判定面接 expect_code；模块属 ARCH 的 closure_model（domain）",
        ),
    ]
    t04["steps"] = [
        step(1, "四入口 expect_code", "C-01 退出 0：tests.test_expect_code 断言四入口拒绝时 stderr 首行是 E_*: 详情",
             "C-01", "{python} -m unittest tests.test_expect_code"),
        step(2, "补半账本与退出码断言：四入口在缺 current.jsonl 的根上都退 2，首行 E_SEGMENT_TAMPERED",
             "C-15 退出 0：tests.test_cli_exit 的 test_half_ledger_commands_have_coded_refusal 断言四入口退 2、首行 E_SEGMENT_TAMPERED: 详情且产物字节不变",
             "C-15", "{python} -m unittest tests.test_cli_exit.CliExitTest.test_half_ledger_commands_have_coded_refusal"),
        step(3, "补 expect_code 维度：用生产收口判定器消费声明码，错码判不符；未声明只判退出码并记明未声明码",
             "C-16 退出 0：ac94_probe 的 ProductionConsumerTest 调 closure_model.l1_closure/evidence_entries，声明码不符即报缺口、未声明码记 code_undeclared；输入同时逐条比对真实 stderr 首行",
             "C-16", "{python} -m unittest discover -s dispatch/A1-DRW-0004/tools -t dispatch/A1-DRW-0004/tools -p ac94_probe.py"),
    ]
    t04["expected"] = [
        expected("X-01", "C-01", "C-01 退出 0"),
        expected("X-02", "C-15", "C-15 退出 0：四入口半账本退 2 且首行带 E_SEGMENT_TAMPERED"),
        expected("X-03", "C-16", "C-16 退出 0：声明码比对与未声明码记录"),
    ]
    t04["done_when"] = {
        "evidence": ["C-01", "C-15", "C-16"],
        "fail": ["收口后仍可派工", "重开无授权"],
    }
    t04["traces"] = {
        "prd": {"hash": PRD_HASH, "id": "PRD-0001", "rev": PRD_REV},
        "req_refs": ["REQ-75"],
        "ac_refs": ["AC-94"],
    }
    t04["declarations"]["created"] = [
        {"path": "tests/test_expect_code.py", "reason": "AC-94 四入口首行码测试"},
    ]

    # ---------------- T05 (F-04) ----------------
    t05 = tasks[3]
    t05["prerequisite"] = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M2)"]
    t05["deliverables"] = [
        deliverable(
            "D-01", "dispatch/DRW-0004/T05/receipt.md",
            "收口→冻结→重开→预算→close/reopen CLI 事件五组 e2e 收据",
            ["REQ-73", "REQ-74", "REQ-75", "REQ-39"], "T05",
            "e2e 收据是 dispatch/ 下的文档产物，不是新模块",
        ),
        deliverable(
            "D-02", "tests/fixtures/close-cycle",
            "close/reopen CLI e2e 的临时根夹具；T05 只在它的副本上跑，不改真夹具",
            ["REQ-73", "REQ-74"], "T05",
            "既有 e2e 夹具，T05 只读副本；不是本图新建模块",
        ),
    ]
    t05["steps"] = [
        step(1, "生命周期 e2e", "C-01 退出 0：tests.test_drawing_lifecycle_e2e 断言 close→冻结→reopen 的事件顺序与载荷",
             "C-01", "{python} -m unittest tests.test_drawing_lifecycle_e2e"),
        step(2, "入口 e2e（EP-01：真实 check 命令，不再用 --help）",
             "C-02 退出 0：check --stage list 真跑 drawing 的 list 路径并输出 pass",
             "C-02", "{python} -m codist.drawing check --stage list drawings/DRW-0004.md"),
        step(3, "入口 e2e（EP-02）", "C-03 退出 0：prd check 读 PRD-0001 并输出 pass",
             "C-03", "{python} -m codist.prd check prd/PRD-0001.md"),
        step(4, "入口 e2e（EP-03）", "C-04 退出 0：milestones check 读已注册草案并输出 pass",
             "C-04", "{python} -m codist.milestones check docs/MILESTONES.draft.md"),
        step(5, "入口 e2e（EP-04）", "C-05 退出 0：plan --stdout 输出派生进度",
             "C-05", "{python} -m codist.plan --stdout"),
        step(6, "执行 AC-92 的验收命令（e2e 复核收口与冻结）",
             "C-08 退出 0：tests.test_drawing_lifecycle 复核收口事件与冻结判定",
             "C-08", "{python} -m unittest tests.test_drawing_lifecycle"),
        step(7, "执行 AC-93 的验收命令（e2e 复核重开）",
             "C-09 退出 0：tests.test_drawing_reopen 复核重开边界与已受理不可改",
             "C-09", "{python} -m unittest tests.test_drawing_reopen"),
        step(8, "执行 AC-94 的验收命令（四入口 stderr 首行码与 expect_code）",
             "C-10 退出 0：tests.test_expect_code 复核四入口的码首行",
             "C-10", "{python} -m unittest tests.test_expect_code"),
        step(9, "入口 e2e（EP-05：AC-30/AC-62 的 milestones check，只读）",
             "C-11 退出 0：milestones check 读账本 pin 但不写 milestone.closed",
             "C-11", "{python} -m codist.milestones check"),
        step(10, "入口 e2e（EP-06：close 写 drawing.closed 到临时根）",
             "C-12 退出 0：在 tests/fixtures/close-cycle 副本上 close 写出 drawing.closed",
             "C-12", "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle"),
        step(11, "入口 e2e（EP-07：reopen 写 drawing.reopened 到临时根）",
             "C-13 退出 0：同一副本上 reopen 写出 drawing.reopened",
             "C-13", "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle"),
    ]
    t05["expected"] = [
        expected("X-01", "C-01", "C-01 退出 0"),
        expected("X-02", "C-02", "C-02 退出 0"),
        expected("X-03", "C-03", "C-03 退出 0"),
        expected("X-04", "C-04", "C-04 退出 0"),
        expected("X-05", "C-05", "C-05 退出 0"),
        expected("X-06", "C-11", "C-11 退出 0"),
        expected("X-07", "C-12", "C-12 退出 0"),
        expected("X-08", "C-13", "C-13 退出 0"),
        expected("X-09", "C-06", "C-06 退出 0：AC-92 e2e 复核"),
        expected("X-10", "C-08", "C-08 退出 0：AC-92 收口/冻结复核"),
        expected("X-11", "C-09", "C-09 退出 0：AC-93 重开复核"),
        expected("X-12", "C-10", "C-10 退出 0：AC-94 码首行复核"),
    ]
    t05["done_when"] = {
        "evidence": [
            "C-01", "C-02", "C-03", "C-04", "C-05", "C-11", "C-12", "C-13",
            "C-06", "C-08", "C-09", "C-10",
        ],
        "fail": ["收口后仍可派工", "重开无授权"],
    }
    t05["traces"] = {
        "prd": {"hash": PRD_HASH, "id": "PRD-0001", "rev": PRD_REV},
        "req_refs": ["REQ-73", "REQ-74", "REQ-75", "REQ-39"],
        "ac_refs": ["AC-92", "AC-93", "AC-94", "AC-55"],
    }

    # Note: T05 has no C-06 step; X-09 above would be invalid. Remove it.
    t05["expected"] = [item for item in t05["expected"] if item["run"] != "C-06"]
    t05["done_when"]["evidence"] = [
        item for item in t05["done_when"]["evidence"] if item != "C-06"
    ]

    block["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-18T01:33:00+08:00",
        "capability_ref": "operator@2026-11-18T00:02+08:00:A1-continue-DRW-0004#milestone-override",
        "drawing_hash": "0" * 64,
    }

    digest = hashlib.sha256(
        json.dumps(
            {key: value for key, value in block.items() if key != "confirmation"},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    block["confirmation"]["drawing_hash"] = digest

    TARGET.write_text(block_to_markdown(block), encoding="utf-8", newline="\n")
    print(f"wrote {TARGET} drawing_hash={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
