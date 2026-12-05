"""一次性生成 tests/fixtures/audit/cases-static/ 与 cases-unbound/（T01 / W-01 负例）。

生成后由真实 CLI 实测；脚本不提交、不参与运行。
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.canonical import prd_hash  # noqa: E402
from codist import prd  # noqa: E402

AUDIT = ROOT / "tests" / "fixtures" / "audit"
STATIC = AUDIT / "cases-static" / "DRW-0001.md"
UNBOUND = AUDIT / "cases-unbound" / "DRW-0001.md"
UNBOUND_PRD = AUDIT / "cases-unbound" / "PRD-0001.md"

prd_block, problems = prd.read_document(ROOT / "prd" / "PRD-0001.md")
assert prd_block is not None and not problems, problems
pin = {"id": prd_block["prd_id"], "rev": prd_block["revision"],
       "hash": prd_hash(prd_block)}


def architecture() -> dict:
    return {
        "layers": [
            {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["cli"]},
            {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["cli"]},
            {"id": "cli", "may_depend_on": ["service", "domain"], "must_not_depend_on": []},
        ],
        "modules": [],
        "forbidden_edges": [
            {"from": "domain", "to": "cli", "reason": "纯判定层不碰入口"}
        ],
        "ceilings": {"file_lines": 2000, "type_members": 20, "method_lines": 220},
        "entrypoints": [{
            "id": "EP-01", "kind": "cli", "created_by": "T01",
            "invoke": "{python} -m codist.closure check --milestone M6",
            "auth": "none", "limits": {"timeout_s": 300},
            "e2e": {"cmd": "{python} -m codist.closure check --milestone M6",
                    "expect_exit": 0},
        }],
        "wiring": [{
            "id": "W-01", "from": "entrypoint:EP-01", "to": "closure#run_cases",
            "negative_case": "断开逐条执行时收口看不出哪条 case 没跑",
            "e2e": {"cmd": "{python} -m codist.drawing check "
                            "tests/fixtures/audit/cases-static/DRW-0001.md --stage list",
                    "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.drawing check "
                                "tests/fixtures/audit/cases-unbound/DRW-0001.md --stage list",
                         "expect_exit": 2},
        }],
    }


def task(*, steps: list[dict], ac_refs: list[str], evidence: list[str]) -> dict:
    return {
        "task_id": "T01",
        "title": "逐条执行 cases 验收（出图只做静态检查）",
        "kind": "build",
        "depends_on": [],
        "prerequisite": [f"prd_registered({pin['id']},{pin['rev']})"],
        "steps": steps,
        "done_when": {"evidence": evidence, "fail": ["出图执行了 case"]},
        "deliverables": [{
            "id": "D-01", "kind": "artifact", "name": "tests/test_audit_fixes.py",
            "shape": "CasesContract c1…c5 与 CasesExecution c1…c8 的真实断言",
            "req_refs": ["REQ-115", "REQ-116"],
        }],
        "expected": [{
            "id": "X-01", "kind": "machine", "run": evidence[0],
            "assert": "契约判据逐条成立；出图只判声明完整与可解析",
        }],
        "must_not": ["不得在 drawing check 里执行任何 case"],
        "traces": {"prd": copy.deepcopy(pin),
                   "req_refs": ["REQ-115", "REQ-116"], "ac_refs": ac_refs},
        "touches": [],
        "declarations": {"authority_of": ["closure#run_cases"]},
    }


def drawing(*, drawing_id: str, title: str, tasks: list[dict],
            ac_refs: list[str]) -> dict:
    return {
        "schema": "codist/drawing@5",
        "drawing_id": drawing_id,
        "revision": 1,
        "title": title,
        "milestone": "M6",
        "prd": copy.deepcopy(pin),
        "scope": {"req_refs": ["REQ-115", "REQ-116"], "ac_refs": ac_refs},
        "entry": "T01",
        "architecture": architecture(),
        "tasks": tasks,
        "forbidden": [".git/**"],
    }


def write(path: Path, block: dict, heading: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(
        f"# {heading}\n\n正文只解释，不是契约。\n\n```codist-drawing\n{body}\n```\n",
        encoding="utf-8", newline="\n")
    print("wrote", path.relative_to(ROOT).as_posix())


cover_all = task(
    steps=[
        {"n": 1, "action": "AC-139 的五条契约 case（以类为入口逐条执行）",
         "run": {"id": "C-01",
                 "cmd": "{python} -m unittest tests.test_audit_fixes.CasesContract",
                 "expect_exit": 0}},
        {"n": 2, "action": "AC-140 的八条执行 case（以类为入口逐条执行）",
         "run": {"id": "C-02",
                 "cmd": "{python} -m unittest tests.test_audit_fixes.CasesExecution",
                 "expect_exit": 0}},
        {"n": 3, "action": "收口入口（声明被步骤走到，不在出图阶段执行）",
         "run": {"id": "C-03",
                 "cmd": "{python} -m codist.closure check --milestone M6",
                 "expect_exit": 0}},
    ],
    ac_refs=["AC-139", "AC-140"],
    evidence=["C-01", "C-02", "C-03"],
)
write(STATIC, drawing(
    drawing_id="DRW-9002",
    title="cases-static 夹具：scope 内 AC 全为 cases 形态",
    tasks=[cover_all], ac_refs=["AC-139", "AC-140"]), "cases-static 夹具")

partial = task(
    steps=[
        {"n": 1, "action": "只执行 AC-139 的 c1（其余 case 没有执行入口）",
         "run": {"id": "C-01",
                 "cmd": "{python} -m unittest "
                        "tests.test_audit_fixes.CasesContract.test_c1_valid_cases_accepted",
                 "expect_exit": 0}},
        {"n": 2, "action": "收口入口",
         "run": {"id": "C-02",
                 "cmd": "{python} -m codist.closure check --milestone M6",
                 "expect_exit": 0}},
    ],
    ac_refs=["AC-139"],
    evidence=["C-01", "C-02"],
)
write(UNBOUND, drawing(
    drawing_id="DRW-9003",
    title="cases-unbound 夹具：任务只覆盖部分 case（必须判缺覆盖）",
    tasks=[partial], ac_refs=["AC-139"]), "cases-unbound 夹具")

unbound_prd = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-9001",
    "revision": 1,
    "title": "cases 未绑定夹具",
    "goal": "criterion 漏点名 case id 时必须拒绝",
    "requirements": [{
        "req_id": "REQ-01",
        "statement": "做一件事。",
        "origin": "user",
        "source_refs": ["codist/2026-11-08-ac-contract#02"],
        "acceptance": ["AC-01"],
    }],
    "acceptance": [{
        "ac_id": "AC-01",
        "criterion": "只点名 c1 通过。",
        "verify": {"kind": "cases", "cases": [
            {"id": "c1", "cmd": "{python} -m codist.closure check --milestone M6",
             "expect_exit": 0},
            {"id": "c2", "cmd": "{python} -m codist.closure check --milestone M5",
             "expect_exit": 0},
        ]},
    }],
}
UNBOUND_PRD.parent.mkdir(parents=True, exist_ok=True)
UNBOUND_PRD.write_text(
    "# cases-unbound PRD 夹具\n\n正文只解释，不是契约。\n\n"
    f"```codist-prd\n{json.dumps(unbound_prd, ensure_ascii=False, indent=2)}\n```\n",
    encoding="utf-8", newline="\n")
print("wrote", UNBOUND_PRD.relative_to(ROOT).as_posix())
