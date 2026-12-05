"""生成 DRW-0030 rev3：按 amend --reason repair 追加 T05（把租约守卫改成 fail-closed，并让两份既有夹具先建租约）。

用法：py -X utf8 run/investigations/drw30_add_t05.py <at ISO-8601 带时区>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import drawing_schema  # noqa: E402

AT = sys.argv[1]
CAP = "operator@2026-11-27:unattended-M9#DRW-0030-T05-fail-closed"
FENCE = "```" + "codist-drawing\n"
NEW_TEST = "{python} -m unittest tests.test_supervisor_lease_guard_cli"

text = Path("drawings/DRW-0030.md").read_text(encoding="utf-8")
i = text.index(FENCE) + len(FENCE)
j = text.index("\n```", i)
block = json.loads(text[i:j])
prd = block["prd"]

STEPS = [
    {"n": 1, "intent": "red",
     "do": "新建 tests/test_supervisor_lease_guard_cli.py：在隔离的临时运行时根与全新项目里，不建任何租约、不设租约环境变量，"
           "直接调用督导 CLI 的队列管理命令，断言它被拒（非 0 退出且报字段越界），且拒绝路径零派发事实落账。"
           "此时实现仍带「无租约放行」的开关，用例必须失败（断言失败，不是导入错误）。",
     "expect": "新用例在 `entrypoint:EP-01`、`supervisor#SupervisorLeaseGuard`（`W-06`）这条边上失败：无租约调用队列命令仍返回成功。",
     "run": {"id": "C-01", "cmd": NEW_TEST, "expect_exit": 1}},
    {"n": 2, "intent": "green",
     "do": "把 `src/codist/supervisor.py` 里队列管理与裁决命令的租约守卫改成 fail-closed：删掉「无租约放行」的开关，"
           "无租约一律拒；保留可在测试与工具场景显式注入租约的既有路径（经环境变量或显式参数），不放宽判定。",
     "expect": "C-01 退出 0：无租约调用队列命令被拒，判定不再有放行开关。",
     "run": {"id": "C-02", "cmd": NEW_TEST, "expect_exit": 0}},
    {"n": 3, "intent": "green",
     "do": "把 `tests/test_supervisor_queue.py` 的夹具改成先建立租约再调用命令（只补建租约，不许删改既有断言）。",
     "expect": "C-03 退出 0：队列模块既有用例全绿，断言零改动。",
     "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_queue", "expect_exit": 0}},
    {"n": 4, "intent": "green",
     "do": "把 `tests/test_supervisor_budget.py` 里三处无租约调用督导 CLI 的地方改成先建立租约（含真实子进程那一路，只补建租约，不许删改既有断言）。",
     "expect": "C-04 退出 0：预算模块既有用例全绿，断言零改动。",
     "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_supervisor_budget", "expect_exit": 0}},
    {"n": 5, "intent": "green",
     "do": "原样执行该验收命令（AC-206/c1：Worker/Reviewer 与旧 epoch 会话被拒）。",
     "expect": "AC-206/c1 退出 0：角色与旧 epoch 拒收路径未被收紧动作改坏。",
     "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_supervisor_handover.Lease.test_denied_for_worker_and_stale_epoch", "expect_exit": 0}},
]

TASK = {
    "task_id": "T05",
    "title": "租约守卫 fail-closed：无租约一律拒（含两份既有夹具补建租约）",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "T01 第 1 轮评审的 P1（F-01）要求督导 CLI 在无租约时无条件拒收，而仓库里两份既有回归夹具"
                    "在无租约条件下直接调用这些命令并断言成功——它们不在 T01 写集内。本任务只做这一件事："
                    "把守卫收紧成 fail-closed，并让那两份夹具先建租约，既有断言一处不改。",
    "prerequisite": ["prd_registered(PRD-0001,40)", "milestone_confirmed(M9)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "无租约调用督导队列命令被拒（fail-closed），且没有放行开关可绕过。"},
        {"id": "X-02", "kind": "machine", "run": "C-03",
         "assert": "队列模块既有用例全绿：夹具改成先建租约，断言零改动。"},
        {"id": "X-03", "kind": "machine", "run": "C-04",
         "assert": "预算模块既有用例全绿（含真实子进程路径）：夹具改成先建租约，断言零改动。"},
        {"id": "X-04", "kind": "machine", "run": "C-05",
         "assert": "AC-206/c1 仍成立：角色不符与旧 epoch 的拒收路径未被本次收紧破坏。"},
    ],
    "must_not": [
        "不得放宽租约守卫：不许保留任何「无租约放行」的开关或环境变量旁路",
        "不得删除或弱化两份既有夹具的断言（只许在夹具里补建租约）",
        "不得改 supervisor_wake.py、supervisor_lease.py、图纸、账本、评审记录、派发事实",
        "不得让 supervisor.py 超过 400 行，也不得为腾行数删判据",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/supervisor.py",
         "shape": "队列管理与裁决命令的租约守卫改成 fail-closed，删除「无租约放行」开关",
         "infrastructure": {"owner": "supervisor", "reason": "既有 cli 模块；只收紧守卫，不新增开关"},
         "req_refs": ["REQ-180"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_supervisor_queue.py",
         "shape": "夹具先建租约再调用队列命令，断言零改动",
         "infrastructure": {"owner": "T05", "reason": "既有回归夹具；只补建租约"},
         "req_refs": ["REQ-180"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/test_supervisor_budget.py",
         "shape": "三处无租约调用改成先建租约（含子进程路径），断言零改动",
         "infrastructure": {"owner": "T05", "reason": "既有回归夹具；只补建租约"},
         "req_refs": ["REQ-180"]},
        {"id": "D-04", "kind": "artifact", "name": "tests/test_supervisor_lease_guard_cli.py",
         "shape": "新增用例：无租约调用督导队列命令必须被拒，零派发事实落账",
         "infrastructure": {"owner": "T05", "reason": "本任务新增的守卫回归用例"},
         "req_refs": ["REQ-180"]},
    ],
    "done_when": {
        "evidence": [s["run"]["id"] for s in STEPS],
        "fail": [
            "无租约调用仍返回成功，或留了「无租约放行」的开关",
            "为了过用例删改既有断言",
            "supervisor.py 超过 400 行，或改了本任务写集之外的文件",
        ],
    },
    "traces": {"prd": prd, "req_refs": ["REQ-180"], "ac_refs": ["AC-206"]},
    "touches": ["contract"],
    "declarations": {
        "authority_of": ["supervisor#SupervisorLeaseGuard"],
        "owners": [],
        "writes": [],
        "created": ["tests/test_supervisor_lease_guard_cli.py"],
        "modified": [
            {"path": "src/codist/supervisor.py", "reason": "T05 把租约守卫改成 fail-closed，删除无租约放行开关"},
            {"path": "tests/test_supervisor_queue.py", "reason": "T05 让既有夹具先建租约，断言零改动"},
            {"path": "tests/test_supervisor_budget.py", "reason": "T05 让既有夹具先建租约，断言零改动"},
        ],
    },
    "steps": STEPS,
}

block = json.loads(json.dumps(block))
block.pop("confirmation", None)
block["revision"] = 3
block["tasks"] = [t for t in block["tasks"] if t.get("task_id") != "T05"] + [TASK]
digest = drawing_schema.drawing_hash(block)
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}

prose = [
    "# DRW-0030 M9：督导租约仓外化、温/冷交接与临时单独任务（REQ-180 / REQ-181）",
    "",
    f"> rev3（{AT}）：`--reason repair` 追加 `T05`（`fix-only`）。起因：`T01` 第 1 轮评审的 P1（`F-01`）要求督导 CLI",
    "> 在无租约时无条件拒收，而仓库里两份既有回归夹具在无租约条件下直接调用这些命令并断言成功——",
    "> 它们不在 `T01` 写集内。本版本只追加这一个修复任务：把守卫收紧成 fail-closed，并让那两份夹具先建租约。",
    "> 任务 `T01`–`T04` 的定义、范围与禁写清单一处不动。",
    "",
]
body = "\n".join(prose) + "\n" + FENCE + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
out = Path("run/investigations/staging/DRAW-0030")
out.mkdir(parents=True, exist_ok=True)
(out / "DRW-0030.rev3.md").write_text(body, encoding="utf-8", newline="\n")
print("drawing_hash", digest)
print("tasks", [(t["task_id"], t["kind"]) for t in block["tasks"]])
print("bytes", len(body.encode("utf-8")))
