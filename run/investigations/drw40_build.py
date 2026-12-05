"""生成 DRW-0040（M9 修复：守护进程入口 `run` 无条件判定租约）候选稿与干跑记录。

用法：py -X utf8 run/investigations/drw40_build.py <at ISO-8601 带时区>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import drawing_schema  # noqa: E402

AT = sys.argv[1]
CAP = "operator@2026-11-27:unattended-M9#DRW-0040-run-guard"
PRD = {"id": "PRD-0001", "rev": 43, "hash": "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"}
ARCH = {"arch_id": "ARCH-0001", "revision": 47, "hash": "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"}
FENCE = "```" + "codist-drawing\n"

src_text = Path("run/investigations/staging/DRAW-0039/DRW-0039.draft.md").read_text(encoding="utf-8")
i, j = src_text.index(FENCE) + len(FENCE), 0
j = src_text.index("\n```", i)
TPL = json.loads(src_text[i:j])

NEW_TEST = "{python} -m unittest tests.test_supervisor_run_guard"

STEPS = [
    {"n": 1, "intent": "red",
     "do": "新建 tests/test_supervisor_run_guard.py：在隔离的临时 CODIST_HOME（仓外）与临时项目根里，先给该项目造一份属于别的会话的活动租约，"
           "然后在不带任何租约环境变量的情况下调用督导 `run` 入口，断言它被拒（非 0 退出、报租约类错误码），且在拒绝路径零派发事实落账。"
           "当前实现因为没有身份就跳过租约判定，用例必须失败（AssertionError，不是导入错误）。",
     "expect": "`tests.test_supervisor_run_guard.RunGuard.test_foreign_live_lease_refused` 在 `entrypoint:EP-01` 与 `W-01` 这条边上失败："
               "无身份调用仍被放行。",
     "run": {"id": "C-01", "cmd": NEW_TEST, "expect_exit": 1}},
    {"n": 2, "intent": "green",
     "do": "把 src/codist/supervisor.py 的 `_run` 守卫改成无条件判定：带身份按现规则授权；不带身份但项目已有他人的活动租约一律拒；"
           "不带身份且没有活动租约时按「引导新督导」放行，并把这次引导记成可核事实。不许出现「既无身份也不查租约」的静默放行。",
     "expect": "C-01 退出 0：他人的活动租约在场时，无身份调用督导 `run` 被拒。",
     "run": {"id": "C-02", "cmd": NEW_TEST, "expect_exit": 0}},
    {"n": 3, "intent": "green",
     "do": "把 tests/test_worker_entry.py 夹具里落在工作树内的运行时目录挪到仓外临时目录（`CODIST_HOME` 不再位于 `--root` 之内），"
           "让继承该夹具的模块满足「租约必须在仓外」的硬要求；断言零改动。",
     "expect": "C-03 退出 0：唤醒模块既有用例全绿（7 处无租约调用 `run` 走引导路径）。",
     "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0}},
    {"n": 4, "intent": "green",
     "do": "同上，确认继承同一夹具的简报模块全绿。",
     "expect": "C-04 退出 0：简报模块既有用例全绿。",
     "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_supervisor_briefs", "expect_exit": 0}},
    {"n": 5, "intent": "green",
     "do": "把 tests/test_supervisor_loop.py 的「第二个实例被拒」用例对齐到新的判定路径（断言同一事实：第二个实例被拒；"
           "错误码按实际返回的那个写，不许把断言改成只看退出码）。",
     "expect": "C-05 退出 0：双实例互斥用例全绿，拒绝事实仍被断言。",
     "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_supervisor_loop", "expect_exit": 0}},
    {"n": 6, "intent": "green",
     "do": "原样执行该验收命令（队列：三张图按序自动激活至全部收口）。",
     "expect": "AC-199/c1 退出 0：三张图按序自动激活用例全绿。",
     "run": {"id": "C-06", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueOrder.test_three_drawings_in_order", "expect_exit": 0}},
    {"n": 7, "intent": "green",
     "do": "原样执行该验收命令（跨图依赖倒置入队被当场拒收）。",
     "expect": "AC-199/c2 退出 0：依赖倒置入队仍被拒。",
     "run": {"id": "C-07", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueOrder.test_dependency_inversion_rejected", "expect_exit": 0}},
    {"n": 8, "intent": "green",
     "do": "原样执行该验收命令（独立 repair 图压栈后弹回主图）。",
     "expect": "AC-199/c3 退出 0：压栈 repair 图收口后自动弹回主图未完任务。",
     "run": {"id": "C-08", "cmd": "{python} -m unittest tests.test_supervisor_queue.RepairStack.test_pop_back_to_main", "expect_exit": 0}},
    {"n": 9, "intent": "green",
     "do": "原样执行该验收命令（阶段代签委派推进与缺委派挡确认门）。",
     "expect": "AC-199/c4 退出 0：有阶段委派时自动推进、缺委派时停在确认门。",
     "run": {"id": "C-09", "cmd": "{python} -m unittest tests.test_supervisor_queue.Delegation.test_stage_delegation_advances_and_missing_blocks_confirm", "expect_exit": 0}},
    {"n": 10, "intent": "green",
     "do": "原样执行该验收命令（队列跑空与里程碑覆盖门）。",
     "expect": "AC-199/c5 退出 0：队列耗尽与里程碑覆盖门判定不变。",
     "run": {"id": "C-10", "cmd": "{python} -m unittest tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close", "expect_exit": 0}},
]

TASK = {
    "task_id": "T01",
    "title": "守护进程入口 `run` 无条件判定租约（三处夹具把运行时目录挪出工作树）",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "`DRW-0030/T01` 的评审 P1 要求 `run` 不得在无身份时静默放过；直接收紧会打红 18 处无租约调用"
                    "（唤醒 7 处、简报 11 处），因为它们继承的夹具把 `CODIST_HOME` 设在项目工作树内、而租约硬要求落在仓外。"
                    "本图把 `run` 改成无条件判定，并把这几处夹具的运行时目录挪到仓外，一处断言都不删。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "他人的活动租约在场时，无身份调用督导 `run` 被拒；不存在「既无身份也不查租约」的静默放行。"},
        {"id": "X-02", "kind": "machine", "run": "C-03",
         "assert": "唤醒模块 7 处无租约调用在夹具挪出工作树后仍全绿（走引导路径），断言零改动。"},
        {"id": "X-03", "kind": "machine", "run": "C-04", "assert": "简报模块 11 处无租约调用仍全绿。"},
        {"id": "X-04", "kind": "machine", "run": "C-05",
         "assert": "双实例互斥用例仍断言「第二个实例被拒」，只对齐错误码不弱化断言。"},
        {"id": "X-05", "kind": "machine", "run": "C-06",
         "assert": "AC-199/c1：三张图按序自动激活至全部收口——守卫收紧后队列调度语义不变。"},
        {"id": "X-06", "kind": "machine", "run": "C-08", "assert": "AC-199/c3：独立 repair 图压栈、收口后自动弹回主图未完任务。"},
    ],
    "must_not": [
        "不许放宽租约必须落在仓外这条硬要求，也不许在运行时目录落入工作树时跳过判定（那会变成新旁路）",
        "不许删除或跳过既有断言，只许把夹具的运行时目录挪出工作树、并按实际返回码对齐双实例用例",
        "不许改 supervisor_wake.py、supervisor_queue.py、channel_adapter.py、图纸、账本、评审记录、派发事实",
        "不许让 supervisor.py 超过 400 行，也不许为腾行数删判据",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/supervisor.py",
         "shape": "`run` 守卫改成无条件判定：带身份授权、他人活动租约拒、无租约引导并记事实",
         "infrastructure": {"owner": "supervisor", "reason": "既有 cli 模块；只改守卫判定，不新增开关"},
         "req_refs": ["REQ-173"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_worker_entry.py",
         "shape": "夹具的运行时目录挪到仓外临时目录，断言零改动",
         "infrastructure": {"owner": "T01", "reason": "既有测试夹具；只改运行时目录位置"},
         "req_refs": ["REQ-173"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/test_supervisor_loop.py",
         "shape": "双实例互斥用例按实际返回码对齐，断言事实不变",
         "infrastructure": {"owner": "T01", "reason": "既有回归用例；只对齐错误码"},
         "req_refs": ["REQ-173"]},
        {"id": "D-04", "kind": "artifact", "name": "tests/test_supervisor_run_guard.py",
         "shape": "新增用例：他人活动租约在场时无身份调用 `run` 被拒，零派发事实落账",
         "infrastructure": {"owner": "T01", "reason": "本图新增的入口守卫回归用例"},
         "req_refs": ["REQ-173"]},
        {"id": "D-05", "kind": "artifact", "name": "tests/test_supervisor_wake.py",
         "shape": "只读复用：既有唤醒用例，只执行不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试文件"}, "req_refs": ["REQ-173"]},
        {"id": "D-06", "kind": "artifact", "name": "tests/test_supervisor_briefs.py",
         "shape": "只读复用：既有简报案用例，只执行不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试文件"}, "req_refs": ["REQ-173"]},
        {"id": "D-08", "kind": "artifact", "name": "tests/test_supervisor_queue.py",
         "shape": "只读复用：既有队列用例，只执行不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试文件"}, "req_refs": ["REQ-173"]},
        {"id": "D-07", "kind": "artifact", "name": "tests/test_supervisor_handover.py",
         "shape": "只读复用：既有租约交接用例，只执行不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试文件"}, "req_refs": ["REQ-173"]},
    ],
    "done_when": {
        "evidence": [s["run"]["id"] for s in STEPS],
        "fail": [
            "无身份调用 `run` 仍被静默放行，或运行时目录落在工作树时跳过判定",
            "为了让用例过而删除/跳过断言，或放宽租约必须在仓外的硬要求",
            "supervisor.py 超过 400 行，或改了本图写集之外的文件",
        ],
    },
    "traces": {"prd": PRD, "req_refs": ["REQ-173"], "ac_refs": ["AC-199"]},
    "touches": [],
    "declarations": {
        "authority_of": ["supervisor#SupervisorLeaseGuard"],
        "owners": [],
        "writes": [],
        "created": ["tests/test_supervisor_run_guard.py"],
        "modified": [
            {"path": "src/codist/supervisor.py", "reason": "T01 把 `run` 守卫改成无条件判定，去掉无身份静默放行"},
            {"path": "tests/test_worker_entry.py", "reason": "T01 把夹具运行时目录挪出工作树，断言零改动"},
            {"path": "tests/test_supervisor_loop.py", "reason": "T01 按实际返回码对齐双实例互斥用例"},
        ],
    },
    "steps": STEPS,
}

BLOCK = json.loads(json.dumps(TPL))
BLOCK.pop("confirmation", None)
BLOCK["drawing_id"] = "DRW-0040"
BLOCK["revision"] = 1
BLOCK["title"] = "M9 修复：守护进程入口 `run` 无条件判定租约（REQ-180 / AC-206）"
BLOCK["prd"] = PRD
BLOCK["architecture"]["arch"] = ARCH
BLOCK["architecture"]["modules"] = [{
    "id": "supervisor",
    "layer": "cli",
    "path_prefix": "src/codist/supervisor.py",
    "responsibility": "机器督导统一 CLI 入口：队列、干预、运行与收口命令，租约鉴权在入口处统一判定",
    "change_reason": "REQ-180 / AC-206：`DRW-0030/T01` 的评审 P1 指出守护进程入口 `run` 在无身份时静默放过；"
                     "本图改成无条件判定，并把三处夹具的运行时目录挪出工作树，使 18 处无租约调用走引导路径",
}]
BLOCK["architecture"]["entrypoints"] = [{"id": "EP-01", "kind": "test", "created_by": "T01", "invoke": NEW_TEST, "auth": "none",
                                         "limits": {"timeout_s": 600}, "e2e": {"cmd": NEW_TEST, "expect_exit": 0}}]
BLOCK["architecture"]["wiring"] = [{
    "id": "W-01", "from": "entrypoint:EP-01", "to": "supervisor#SupervisorLeaseGuard",
    "negative_case": "若守卫在无身份时仍直接放过，或运行时目录落在工作树内就跳过判定，这条负例必须失败："
                     "宁可用引导路径显式记账，也不许给入口留静默旁路。",
    "e2e": {"cmd": NEW_TEST, "expect_exit": 0},
    "negative": {"cmd": NEW_TEST, "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
}]
BLOCK["handover"] = [{"module": "supervisor", "to_drawing": "DRW-0040", "to_task": "T01", "capability_ref": CAP}]
BLOCK["scope"] = {"req_refs": ["REQ-173"], "ac_refs": ["AC-199"]}
BLOCK["forbidden"] = [
    ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
    "dispatch/**/dry-run.md", "src/codist/supervisor_wake.py", "src/codist/supervisor_queue.py",
    "src/codist/channel_adapter.py", ".codist/agents.json", "tests/test_supervisor_handover.py",
]
BLOCK["tasks"] = [TASK]

HEADER = f"""# DRW-0040 M9 修复：守护进程入口 `run` 无条件判定租约（REQ-180 / AC-206）

> rev1（{AT}）：独立 repair 图，压栈在最前。它只解一件事——**守护进程入口不许有静默旁路**。
>
> 起因：`DRW-0030/T01` 的评审 P1 指出 `src/codist/supervisor.py` 的 `_run` 在**没有租约环境变量**时跳过鉴权。
> 直接收紧会打红 18 处无租约调用（`tests/test_supervisor_wake.py` 7 处、`tests/test_supervisor_briefs.py` 11 处）——
> 它们继承的夹具把 `CODIST_HOME` 设在**项目工作树内**，而租约硬要求落在仓外，于是「收紧」与「既有回归」互相排斥。
> 本仓没有可用的争议裁决实现（`review.adjudicate` 在 M6 直接报能力不足），所以这条 P1 只能靠改代码收敛。
>
> 本图把 `run` 改成无条件判定，并把这几处夹具的运行时目录挪到仓外；**一处断言都不删**。
>
> 不做的事：不放宽「租约必须落在仓外」；不在运行时目录落入工作树时跳过判定；不动 `supervisor_wake.py` 与 `supervisor_queue.py`。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后弹回 `DRW-0030`） |
| 需求 | `REQ-180`（督导代决权与唯一租约） |
| 验收 | `AC-206` |
| PRD | `PRD-0001` rev43（`{PRD['hash']}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH['hash']}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/supervisor.py`、`tests/test_worker_entry.py`、`tests/test_supervisor_loop.py`、新建 `tests/test_supervisor_run_guard.py` |

## 2. 判据（要达成的性质）

1. **没有静默旁路**：`run` 三条路径各自有明确判定——带身份按规则授权；他人活动租约拒；无租约走引导并记账。
2. **租约仍在仓外**：不许为了迁就夹具把租约写进工作树，也不许在运行时目录落入工作树时跳过判定。
3. **既有回归零删改**：18 处无租约调用通过「夹具的运行时目录挪出工作树」继续绿，断言一条不删。
"""

DRY = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、4 个写集文件

## 为什么出这张图

`DRW-0030/T01` 的评审 P1：`run` 在无租约身份时跳过鉴权。收紧会打红 18 处无租约调用，因为它们的夹具把运行时目录设在
项目工作树内、而租约硬要求落在仓外。本图把 `run` 改成无条件判定，并把夹具运行时目录挪出工作树，一处断言都不删。

## 缺口清单

1. [P2] **`supervisor.py` 属主是既有 cli 模块**：本图在 `handover` 里接手 T01 写权。
2. [P2] **不许用「跳过判定」换绿灯**：运行时目录落入工作树时必须仍然拒绝或走引导，不能放行。
3. [P2] **双实例用例只许对齐错误码**：断言「第二个实例被拒」这个事实必须保留。
4. [P3] **不动 `supervisor_wake.py` 与 `supervisor_queue.py`**：它们在禁改清单里。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 第 2 条与 `must_not` 第 1 条。 |
| 3 | 已闭环：写进 `must_not` 第 2 条与 expected `X-04`。 |
| 4 | 已闭环：禁改清单。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、4 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `supervisor_wake.py`、`supervisor_queue.py`、`channel_adapter.py`、`.codist/agents.json` 都在禁改清单里。
"""


def main() -> int:
    digest = drawing_schema.drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + FENCE + json.dumps(BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    out = Path("run/investigations/staging/DRAW-0040")
    out.mkdir(parents=True, exist_ok=True)
    (out / "DRW-0040.draft.md").write_text(body, encoding="utf-8", newline="\n")
    (out / "dry-run.md").write_text(DRY.replace("__HASH__", digest), encoding="utf-8", newline="\n")
    print("drawing_hash", digest)
    print("bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
