"""生成 DRW-0032（rev1）图纸正文 + 干跑记录。用：py -X utf8 run/investigations/drw32_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0032-p2debt-lock"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27T16:55:00+08:00"
NEWTEST = "tests.test_p2_debt_concurrency"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [{
    "id": "review_debt",
    "layer": "service",
    "path_prefix": "src/codist/review_debt.py",
    "responsibility": "评审债务读写（service）：给 reviews/P2-DEBT.json 的读改写加一道互斥与合并写——"
                      "任何写者在落盘前重读当前文件，按 id 合并并把更“终点”的状态（closed/waived/argued）留住，"
                      "并发写者新增的条目不许丢，从而让验收落债与后续核销不会互相覆盖",
    "change_reason": "REQ-169 / AC-195：验收链现在会写 P2 债表（DRW-0031 引入），与 set_status/close_p2 并发时"
                     "旧快照可能覆盖新债；本图补互斥+合并写，零新增模块",
}]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + NEWTEST,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
}]

WIRING = [
    {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "review_debt#add_rows",
        "negative_case": "两个写者交错时不许丢条目：A 读到旧快照后 B 写入一条新债，A 再落盘时若把整份文档写回旧快照，"
                         "新债就消失；正确行为是落盘前重读并合并，B 的条目仍在，A 的条目也在。",
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest " + NEWTEST + ".Interleave.test_concurrent_close_survives_stale_writer",
            "expect_exit": 0,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    },
    {
        "id": "W-02",
        "from": "entrypoint:EP-01",
        "to": "review_debt#set_status",
        "negative_case": "核销不许被复活：旧快照里是 open、当前文件里已是 closed 的同 id 条目，"
                         "按状态写回时不得把 closed 改回 open；正确行为是按终点序取高。",
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest " + NEWTEST + ".Interleave.test_stale_writer_does_not_reopen_closed",
            "expect_exit": 0,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    },
    {
        "id": "W-03",
        "from": "entrypoint:EP-01",
        "to": "review_debt#close_p2",
        "negative_case": "写入失败不许留半截：替换前任何一步抛错时，磁盘上的债表必须还是完整旧内容（或缺文件），"
                         "不能出现空文件、截断 JSON 或半份条目。",
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest " + NEWTEST + ".Interleave.test_failed_write_leaves_whole_file",
            "expect_exit": 0,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    },
]

STEPS = [
    {
        "n": 1, "intent": "red",
        "action": "先把并发丢债写成用例",
        "do": "新建用例文件，写三条：① 慢写者持有旧快照（先读、后写）期间，另一写者追加一条新债并核销旧债；"
              "慢写者落盘后，新债仍在、核销仍在（旧实现会把整份旧快照写回，两件都丢）；"
              "② 同一 id 的两次写，状态按终点序保留（closed 不被 open 覆盖）；"
              "③ 写入过程任一步抛错时，磁盘上的债表要么是旧内容、要么是新内容，不能是半截或空文件。"
              "此步只写这一个新测试文件，不动实现。",
        "expect": "C-01 退出 1：`Interleave.test_concurrent_close_survives_stale_writer` 在 "
                  "`entrypoint:EP-01、review_debt#add_rows`（W-01）这条边上抛 AssertionError——旧实现整文件覆盖，"
                  "另一写者新增的条目与核销都消失。",
        "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 1},
    },
    {
        "n": 2, "intent": "green",
        "action": "加互斥与合并写",
        "do": "给 P2 债表的读改写加一道文件级互斥（独占创建锁文件，用完释放），并把落盘改成「先重读当前文件、按 id 合并、"
              "再原子替换」：合并时同 id 取更终点的状态（open < argued < closed < waived），"
              "当前文件里有、本次快照里没有的条目必须保留；合并结果过一次形状校验再落盘，校验不过就整体放弃写入。"
              "add_rows / set_status / close_p2 三个入口都要走同一条路径，不许各自再写一份。",
        "expect": "C-02 退出 0：三条用例全绿——交错写不丢条目、同 id 取终点态、写入失败不留半截文件。",
        "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    },
    {
        "n": 3, "intent": "green",
        "action": "回归 AC-195/c1：L3 过滤与归档收据",
        "do": "原样执行该验收命令，确认债表改动没有碰坏账本查询路径。",
        "expect": "C-03 退出 0：AC-195/c1 L3 四个过滤项精准命中，只读事件摘要与归档收据路径。",
        "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references",
                "expect_exit": 0},
    },
    {
        "n": 4, "intent": "green",
        "action": "回归 AC-195/c2：L4 只在 close 加载",
        "do": "原样执行该验收命令，确认 L4 清债清单的读取口径没变。",
        "expect": "C-04 退出 0：AC-195/c2 L4 只在 close 加载，所列欠账无遗漏，派工不注入。",
        "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver",
                "expect_exit": 0},
    },
    {
        "n": 5, "intent": "green",
        "action": "回归 AC-195/c3：四层投影逐字节一致",
        "do": "原样执行该验收命令，确认删缓存重算后四层输出各自稳定。",
        "expect": "C-05 退出 0：AC-195/c3 四层投影删缓存重算逐字节一致。",
        "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers",
                "expect_exit": 0},
    },
    {
        "n": 6, "intent": "green",
        "action": "专项离线回归",
        "do": "跑与本轮写集相关的既有模块：债务清单、收口、提交门、验收链与新增用例，确认没有放宽任何判据。",
        "expect": "C-06 退出 0：相关模块全绿，无 skip（Windows 既有 skip 除外）；债表形状校验与收口门判据未被放宽。",
        "run": {"id": "C-06", "cmd": "{python} -m unittest " + NEWTEST + " tests.test_review_debt "
                "tests.test_review_debt_retro tests.test_gate_decoupling tests.test_p2_debt_gate "
                "tests.test_submit_review_report tests.test_supervisor_wake",
                "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "P2 债表互斥与合并写：并发写者不丢条目、不覆盖核销",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "验收链在 DRW-0031 里开始写 P2 债表，与既有的 set_status/close_p2 形成多个无锁写者；"
                    "同一份 JSON 的读改写必须在一个地方收口，否则任何一处补锁都会被另一处绕过。"
                    "所以只做一个任务、只改债务模块与它的新用例。"
                    "行数：债务模块 1988 行已在棘轮基线，改动必须最小（目标净增 ≤20 行，且不得为腾行数改判据）。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "AC-195/c2：并发写者交错时，验收刚落账的 P2 债与另一写者的核销都不丢；"
                   "收口清债清单因此不再漏项（跑 L4 用例证明）。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "同 id 的两次写按终点序合并：closed 不被 open 覆盖，argued 不被普通登记覆盖。"
                   "写入失败时债表要么旧内容要么新内容，不留半截。"
         },
        {"id": "X-03", "kind": "machine", "run": "C-06",
         "assert": "判据不变：债表形状校验、收口门、提交门一律不放宽；既有用例全绿。"},
    ],
    "must_not": [
        "不得放宽债表形状校验或收口门：本图只加互斥与合并写，不改任何拒绝条件",
        "不得修改 submit.py、supervisor_wake.py、review_schema.py 与 DRW-0031 的写集文件",
        "不得新增第三套写入口：add_rows / set_status / close_p2 必须走同一条合并写路径",
        "不得为腾行数删改既有判据或用格式化手段压行数",
        "不得改写 reviews/P2-DEBT.json 的既有条目（用例只能用临时根）",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/review_debt.py",
         "shape": "P2 债表读改写收口：文件级互斥 + 落盘前重读并按 id 合并（终点态优先、未知条目保留）+ 形状校验后再原子替换；三个写入口共用",
         "infrastructure": {"owner": "review_debt",
                            "reason": "既有 service 模块（ARCH rev47 layer=service、status=existing）；本轮只把它的写路径收成一处，不新建模块。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_p2_debt_concurrency.py",
         "shape": "三条并发用例：交错写不丢条目、同 id 取终点态、写入失败不留半截文件",
         "infrastructure": {"owner": "T01", "reason": "新文件承载并发回归；既有债务用例是单写者语义，不混进去。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：AC-195 三条命令与相关模块原样执行，不改任何断言",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容），本图只执行。"},
         "req_refs": ["REQ-169"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"],
        "fail": [
            "并发交错后仍有条目或核销丢失",
            "同 id 的 closed 冤案被 open 覆盖，或 argued 被普通登记覆盖",
            "写入失败留下半截或空文件",
            "债表形状校验、收口门或提交门被放宽，或改了本图之外的模块",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "touches": [],
    "declarations": {
        "authority_of": ["review_debt#add_rows", "review_debt#set_status", "review_debt#close_p2"],
        "owners": [],
        "writes": [],
        "created": [{"path": "tests/test_p2_debt_concurrency.py",
                     "reason": "T01 新增三条并发回归（交错写不丢、终点态优先、失败不留半截）"}],
        "modified": [{"path": "src/codist/review_debt.py",
                      "reason": "T01 把 P2 债表读改写收成一处：互斥 + 重读合并 + 形状校验后原子替换"}],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0032",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：P2 债表互斥与合并写（REQ-169 / AC-195）",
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
    "handover": [{"module": "review_debt", "to_drawing": "DRW-0032", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/submit.py", "src/codist/supervisor_wake.py", "src/codist/review_schema.py",
        "src/codist/supervisor_preview.py", "src/codist/ledger_view.py",
        "tests/test_p2_debt_gate.py", "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0032 M9 修复：P2 债表互斥与合并写（REQ-169 / AC-195）

> rev1（{AT[:10]}）：独立 repair 图，接在 `DRW-0031` 之后压栈。它只解一件事——
> 上一轮评审的 **P1 `F-02`**：验收链开始写 `reviews/P2-DEBT.json` 之后，这份 JSON 有了多个无锁写者
> （`add_rows`、`set_status`、`close_p2`，以及提交门里直接调 `_write_p2` 的那一处），
> 各自「读—改—整文件替换」，一次交错的旧快照写回就能把刚落账的债或刚做的核销抹掉。
> 修它必须动债务模块，而债务模块在 `DRW-0031` 的禁改清单里，所以单开这张图（操作员 2026-11-27 选 A）。
>
> 写集与 `DRW-0031` 的在途写集交集为空：本图只碰 `review_debt.py` 与一个新的并发用例文件。
>
> 不做的事：不动 `submit.py`（712/712）、`supervisor_wake.py`、`review_schema.py`；
> 不改债表形状校验、收口门、提交门的任何拒绝条件；不重写 `reviews/P2-DEBT.json` 的既有条目。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动回到 `DRW-0031` rev3） |
| 需求 | `REQ-169`（L4 清债清单读 P2 债） |
| 验收 | `AC-195`（c1–c3 三条命令原样执行） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review_debt.py`、`tests/test_p2_debt_concurrency.py`（新） |

## 2. 判据（要达成的性质）

1. **不丢条目**：任何时刻落盘，磁盘上的条目集合 ⊇ 当前文件里已有的条目 ∪ 本次快照里的条目
   （同 id 合并，不同 id 保留）。
2. **终点态优先**：同 id 两次写，`open < argued < closed < waived`，低的不许覆盖高的。
3. **不留半截**：写入任何一步失败，磁盘上要么是旧内容、要么是新内容；合并结果先过形状校验再替换。
4. **一处收口**：三个写入口共用同一条路径，不许出现第二套写逻辑。

## 3. 行数与棘轮

- `review_debt.py` 现在 **1988 行**，已在棘轮基线里：改动要最小（目标净增 ≤20 行），
  **不许**为腾行数删改判据或做纯格式化压缩。
- 新用例文件 ≤400 行。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、2 个写集文件

## 为什么出这张图

`DRW-0031` 第 4 轮的 baseline 评审开出一条 P1（F-02）：验收链写 `reviews/P2-DEBT.json` 与既有的
`set_status` / `close_p2` / 提交门那一处写，各自都是「读—改—整文件替换」，没有互斥也没有版本校验。
一次交错就能让旧快照覆盖掉刚落账的债或刚做的核销——「任务已 accepted，债却没了」，收口清账会漏。
根因在债务模块，而债务模块在 `DRW-0031` 的禁改清单里，所以按操作员选择单开这张图。

## 缺口清单

1. [P2] **`review_debt.py` 属主是 `DRW-0016`**：本图按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **写入互斥的实现方式**：Windows 上没有 `fcntl`，用「独占创建锁文件 + 释放」还是「重读合并」，
   由施工者按最小改动选；判据是那三条性质，不是某种具体机制。若两者都要，合并写必须保留，锁只作加速。
3. [P2] **提交门里那一处直写**：`submit.py` 已顶格（712/712）不许改；只要 `_write_p2` 变成「重读合并」，
   那一处也会自动获得保护——施工者要在报告里说明这一点怎么成立。
4. [P3] **AC-195 是 cases 型**：c1–c3 三条命令原样放进 steps 3–5 执行（只读回归）。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 的四条性质；不指定机制。 |
| 3 | 已闭环：把 `_write_p2` 作为唯一收口点，报告里给出「哪几处调用它」的清单。 |
| 4 | 已闭环：steps 3–5 原样复用 AC-195 的命令。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `DRW-0031` 的 4 个在途文件、`submit.py`、`supervisor_wake.py` 都在禁改清单里。
- 判据只加性质、不放宽：形状校验、收口门、提交门一律不动。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0032.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0032").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0032/dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
