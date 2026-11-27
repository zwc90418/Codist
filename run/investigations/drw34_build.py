"""生成 DRW-0034（rev1）：选报按发布序取最近一份。用：py -X utf8 run/investigations/drw34_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0034-report-order"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27T18:30:00+08:00"
NEWTEST = "tests.test_worker_report_order"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [{
    "id": "worker", "layer": "cli", "path_prefix": "src/codist/worker.py",
    "responsibility": "托管 worker 与完工回执（cli）：选报按发布序取该派发**最近一份**合格报告，"
                      "不再固定优先裸名记录；同派发存在多轮报告时以报告时点为序，缺时点则按轮次后缀兜底",
    "change_reason": "REQ-142：delta 前报必须按发布序取最近一份，工具定、不得改选或跳轮；"
                     "现实现固定优先第一份记录，多轮派发必然绑到旧报告（已连续三次触发 E_REVIEW_RECORD_STALE）",
}]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + NEWTEST,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
}]

WIRING = [{
    "id": "W-01", "from": "entrypoint:EP-01", "to": "worker#_round_report",
    "negative_case": "同派发有两份合格报告（第一份绑旧受审束、第二份绑当前受审束）时，选报必须取后发布的那份；"
                     "旧实现固定先看裸名记录，会绑定第一份导致受审束哈希过期。",
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    "negative": {"cmd": "{python} -m unittest " + NEWTEST + ".ReportOrder.test_latest_round_wins",
                 "expect_exit": 0, "error_code": "E_REVIEW_RECORD_STALE"},
}]

STEPS = [
    {"n": 1, "intent": "red", "action": "先把选报顺序写成用例",
     "do": "新建用例文件，用临时根造两份都合格的报告（同派发、同任务、同 schema，区别是 `at` 与绑定的受审束哈希，"
           "文件名一份是裸名、一份带轮次后缀且时点更晚），断言选报返回**后发布**的那份；"
           "再补一条：只有裸名一份时照旧返回它；再补一条：两份时点相同则取轮次后缀更大者。此步只写新测试文件。",
     "expect": "C-01 退出 1：`ReportOrder.test_latest_round_wins` 在 `entrypoint:EP-01、worker#_round_report`（W-01）"
               "这条边上抛 AssertionError——旧实现固定先返回裸名那份。",
     "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 1}},
    {"n": 2, "intent": "green", "action": "按发布序取最近一份",
     "do": "改选报逻辑：收集该派发全部合格报告，按报告时点（缺失时按文件轮次后缀、再按修改时间）取最新一份，"
           "不再「先裸名后目录」。时点解析必须是带时区的 ISO；无法比较时退回轮次后缀比较，仍无法比较则报结构化拒绝，"
           "不许静默挑一份。",
     "expect": "C-02 退出 0：三条用例全绿——多轮取最新、单份照旧、同时点按轮次后缀。",
     "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0}},
    {"n": 3, "intent": "green", "action": "回归 AC-200/c1：完工分流复用同一份 @2 报告", "do": "原样执行该验收命令。",
     "expect": "C-03 退出 0：AC-200/c1 一个 tick 一个动作推进 reviewing 链，复核用的就是同一份 @2 报告（哈希相同）。",
     "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_wake.DirectDispatch.test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor",
             "expect_exit": 0}},
    {"n": 4, "intent": "green", "action": "回归 AC-200/c2：三类异常与风险 note 的唤醒包", "do": "原样执行该验收命令。",
     "expect": "C-04 退出 0：AC-200/c2 三类异常各生成合法唤醒包并让等待立即返回，无关 note 不触发。",
     "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_supervisor_wake.WakePacket.test_three_triggers_and_risk_note_with_unrelated_control",
             "expect_exit": 0}},
    {"n": 5, "intent": "green", "action": "回归 AC-200/c3：Push 投递与回退 Pull", "do": "原样执行该验收命令。",
     "expect": "C-05 退出 0：AC-200/c3 假 DSH 下 Push 成功、失败退回 Pull 并记日志、非 DSH 不尝试 Push。",
     "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_supervisor_wake.PushDelivery.test_dsh_push_success_fallback_and_non_dsh_skip",
             "expect_exit": 0}},
    {"n": 6, "intent": "green", "action": "回归 AC-200/c4：静默回收与切组", "do": "原样执行该验收命令（只读执行，不改用例）。",
     "expect": "C-06 退出 0：AC-200/c4 静默超时回收进程树并切次优组，达阈值唤醒督导改配置。",
     "run": {"id": "C-06", "cmd": "{python} -m unittest tests.test_supervisor_wake.Stall.test_channel_switch",
             "expect_exit": 0}},
    {"n": 7, "intent": "green", "action": "专项离线回归", "do": "跑评审入口、验收链与债务相关的既有模块。",
     "expect": "C-07 退出 0：相关模块全绿；没有放宽任何判据。",
     "run": {"id": "C-07", "cmd": "{python} -m unittest " + NEWTEST + " tests.test_m6_review tests.test_review_debt "
             "tests.test_submit_review_report tests.test_supervisor_wake tests.test_p2_debt_gate",
             "expect_exit": 0}},
]

TASK = {
    "task_id": "T01",
    "title": "选报按发布序取最近一份（REQ-142 前报口径）",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "这条工具 bug 卡住所有多轮派发的验收：同派发出现第二份报告后，选报仍固定返回第一份，"
                    "受审束哈希必然过期。它必须在其它派发再来多轮之前修掉。写集只有 worker 与一个新用例文件。"
                    "行数：worker 386 行，改动应很小。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "同派发多轮报告时选报取后发布的那份；绑定受审束为当前内容，不再触发 E_REVIEW_RECORD_STALE。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "单份报告时行为不变；时点相同按轮次后缀比较；无法比较时报结构化拒绝而不是静默挑一份。"},
        {"id": "X-03", "kind": "machine", "run": "C-03",
         "assert": "既有 worker 合同与回执判据不放宽，回执字段不变。"},
    ],
    "must_not": [
        "不得放宽任何判据：本图只改「取哪一份报告」，不改报告的合格条件",
        "不得修改 review.py、review_debt.py、submit.py、supervisor_wake.py 与评审 schema",
        "不得改写既有评审记录（不许删、不许覆盖、不许改名）",
        "不得让选报在无法比较时静默挑一份：必须报结构化拒绝",
        "不得为腾行数删改判据或做纯格式化压缩",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/worker.py",
         "shape": "选报收集该派发全部合格报告并按发布序取最近一份；无法比较时结构化拒绝",
         "infrastructure": {"owner": "worker", "reason": "既有 cli 模块；选报就在这里，只替换挑选规则。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_worker_report_order.py",
         "shape": "三条用例：多轮取最新、单份照旧、同时点按轮次后缀",
         "infrastructure": {"owner": "T01", "reason": "新文件承载选报顺序回归。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：worker 合同、回执、评审与验收链原样执行",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容）。"},
         "req_refs": ["REQ-174"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07"],
        "fail": [
            "多轮派发仍绑定第一份报告",
            "单份报告时行为改变（回归）",
            "无法比较时静默挑一份而不是结构化拒绝",
            "报告合格条件被放宽",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-174"], "ac_refs": ["AC-200"]},
    "touches": [],
    "declarations": {
        "authority_of": ["worker#_round_report"],
        "owners": [],
        "writes": [],
        "created": [{"path": "tests/test_worker_report_order.py",
                     "reason": "T01 新增三条选报顺序回归"}],
        "modified": [{"path": "src/codist/worker.py",
                      "reason": "T01 选报由「先裸名」改为按发布序取最近一份，无法比较时结构化拒绝"}],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0034",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：选报按发布序取最近一份（REQ-142）",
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
        "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "handover": [{"module": "worker", "to_drawing": "DRW-0034", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-174"], "ac_refs": ["AC-200"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/review.py", "src/codist/review_debt.py", "src/codist/submit.py",
        "src/codist/supervisor_wake.py", "src/codist/supervisor_preview.py",
        "tests/test_p2_debt_gate.py", "tests/test_p2_debt_concurrency.py", "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0034 M9 修复：选报按发布序取最近一份（REQ-142）

> rev1（{AT[:10]}）：独立 repair 图。修的是**工具 bug**，不是业务判据：
> `worker._round_report` 的候选顺序是「先裸名记录，再扫目录」，于是同一派发只要跑过两轮评审，
> 选报永远返回第一份（通常是 baseline 失败报告），验收就会拿旧受审束哈希比对，报
> `E_REVIEW_RECORD_STALE`。这个坑已连续在 DRW-0031、DRW-0032、DRW-0033 三次多轮派发上触发，
> 每次都要多花一整轮。
>
> 已注册契约（`REQ-142`）写的是：delta 前报**按发布序取最近一份**，工具定、不得改选或跳轮。
> 本图就是把实现拉回这句话。
>
> 不做的事：不动评审入口、债务模块、提交门与唤醒模块；不改报告的合格条件；不删不覆盖既有评审记录。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动回到 `DRW-0033`） |
| 需求 | `REQ-142`（前报按发布序取最近一份） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/worker.py`、`tests/test_worker_report_order.py`（新） |

## 2. 判据

1. **取最近**：同一派发有多份合格报告时，返回发布序最后的一份（按报告时点；缺时点按轮次后缀；再缺按修改时间）。
2. **单份不变**：只有一份时行为与现在一致。
3. **判不了就拒**：时点与后缀都无法比较时，报结构化拒绝，不许静默挑一份。
4. **合格条件不变**：`schema`/`type`/dispatch 绑定/artifact 绑定四道判定原样保留。

## 3. 行数

- `worker.py` 386 行：改动应很小，且不得挤压既有逻辑的可读性。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、2 个写集文件

## 为什么出这张图

同一派发跑两轮评审后，`worker` 的选报仍固定返回第一份（baseline 失败报告），
验收拿它绑定的旧受审束哈希与当前产物比对，必然 `E_REVIEW_RECORD_STALE`。
DRW-0031/0032/0033 各因此多花一轮。REQ-142 已写死「按发布序取最近一份」，本图把实现拉回来。

## 缺口清单

1. [P2] **`worker.py` 属主是 `DRW-0028`**：按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **时点缺失的报告**：`at` 可能是不带时区的历史值，此时按轮次后缀比较；两者都判不了就结构化拒绝。
3. [P3] **scope 的验收条目**：`REQ-142` 的 AC 已有覆盖，本图不再重复认领，靠用例与评审兜住。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 第 1、3 条。 |
| 3 | 已闭环：`expected` 三条只断言选报行为，不重写验收形态。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- 评审入口、债务模块、提交门、唤醒模块与上一张图的测试文件都在禁改清单里。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0034.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0034").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0034/dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
