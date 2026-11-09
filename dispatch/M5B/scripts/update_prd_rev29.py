"""R1：写 PRD rev29。

内容：
- revision 28 → 29
- REQ-115 追加 command/manual 边界 + 新 AC-141
- 新增 REQ-117…125 / AC-142…150（run3 非 review 判据）
- confirmation 由 `prd confirm` 之后重算；本脚本只改内容块
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "prd" / "PRD-0001.md"
MARKER = "```codist-prd"
CLOSE = "\n```"

CLASSES = {
    "141": ("ManualPolicy", [
        ("c1", "single_command_two_criteria_rejected"),
        ("c2", "manual_missing_why_rejected"),
        ("c3", "single_readonly_command_accepted"),
        ("c4", "complete_manual_accepted"),
    ]),
    "142": ("StepIntent", [
        ("c1", "missing_intent_rejected"),
        ("c2", "invalid_intent_rejected"),
        ("c3", "run_only_step_rejected"),
        ("c4", "complete_step_accepted"),
    ]),
    "143": ("ComponentReqRefs", [
        ("c1", "missing_req_refs_rejected"),
        ("c2", "unknown_req_rejected"),
        ("c3", "uncovered_req_warned"),
        ("c4", "complete_coverage_accepted"),
    ]),
    "144": ("DeliverableIndex", [
        ("c1", "missing_both_rejected"),
        ("c2", "unknown_path_rejected"),
        ("c3", "infrastructure_without_owner_rejected"),
        ("c4", "complete_index_accepted"),
    ]),
    "145": ("LaterFile", [
        ("c1", "later_created_file_rejected"),
        ("c2", "unknown_file_rejected"),
        ("c3", "earlier_created_file_accepted"),
        ("c4", "same_task_created_then_used_accepted"),
    ]),
    "146": ("TechSubset", [
        ("c1", "unregistered_library_rejected"),
        ("c2", "registered_library_accepted"),
        ("c3", "two_implementations_rejected"),
        ("c4", "arch_updated_with_decision_accepted"),
    ]),
    "147": ("ConstantAuthority", [
        ("c1", "mismatch_rejected_with_both_values"),
        ("c2", "single_source_accepted"),
        ("c3", "unregistered_constant_rejected"),
        ("c4", "consistent_values_accepted"),
    ]),
    "148": ("TestProducer", [
        ("c1", "reference_without_created_rejected"),
        ("c2", "created_without_file_rejected"),
        ("c3", "covered_reference_accepted"),
        ("c4", "promise_later_rejected"),
    ]),
    "149": ("WiringPath", [
        ("c1", "missing_path_rejected"),
        ("c2", "complete_path_accepted"),
        ("c3", "shared_edge_still_judged_per_entrypoint"),
        ("c4", "unknown_port_rejected"),
    ]),
    "150": ("Triggers", [
        ("c1", "mismatch_rejected"),
        ("c2", "copied_trigger_group_rejected"),
        ("c3", "module_name_as_trigger_rejected"),
        ("c4", "honest_triggers_accepted"),
    ]),
}

NEW_REQS = [
    ("REQ-117", "图纸的每个施工步骤必须同时写清 `do`（这一步做什么）、`intent`（`red` 或 `green`）与 `expect`（做完后能观察到什么）；只写 `run` 的步骤不算施工步骤。负例的 `intent` 必须是 `red`，且 `expect` 必须指向一条真实调用边。判定不了就拒。", "codist/2026-11-09-review-reqs#03", "AC-142"),
    ("REQ-118", "架构的每个组件必须带 `req_refs`（该组件承载的需求编号），组件到需求的覆盖可由机器算出；`req_refs` 指向不存在的 REQ 即拒；某个 REQ 不被任何组件承载时报 warning 并点名该 REQ。只写在正文表格里的映射不算数。", "codist/2026-11-09-review-reqs#04", "AC-143"),
    ("REQ-119", "图纸的每个交付物必须有生产索引：`produces` 或 `infrastructure{owner, reason}` 二者必居其一，且指向真实路径；只有文件覆盖、没有能力索引的图纸不算通过。空名、无名或不存在的路径即拒。", "codist/2026-11-09-review-reqs#05", "AC-144"),
    ("REQ-120", "图纸任一步骤引用的模块、测试、夹具必须由不晚于该任务的 `created` 覆盖；安装、脚手架、依赖落地这类前置动作必须排在第一次 import 之前；引用不到任何任务的同样拒。", "codist/2026-11-09-review-reqs#07", "AC-145"),
    ("REQ-121", "图纸出现的技术选型（第三方库、锁方案、UUID 策略等）必须是 ARCH `technology` 与 `build_buy` 的子集；出现架构未登记的库或方案即拒；同一能力两种实现并存即拒，除非架构先改并留下决定记录。", "codist/2026-11-09-review-reqs#08", "AC-146"),
    ("REQ-122", "同一常量（上限、阈值、字段数、超时等）在 PRD、ARCH 与图纸中只能有一个权威取值；两处不一致即拒，并指出哪两处、各自取值。新增常量必须先登记到唯一权威处，再被引用。", "codist/2026-11-09-review-reqs#09", "AC-147"),
    ("REQ-123", "被图纸引用的测试方法、夹具类与测试文件必须由某个任务的 `created` 覆盖；「后续任务补齐」不算覆盖。判定与入口生产者同一套：声明、覆盖、两向都查。", "codist/2026-11-09-review-reqs#10", "AC-148"),
    ("REQ-124", "图纸的 wiring 必须给出从每个入口到它实际使用的端口或适配器的路径；路径不存在即拒并点名缺哪条边。只数边数、或让多个入口共用一条边使全图连通，都不算有路径；声明了不存在的端口同样拒。", "codist/2026-11-09-review-reqs#11", "AC-149"),
    ("REQ-125", "任务声明的 `touches` 必须反映它实际改动的文件类型与层（errors/persistence/time/output 等闭集词）；照抄同一组机制、或把模块名当触发器写，都不算如实声明；判定不了就拒。", "codist/2026-11-09-review-reqs#12", "AC-150"),
]

AC_TEXT = {
    "141": "验收契约的 command 与 manual 边界：c1 一条命令承载两个判据（合法通过 + 非法拒绝）时拒绝并点名；c2 manual 缺「为什么机器判不了」、判定者或到期任一项时拒绝；c3 只承载单条只读判据的 command 通过；c4 三要素齐全的 manual 通过。",
    "142": "步骤红绿意图：c1 缺 intent 的步骤被拒；c2 intent 不是 red/green 被拒；c3 只写 run 的步骤被拒；c4 do/intent/expect 齐全的步骤通过。",
    "143": "组件需求覆盖：c1 组件缺 req_refs 被拒；c2 req_refs 指向不存在的 REQ 被拒；c3 某 REQ 不被任何组件承载时给出 warning 并点名；c4 完整覆盖时通过。",
    "144": "交付物生产索引：c1 既无 produces 也无 infrastructure 被拒；c2 索引指向不存在的路径被拒；c3 infrastructure 缺 owner 或 reason 被拒；c4 完整时通过。",
    "145": "步骤引用后建文件：c1 引用由更晚任务创建的文件被拒；c2 引用不存在且无任务创建的文件被拒；c3 由更早任务创建后被引用时通过；c4 同一任务内先创建后引用时通过。",
    "146": "技术选型子集：c1 图纸使用架构未登记的库被拒；c2 架构登记过的库通过；c3 同一能力两种实现并存被拒；c4 架构改过并留下决定记录后通过。",
    "147": "常量单一权威：c1 两处取值不同被拒并点名两处与取值；c2 只存在一处时通过；c3 引用未登记常量被拒；c4 多处一致时通过。",
    "148": "被引用测试与夹具有生产者：c1 被引用但没有任何任务的 created 覆盖时被拒；c2 有覆盖但文件不在 created 列表里被拒；c3 覆盖存在时通过；c4 只写「后续任务补齐」被拒。",
    "149": "接线可达性：c1 入口到声明端口没有路径时被拒并点名缺哪条边；c2 路径完整时通过；c3 多入口共用一条边时仍按各自路径判；c4 声明了不存在的端口时被拒。",
    "150": "触发器如实：c1 声明与改动文件类型不匹配被拒；c2 多个改动面不同的任务照抄同一组触发器被拒；c3 把模块名当触发器写被拒；c4 如实声明时通过。",
}


def case_cmd(class_name: str, method: str) -> str:
    return f"{{python}} -m unittest tests.test_m5b_checks.{class_name}.test_{method}"


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index(CLOSE, start)
    data = json.loads(text[start:end])
    assert data["revision"] == 28, data["revision"]

    for req in data["requirements"]:
        if req["req_id"] != "REQ-115":
            continue
        extra = ("要表达「合法通过 + 非法拒绝」两个判据时不得用单条命令承载；`command` 只承载单条只读判据；"
                 "`manual` 必须写明为什么机器判不了、谁判、何时判（到期）。")
        if extra not in req["statement"]:
            req["statement"] = req["statement"] + extra
        refs = req["source_refs"]
        anchor = "codist/2026-11-09-review-reqs#02"
        if anchor not in refs:
            refs.append(anchor)
        if "AC-141" not in req["acceptance"]:
            req["acceptance"].append("AC-141")

    for req_id, statement, anchor, ac_id in NEW_REQS:
        data["requirements"].append({
            "req_id": req_id,
            "statement": statement,
            "origin": "user",
            "source_refs": [anchor],
            "acceptance": [ac_id],
        })

    for suffix in ["141"] + [str(number) for number in range(142, 151)]:
        class_name, cases = CLASSES[suffix]
        data["acceptance"].append({
            "ac_id": f"AC-{suffix}",
            "criterion": AC_TEXT[suffix],
            "verify": {
                "kind": "cases",
                "cases": [
                    {"id": case_id, "cmd": case_cmd(class_name, method), "expect_exit": 0}
                    for case_id, method in cases
                ],
            },
        })

    data["revision"] = 29
    PATH.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )
    print("wrote rev", data["revision"], "reqs", len(data["requirements"]), "acs", len(data["acceptance"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
