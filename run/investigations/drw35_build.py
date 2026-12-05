"""生成 DRW-0035（rev1）：债表单读快速路径（无恢复记录时只读一次）。用：py -X utf8 run/investigations/drw35_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0035-debt-single-read"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27T22:10:00+08:00"
NEWTEST = "tests.test_p2_debt_single_read"

REGRESSION = (
    NEWTEST + " tests.test_p2_debt_concurrency tests.test_review_debt tests.test_review_debt_retro "
    "tests.test_p2_debt_gate tests.test_review_schema tests.test_supervisor_wake tests.test_gate_decoupling "
    "tests.test_submit_review_report tests.test_supervisor_preview tests.test_review_lenses "
    "tests.test_review_report tests.test_review_channel tests.test_findings tests.test_worker_contract"
)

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
    "responsibility": "评审债务读写（service）：无锁只读投影在**没有恢复记录**时只取一次债表快照并直接返回；"
                      "只在恢复记录存在或前后出现时，才退回双快照一致性复检与 WAL 投影，"
                      "从而同时满足「单次快照读」与「不暴露未提交状态」两条契约",
    "change_reason": "REQ-169 / AC-195：DRW-0033 为防无锁读者看见未提交的 argued 加了无条件双采样，"
                     "把「整图预览只读一次」的既有契约打破（C-07 回归里 test_supervisor_preview 单读断言失败）；"
                     "本图把双采样收窄成只在有恢复记录时才做，零新增模块",
}]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + NEWTEST,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
}]

WIRING = [{
    "id": "W-01",
    "from": "entrypoint:EP-01",
    "to": "review_debt#p2_document",
    "negative_case": "无恢复记录时不许重复读盘：调用方一次只读投影只允许读一次债表；"
                     "若写成无条件双采样，同一次投影要读两次，整图预览的「一次读盘、全任务共享」契约就破了。"
                     "正确行为是：前后都没有恢复记录时，一次快照直接返回。",
    "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest " + NEWTEST + ".SingleRead.test_no_wal_reads_table_once",
        "expect_exit": 0,
        "error_code": "E_REVIEW_DEBT_SHAPE",
    },
}]

STEPS = [
    {
        "n": 1, "intent": "red",
        "action": "先把「单次快照读」与「不暴露未提交状态」写成用例",
        "do": "新建用例文件写三条：① 债表已提交、没有恢复记录时，一次只读投影只许读一次债表（给 Path.read_text 计数，"
              "读同一路径超过一次即失败）；② 存在恢复记录（未提交的 argue 事务）时，只读投影仍须按 WAL 投影，"
              "既不能把未提交的 argued 当已提交、也不能把恢复记录删掉；③ 读盘失败时照旧上抛结构化错误，"
              "不许缓存成空债表。此步只写这一个新测试文件，不动实现。",
        "expect": "C-01 退出 1：`SingleRead.test_no_wal_reads_table_once` 在 "
                  "`entrypoint:EP-01、review_debt#p2_document`（W-01）这条边上抛 AssertionError——"
                  "旧实现在没有恢复记录时也做两次快照，读盘 2 次。",
        "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 1},
    },
    {
        "n": 2, "intent": "green",
        "action": "把双采样收窄成「有恢复记录才做」",
        "do": "改只读投影：先看恢复记录在不在 → 取一次债表快照 → 再看一次恢复记录；两次都没有恢复记录就直接返回"
              "这一次快照（一次读盘、内容即提交态）。只要任一时刻存在恢复记录、或两次探测不一致，就退回现有的"
              "双快照一致性复检 + WAL 投影，语义与现在完全一致（不写盘、不删恢复记录、失败上抛）。"
              "行数必须净零：把收窄后不再需要的分支删掉，不许做纯格式化压缩。",
        "expect": "C-02 退出 0：三条用例全绿——无恢复记录只读一次、有恢复记录仍按 WAL 投影、读失败照旧上抛。",
        "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    },
    {
        "n": 3, "intent": "green",
        "action": "回归 AC-195/c1",
        "do": "原样执行该验收命令。",
        "expect": "C-03 退出 0：AC-195/c1 L3 四个过滤项精准命中，只读摘要与归档收据路径。",
        "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references",
                "expect_exit": 0},
    },
    {
        "n": 4, "intent": "green",
        "action": "回归 AC-195/c2",
        "do": "原样执行该验收命令。",
        "expect": "C-04 退出 0：AC-195/c2 L4 只在 close 加载，欠账无遗漏，派工不注入。",
        "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver",
                "expect_exit": 0},
    },
    {
        "n": 5, "intent": "green",
        "action": "回归 AC-195/c3",
        "do": "原样执行该验收命令。",
        "expect": "C-05 退出 0：AC-195/c3 四层投影删缓存重算逐字节一致。",
        "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_ledger_query.LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers",
                "expect_exit": 0},
    },
    {
        "n": 6, "intent": "green",
        "action": "专项离线回归（含整图预览单读断言）",
        "do": "跑本图写集与相邻模块的既有用例，特别要跑整图预览的既有单读断言，确认这次收窄把被打断的契约恢复回来，"
              "且没有放宽任何判据。",
        "expect": "C-06 退出 0：相关模块全绿（Windows 既有 skip 除外）；`test_supervisor_preview` 的整图预览单读断言恢复通过。",
        "run": {"id": "C-06", "cmd": "{python} -m unittest " + REGRESSION, "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "债表单读快速路径：无恢复记录时只取一次快照",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "「无锁读者不许看见未提交的 argued」与「整图预览只读一次债表」是两条都要成立的契约："
                    "前者由恢复记录（WAL）保证——未提交事务期间恢复记录一定在盘上；所以没有恢复记录时，一次快照即提交态，"
                    "不需要第二次快照。现在的实现无条件双采样，把第二条契约打破（C-07 回归已实测 4 次读盘）。"
                    "修法只在只读投影一处：先探恢复记录、再修正缓存下的那一处无条件采样。"
                    "行数：债务模块正处 1988/1988 棘轮基线，必须净零——把收窄后不再需要的分支删掉，不许格式化压行。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "AC-195/c2：无恢复记录时一次只读投影只读一次债表；整图预览的多任务共享同一份快照，"
                   "文件在预览中途变化也不影响已取快照。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "存在恢复记录时仍按 WAL 投影：不把未提交的 argued 当已提交，不删恢复记录，失败上抛。"},
        {"id": "X-03", "kind": "machine", "run": "C-06",
         "assert": "判据不变：债表形状校验、收口门、四次投影与预览单读断言全部保持原样；既有用例全绿。"},
    ],
    "must_not": [
        "不得放宽任何判据：债表形状校验、收口门、提交门一律不改",
        "不得改 supervisor_preview.py、ledger_view.py、submit.py、supervisor_wake.py、review_schema.py",
        "不得改写既有用例断言（尤其 test_supervisor_preview 的整图预览单读断言），本图只允许新增用例文件",
        "不得为腾行数删改判据或做纯格式化压缩；债务模块必须净零行",
        "不得让只读投影写盘或删除恢复记录",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/review_debt.py",
         "shape": "只读投影收窄：无恢复记录时单次快照直接返回；有恢复记录时退回双快照复检 + WAL 投影，语义不变",
         "infrastructure": {"owner": "review_debt",
                            "reason": "既有 service 模块（ARCH rev47 layer=service、status=existing）；本轮只改它的只读路径，不新建模块。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_p2_debt_single_read.py",
         "shape": "三条用例：无恢复记录只读一次、有恢复记录按 WAL 投影、读失败上抛不缓存",
         "infrastructure": {"owner": "T01", "reason": "新文件承载单读契约回归；既有并发用例文件已顶格 400 行，不混进去。"},
         "req_refs": ["REQ-169"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：AC-195 三条命令与相邻模块原样执行，不改任何断言",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容），本图只执行。"},
         "req_refs": ["REQ-169"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"],
        "fail": [
            "无恢复记录时仍然读两次债表",
            "有恢复记录时把未提交的 argued 当已提交，或删掉了恢复记录",
            "为了让预览单读断言通过去改写既有断言",
            "债务模块行数超过 1988，或任何判据被放宽",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "touches": [],
    "declarations": {
        "authority_of": ["review_debt#p2_document"],
        "owners": [],
        "writes": [],
        "created": [{"path": "tests/test_p2_debt_single_read.py",
                     "reason": "T01 新增三条单读契约回归（无 WAL 只读一次、有 WAL 投影、读失败上抛）"}],
        "modified": [{"path": "src/codist/review_debt.py",
                      "reason": "T01 把无锁只读投影的无条件双采样收窄成「有恢复记录才做」，净零行"}],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0035",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：债表单读快速路径（REQ-169 / AC-195）",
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
    "handover": [{"module": "review_debt", "to_drawing": "DRW-0035", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/submit.py", "src/codist/supervisor_wake.py", "src/codist/review_schema.py",
        "src/codist/supervisor_preview.py", "src/codist/ledger_view.py", "src/codist/worker_prompt.py",
        "tests/test_supervisor_preview.py", "tests/test_p2_debt_concurrency.py", "tests/test_p2_debt_gate.py",
        "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0035 M9 修复：债表单读快速路径（REQ-169 / AC-195）

> rev1（{AT[:10]}）：独立 repair 图，接在 `DRW-0031` 之后压栈。它只解一件事——
> `DRW-0033` 为防无锁读者看见未提交的 `argued`，把只读投影写成**无条件双采样**；
> 由此每次只读投影都要读两次债表，把「整图预览只读一次、所有任务共享同一份快照」的既有契约打破
> （`DRW-0031` 的 `C-07` 回归实测 4 次读盘，`tests/test_supervisor_preview.py:2818` 断言失败）。
>
> 两条契约其实不冲突：未提交事务期间，恢复记录（`P2-DEBT.json.pending`）一定在盘上。
> 所以**没有恢复记录时，一次快照即提交态**；只在恢复记录存在时才需要第二次快照做一致性复检。
> 修法只落在债务模块的只读投影一处，行数净零。
>
> 不做的事：不动 `supervisor_preview.py`、`ledger_view.py`（400/400）、`submit.py`、`supervisor_wake.py`；
> 不改任何既有用例断言（尤其那条单读断言）；不写盘、不删恢复记录。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动回到 `DRW-0031` rev3） |
| 需求 | `REQ-169`（L4 清债清单读 P2 债） |
| 验收 | `AC-195`（c1–c3 三条命令原样执行） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review_debt.py`、`tests/test_p2_debt_single_read.py`（新） |

## 2. 判据（要达成的性质）

1. **单读**：没有恢复记录时，一次只读投影只读一次债表；返回的就是那一次的字节。
2. **不暴露未提交**：存在恢复记录时仍按 WAL 投影，未提交的 `argued` 不许当已提交，恢复记录不许删。
3. **失败不缓存**：读盘失败照旧上抛结构化错误，不许退化成空债表。
4. **判据不动**：形状校验、收口门、提交门与整图预览的单读断言一律保持原样。

## 3. 行数与棘轮

- `review_debt.py` 现在 **1988 行**（棘轮 1988）：本图必须**净零**——收窄后不再需要的分支直接删掉，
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

`DRW-0033` 的 P1 修法（无锁读者双采样，防看见未提交的 `argued`）与 `tests/test_supervisor_preview.py:2818`
的「整图预览只读一次」契约直接冲突：前者无条件读两次，后者要求一次。`DRW-0031` 的 `C-07` 回归因此失败
（`AssertionError: 4 != 1`），而 `review_debt.py` 在 `DRW-0031` 的禁改清单里，所以单开这张图。

## 缺口清单

1. [P2] **`review_debt.py` 属主是 `DRW-0016`**：本图按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **债务模块已顶格（1988/1988）**：收窄后必须净零；施工者不许改棘轮、不许格式化压行。
3. [P2] **两条契约的边界**：单读只在「没有恢复记录」时成立；有恢复记录时必须保留双快照复检，
   施工者要在报告里逐条说明怎么证明这两种情形都没有退化。
4. [P3] **AC-195 是 cases 型**：c1–c3 三条命令原样放进 steps 3–5 执行（只读回归）。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §3 与 `must_not`。 |
| 3 | 已闭环：写进 §2 第 1–2 条与 expected `X-01`/`X-02`。 |
| 4 | 已闭环：steps 3–5 原样复用 AC-195 命令。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `supervisor_preview.py`、`ledger_view.py`、`submit.py`、`supervisor_wake.py` 与三条既有测试文件都在禁改清单里。
- 判据只收窄采样时机、不放宽：形状校验、收口门、提交门、预览单读断言一律不动。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0035.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0035").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0035/dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
