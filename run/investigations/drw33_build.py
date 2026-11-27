"""生成 DRW-0033（rev1）：争议事件与债表状态必须同锁原子。用：py -X utf8 run/investigations/drw33_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0033-argue-atomic"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27T17:50:00+08:00"
NEWTEST = "tests.test_review_debt_dispute_atomic"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [
    {"id": "review_debt", "layer": "service", "path_prefix": "src/codist/review_debt.py",
     "responsibility": "评审债务读写（service）：把「记争议事件 + 把债表状态推进到 argued」收成一个持锁的原子操作，"
                       "供评审入口直接调用；锁内复检已清/已争议状态，避免两个写者交错漏记争议",
     "change_reason": "REQ-169 / AC-195：争议事件写在账本、状态写在债表，两处分离导致 TOCTOU 窗口；"
                      "本图把这条序列收口到债务模块的锁里"},
    {"id": "review", "layer": "cli", "path_prefix": "src/codist/review.py",
     "responsibility": "评审唯一入口（cli）：argue 子命令改为调用债务模块的持锁原子操作，不再自己先追加事件再单独改状态；"
                       "状态写入的返回值必须被消费，不许静默丢弃",
     "change_reason": "REQ-169：review.py 现在在锁外追加 finding.disputed 并忽略 set_status 的返回值，"
                      "正是评审开出的 P1 根因；改成一次持锁调用后行数净减"},
]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + NEWTEST,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
}]

WIRING = [
    {"id": "W-01", "from": "entrypoint:EP-01", "to": "review_debt#argue",
     "negative_case": "拿锁窗口内落争议不许漏：写者 A 在持锁前一刻另一线程记了一条争议，A 的锁内复检必须看见它，"
                      "不得把该条状态推进成 closed；正确行为是在锁内重读争议集合后再决定。",
     "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest " + NEWTEST + ".Atomic.test_dispute_before_lock_is_observed",
                  "expect_exit": 0, "error_code": "E_REVIEW_DEBT_SHAPE"}},
    {"id": "W-02", "from": "entrypoint:EP-01", "to": "review#argue",
     "negative_case": "评审入口不许绕过锁：argue 子命令必须先取得债表锁再写账本事件；旧实现先追加事件、后单独改状态，"
                      "交错时状态可能没推进。",
     "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest " + NEWTEST + ".Atomic.test_cli_argue_holds_debt_lock",
                  "expect_exit": 0, "error_code": "E_REVIEW_DEBT_SHAPE"}},
]

STEPS = [
    {"n": 1, "intent": "red", "action": "先把「争议与状态分离」的窗口写成用例",
     "do": "新建用例文件写三条：① 另一线程在拿锁前一刻记录争议，持锁方复检时必须看见（旧实现看不见，会把条目推进到已清）；"
           "② `argue` 子命令执行期间，债表锁必须被持有（用可重入探测或锁文件占用探测），旧实现是先写账本再单独改状态；"
           "③ 状态写入失败时账本事件不许留下「已争议但债表未推进」的半截（旧实现忽略返回值）。此步只写新测试文件。",
     "expect": "C-01 退出 1：`Atomic.test_dispute_before_lock_is_observed` 在 `entrypoint:EP-01、review_debt#argue`（W-01）"
               "这条边上抛 AssertionError——旧实现先写账本再改状态，锁内没有复检窗口内的争议。",
     "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 1}},
    {"n": 2, "intent": "green", "action": "把序列收口到债务模块的锁里",
     "do": "在债务模块新增一个持锁的公开操作：取锁 → 复检争议与状态 → 追加 `finding.disputed` 到账本 → 在锁内把债表状态推进到 argued →"
           "返回事件与状态；评审入口的 argue 子命令改成调用它，并消费返回值（写失败必须上抛）。"
           "不许在评审入口里再自己取锁或再自己改状态。",
     "expect": "C-02 退出 0：三条用例全绿——锁内复检看见窗口内争议、argue 全程持锁、状态写失败不留半截。",
     "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0}},
    {"n": 3, "intent": "green", "action": "回归 AC-195/c1", "do": "原样执行该验收命令。",
     "expect": "C-03 退出 0：AC-195/c1 L3 四个过滤项精准命中，只读摘要与归档收据路径。",
     "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references",
             "expect_exit": 0}},
    {"n": 4, "intent": "green", "action": "回归 AC-195/c2", "do": "原样执行该验收命令。",
     "expect": "C-04 退出 0：AC-195/c2 L4 只在 close 加载，欠账无遗漏，派工不注入。",
     "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver",
             "expect_exit": 0}},
    {"n": 5, "intent": "green", "action": "回归 AC-195/c3", "do": "原样执行该验收命令。",
     "expect": "C-05 退出 0：AC-195/c3 四层投影删缓存重算逐字节一致。",
     "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers",
             "expect_exit": 0}},
    {"n": 6, "intent": "green", "action": "专项离线回归",
     "do": "跑评审与债务相关的既有模块与两个新用例文件，确认 argue 语义、收口门与债表判据都没被放宽。",
     "expect": "C-06 退出 0：相关模块全绿；argue 的拒绝判据（已清的 finding 不能再 argue）保持原样。",
     "run": {"id": "C-06", "cmd": "{python} -m unittest " + NEWTEST + " tests.test_m6_review tests.test_review_debt "
             "tests.test_review_debt_retro tests.test_p2_debt_concurrency tests.test_p2_debt_gate "
             "tests.test_findings",
             "expect_exit": 0}},
]

TASK = {
    "task_id": "T01",
    "title": "争议事件与债表状态同锁原子：argue 一次持锁完成并消费返回值",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "争议写在账本、状态写在债表，两处分离就是那条 P1：评审入口先追加事件、再单独改状态，"
                    "中间可以插进另一个写者，于是「已争议」与「已推进」不一致。修法只有一个落点——把这条序列收进债务模块的锁里，"
                    "评审入口只调用一次。两个文件必须同一轮改，否则中间态更糟。"
                    "行数：评审入口 2101 行（棘轮 2102）、债务模块 1988 行（棘轮 1988）——"
                    "评审入口应净减，债务模块净增部分必须先从同文件里等量腾出；实在腾不动就在报告里给出超出量，由督导决定是否升棘轮。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "AC-195/c2：记争议与推进状态在同一把锁内完成；窗口内落下的争议一定被看见，"
                   "已清条目不会被误推进，收口清债清单不漏项。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "状态写入失败时上抛且不留下「已争议未推进」的半截；评审入口消费返回值而非静默丢弃。"},
        {"id": "X-03", "kind": "machine", "run": "C-06",
         "assert": "判据不变：argue 的拒绝条件、债表形状校验、收口门一律不放宽；既有用例全绿。"},
    ],
    "must_not": [
        "不得放宽任何拒绝判据；本图只把写序列收口，不改判定条件",
        "不得修改 submit.py、supervisor_wake.py、review_schema.py、supervisor_preview.py",
        "不得在评审入口里再自己取一次锁或再自己改一次状态（必须只调用一个持锁操作）",
        "不得为腾行数删改判据或做纯格式化压缩",
        "不得改写既有评审记录与账本历史",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/review_debt.py",
         "shape": "新增持锁原子操作：取锁→复检争议与状态→追加争议事件→锁内推进状态→返回结果；失败上抛",
         "infrastructure": {"owner": "review_debt", "reason": "既有 service 模块；锁与合并写已经在这里，原子操作必须和它们同处一地。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-02", "kind": "artifact", "name": "src/codist/review.py",
         "shape": "argue 子命令改为一次调用持锁操作并消费返回值；删掉自己追加事件+单独改状态的老路径",
         "infrastructure": {"owner": "review", "reason": "既有 cli 模块；只改调用点，净减行数。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/test_review_debt_dispute_atomic.py",
         "shape": "三条原子性用例：锁前争议可见、argue 全程持锁、状态失败不留半截",
         "infrastructure": {"owner": "T01", "reason": "新文件承载原子性回归；既有债务用例是单写者语义。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-04", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：AC-195 三条命令与相关模块原样执行",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容）。"},
         "req_refs": ["REQ-169"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"],
        "fail": [
            "argue 仍然先写账本再单独改状态（窗口没封）",
            "状态写入失败被静默吞掉，留下「已争议未推进」的半截",
            "评审入口自己取锁或自己改状态，出现第二套写路径",
            "任何拒绝判据被放宽，或改了本图之外的模块",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "touches": [],
    "declarations": {
        "authority_of": ["review_debt#argue", "review#argue"],
        "owners": [],
        "writes": [],
        "created": [{"path": "tests/test_review_debt_dispute_atomic.py",
                     "reason": "T01 新增三条原子性回归（锁前争议可见、全程持锁、失败不留半截）"}],
        "modified": [
            {"path": "src/codist/review_debt.py", "reason": "T01 新增持锁原子操作，把争议事件与状态推进收成一次调用"},
            {"path": "src/codist/review.py", "reason": "T01 argue 子命令改为调用该原子操作并消费返回值"},
        ],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0033",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：争议事件与债表状态同锁原子（REQ-169 / AC-195）",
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
    "handover": [
        {"module": "review_debt", "to_drawing": "DRW-0033", "to_task": "T01", "capability_ref": CAP},
        {"module": "review", "to_drawing": "DRW-0033", "to_task": "T01", "capability_ref": CAP},
    ],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/submit.py", "src/codist/supervisor_wake.py", "src/codist/review_schema.py",
        "src/codist/supervisor_preview.py", "tests/test_p2_debt_gate.py", "tests/test_p2_debt_concurrency.py",
        "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0033 M9 修复：争议事件与债表状态同锁原子（REQ-169 / AC-195）

> rev1（{AT[:10]}）：独立 repair 图，接在 `DRW-0032` 之后压栈。它只解一条 P1：
> `DRW-0032` 第 2 轮 delta 评审的 **`F-01`**——评审入口在**不持债表锁**的情况下往账本追加 `finding.disputed`，
> 之后才单独调用状态更新，且**忽略返回值**；两个写者交错时会出现「事件已记、状态没推进」，
> 收口清债只看债表状态就会把一条争议条目当已清了。
>
> 修法只有一个落点：把「记争议事件 + 推进状态」收成债务模块里**一次持锁调用**，评审入口改成只调用它并消费返回值。
> 这张图必须同时动这两个文件——只动一个会留下更糟的中间态。
>
> 不做的事：不动 `submit.py`、`supervisor_wake.py`、`review_schema.py`；不改任何拒绝判据；
> 不重写账本历史与既有评审记录。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动回到 `DRW-0032`） |
| 需求 | `REQ-169`（L4 清债清单读 P2 债） |
| 验收 | `AC-195`（c1–c3 三条命令原样执行） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review_debt.py`、`src/codist/review.py`、`tests/test_review_debt_dispute_atomic.py`（新） |

## 2. 判据

1. **同锁**：争议事件追加与债表状态推进在同一把锁的持有期内完成；中途不释放。
2. **锁内复检**：取得锁之后重新读争议集合与条目状态，再决定是否推进；窗口内落下的争议必须被看见。
3. **失败上抛**：状态推进失败时事件不许留下半截（要么都不生效，要么都生效），评审入口必须消费返回值。
4. **一处收口**：评审入口不再自己取锁、不再自己改状态。

## 3. 行数

- `review.py` **2101 行**（棘轮 2102）：本图应**净减**（删掉旧的两步写路径）。
- `review_debt.py` **1988 行**（棘轮 1988）：新增部分必须先从同文件里等量腾出；
  实在腾不动，在报告里给出精确超出量与腾挪候选，由督导决定是否升棘轮——**不许**自行改棘轮或做格式化压行。
- 新用例文件 ≤400 行。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、3 个写集文件

## 为什么出这张图

`DRW-0032` 已把 P2 债表的写路径收成一处（互斥 + 合并写），第 2 轮评审核销了 8 条发现，只剩一条 P1：
争议事件写在账本里、状态写在债表里，评审入口先追加事件、再单独改状态、且不看返回值——
两个写者交错就会出现「事件已记、状态没推进」，收口清债会把它当已清。
根因横跨评审入口与债务模块，而这两份在上一张图里一个禁改、一个顶格，所以单开这张图。

## 缺口清单

1. [P2] **两个模块的属主分别是 `DRW-0016` 与 `DRW-0025`**：按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **债务模块已顶格（1988/1988）**：新增持锁操作要净腾出等量行；腾不动就让督导决定升棘轮，
   施工者不许自己改棘轮数值，也不许用格式化手段压行。
3. [P2] **评审入口只许净减**：删掉「先追加事件、再单独改状态」的老路径，改成一次调用。
4. [P3] **AC-195 是 cases 型**：c1–c3 三条命令原样放进 steps 3–5 执行。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 两条 + 图头说明。 |
| 2 | 已闭环：写进 §3；超出量由督导裁决。 |
| 3 | 已闭环：写进 §2 第 4 条与 `must_not`。 |
| 4 | 已闭环：steps 3–5 原样复用 AC-195 命令。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、3 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `submit.py`、`supervisor_wake.py`、`review_schema.py`、上一张图的两个测试文件都在禁改清单里。
- 判据只加原子性要求，不放宽：argue 拒绝条件、债表形状校验、收口门一律不动。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0033.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0033").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0033/dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
