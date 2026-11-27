"""生成 DRW-0039（M9 修复：督导 CLI 租约守卫 fail-closed）候选稿与干跑记录。

用法：py -X utf8 run/investigations/drw39_build.py <at ISO-8601 带时区>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import drawing_schema  # noqa: E402

AT = sys.argv[1]
CAP = "operator@2026-11-27:unattended-M9#DRW-0039-lease-guard"
PRD = {"id": "PRD-0001", "rev": 43, "hash": "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"}
ARCH = {"arch_id": "ARCH-0001", "revision": 47, "hash": "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"}
TPL = json.loads(Path("run/investigations/drw36_block.json").read_text(encoding="utf-8"))
NEW = "{python} -m unittest tests.test_supervisor_lease_guard"
QUEUE = "tests.test_supervisor_queue"

STEPS = [
    {"n": 1, "intent": "red",
     "do": "新建 tests/test_supervisor_lease_guard.py：在隔离的临时运行时根与全新项目里，不建任何租约、不设租约环境变量，"
           "直接调用督导 CLI 的队列管理命令，断言它被拒（非 0 退出且报字段越界），且拒绝路径零派发事实落账。"
           "此时实现仍带「无租约放行」的开关，用例必须失败。",
     "expect": "`tests.test_supervisor_lease_guard.FailClosed.test_unleased_queue_cli_rejected` 在 `entrypoint:EP-01` 与 `W-01` 这条边上失败（AssertionError：无租约调用仍成功）。",
     "run": {"id": "C-01", "cmd": NEW, "expect_exit": 1}},
    {"n": 2, "intent": "green",
     "do": "把 src/codist/supervisor.py 里督导管理命令的租约守卫改成 fail-closed：删掉「无租约放行」的开关，无租约一律拒；"
           "保留既有可显式注入租约的路径，不放宽判定。",
     "expect": "C-01 退出 0：无租约调用督导队列命令被拒，且没有放行开关可绕过。",
     "run": {"id": "C-02", "cmd": NEW, "expect_exit": 0}},
    {"n": 3, "intent": "green",
     "do": "把 tests/test_supervisor_queue.py 的夹具改成先建立租约（或在夹具里显式注入租约）再调用督导命令，既有断言一处不改。",
     "expect": "AC-199/c1 退出 0：三张图按序自动激活用例全绿（夹具已先建租约）。",
     "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order", "expect_exit": 0}},
    {"n": 4, "intent": "green",
     "do": "原样执行该验收命令（跨图依赖倒置入队被拒）。",
     "expect": "AC-199/c2 退出 0：依赖倒置入队仍被当场拒收。",
     "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueOrder.test_dependency_inversion_rejected", "expect_exit": 0}},
    {"n": 5, "intent": "green",
     "do": "原样执行该验收命令（独立 repair 图压栈后弹回主图）。",
     "expect": "AC-199/c3 退出 0：压栈 repair 图收口后自动弹回主图未完任务。",
     "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_supervisor_queue.RepairStack.test_pop_back_to_main", "expect_exit": 0}},
    {"n": 6, "intent": "green",
     "do": "原样执行该验收命令（阶段代签委派推进与缺委派挡确认门）。",
     "expect": "AC-199/c4 退出 0：有阶段委派时自动推进、缺委派时在确认门前停。",
     "run": {"id": "C-06", "cmd": "{python} -m unittest tests.test_supervisor_queue.Delegation.test_stage_delegation_advances_and_missing_blocks_confirm", "expect_exit": 0}},
    {"n": 7, "intent": "green",
     "do": "原样执行该验收命令（队列跑空与里程碑覆盖门）。",
     "expect": "AC-199/c5 退出 0：队列耗尽与里程碑覆盖门判定不变。",
     "run": {"id": "C-07", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close", "expect_exit": 0}},
    {"n": 8, "intent": "green",
     "do": "把 tests/test_supervisor_budget.py 里无租约调用督导命令的三处（含真实子进程那一路）改成先建立租约，既有断言一处不改，然后跑整模块。",
     "expect": "C-08 退出 0：预算模块既有用例全绿，断言零改动。",
     "run": {"id": "C-08", "cmd": "{python} -m unittest tests.test_supervisor_budget", "expect_exit": 0}},
]

TASK = {
    "task_id": "T01",
    "title": "督导 CLI 租约守卫 fail-closed：无租约一律拒（两处既有夹具补建租约）",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "`DRW-0030/T01` 的评审 P1 要求督导管理命令在无租约时无条件拒收，但仓库里两处既有回归夹具"
                    "在无租约条件下直接调用这些命令并断言成功——它们不在那张图的写集里。本图只做这一件事："
                    "把守卫收紧成 fail-closed，并让两处夹具先建租约，既有断言一处不改。单任务、四个写集文件。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "无租约调用督导管理命令被拒（fail-closed），没有放行开关可绕过，且拒绝路径零派发事实落账。"},
        {"id": "X-02", "kind": "machine", "run": "C-03", "assert": "AC-199/c1：三张图按序自动激活至全部收口——夹具补建租约后仍全绿。"},
        {"id": "X-03", "kind": "machine", "run": "C-04", "assert": "AC-199/c2：跨图依赖倒置入队仍被当场拒收。"},
        {"id": "X-04", "kind": "machine", "run": "C-05", "assert": "AC-199/c3：独立 repair 图压栈、收口后自动弹回主图未完任务。"},
        {"id": "X-05", "kind": "machine", "run": "C-06", "assert": "AC-199/c4：有阶段代签委派时自注册 PRD 推进至施工，缺委派时停在确认门。"},
        {"id": "X-06", "kind": "machine", "run": "C-07", "assert": "AC-199/c5：队列耗尽与里程碑覆盖门判定不变。"},
        {"id": "X-07", "kind": "machine", "run": "C-08", "assert": "预算模块既有用例全绿（含真实子进程路径），断言零改动。"},
    ],
    "must_not": [
        "不得保留任何「无租约放行」的开关或环境变量旁路",
        "不得删除或弱化既有夹具断言（只许在夹具里补建租约）",
        "不得改 supervisor_lease.py、supervisor_wake.py、图纸、账本、评审记录、派发事实",
        "不得让 supervisor.py 超过 400 行，也不许为腾行数删判据",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/supervisor.py",
         "shape": "督导管理命令的租约守卫改成 fail-closed，删除无租约放行开关",
         "infrastructure": {"owner": "supervisor", "reason": "既有 cli 模块；只收紧守卫，不新增开关"},
         "req_refs": ["REQ-173"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_supervisor_queue.py",
         "shape": "夹具先建租约再调用督导命令，断言零改动",
         "infrastructure": {"owner": "T01", "reason": "既有回归夹具；只补建租约"},
         "req_refs": ["REQ-173"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/test_supervisor_budget.py",
         "shape": "三处无租约调用改成先建租约（含子进程路径），断言零改动",
         "infrastructure": {"owner": "T01", "reason": "既有回归夹具；只补建租约"},
         "req_refs": ["REQ-173"]},
        {"id": "D-04", "kind": "artifact", "name": "tests/test_supervisor_lease_guard.py",
         "shape": "新增用例：无租约调用督导管理命令必须被拒，零派发事实落账",
         "infrastructure": {"owner": "T01", "reason": "本图新增的守卫回归用例"},
         "req_refs": ["REQ-173"]},
    ],
    "done_when": {
        "evidence": [s["run"]["id"] for s in STEPS],
        "fail": [
            "无租约调用仍返回成功，或留了「无租约放行」的开关",
            "为了过用例删改既有断言",
            "supervisor.py 超过 400 行，或改了本图写集之外的文件",
        ],
    },
    "traces": {"prd": PRD, "req_refs": ["REQ-173"], "ac_refs": ["AC-199"]},
    "touches": [],
    "declarations": {
        "authority_of": ["supervisor#SupervisorLeaseGuard"],
        "owners": [],
        "writes": [],
        "created": ["tests/test_supervisor_lease_guard.py"],
        "modified": [
            {"path": "src/codist/supervisor.py", "reason": "T01 把租约守卫改成 fail-closed，删除无租约放行开关"},
            {"path": "tests/test_supervisor_queue.py", "reason": "T01 让既有夹具先建租约，断言零改动"},
            {"path": "tests/test_supervisor_budget.py", "reason": "T01 让既有夹具先建租约，断言零改动"},
        ],
    },
    "steps": STEPS,
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0039",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：督导 CLI 租约守卫 fail-closed（REQ-173 / AC-199）",
    "prd": PRD,
    "architecture": {
        "arch": ARCH,
        "layers": TPL["architecture"]["layers"],
        "modules": [{
            "id": "supervisor",
            "layer": "cli",
            "path_prefix": "src/codist/supervisor.py",
            "responsibility": "机器督导统一 CLI 入口：队列、干预、运行与收口命令，租约鉴权在入口处统一判定",
            "change_reason": "REQ-173 / AC-199：`DRW-0030/T01` 的评审 P1 要求无租约一律拒，"
                             "但两处既有回归夹具在无租约条件下调用并断言成功，且不在那张图写集内；"
                             "本图把守卫收紧成 fail-closed 并让夹具先建租约，判定不放宽",
        }],
        "forbidden_edges": TPL["architecture"]["forbidden_edges"],
        "ceilings": TPL["architecture"]["ceilings"],
        "entrypoints": [{"id": "EP-01", "kind": "test", "created_by": "T01", "invoke": NEW, "auth": "none",
                         "limits": {"timeout_s": 600}, "e2e": {"cmd": NEW, "expect_exit": 0}}],
        "wiring": [{
            "id": "W-01", "from": "entrypoint:EP-01", "to": "supervisor#SupervisorLeaseGuard",
            "negative_case": "守卫若再次出现「无租约放行」的开关，或夹具改用删除断言来通过，"
                             "无租约调用必须仍被拒：宁可让夹具显式建租约，也不许给守卫开后门。",
            "e2e": {"cmd": NEW, "expect_exit": 0},
            "negative": {"cmd": NEW, "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
        }],
    },
    "handover": [{"module": "supervisor", "to_drawing": "DRW-0039", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-173"], "ac_refs": ["AC-199"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "dispatch/**/dry-run.md", "src/codist/supervisor_wake.py", "src/codist/supervisor_lease.py",
        "src/codist/supervisor_queue.py", ".codist/agents.json", "tests/test_supervisor_handover.py",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0039 M9 修复：督导 CLI 租约守卫 fail-closed（REQ-173 / AC-199）

> rev1（{AT}）：独立 repair 图，压栈在最前。它只解一件事——**督导管理命令在无租约时必须拒**。
>
> 起因：`DRW-0030/T01` 第 1 轮把仓外租约、单会话单项目、epoch 防伪都做完了（`supervisor_lease.py` 397 行，
> 三门 + 架构检查 + 11 个相邻模块全绿），但评审留了一条 P1：队列管理与裁决命令仍带着「无租约放行」的开关，
> 全新项目上无租约也能改队列。要按评审收紧，就会打红两处既有回归夹具
> （`tests/test_supervisor_queue.py` 与 `tests/test_supervisor_budget.py` 在无租约条件下直接调用这些命令并断言成功），
> 而它们不在那张图的写集里。
>
> 本图把守卫收紧成 fail-closed，并让那两处夹具先建租约；**既有断言一处不改**。
>
> 不做的事：不动 `supervisor_lease.py` 与 `supervisor_wake.py`；不给守卫留任何旁路开关；不做 Git 写操作。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后弹回 `DRW-0030`） |
| 需求 | `REQ-173`（图纸调度与队列权威） |
| 验收 | `AC-199` |
| PRD | `PRD-0001` rev43（`{PRD['hash']}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH['hash']}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/supervisor.py`、`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`、新建 `tests/test_supervisor_lease_guard.py` |

## 2. 判据（要达成的性质）

1. **无租约即拒**：全新项目、无租约、无租约环境变量时，督导管理命令一律非 0 退出，且拒绝路径零派发事实落账。
2. **没有旁路**：实现里不存在「无租约放行」的开关或环境变量旁路。
3. **夹具自建租约**：两处既有回归夹具改成先建租约再调用命令，既有断言一处不改。
"""

DRY = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、4 个写集文件

## 为什么出这张图

`DRW-0030/T01` 第 1 轮评审留下 P1：督导管理命令仍带「无租约放行」开关，全新项目无租约也能改队列。
按评审收紧会打红两处既有回归夹具（它们不在那张图写集里），所以单开这张图，只做「守卫 fail-closed + 夹具补建租约」。

## 缺口清单

1. [P2] **`supervisor.py` 属主是既有 cli 模块**：本图在 `handover` 里接手 T01 写权。
2. [P2] **只许在夹具里补建租约**：不许删改既有断言，否则就是用删测试换绿灯。
3. [P2] **不许留旁路**：任何「无租约放行」的开关（含环境变量）都算没修好。
4. [P3] **`supervisor_lease.py` 不动**：它是 `DRW-0030/T01` 的产物，本图只消费。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 第 3 条、`must_not` 第 2 条与 expected `X-02`。 |
| 3 | 已闭环：写进 §2 第 2 条与 `must_not` 第 1 条。 |
| 4 | 已闭环：写进禁改清单与图头「不做的事」。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、4 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `supervisor_lease.py`、`supervisor_wake.py`、`supervisor_queue.py`、`.codist/agents.json` 都在禁改清单里。
- 判据只收紧守卫，不放宽：夹具补建租约，不许删断言。
"""


def main() -> int:
    digest = drawing_schema.drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    out = Path("run/investigations/staging/DRAW-0039")
    out.mkdir(parents=True, exist_ok=True)
    (out / "DRW-0039.draft.md").write_text(body, encoding="utf-8", newline="\n")
    (out / "dry-run.md").write_text(DRY.replace("__HASH__", digest), encoding="utf-8", newline="\n")
    print("drawing_hash", digest)
    print("bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
