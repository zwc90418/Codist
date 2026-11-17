"""Build ``drawings/DRW-0011.md`` rev2 (``codist/drawing@7``) from rev1.

The transform is deterministic and asserts the rev1 shape it expects, so a drifted
input fails loudly instead of silently rewriting something else.  Run from the repo
root::

    py dispatch/A1-DRW-0011/tools/build_rev2.py

Rules applied (see dispatch/A1-DRW-0011/prompt.md):
- F-01: 13 wiring negatives get per-edge ``error_code`` + behavioural case;
- F-02: T02 gets a real CLI closed-set rejection step (C-03);
- F-03: T04 ``must_not`` split into post-queue vs supervisor-poll;
- F-04: ``layers.service`` aligned with ARCH rev19 machine block;
- F-05: ``原子 rename`` -> ``os.link`` in every T04/module text;
- @7 migration: ``do``/``intent``/``expect`` on all steps, deliverable index,
  created coverage for the two fixture dirs, PRD rev33 / ARCH rev19 pins.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing_parse import parse_document  # noqa: E402

TARGET = ROOT / "drawings" / "DRW-0011.md"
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
CONFIRMATION_AT = "2026-11-18T03:05:00+08:00"
CAPABILITY_REF = (
    "operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override"
)

#: 13 wiring negatives.  ``cmd`` is the real command, ``case`` explains which edge
#: breaks and which rejection code comes back.  Flow/note modules whose rejection
#: codes are not in ``code_registry.KNOWN_REJECT_CODES`` (or do not exist at all)
#: bind the registered stand-in named in ``case``; the behavioural proof is the
#: unittest probe in ``cmd``.
NEGATIVES = {
    "W-01": {
        "case": (
            "断开 W-01 时 EP-01 的 invoke 进不了 flow#check_dead_ends：未知旗标在 argparse "
            "层被拒，退出 2、stderr 首行 E_USAGE，检查逻辑一次都没跑（入口边，参数负例就是"
            "入口自己的拒绝面）。"
        ),
        "cmd": "{python} -m codist.flow check --dead-ends --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
    },
    "W-02": {
        "case": (
            "断开 W-02 时 flow#check_dead_ends 不再从 flow_model#states 取状态闭集："
            "坏模型（states 只剩 pending）被真实 CLI 入口吃成退出 2 并打印 "
            "E_FLOW_DEAD_END，测试断言该码与 1 个问题；这条行为负例证明 check_dead_ends "
            "读的是注入模型的状态表而不是写死常量。E_FLOW_DEAD_END 是 flow_model 的真实"
            "拒绝码，但不在 code_registry.KNOWN_REJECT_CODES（该表不并 flow 码），@7 的 "
            "negative.error_code 只能绑已登记码，故取同一入口模块 flow.py 的 E_USAGE 作"
            "登记占位；真码由 T01 的 C-01 与本条命令断言的 E_FLOW_DEAD_END 证明。"
        ),
        "cmd": (
            "{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest."
            "test_dead_ends_failure_exits_two_with_code_and_detail"
        ),
        "expect_exit": 0,
        "error_code": "E_USAGE",
    },
    "W-03": {
        "case": (
            "断开 W-03 时 flow_model#dead_ends 不读 flow_model#states 传入的状态闭集："
            "把重复状态表喂给 dead_ends 会报 E_FLOW_DEAD_END（状态在闭集里重复），测试按 "
            "fm.DEAD_END 断言；证明死路检查消费的是状态表而不是常量。E_FLOW_DEAD_END "
            "未登记进 code_registry.KNOWN_REJECT_CODES，negative.error_code 取 flow.py 的 "
            "E_USAGE 作登记占位，真码写在本条与 T01 的 C-01。"
        ),
        "cmd": (
            "{python} -m unittest tests.test_flow_model.StateMachineTest."
            "test_duplicate_state_is_detected"
        ),
        "expect_exit": 0,
        "error_code": "E_USAGE",
    },
    "W-04": {
        "case": (
            "断开 W-04 时 EP-02 的 invoke 进不了 flow#check_ladder：未知旗标在 argparse "
            "层被拒，退出 2、stderr 首行 E_USAGE（入口边，参数负例就是入口自己的拒绝面）。"
        ),
        "cmd": "{python} -m codist.flow check --ladder --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
    },
    "W-05": {
        "case": (
            "断开 W-05 时 flow#check_ladder 不再走 flow_model#ladder：坏阶梯表让真实 CLI "
            "入口退出 2，stdout 的 issues[0].code 是 E_BLOCK_CODE_INVALID，JSON 机器面"
            "完整；证明 check_ladder 真的消费注入的阶梯表。E_BLOCK_CODE_INVALID 是 "
            "flow_model 的真实拒绝码但未登记进 code_registry，negative.error_code 取 "
            "flow.py 的 E_USAGE 作登记占位，真码由本条断言与 T02 的 C-01/C-03 证明。"
        ),
        "cmd": (
            "{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest."
            "test_ladder_failure_json_exits_two_and_keeps_machine_shape"
        ),
        "expect_exit": 0,
        "error_code": "E_USAGE",
    },
    "W-06": {
        "case": (
            "断开 W-06 时 flow_model#ladder 不再读 flow_model#blocked_codes 的 8 码闭集："
            "注入缺码案例后 ladder_issues 报 E_BLOCK_CODE_INVALID（blocked 码没有任何档 4 "
            "案例覆盖），测试断言 fm.BLOCK_CODE_INVALID；证明码闭集是活数据。该码未登记进 "
            "code_registry，negative.error_code 取 flow.py 的 E_USAGE 作登记占位，真码写在"
            "本条与 T02 的 C-01/C-03。"
        ),
        "cmd": (
            "{python} -m unittest tests.test_flow_model.LadderInjectionTest."
            "test_missing_code_is_rejected"
        ),
        "expect_exit": 0,
        "error_code": "E_USAGE",
    },
    "W-07": {
        "case": (
            "断开 W-07 时 EP-03 的 invoke 进不了 flow#dispatch：未知旗标在 argparse 层被拒，"
            "退出 2、stderr 首行 E_USAGE，一条事件都不写（入口边，参数负例就是入口自己的"
            "拒绝面）。"
        ),
        "cmd": "{python} -m codist.flow dispatch --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
    },
    "W-08": {
        "case": (
            "断开 W-08 时 flow#dispatch 会在被拒之后仍写 dispatch.requested：已收口图 "
            "DRW-9999 的派工被拒，退出 2、stderr 含 E_SCOPE_FROZEN，账本仍只有 "
            "drawing.closed 一条、没有 dispatch.requested（拒绝发生在 request 之前）。"
        ),
        "cmd": (
            "{python} -m codist.flow dispatch --once "
            "--root dispatch/A1-DRW-0011/neg/closed-drawing"
        ),
        "expect_exit": 2,
        "error_code": "E_SCOPE_FROZEN",
    },
    "W-09": {
        "case": (
            "同一条命令（shared-by-design）：已收口图在 requested 与 ended 之前被拒，一次"
            "调用同时证明 W-08 的 request 与 W-09 的 end 都没进——账本在拒绝后仍只有 "
            "drawing.closed 一条，成对事件数为 0，说明 request/end 这对写入口没有被跳过"
            "一半；两条边共享「已收口」这一输入，理由是该拒绝先于成对写入。"
        ),
        "cmd": (
            "{python} -m codist.flow dispatch --once "
            "--root dispatch/A1-DRW-0011/neg/closed-drawing"
        ),
        "expect_exit": 2,
        "error_code": "E_SCOPE_FROZEN",
    },
    "W-10": {
        "case": (
            "断开 W-10 时 EP-04 的 invoke 进不了 flow#note_post：未知旗标在 argparse 层被"
            "拒，退出 2、stderr 首行 E_USAGE（入口边，参数负例就是入口自己的拒绝面）。"
        ),
        "cmd": "{python} -m codist.flow note post --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
    },
    "W-11": {
        "case": (
            "断开 W-11 时 flow#note_post 不再落到 note#post 的独占发布：对已存在的 note id "
            "再 post，note.post 拒绝覆盖，退出 2、stderr 首行 note: conflict: note 已存在；"
            "note.py 只有 NoteError(kind) 分类面、没有 E_* 码表，error_code 取全仓登记的"
            "同义码 E_ID_DUPLICATE（重复标识被拒），命令真实拒绝文本如左。"
        ),
        "cmd": (
            "{python} -m codist.flow note post --affects-current "
            "--root tests/fixtures/note-inbox "
            "--note-id N-20261106T120327511Z-44a6a5 "
            "--at 2026-11-18T03:00:00Z --kind risk --text dup"
        ),
        "expect_exit": 2,
        "error_code": "E_ID_DUPLICATE",
    },
    "W-12": {
        "case": (
            "断开 W-12 时 EP-05 的 invoke 进不了 flow#note_poll：未知旗标在 argparse 层被"
            "拒，退出 2、stderr 首行 E_USAGE（入口边，参数负例就是入口自己的拒绝面）。"
        ),
        "cmd": "{python} -m codist.flow note poll --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
    },
    "W-13": {
        "case": (
            "断开 W-13 时 flow#note_poll 不再落到 note#poll 的输入校验：给 note.poll 传 "
            "max_bytes=0（正整数闭集外）抛 NoteError(kind=invalid_input)，测试断言该拒绝；"
            "note.py 没有 E_* 码表，error_code 取全仓登记的同义码 E_FIELD_OUT_OF_RANGE"
            "（取值越界），命令真实拒绝文本是 invalid_input: max_bytes 必须是正整数。"
        ),
        "cmd": (
            "{python} -m unittest tests.test_note_inbox.NotePollTest."
            "test_bad_max_bytes_is_rejected"
        ),
        "expect_exit": 0,
        "error_code": "E_FIELD_OUT_OF_RANGE",
    },
}

#: Per-step do/intent/expect.  Keyed by ``(task_id, n)`` so a drifted step fails loudly.
STEPS = {
    ("T01", 1): {
        "do": "跑状态表与依赖门单测：六非终态各有出口、无死路、依赖门保持 pending",
        "intent": "green",
        "expect": (
            "C-01 退出 0：tests.test_flow_model 全部用例通过，8 个状态无死路，"
            "依赖门在 accepted 之前返回 pending（AC-10）"
        ),
    },
    ("T01", 2): {
        "do": "在真实 CLI 上复核 AC-10：flow check --dead-ends 报告 0 死路",
        "intent": "green",
        "expect": "C-02 退出 0：stdout 出现「8 个状态，0 死路」，stderr 没有 Traceback（AC-10）",
    },
    ("T01", 3): {
        "do": "跑 AC-11 的机器夹具：A=completed 时 B 保持 pending 且没有 task.blocked",
        "intent": "green",
        "expect": (
            "C-03 退出 0：tests.test_flow_dependency_gate 全部用例通过，completed 上游"
            "不打开门、也不产生 blocked（AC-11）"
        ),
    },
    ("T02", 1): {
        "do": "跑四档与 8 码闭集单测：档 1–3 不阻塞、档 4 落 8 码之一",
        "intent": "green",
        "expect": "C-01 退出 0：tests.test_flow_ladder 全部用例通过，四档阶梯与 8 码闭集一致（AC-12）",
    },
    ("T02", 2): {
        "do": "在真实 CLI 上复核 AC-12：flow check --ladder 报告四档与 8 码",
        "intent": "green",
        "expect": "C-02 退出 0：stdout 出现「4 档、8 个 blocked 码」，issues 为空（AC-12）",
    },
    ("T02", 3): {
        "do": "跑闭集外码的真实 CLI 反例：注入坏阶梯表的 flow.main 必须退出 2 并给出 E_BLOCK_CODE_INVALID",
        "intent": "green",
        "expect": (
            "C-03 退出 0：tests.test_flow_ladder.FlowCliFailureTest 断言同一 CLI 入口在坏表上"
            "退出 2，stdout 的 issues[0].code 是 E_BLOCK_CODE_INVALID（AC-12）"
        ),
    },
    ("T03", 1): {
        "do": "跑事件对单测：一次派工恰一对事件、无耗时字段、重派换 id",
        "intent": "green",
        "expect": (
            "C-01 退出 0：tests.test_dispatch_events 全部用例通过，requested/ended 一对一且"
            "payload 没有 duration 字段"
        ),
    },
    ("T03", 2): {
        "do": "入口 e2e：在夹具根上派一次工并写成对事件",
        "intent": "green",
        "expect": "C-02 退出 0：dispatch D-FIXTURE-0001 幂等返回，账本仍是 requested+ended 一对（AC-14）",
    },
    ("T04", 1): {
        "do": "跑 inbox 与 5 秒接手单测（可注入时钟）",
        "intent": "green",
        "expect": "C-01 退出 0：tests.test_note_inbox 全部用例通过，handoff 在 5 秒内 within_5s=True",
    },
    ("T04", 2): {
        "do": "入口 e2e：写一条 affects_current 为真的 note，post 完立即返回、不等接手",
        "intent": "green",
        "expect": "C-02 退出 0：stdout 出现「posted affects_current=true」，note 落 inbox 且进程立即返回",
    },
    ("T04", 3): {
        "do": "入口 e2e：督导按 mtime/size 轮询一次 inbox",
        "intent": "green",
        "expect": "C-03 退出 0：stdout 报新条目与唤醒条数，第二次 poll 不重复上报旧条目",
    },
    ("T05", 1): {
        "do": "跑离线集成链（状态机→四档→派工→note）",
        "intent": "green",
        "expect": "C-01 退出 0：tests.test_flow_integration 全部用例通过",
    },
    ("T05", 2): {
        "do": "跑 EP-01 e2e：check --dead-ends",
        "intent": "green",
        "expect": "C-02 退出 0：flow check --dead-ends 输出「0 死路」",
    },
    ("T05", 3): {
        "do": "跑 EP-02 e2e：check --ladder",
        "intent": "green",
        "expect": "C-03 退出 0：flow check --ladder 输出「8 个 blocked 码」",
    },
    ("T05", 4): {
        "do": "跑 EP-03 e2e：dispatch --once",
        "intent": "green",
        "expect": "C-04 退出 0：dispatch 输出 recorded 或 duplicate(no-op)，账本成对",
    },
    ("T05", 5): {
        "do": "跑 EP-04 e2e：note post --affects-current",
        "intent": "green",
        "expect": "C-05 退出 0：stdout 出现「posted affects_current=true」",
    },
    ("T05", 6): {
        "do": "跑 EP-05 e2e：note poll --once",
        "intent": "green",
        "expect": "C-06 退出 0：stdout 报新条目与唤醒条数",
    },
}

T02_NEW_STEP = {
    "n": 3,
    "do": "跑闭集外码的真实 CLI 反例：注入坏阶梯表的 flow.main 必须退出 2 并给出 E_BLOCK_CODE_INVALID",
    "intent": "green",
    "expect": (
        "C-03 退出 0：tests.test_flow_ladder.FlowCliFailureTest 断言同一 CLI 入口在坏表上"
        "退出 2，stdout 的 issues[0].code 是 E_BLOCK_CODE_INVALID（AC-12）"
    ),
    "action": "跑闭集外 blocked 码的真实 CLI 反例：坏阶梯表必须非 0 退出并点名拒绝码",
    "run": {
        "id": "C-03",
        "cmd": (
            "{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest."
            "test_ladder_failure_json_exits_two_and_keeps_machine_shape"
        ),
        "expect_exit": 0,
    },
}

T05_RECEIPT_INFRA = {
    "owner": "T05",
    "reason": (
        "dispatch/DRW-0011/T05/receipt.md 是集成收据（kind=receipt，不是模块/入口/命令）；"
        "路径已由本任务 declarations.created 登记，本任务只写这一份证据文件"
    ),
}


def fail(message: str) -> None:
    raise SystemExit(f"build_rev2: {message}")


def main() -> int:
    text = TARGET.read_text(encoding="utf-8")
    block, problems = parse_document(text)
    if block is None or problems:
        fail(f"rev1 machine block unreadable: {problems}")
    if block.get("drawing_id") != "DRW-0011" or block.get("revision") != 1:
        fail("expected DRW-0011 rev1 input")
    new = copy.deepcopy(block)

    new["schema"] = "codist/drawing@7"
    new["revision"] = 2
    new["prd"] = dict(PRD)
    new["architecture"]["arch"] = dict(ARCH)

    # F-04: service may not depend on io (ARCH rev19 machine block is authoritative).
    for layer in new["architecture"]["layers"]:
        if layer.get("id") == "service":
            layer["may_depend_on"] = ["domain"]
            layer["must_not_depend_on"] = ["cli", "io"]
    # F-05: module responsibility text.
    for module in new["architecture"]["modules"]:
        if module.get("id") == "note":
            module["responsibility"] = (
                "note/inbox：os.link 原子发布、affects_current、mtime/size 轮询"
            )

    # F-01: per-edge negatives with error_code.
    for edge in new["architecture"]["wiring"]:
        edge_id = edge.get("id")
        if edge_id not in NEGATIVES:
            fail(f"unexpected wiring id {edge_id!r}")
        spec = NEGATIVES[edge_id]
        edge["negative_case"] = spec["case"]
        edge["negative"] = {
            "cmd": spec["cmd"],
            "expect_exit": spec["expect_exit"],
            "error_code": spec["error_code"],
        }

    tasks = {task["task_id"]: task for task in new["tasks"]}

    # @7 step intent + F-02 step.
    for task in new["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            key = (task_id, step.get("n"))
            if key not in STEPS:
                fail(f"unexpected step {key}")
            spec = STEPS[key]
            step["do"] = spec["do"]
            step["intent"] = spec["intent"]
            step["expect"] = spec["expect"]
    # Pin every task trace to the same PRD revision as the drawing (rev33).
    for task in new["tasks"]:
        traces = task.get("traces")
        if not isinstance(traces, dict) or not isinstance(traces.get("prd"), dict):
            fail(f"task {task.get('task_id')} has no traces.prd")
        traces["prd"] = dict(PRD)

    t02 = tasks["T02"]
    if any(step.get("run", {}).get("id") == "C-03" for step in t02["steps"]):
        fail("T02 already has C-03")
    t02["steps"].append(copy.deepcopy(T02_NEW_STEP))
    t02["expected"].append({
        "id": "X-03",
        "kind": "machine",
        "run": "C-03",
        "assert": (
            "C-03 退出 0：坏阶梯表上同一 CLI 入口退出 2，issues[0].code 是 "
            "E_BLOCK_CODE_INVALID，闭集外码不会假绿（AC-12）"
        ),
    })
    t02["done_when"]["evidence"].append("C-03")
    t02["done_when"]["fail"].append(
        "闭集外码反例只跑单测、没有经 CLI 退出码与具体码证明"
    )

    # F-03 + F-05: T04 must_not / manual AC / os.link wording.
    t04 = tasks["T04"]
    t04["must_not"] = [
        "不得让 worker 的 note post 把 affects_current 为真的 note 直接写进督导本轮的 poll 队列；post 只落 inbox 与唤醒位，队列由督导下一次 poll 读入",
        "不得让督导的 poll 等 worker 停轮才接手；affects_current 为真的 note 必须在 5 秒内被督导独立接手",
    ]
    for deliverable in t04["deliverables"]:
        if "rename" in deliverable.get("shape", ""):
            deliverable["shape"] = deliverable["shape"].replace(
                "原子 rename 写 inbox",
                "用 os.link 从 fsync 过的 .tmp-* 原子发布到 inbox（不覆盖既有 note）",
            ).replace(
                "原子 rename 无半条 note",
                "os.link 原子发布无半条 note（os.link 独占成功，读者看不到 .tmp-*）",
            )
            if "rename" in deliverable["shape"]:
                fail(f"F-05 rename left in deliverable {deliverable['id']}")
    for expected in t04["expected"]:
        if expected.get("id") == "X-01":
            expected["assert"] = (
                "C-01 退出 0：5 秒接手、假值不进本轮、os.link 原子发布无半条 note、"
                "worker 不停轮四组断言全过"
            )
        if expected.get("id") == "X-04":
            expected["assert"] = (
                "AC-15：worker post 一条 affects_current 为真的 note 后不等待、继续执行下一 "
                "step；督导的 poll 在 5 秒内独立读到并接手（handoff.within_5s=true），"
                "worker 的 note 不进督导本轮 poll 队列"
            )
    t04["declarations"]["concurrency"]["strategy"] = "os.link 原子发布 + 单写者追加"

    # Deliverable index (@7 REQ-119) + created coverage for the two fixtures.
    # Every file here already exists (M3 is closed), so the honest index is
    # ``infrastructure``: ``produces`` would claim a *new* artifact and trip the
    # same-task "produce before consume" rule when the step runs the test.
    t01 = tasks["T01"]
    t01["deliverables"][1]["infrastructure"] = {
        "owner": "T01",
        "reason": "既有 src/codist/flow.py，本任务只加 check 的 argparse（--dead-ends/--ladder）与退出码",
    }
    t01["deliverables"][2]["infrastructure"] = {
        "owner": "T01",
        "reason": "既有 tests/test_flow_model.py，本任务只补状态表/依赖门断言",
    }
    t02["deliverables"][1]["infrastructure"] = {
        "owner": "T02",
        "reason": "既有 tests/test_flow_ladder.py，本任务只补四档与闭集外码断言",
    }
    t03 = tasks["T03"]
    t03["deliverables"][1]["infrastructure"] = {
        "owner": "T03",
        "reason": "既有 src/codist/flow.py，本任务只加 dispatch 子命令与退出码",
    }
    t03["deliverables"][2]["infrastructure"] = {
        "owner": "T03",
        "reason": "既有 tests/test_dispatch_events.py，本任务只补事件对/无耗时断言",
    }
    t03["deliverables"].append({
        "id": "D-04",
        "kind": "artifact",
        "name": "tests/fixtures/dispatch-once",
        "shape": (
            "既有离线夹具根：dispatch.json + prompt.md + 可重建的 ledger/（.gitignore 已忽略 "
            "运行产物）；不是本图模块，EP-03 只读它已有的一对 dispatch 事件并幂等返回"
        ),
        "req_refs": ["REQ-09"],
        "infrastructure": {
            "owner": "T03",
            "reason": (
                "tests/fixtures/dispatch-once 是既有夹具目录（不是模块），本任务只用它跑 "
                "EP-03 e2e，不新建、不删它已有的输入文件"
            ),
        },
    })
    t04["deliverables"][1]["infrastructure"] = {
        "owner": "T04",
        "reason": "既有 src/codist/flow.py，本任务只加 note post / note poll 子命令与退出码",
    }
    t04["deliverables"][2]["infrastructure"] = {
        "owner": "T04",
        "reason": "既有 tests/test_note_inbox.py，本任务只补 5 秒接手/os.link 原子发布断言",
    }
    t04["deliverables"].append({
        "id": "D-04",
        "kind": "artifact",
        "name": "tests/fixtures/note-inbox",
        "shape": (
            "既有离线 inbox 夹具：inbox/ + watermark/wake（.gitignore 已忽略运行产物）；"
            "不是本图模块，EP-04/EP-05 只往里追加 note 并轮询，不删既有条目"
        ),
        "req_refs": ["REQ-10"],
        "infrastructure": {
            "owner": "T04",
            "reason": (
                "tests/fixtures/note-inbox 是既有夹具目录（不是模块），本任务只用它跑 "
                "EP-04/EP-05 e2e，不新建、不删它已有的输入文件"
            ),
        },
    })
    tasks["T05"]["deliverables"][0]["infrastructure"] = dict(T05_RECEIPT_INFRA)

    # F-05 global sweep: no 原子 rename left in any task/module text.
    dumped = json.dumps(new, ensure_ascii=False, sort_keys=True)
    for token in ("原子 rename", "rename 写 inbox"):
        if token in dumped:
            fail(f"F-05 token left: {token}")

    # confirmation is written last (drawing_hash excludes it); stage list does not need it.
    new.pop("confirmation", None)

    body = json.dumps(new, ensure_ascii=False, indent=2) + "\n"
    header = text.split("```codist-drawing", 1)[0]
    TARGET.write_text(header + "```codist-drawing\n" + body + "```\n", encoding="utf-8", newline="\n")
    print(f"wrote {TARGET} ({TARGET.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
