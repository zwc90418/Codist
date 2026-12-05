"""Verify the 14 contracted rev4 changes and print their line numbers.

Read-only: parses drawings/DRW-0016.md, the placeholder and the dry-run record.
No ledger writes, no test execution.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

from codist.drawing_schema import drawing_hash

ROOT = pathlib.Path(r"F:\codist")
PATH = ROOT / "drawings" / "DRW-0016.md"
TEXT = PATH.read_text(encoding="utf-8")
BLOCK = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", TEXT, re.S).group(1))
TASKS = {task["task_id"]: task for task in BLOCK["tasks"]}

PRD = {"id": "PRD-0001", "rev": 31, "hash": "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"}
ARCH = {"arch_id": "ARCH-0001", "revision": 17, "hash": "aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c"}

problems: list[str] = []


def check(ok: bool, label: str) -> None:
    if not ok:
        problems.append(label)
    print(("OK   " if ok else "FAIL ") + label)


def line_of(needle: str) -> int:
    index = TEXT.find(needle)
    if index < 0:
        return -1
    return TEXT.count("\n", 0, index) + 1


# 1 pin -----------------------------------------------------------------------
check(BLOCK["prd"] == PRD, "top-level prd rev31/hash")
check(BLOCK["architecture"]["arch"] == ARCH, "architecture.arch rev17/hash")
check(all(task["traces"]["prd"] == PRD for task in BLOCK["tasks"]), "12 tasks traces.prd == top-level prd")
check(TEXT.count("prd_registered(PRD-0001,31)") == 12, "12 prerequisites point at rev31")
check(TEXT.count("prd_registered(PRD-0001,30)") == 0, "no rev30 prerequisite left")

# 2 revision / counts ---------------------------------------------------------
check(BLOCK["revision"] == 4, "revision == 4")
check(TEXT.count("23 条 AC") >= 2, "body 23 条 AC count")
check("AC-132…AC-141（10 条）+ AC-152…AC-164（13 条），共 23 条" in TEXT, "§1 ac_refs wording")
check("22 条 AC" not in TEXT and "22 REQ / 22 AC" not in TEXT, "no stale 22-AC count")

# 3 scope + T01 trace ---------------------------------------------------------
check("AC-141" in BLOCK["scope"]["ac_refs"], "scope.ac_refs has AC-141")
check(len(BLOCK["scope"]["ac_refs"]) == 23, "scope.ac_refs length 23")
check(BLOCK["scope"]["ac_refs"].index("AC-141") == BLOCK["scope"]["ac_refs"].index("AC-140") + 1, "AC-141 after AC-140")
check("AC-141" in TASKS["T01"]["traces"]["ac_refs"], "T01 traces.ac_refs has AC-141")

# 4 T01 boundary --------------------------------------------------------------
check("command/manual" in TASKS["T01"]["title"], "T01 title names command/manual")
check("command/manual 边界判定" in TEXT, "§3 table names command/manual boundary")
check(
    "closure_model#case_and_manual_policy" in TASKS["T01"]["declarations"]["authority_of"],
    "T01 authority_of names command/manual policy",
)
check(
    any(edge["to"] == "closure_model#case_and_manual_policy" for edge in BLOCK["architecture"]["wiring"]),
    "wiring edge resolves to renamed authority",
)
modules = {module["id"]: module for module in BLOCK["architecture"]["modules"]}
check("command/manual" in modules["closure_model"]["responsibility"], "closure_model responsibility")
check("command/manual" in modules["prd_schema"]["responsibility"], "prd_schema responsibility")

# 5 D-08 ----------------------------------------------------------------------
deliverables = {item["id"]: item for item in TASKS["T01"]["deliverables"]}
check("D-08" in deliverables, "T01 D-08 exists")
d08 = deliverables.get("D-08", {})
check(d08.get("name") == "tests/test_m5b_checks.py", "D-08 name")
check(d08.get("kind") == "artifact", "D-08 kind")
check(d08.get("infrastructure", {}).get("owner") == "T01", "D-08 infrastructure owner T01")
check(all(created.get("path") != "tests/test_m5b_checks.py" for created in TASKS["T01"]["declarations"]["created"]), "D-08 not in created")

# 6 C-01 removed / C-05 added -------------------------------------------------
t01_runs = [step["run"]["id"] for step in TASKS["T01"]["steps"]]
check("C-01" not in t01_runs, "T01 has no C-01")
check([step["n"] for step in TASKS["T01"]["steps"]] == [1, 2, 3, 4], "T01 steps n contiguous")
check("C-05" in t01_runs, "T01 has C-05")
c05 = next(step for step in TASKS["T01"]["steps"] if step["run"]["id"] == "C-05")
check(c05["run"]["cmd"] == "{python} -m unittest tests.test_m5b_checks.ManualPolicy", "C-05 cmd class target")
check(c05["run"]["expect_exit"] == 0 and c05["intent"] == "green", "C-05 green exit 0")
check(all(f"AC-141/c{index}" in c05["expect"] for index in range(1, 6)), "C-05 expect names AC-141/c1..c5")
check("C-05" in TASKS["T01"]["done_when"]["evidence"] and "C-01" not in TASKS["T01"]["done_when"]["evidence"], "T01 evidence C-05 in / C-01 out")
check(any(item["id"] == "X-03" and item.get("run") == "C-05" for item in TASKS["T01"]["expected"]), "T01 X-03 -> C-05")
check(any("closure check" in item and "步骤命令" in item for item in TASKS["T01"]["must_not"]), "T01 must_not forbids closure check as step")
check(any("manual" in item and "why" in item for item in TASKS["T01"]["must_not"]), "T01 must_not AC-141 counterexample")
check(any("manual" in item and "why" in item for item in TASKS["T01"]["done_when"]["fail"]), "T01 fail AC-141 counterexample")
check(len(TASKS["T01"]["must_not"]) <= 5, "T01 must_not within 5")

# 7 T02 c1..c6 ----------------------------------------------------------------
t02 = TASKS["T02"]
t02_c01 = next(step for step in t02["steps"] if step["run"]["id"] == "C-01")
check("c1…c6" in t02_c01["action"], "T02 C-01 action c1…c6")
check("c1…c6" in t02_c01["do"], "T02 C-01 do c1…c6")
check(all(f"AC-132/c{index}" in t02_c01["expect"] for index in range(1, 7)), "T02 C-01 expect c1..c6")
check("AC-132/c5" in t02["expected"][0]["assert"] and "AC-132/c6" in t02["expected"][0]["assert"], "T02 X-01 names c5/c6")
t02_d04 = next(item for item in t02["deliverables"] if item["id"] == "D-04")
check("c1…c6" in t02_d04["shape"], "T02 D-04 shape c1…c6")
check("test_c5_incomplete_axes_rejected" in t02_d04["shape"] and "test_c6_pass_with_notes_registrable" in t02_d04["shape"], "T02 D-04 names new methods")
t02_c05 = next(step for step in t02["steps"] if step["run"]["id"] == "C-05")
check("rev31" in t02_c05["do"] and "rev30" not in t02_c05["do"], "T02 C-05 reads rev31")

# 8 T07 / T08 wording ---------------------------------------------------------
t07_d01 = next(item for item in TASKS["T07"]["deliverables"] if item["id"] == "D-01")
check("worker" in t07_d01["shape"] and "propose" in t07_d01["shape"], "T07 D-01 subject boundary")
check(any("worker" in item and "propose" in item for item in TASKS["T07"]["must_not"]), "T07 must_not subject boundary")
check("同一输入快照" in TASKS["T08"]["steps"][2]["do"], "T08 do snapshot-limited determinism")
check("同一输入快照" in TASKS["T08"]["expected"][0]["assert"], "T08 X-01 snapshot-limited determinism")
t08_d02 = next(item for item in TASKS["T08"]["deliverables"] if item["id"] == "D-02")
check("同一输入快照" in t08_d02["shape"], "T08 D-02 snapshot-limited determinism")

# 9 body §5 -------------------------------------------------------------------
check("DRW-0019" in TEXT and "AC-22 / AC-26 / AC-27 / AC-28 / AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48 / AC-73" in TEXT, "§5 12 cross-cutting ACs -> DRW-0019")
check("owner=supervisor" in TEXT and "M6 收口前" in TEXT, "§5 DRW-0019 owner/due")
check("不作为 M6 收口证据" in TEXT, "§5 EP-03 not closure evidence")
check("PRD rev30 的文本债" not in TEXT or "已由 rev31 修复" in TEXT, "§5 no open PRD text debt")

# 10 machine block snapshot ---------------------------------------------------
placeholder = json.loads((ROOT / "reviews" / "DRW-0016.rev4.placeholder.json").read_text(encoding="utf-8"))
check(drawing_hash(BLOCK) == placeholder["artifact"]["hash"], "drawing_hash == placeholder hash")
check(placeholder["artifact"]["rev"] == 4 and placeholder["created_by"] == "supervisor", "placeholder rev/created_by")
check(placeholder["target_milestone"] == "M6", "placeholder target milestone")
check("rev4" in (ROOT / "dispatch" / "DRW-0016" / "dry-run.md").read_text(encoding="utf-8"), "dry-run.md mentions rev4")

# line numbers -----------------------------------------------------------------
print("\n--- line numbers ---")
for label, needle in [
    ("header rev4", "（rev4，codist/drawing@7）"),
    ("header pin", "PRD-0001 rev31"),
    ("§1 counts", "## 1. 范围：22 条 REQ / 23 条 AC"),
    ("§2 pin table", "| PRD-0001 | rev31 |"),
    ("§3 T01 row", "| T01 | REQ-115、REQ-116 / AC-139、AC-140、AC-141 |"),
    ("§5 head", "## 5. 已知边界"),
    ("§5 C-01", "**C-01 已整步删除"),
    ("§5 DRW-0019", "DRW-0019 承接"),
    ("§5 EP-03", "EP-03 原是"),
    ("block prd", '"rev": 31'),
    ("block arch", '"revision": 17'),
    ("scope AC-141", '      "AC-141",'),
    ("T01 title", '"cases 契约与 command/manual 边界落地'),
    ("T01 authority", '"closure_model#case_and_manual_policy"'),
    ("T01 D-08", '"id": "D-08"'),
    ("T01 C-05", '"id": "C-05"'),
    ("T01 X-03", '"id": "X-03"'),
    ("T01 must_not closure", "不得把 `closure check` 本身写成步骤命令"),
    ("T02 action", "ReviewRecord 的 c1…c6"),
    ("T02 D-04", "补齐 ReviewRecord（c1…c6）"),
    ("T07 D-01", "不得让评审者改制品或账本"),
    ("T08 step", "同一输入快照下报告本身的校验与序列化"),
    ("dry-run rev4", "## rev4 干跑（2026-11-12）"),
]:
    print(f"{line_of(needle):5d}  {label}")

print("\nproblems:", len(problems))
for problem in problems:
    print(" -", problem)
sys.exit(1 if problems else 0)
