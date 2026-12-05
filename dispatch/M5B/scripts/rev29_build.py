"""R1 第三轮：按 rev29 第二轮评审修 REQ-120/121/122/123 的 4 个 p1 + 4 个 p2。

- 120：既有文件/模块的创建证明、测试方法必须真实存在、同任务先引用后创建
- 121：build_buy.chosen 允许 {id,why}，取 chosen.id
- 122：入口自身不计可达、每个入口必须有出边
- 123：闭集补 concurrency；去掉「照抄」误拒规则，空 touches 允许
其余 117/118/119 不变。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "prd" / "PRD-0001.md"
MARKER = "```codist-prd"
CLOSE = "\n```"

NEW_REQS = [
    ("REQ-117",
     "图纸的每个施工步骤必须同时写清 `do`（这一步做什么）、`intent`（`red` 或 `green`）与 `expect`（做完后能观察到什么）；只写 `run` 的步骤不算施工步骤。`intent=red` 的步骤必须给出一个负例，且 `expect` 必须点名它打到的那条真实调用边（入口或 wiring 节点）；`intent=green` 的步骤必须给出一个可观察的通过结果。判定不了就拒。",
     "codist/2026-11-09-review-reqs#03", "AC-142", "StepIntent"),
    ("REQ-118",
     "架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；`req_refs` 指向不存在的 REQ 即拒；某个 REQ 不被任何组件承载时报 warning 并点名该 REQ。只写在正文表格里的映射不算数。",
     "codist/2026-11-09-review-reqs#04", "AC-143", "ComponentReqRefs"),
    ("REQ-119",
     "图纸的每个交付物必须有文件级生产索引：`produces` 或 `infrastructure{owner, reason}` 二者必居其一，且指向本图 `modules` 或 `authority_of` 里真实存在的符号或路径。`produces`/`consumes` 的图级 DAG 关系仍由 REQ-71 判，本条只判「每个交付物有没有归宿」。空名、无名、指向不存在的路径即拒。",
     "codist/2026-11-09-review-reqs#05", "AC-144", "DeliverableIndex"),
    ("REQ-120",
     "图纸任一步骤引用的 `src/`、`tests/` 路径必须由不晚于该任务的 `created` 覆盖，或属于本图声明且工作树里已存在的既有文件；`authority_of` 只是行为归属，不算创建。引用测试方法时该方法必须在被引用文件里按 AST 真实存在，文件存在不能代替方法存在。安装、脚手架、依赖落地这类任务必须排在引用它们的任务之前；引用不到任务且文件不存在即拒；「后续任务补齐」不算覆盖。同一任务内的步骤先后不判。",
     "codist/2026-11-09-review-reqs#07", "AC-145", "CreatedCoverage"),
    ("REQ-121",
     "图纸出现的技术选型（第三方库、锁方案、UUID 策略等）必须命中 ARCH `technology[].decision` 字符串，或 `build_buy[].chosen` 的 `id`（`chosen` 为字符串时取自身）；出现未登记的库或方案即拒；同一能力出现两种实现即拒，除非架构先改并留下决定记录。",
     "codist/2026-11-09-review-reqs#08", "AC-146", "TechSubset"),
    ("REQ-122",
     "图纸的 wiring 必须让每个声明节点由某个入口经至少一条边到达（入口自身不计入可达），每个入口必须至少有一条出边；声明了不在 `entrypoints` 或 `modules` 里的节点即拒。多个入口共用一条边时按各自的 BFS 路径判，不能以全图连通代替。",
     "codist/2026-11-09-review-reqs#11", "AC-147", "WiringReachability"),
    ("REQ-123",
     "任务声明的 `touches` 只能是闭集词（errors/persistence/time/config/state/output/typing/contract/retire/concurrency）；写了闭集外的词（含模块名）即拒；空 `touches` 允许（如纯文档任务）。「改动面是否匹配」与「是否照抄」的语义判断归评审，本条不判。",
     "codist/2026-11-09-review-reqs#12", "AC-148", "Triggers"),
]

CASES = {
    "AC-141": ("ManualPolicy", [
        ("c1", "two_criteria_rejected"),
        ("c2", "missing_why_rejected"),
        ("c3", "missing_judge_or_due_rejected"),
        ("c4", "single_readonly_command_accepted"),
        ("c5", "complete_manual_accepted"),
    ], "验收契约的 command 与 manual 边界：c1 一条命令承载两个判据（合法通过 + 非法拒绝）时拒绝并点名；c2 manual 缺「为什么机器判不了」时拒绝；c3 manual 缺判定者或到期时拒绝；c4 只承载单条只读判据的 command 通过；c5 为什么判不了/判定者/到期齐全的 manual 通过。"),
    "AC-142": ("StepIntent", [
        ("c1", "missing_intent_rejected"),
        ("c2", "invalid_intent_rejected"),
        ("c3", "run_only_step_rejected"),
        ("c4", "green_complete_step_accepted"),
        ("c5", "red_without_real_edge_rejected"),
        ("c6", "red_with_real_edge_accepted"),
    ], "步骤红绿意图：c1 缺 intent 的步骤被拒；c2 intent 不是 red/green 被拒；c3 只写 run 的步骤被拒；c4 intent=green 且 expect 可观察的步骤通过；c5 intent=red 但 expect 没点名真实调用边被拒；c6 intent=red 且 expect 点名真实调用边时通过。"),
    "AC-143": ("ComponentReqRefs", [
        ("c1", "missing_req_refs_rejected"),
        ("c2", "unknown_req_rejected"),
        ("c3", "uncovered_req_warned"),
        ("c4", "complete_coverage_accepted"),
    ], "组件需求覆盖：c1 组件缺 req_refs 被拒；c2 req_refs 指向不存在的 REQ 被拒；c3 某 REQ 不被任何组件承载时给出 warning 并点名；c4 完整覆盖时通过。"),
    "AC-144": ("DeliverableIndex", [
        ("c1", "missing_both_rejected"),
        ("c2", "unknown_symbol_rejected"),
        ("c3", "infrastructure_without_owner_rejected"),
        ("c4", "complete_index_accepted"),
    ], "交付物文件级生产索引：c1 既无 produces 也无 infrastructure 被拒；c2 索引指向本图不存在的符号或路径被拒；c3 infrastructure 缺 owner 或 reason 被拒；c4 完整时通过。"),
    "AC-145": ("CreatedCoverage", [
        ("c1", "later_created_rejected"),
        ("c2", "no_creator_rejected"),
        ("c3", "earlier_created_accepted"),
        ("c4", "same_task_created_accepted"),
        ("c5", "authority_only_rejected"),
        ("c6", "missing_test_method_rejected"),
        ("c7", "existing_declared_file_accepted"),
    ], "引用必须由不晚于任务的 created 覆盖：c1 引用由更晚任务创建的文件被拒；c2 引用没有任务创建且文件不存在的路径被拒；c3 由更早任务创建后被引用时通过；c4 同一任务内 created 覆盖时通过（同任务内不判步骤先后）；c5 只写 authority_of 不算创建、仍被拒；c6 文件已创建但被引用的测试方法在文件里不存在时被拒；c7 本图声明且工作树已存在的既有文件不需要 created。"),
    "AC-146": ("TechSubset", [
        ("c1", "unregistered_library_rejected"),
        ("c2", "registered_decision_accepted"),
        ("c3", "two_implementations_rejected"),
        ("c4", "arch_updated_with_decision_accepted"),
        ("c5", "chosen_object_id_accepted"),
    ], "技术选型子集：c1 图纸使用架构未登记的库被拒；c2 technology.decision 登记过的同一字符串通过；c3 同一能力两种实现并存被拒；c4 架构改过并留下决定记录后通过；c5 build_buy.chosen 为 {id,why} 时按 chosen.id 命中并通过。"),
    "AC-147": ("WiringReachability", [
        ("c1", "missing_path_rejected"),
        ("c2", "complete_path_accepted"),
        ("c3", "isolated_entry_rejected"),
        ("c4", "unknown_node_rejected"),
        ("c5", "shared_edge_per_entrypoint_accepted"),
    ], "接线可达性：c1 节点无法从任何入口经至少一条边到达时被拒并点名；c2 所有节点可达且每个入口都有出边时通过；c3 某个入口没有任何出边时被拒；c4 声明了不在 entrypoints/modules 里的节点时被拒；c5 多入口共用首条边但各自有路径时通过。"),
    "AC-148": ("Triggers", [
        ("c1", "non_closed_word_rejected"),
        ("c2", "module_name_as_trigger_rejected"),
        ("c3", "empty_touches_accepted"),
        ("c4", "closed_words_accepted"),
    ], "触发器闭集：c1 touches 含闭集外的词被拒；c2 把模块名当触发器写被拒；c3 空 touches（纯文档任务）通过；c4 只含闭集词时通过。"),
}

REQ115 = (
    "验收契约必须能表达成对判据：验收增加 cases 形态——setup 写在验收级"
    "（可选，0 条以上可移植命令，先于全部 case 执行一次），若干 case 各有唯一编号（cN）、"
    "可移植 cmd 与整数 expect_exit；判据文字必须逐字点名每个编号，缺一条即拒；"
    "setup 退出码必须为 0，失败则不执行任何 case。一条验收不得用单条命令承载两个判据；"
    "command 只承载单条只读判据；manual 只用于机器判不了且写明为什么判不了、谁判、何时判的条目；"
    "cases 验收必须由任务整条认领。"
)


def main() -> int:
    assert len(REQ115) <= 300, len(REQ115)
    baseline = subprocess.run(
        ["git", "-C", str(ROOT), "show", "HEAD:prd/PRD-0001.md"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    start = baseline.index(MARKER) + len(MARKER)
    end = baseline.index(CLOSE, start)
    data = json.loads(baseline[start:end])
    assert data["revision"] == 28, data["revision"]
    data["revision"] = 29

    for req in data["requirements"]:
        if req["req_id"] != "REQ-115":
            continue
        req["statement"] = REQ115
        req["acceptance"] = ["AC-139", "AC-141"]
        if "codist/2026-11-09-review-reqs#02" not in req["source_refs"]:
            req["source_refs"].append("codist/2026-11-09-review-reqs#02")

    for req_id, statement, anchor, ac_id, _class in NEW_REQS:
        assert len(statement) <= 300, (req_id, len(statement))
        data["requirements"].append({
            "req_id": req_id,
            "statement": statement,
            "origin": "user",
            "source_refs": [anchor, "codist/2026-11-09-review-reqs#10"] if req_id == "REQ-120" else [anchor],
            "acceptance": [ac_id],
        })

    for ac_id in ["AC-141"] + [item[3] for item in NEW_REQS]:
        class_name, cases, criterion = CASES[ac_id]
        data["acceptance"].append({
            "ac_id": ac_id,
            "criterion": criterion,
            "verify": {
                "kind": "cases",
                "cases": [
                    {"id": case_id, "cmd": f"{{python}} -m unittest tests.test_m5b_checks.{class_name}.test_{method}", "expect_exit": 0}
                    for case_id, method in cases
                ],
            },
        })

    PATH.write_text(
        baseline[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + baseline[end:],
        encoding="utf-8",
    )
    print("rev29 v3: reqs", len(data["requirements"]), "acs", len(data["acceptance"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
