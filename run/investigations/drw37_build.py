"""生成 DRW-0037（rev1）：跨图依赖与跳过语义在调度侧一致。用：py -X utf8 run/investigations/drw37_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0037-cross-deps"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-28T01:50:00+08:00"
NEW_TEST = "tests.test_next_cross_deps"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [
    {
        "id": "next_model",
        "layer": "domain",
        "path_prefix": "src/codist/next_model.py",
        "responsibility": "调度候选的纯判定（domain）：从 facts 里挑出第一个依赖真正满足的任务；依赖按 depends_on 的"
                          "本图/跨图坐标判定，skipped 不算完成，superseded 按 superseded_by 改指，判定复用 plan_model 的同一套纯函数",
        "change_reason": "REQ-40 / AC-53 / AC-56：_dep_done 私自重写了依赖判定并拒掉一切外图前缀，导致跨图依赖永远判未满足"
                         "（DRW-0028/T02、T03，DRW-0029/T03、T04，DRW-0030/T03、T04 共 6 处必撞）；同时把 skipped 当成完成，"
                         "违反 REQ-40。本图只换判定来源，不新建模块",
    },
    {
        "id": "next",
        "layer": "cli",
        "path_prefix": "src/codist/next.py",
        "responsibility": "只读事实生产与入口（cli）：把账本折叠成阶段判定所需的确定性 facts（含当前图任务状态、全仓已受理任务集、"
                          "仍生效的跳过记录），并负责路由输出；判定本身不在这一层",
        "change_reason": "REQ-40 / AC-53 / AC-56：facts 只带了当前图 task_states，判定侧拿不到别图的受理事实；任务状态也没按角色过滤。"
                         "顺带删掉与 next_model 重复的 _SKILLS/_render（R4 单一事实来源），行数只减不增",
    },
]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + NEW_TEST,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + NEW_TEST, "expect_exit": 0},
}]

WIRING = [{
    "id": "W-02",
    "from": "entrypoint:EP-01",
    "to": "next#collect_facts",
    "negative_case": "facts 只折叠当前图状态时，跨图依赖拿不到别图的受理事实，判定侧永远等不到；"
                     "角色不过滤时，伪造 worker 角色的受理会进入已受理集合——两条都用例 ①④ 从事实生产面反证。",
    "e2e": {"cmd": "{python} -m unittest " + NEW_TEST, "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest " + NEW_TEST + ".CrossDependencyTest.test_forged_worker_accepted_is_ignored",
        "expect_exit": 0,
        "error_code": "E_CAPABILITY",
    },
}, {
    "id": "W-01",
    "from": "entrypoint:EP-01",
    "to": "next_model#_ready_task",
    "negative_case": "依赖判定把「别图已受理」当成未满足、或把「被跳过」当成完成：前者让跨图依赖永远等不到、"
                     "督导每张多任务图都要人工补建 task.activated；后者违反 REQ-40，让下游在跳过任务未真正交付时就开跑。",
    "e2e": {"cmd": "{python} -m unittest " + NEW_TEST, "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest " + NEW_TEST + ".CrossDependencyTest.test_deferred_skip_does_not_satisfy_dependency",
        "expect_exit": 0,
        "error_code": "E_DEPEND_SKIPPED",
    },
}]

STEPS = [
    {
        "n": 1, "intent": "red",
        "action": "先把五条调度事实写成用例（不改实现）",
        "do": "新建 tests/test_next_cross_deps.py，用两份事件流 + 一张最小图纸夹具构造 facts，覆盖五条："
              "① 跨图依赖：甲方任务 depends_on 写 `DRW-BBBB/T01`，乙方已 task.accepted（且可先 drawing.closed）→ "
              "`next_model._ready_task` 必须返回该任务；把乙方的受理撤掉 → 返回 None。"
              "② deferred 跳过不满足下游：`task.skipped(kind=deferred)` 的任务即便在 task_states 里是 skipped，也不得满足下游依赖。"
              "③ superseded 改指：本图 T01 已 superseded_by T07、T07 accepted → 依赖 T01 的 T02 就绪；成环或缺 superseded_by → 不就绪且不抛未捕获异常。"
              "④ 角色过滤：伪造 `actor.role=worker` 的 task.accepted（事件形状合法）不得进入已受理集合。"
              "⑤ 兼容：只给 `{\"task_states\": {\"T01\": \"accepted\"}}` 的旧合成 facts 仍满足本图依赖；`{\"T01\": \"skipped\"}` 不得被当成完成。"
              "此步只写用例。",
        "expect": "C-01 退出 1：`CrossDependencyTest.test_cross_drawing_accepted_satisfies_dependency` 在 "
                  "`entrypoint:EP-01、next_model#_ready_task`（W-01）这条边上抛 AssertionError——旧实现对外图前缀一律返回 False。",
        "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEW_TEST, "expect_exit": 1},
    },
    {
        "n": 2, "intent": "green",
        "action": "事实生产补齐，判定改走 plan_model 的同一套纯函数",
        "do": "四处改到位：① next._task_states 加角色过滤（`ledger_core.allowed_roles(type)` 之外的角色事件不计入），"
              "并保留 `payload.drawing_id in (None, 当前图)` 的合成事件兼容；"
              "② next.collect_facts 新增两项只读事实：`accepted_tasks`（全仓按 (drawing_id, task_id) 折叠最后一次生命周期状态，"
              "取 state == accepted 的 `DRW-xxxx/Txx`，sorted）与 `skips`（`plan_model.fold_skips(events)`；"
              "SkipStateError 转 NextError 失败关闭，不静默吞坏账）；"
              "③ next_model._dep_done 改调 `plan_model.resolve_dependency` + `dependency_met`：入参从「完成集」换成「已受理集」，"
              "形如 `_ready_task`/`_missing_deps` 先用当前图 accepted（bare 与 qualified 两种）合并 `facts[\"accepted_tasks\"]` 得到 accepted 集合，"
              "候选排除仍用 `_task_done`（accepted 与 skipped 都不再被选为待派工）；"
              "④ 删 next.py 里与 next_model 重复的 `_SKILLS`（9 行）与 `_render`（21 行），改用 `next_model.skill_for`/`render_text`，"
              "并在 render_text 的 blocked 行补 `isinstance(item, str)` 过滤，保证 CLI 输出逐字不变。"
              "行数：next.py ≤ 630（现 641，先净删再补）、next_model.py ≤ 409（现 409，用删掉的 `_dep_done` 9 行抵）、plan_model.py 不动（547）。",
        "expect": "C-02 退出 0：新增五条用例全绿；`tests.test_next_stage tests.test_next_model_preflight tests.test_next_preflight` 不改一行仍全绿。",
        "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEW_TEST + " tests.test_next_stage "
                "tests.test_next_model_preflight tests.test_next_preflight", "expect_exit": 0},
    },
    {
        "n": 3, "intent": "green",
        "action": "回归督导派工与队列（同一个 _ready_task 的消费方）",
        "do": "原样执行该验收命令。",
        "expect": "C-03 退出 0：唤醒服务与队列用例全绿——单 tick 一动作、压栈 repair、pending 依次激活都没被改坏。",
        "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_wake tests.test_supervisor_queue",
                "expect_exit": 0},
    },
    {
        "n": 4, "intent": "green",
        "action": "回归委派锚与入口事实（facts 的另一个消费面）",
        "do": "原样执行该验收命令。",
        "expect": "C-04 退出 0：委派锚用例全绿——facts 里新增的 accepted_tasks/skips 没有改变既有委派与入口判定。",
        "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_delegation_anchor", "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "跨图依赖与跳过语义在调度侧一致：判定改走 plan_model，facts 补全仓已受理与跳过",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "DRW-0028 的 T01 验收后，督导在 T02 处报 `E_SUPERVISOR_WAKE_INVALID: no verified ready task`——"
                    "T02 依赖 DRW-0025/T05，而 next_model._dep_done 只认本图任务号与 `<当前图>/` 前缀，跨图依赖永远判未满足。"
                    "全仓还剩 5 处同类边（DRW-0028/T03，DRW-0029/T03、T04，DRW-0030/T03、T04），不修就要每张图都人工补建 task.activated，"
                    "长程自动推进名存实亡。根因在两层：facts 只生产当前图的状态；判定侧又私自重写依赖语义（还把 skipped 当完成，违反 REQ-40）。"
                    "所以在一张单任务 repair 图里把「事实生产 → 判定」一次性对齐 plan_model 的既有纯函数，不拖到收口轮。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "AC-53：同一里程碑多张图、依赖跨图时按依赖而不是按图号推进——别图已受理的 `DRW-xxxx/Txx` 依赖必须放行，"
                   "撤销受理后必须不放行；既有只带 task_states 的合成事实零改动兼容。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "AC-56：deferred 可复活但复活的顺序由图决定——未复活的 deferred 与任何 skipped 都不得满足下游；"
                   "superseded 按 superseded_by 多跳改指到真实未终止任务，成环/缺改指时失败关闭而不是静默放行。"},
        {"id": "X-03", "kind": "machine", "run": "C-02",
         "assert": "角色过滤：只有事件类型允许的角色（如 supervisor 写 task.accepted）能进入已受理集合；伪造 worker 角色的受理不生效。"},
        {"id": "X-04", "kind": "machine", "run": "C-03",
         "assert": "消费方未被改坏：唤醒服务与队列的既有用例全绿（单 tick 一动作、压栈 repair 与弹回、pending 依次激活）。"},
        {"id": "X-05", "kind": "manual",
         "assert": "AC-53：派工顺序按依赖而不是按图号（跨图依赖倒置在出图时被拒，见 drawing_graph 的 E_DEPEND_CYCLE/UNKNOWN 既有判定，本图只读复用）。"},
        {"id": "X-06", "kind": "manual",
         "assert": "AC-56：依赖 skipped 任务的边在出图时就被拒（E_DEPEND_SKIPPED）；本图只在调度侧做纵深防御，不改出图判据。"},
    ],
    "must_not": [
        "不得放宽依赖判定：跨图 accepted 必须放行，skipped / 未复活 deferred 必须阻断，两者都不能靠「宽容」糊过去",
        "不得改 supervisor_wake.py、supervisor_queue.py、plan_model.py、drawing_graph.py、supervisor.py",
        "不得改既有用例断言（只许新增 tests/test_next_cross_deps.py）",
        "不得为腾行数做纯格式化压行或删判据：next.py ≤ 641、next_model.py ≤ 409、plan_model.py 保持 547",
        "不得新增 PRD/ARCH 条目、不改 drawings/ 与 reviews/（图纸与债务表由督导维护）",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/next_model.py",
         "shape": "依赖判定改走 plan_model.resolve_dependency + dependency_met；accepted 集合由当前图 accepted 与 facts.accepted_tasks 合并；"
                  "render_text 对 blocked 行加 isinstance(str) 过滤",
         "infrastructure": {"owner": "next_model",
                            "reason": "既有 domain 模块（ARCH rev47 component=dispatch、layer=domain、status=existing）；只换判定来源，不新建模块。"},
         "req_refs": ["REQ-173", "REQ-174"]},
        {"id": "D-02", "kind": "artifact", "name": "src/codist/next.py",
         "shape": "facts 新增 accepted_tasks 与 skips；_task_states 按角色过滤；删掉重复的 _SKILLS/_render，改用 next_model.skill_for/render_text",
         "infrastructure": {"owner": "next",
                            "reason": "既有 cli 模块（ARCH rev47 component=dispatch、layer=cli、status=existing）；只改事实生产与输出接线。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/test_next_cross_deps.py",
         "shape": "新增五条用例：跨图 accepted 放行、deferred/skipped 阻断、superseded 改指与失败关闭、伪造角色不生效、旧合成 facts 兼容",
         "infrastructure": {"owner": "T01", "reason": "新文件；离线夹具，不依赖网络与真实账本。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-04", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：相邻模块原样执行，不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容），本图只执行。"},
         "req_refs": ["REQ-174"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04"],
        "fail": [
            "跨图已受理的依赖仍判未满足（同一道门还会再撞 5 次）",
            "deferred / skipped 仍被当成完成满足下游（REQ-40 违约）",
            "superseded 依赖未按 superseded_by 改指，或成环时静默放行",
            "伪造角色的受理事件能影响 accepted 集合",
            "改了既有用例断言，或 next.py 超 641 行 / next_model.py 超 409 行 / plan_model.py 被改动",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-173", "REQ-174"], "ac_refs": ["AC-53", "AC-56"]},
    "touches": [],
    "declarations": {
        "authority_of": ["next_model#_ready_task", "next#collect_facts"],
        "owners": [],
        "writes": [],
        "created": [{"path": "tests/test_next_cross_deps.py",
                     "reason": "T01 新增五条跨图依赖与跳过语义用例（跨图放行、deferred 阻断、superseded 改指、角色过滤、旧 facts 兼容）"}],
        "modified": [{"path": "src/codist/next_model.py",
                      "reason": "T01 把依赖判定换成 plan_model 的纯函数：accepted 集合含全仓已受理任务，skipped 不再算完成，superseded 按链改指"},
                     {"path": "src/codist/next.py",
                      "reason": "T01 补 accepted_tasks 与 skips 两项事实、状态按角色过滤，并删掉与 next_model 重复的 _SKILLS/_render"}],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0037",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：跨图依赖与跳过语义在调度侧一致（REQ-40 / AC-53 / AC-56）",
    "prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
    "architecture": {
        "arch": {"arch_id": "ARCH-0001", "revision": 47, "hash": ARCH_HASH},
        "layers": LAYERS,
        "modules": MODULES,
        "forbidden_edges": [
            {"from": "domain", "to": "service", "reason": "纯函数层不得反向依赖编排层"},
            {"from": "domain", "to": "io", "reason": "纯函数层不得触碰文件系统"},
            {"from": "domain", "to": "cli", "reason": "纯函数层不得依赖入口"},
            {"from": "io", "to": "service", "reason": "存储层不得反向依赖编排层"},
            {"from": "io", "to": "cli", "reason": "存储层不得依赖入口"},
            {"from": "service", "to": "cli", "reason": "编排层不得依赖入口"},
        ],
        "ceilings": {"file_lines": 700, "method_lines": 150, "type_members": 24},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "handover": [
        {"module": "next", "to_drawing": "DRW-0037", "to_task": "T01", "capability_ref": CAP},
        {"module": "next_model", "to_drawing": "DRW-0037", "to_task": "T01", "capability_ref": CAP},
    ],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-173", "REQ-174"], "ac_refs": ["AC-53", "AC-56"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/plan_model.py", "src/codist/supervisor_wake.py", "src/codist/supervisor_queue.py",
        "src/codist/supervisor.py", "src/codist/drawing_graph.py", "src/codist/drawing.py",
        "src/codist/review.py", "src/codist/review_schema.py", "src/codist/review_report.py",
        "src/codist/review_debt.py", "src/codist/submit.py", "src/codist/channel_adapter.py",
        ".codist/agents.json", "tests/test_next_stage.py", "tests/test_next_model_preflight.py",
        "tests/test_next_preflight.py", "tests/test_supervisor_wake.py", "tests/test_supervisor_queue.py",
        "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0037 M9 修复：跨图依赖与跳过语义在调度侧一致（REQ-40 / AC-53 / AC-56）

> rev1（{AT[:10]}）：独立 repair 图，插在 `DRW-0028` 的 T02 与 T03 之间压栈。它只解一件事——
> **调度侧对「依赖是否满足」的判定与出图侧、与 REQ-40 不一致**。
>
> 实测：`DRW-0028/T01` 验收后，督导报 `E_SUPERVISOR_WAKE_INVALID: no verified ready task`，T02 只能由督导手工建
> `task.activated` 才走起来。T02 声明 `depends_on: ["T01", "DRW-0025/T05"]`，`DRW-0025/T05` 早已 accepted，
> 但 `next_model._dep_done` 只认本图任务号与 `<当前图>/` 前缀，**任何外图坐标一律返回 False**——跨图依赖永远等不到。
>
> 全仓还剩 5 处同类边（`DRW-0028/T03`；`DRW-0029/T03`、`T04`；`DRW-0030/T03`、`T04`），不修就要每张图都人工补账，
> 长程自动推进名存实亡。
>
> 四层根因（修复必须四层一起动，否则评审仍会开 P1）：
>
> | 层 | 事实 | 后果 |
> |---|---|---|
> | 事实生产 | `next.collect_facts` 只折叠**当前图**的 `task_states`，别的图受理了什么都看不到 | 判定侧没有可用的跨图事实 |
> | 判定重复实现 | `next_model._dep_done` 私自重写本图/跨图判定，拒掉一切外图前缀；`plan_model.dependency_met`/`resolve_dependency` 早就是同一套口径 | R3/R4：一处语义两个实现，只有一个对 |
> | REQ-40 违约 | `_task_done` 把 `accepted` 与 `skipped` 一起当「完成」，既用来排除候选，也用来满足依赖；superseded 没走 `superseded_by` 改指 | deferred 跳过会被误判成已完成并放行下游 |
> | 角色/坐标 | `_task_states` 不校验 `actor.role`，也不按图纸生效 revision 归位 | 伪造角色的受理能影响判定 |
>
> 不做的事：不动 `close_packet` / `exhaustion()` / `review_lenses._delta`（都在 stage=close 或复审才触发，单开收口工具图）；
> 不改 `supervisor_wake.py`（消费方只读 `_ready_task`，改它就把受审面撑到服务层）；不改出图门（`E_DEPEND_SKIPPED` 判据在
> `drawing_graph`，调度侧只做纵深防御）；不改任何既有用例断言。
>
> 版次坐标这件事本图**不做**：重开升版的已受理任务按 `E_REOPEN_ACCEPTED_CHANGED` 保证「未动过的受理跨版继续有效」，
> 给调度侧再叠一层 revision 过滤会把合法的跨版受理判丢（`tests/test_drawing_reopen.py` 已锁住该语义）。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动弹回 `DRW-0028` rev7，继续 T03 → T04） |
| 需求 | `REQ-173`（图纸调度顺序）、`REQ-174`（分 tick 派下任务）；判据源是 `REQ-40` 的跳过语义与 `E_DEPEND_SKIPPED`（属 M3，只作只读依据，不入 M9 scope） |
| 验收 | `AC-53`（跨图依赖按依赖不按图号）、`AC-56`（superseded 改指 / deferred 复活 / 依赖 skipped 被拒） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/next_model.py`、`src/codist/next.py`、`tests/test_next_cross_deps.py` |

## 2. 判据（要达成的性质）

1. **跨图放行**：依赖写 `DRW-xxxx/Txx` 时，别图已受理即满足；撤销受理即不满足。既有只带 `task_states` 的合成事实零改动兼容。
2. **跳过阻断**：任何 `skipped`（含未复活的 deferred）都不再满足下游；`superseded` 按 `superseded_by` 多跳改指，成环或缺改指时失败关闭。
3. **角色过滤**：只有事件类型允许的角色能进入已受理集合；伪造 worker 角色的受理不生效。
4. **单一事实来源**：skill 路由与文本渲染只留 `next_model` 一份，`next.py` 删掉重复实现；行数只减不增。
5. **消费方不动**：`supervisor_wake` 与队列一行不改，既有用例全绿。

## 3. 行数

- `next.py` 现在 **641 行**（棘轮上限 641）：先净删 `_SKILLS`（9 行）与 `_render`（21 行）腾空间，再补事实；结束 **≤ 630**。
- `next_model.py` 现在 **409 行**（棘轮上限 409）：删掉 9 行 `_dep_done` 换成 3 行委托，新增的 accepted 合并逻辑必须在差额内；结束 **≤ 409**。
- `plan_model.py` 547 行**不动**；不许用格式化压行换行数，删的必须是与 `next_model` 重复的实现。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、3 个写集文件

## 为什么出这张图

`DRW-0028/T01` 验收后督导在 T02 处硬停：T02 依赖 `DRW-0025/T05`（早已 accepted），但 `next_model._dep_done`
只认本图任务号与 `<当前图>/` 前缀，外图坐标一律 False。全仓还有 5 处同类边（`DRW-0028/T03`、`DRW-0029/T03`、`T04`、
`DRW-0030/T03`、`T04`）。根因两层：facts 只生产当前图状态；判定侧重写了依赖语义并把 skipped 当完成（REQ-40）。

## 缺口清单

1. [P1] **跨图依赖永远判未满足**：不修则接下来 5 次派工都要人工补 `task.activated`，督导的自动推进是假的。
2. [P1] **skipped 被当成完成**：deferred 跳过会放行下游，违反 REQ-40；出图门虽有 `E_DEPEND_SKIPPED`，调度侧没有纵深防御。
3. [P2] **事实缺角色过滤**：`_task_states` 不校验 `actor.role`，与 `_latest_drawing_for`/`_current_task` 的既有写法不一致。
4. [P2] **R4 重复实现**：`next._SKILLS`/`next._render` 与 `next_model.SKILLS`/`render_text` 两份，行数又都在棘轮上限。
5. [P3] **版次坐标不做**：重开升版的「未动过的受理跨版有效」由 `E_REOPEN_ACCEPTED_CHANGED` 保证，再叠 revision 过滤会判丢合法受理。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`collect_facts` 补 `accepted_tasks`，判定改调 `plan_model.dependency_met`；用例 ① 与 X-01 锁住。 |
| 2 | 已闭环：候选排除仍用 `_task_done`，依赖满足只看 accepted；`resolve_dependency` 处理改指与成环；用例 ②③ 与 X-02 锁住。 |
| 3 | 已闭环：`_task_states` 按 `allowed_roles` 过滤；用例 ④ 与 X-03 锁住。 |
| 4 | 已闭环：删 `_SKILLS`/`_render`，改用 `skill_for`/`render_text`，CLI 输出逐字不变。 |
| 5 | 已闭环：写进图头与 must_not，明确不做并给出证据用例。 |

## 我确认没问题的点

- 单任务、3 个写集文件；不新增 build 任务、不改 scope/milestone、不动 ADR/层/边/technology。
- `plan_model.py`、`supervisor_wake.py`、`supervisor_queue.py`、`drawing_graph.py`、review 系列与 `.codist/agents.json` 都在禁改清单里。
- 行数只减不增：next.py 641 → ≤630；next_model.py 409 → ≤409；plan_model 547 不动。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    out = Path("run/investigations/staging/DRAW-0037")  # 候选稿暂存区必须在禁改清单 glob 之外：`dispatch/*/dry-run.md` 在受保护路径里，施工轮中往那儿写会把在途派工判成 BLOCK_WORKER_DENYLIST
    out.mkdir(parents=True, exist_ok=True)
    (out / "DRW-0037.draft.md").write_text(body, encoding="utf-8")
    (out / "dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
