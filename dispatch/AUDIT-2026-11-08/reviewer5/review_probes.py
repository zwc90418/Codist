"""Read-only PRD review probes; writes evidence only beside this script."""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from codist.canonical import prd_hash
from codist.closure_model import l0_closure
from codist.drawing_selfproof import check_deliverable_trace
from codist.prd_checks import _check_cases

def read(rev):
    return json.loads((ROOT / f"prd/PRD-0001.rev{rev}.json").read_text(encoding="utf-8"))

old, new = read(25), read(26)
a, b = old["machine"], new["machine"]
result = {"python": sys.version, "artifact_hash": prd_hash(b),
          "expected_hash_matches": prd_hash(b) == "3414a819f410b6d9e897625400792b069e535849e86d4ea63c33a53fcef6a000",
          "extraction_sha256": hashlib.sha256((HERE / "extraction.json").read_bytes()).hexdigest()}
result["delta"] = {}
for field, key in (("requirements", "req_id"), ("acceptance", "ac_id")):
    left, right = ({x[key]: x for x in v[field]} for v in (a, b))
    changed = [k for k in left.keys() & right.keys() if left[k] != right[k]]
    result["delta"][field] = {
        "old_count": len(left), "new_count": len(right),
        "unchanged_count": sum(left[k] == right[k] for k in left.keys() & right.keys()),
        "added": sorted(right.keys() - left.keys()), "removed": sorted(left.keys() - right.keys()),
        "changed": {k: {"before": left[k], "after": right[k]} for k in sorted(changed)}}
result["delta"]["other_machine_fields_changed"] = [k for k in sorted(a.keys() | b.keys())
    if k not in ("requirements", "acceptance") and a.get(k) != b.get(k)]

cmd1 = "{python} -m unittest tests.test_one"
cmd2 = "{python} -m unittest tests.test_two"
prd = {"requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
       "acceptance": [{"ac_id": "AC-01", "criterion": "c1 succeeds; c2 succeeds",
                       "verify": {"kind": "cases", "cases": [
                           {"id": "c1", "cmd": cmd1, "expect_exit": 0},
                           {"id": "c2", "cmd": cmd2, "expect_exit": 0}]}}]}
plan = {"milestone": "M1", "requirement_milestone": {"REQ-01": "M1"}}
drawing = {"scope": {"req_refs": ["REQ-01"]}, "tasks": [{
    "task_id": "T01", "traces": {"ac_refs": ["AC-01"]},
    "deliverables": [{"req_refs": ["REQ-01"]}],
    "steps": [{"run": {"id": "S01", "cmd": cmd1, "expect_exit": 0}}]}]}
result["coverage_probes"] = []
for label, refs, steps in (
    ("only_case_reference", ["AC-01/c1"], drawing["tasks"][0]["steps"]),
    ("whole_ac_reference_only_c1_step", ["AC-01"], drawing["tasks"][0]["steps"]),
    ("whole_ac_reference_no_steps", ["AC-01"], []),
):
    block = copy.deepcopy(drawing)
    block["tasks"][0]["traces"]["ac_refs"] = refs
    block["tasks"][0]["steps"] = steps
    findings = []
    check_deliverable_trace(block, prd, findings)
    result["coverage_probes"].append({"name": label, "ac_refs": refs,
        "step_count": len(steps), "l0": l0_closure(plan, prd, [block], {}),
        "static_trace_checker": findings})
control_prd = copy.deepcopy(prd)
control_prd["acceptance"][0]["verify"] = {"kind": "command", "cmd": cmd2, "expect_exit": 0}
findings = []
check_deliverable_trace(drawing, control_prd, findings)
result["command_control_unrelated_step"] = findings
result["coverage_probe_limits"] = "Pure consumers receive an assumed registered drawing; no registration performed. AC-01/c1 is an illustrative string, not a claim that case-level refs are valid drawing syntax. No all-gates-pass claim."

findings = []
verify = copy.deepcopy(prd["acceptance"][0]["verify"])
verify["setup"] = None
_check_cases(verify, "c1 succeeds; c2 succeeds", "/acceptance/0/verify", findings)
result["setup_null_local_checker"] = findings

test_path = ROOT / "tests/test_audit_fixes.py"
tree = ast.parse(test_path.read_text(encoding="utf-8"))
method_names = {f"{cls.name}.{method.name}" for cls in tree.body if isinstance(cls, ast.ClassDef)
    for method in cls.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")}
targets = [case["cmd"].split("tests.test_audit_fixes.", 1)[1]
    for ac in b["acceptance"] for case in ac.get("verify", {}).get("cases", [])
    if "tests.test_audit_fixes." in case["cmd"]]
spec = importlib.util.spec_from_file_location("review_audit_fixes", test_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
output = io.StringIO()
test_result = unittest.TextTestRunner(stream=output).run(suite)
result["red_fixture"] = {"target_count": len(targets), "missing_targets": sorted(set(targets)-method_names),
    "tests_run": test_result.testsRun, "errors": len(test_result.errors),
    "failures": len(test_result.failures), "skipped": len(test_result.skipped),
    "all_errors_not_implemented": all("NotImplementedError:" in error for _, error in test_result.errors)}
result["source_hashes"] = {str(path.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (ROOT / "reqdiscuss/codist/2026-11-08-ac-contract.md", ROOT / "reqdiscuss/codist/2026-11-08-audit-gaps.md",
                 ROOT / "dispatch/AUDIT-2026-11-08/MERGED.md", ROOT / "prd/PRD-0001.rev25.json",
                 ROOT / "prd/PRD-0001.rev26.json", test_path, ROOT / "src/codist/closure_model.py",
                 ROOT / "src/codist/drawing_selfproof.py")}
(HERE / "probe-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
summary = {k: v for k, v in result.items() if k not in ("delta", "source_hashes")}
summary["delta"] = {k: {n: v for n, v in entry.items() if n != "changed"} | {"changed_ids": list(entry["changed"])}
                    for k, entry in result["delta"].items() if isinstance(entry, dict)}
print(json.dumps(summary, ensure_ascii=False, indent=2))
