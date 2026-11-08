"""Read-only audit probes; all output is confined to this script's directory."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))
from codist.canonical import prd_hash
from codist import prd_checks, prd_consistency, drawing_selfproof, closure_model

raw = (ROOT / "prd/PRD-0001.md").read_bytes()
body = json.loads(re.search(r"```codist-prd\s*(.*?)```", raw.decode("utf-8"), re.S).group(1))
out = {
    "python": sys.version.split()[0],
    "artifact_hash": prd_hash(body),
    "expected_hash": "64c01360fc2400956f6edb022452e95e6cb77f0eefdbe89b63afa93c1902a068",
    "file_sha256": hashlib.sha256(raw).hexdigest(),
    "revision": body["revision"],
    "source_hashes": {},
}
for name in ["src/codist/prd_checks.py", "src/codist/prd_consistency.py",
             "src/codist/drawing_selfproof.py", "src/codist/closure_model.py",
             "src/codist/closure.py", "tests/test_audit_fixes.py",
             "reqdiscuss/codist/2026-11-08-ac-contract.md",
             "reqdiscuss/codist/2026-11-08-audit-gaps.md",
             "dispatch/AUDIT-2026-11-08/MERGED.md"]:
    out["source_hashes"][name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()

cmd = "{python} -m unittest tests.test_audit_fixes.CasesExecution.test_c1_all_cases_pass"
base = {"kind": "cases", "cases": [{"id": "c1", "cmd": cmd, "expect_exit": 0}]}
probes = {}
def shape(name, verify):
    findings = []
    prd_checks._check_verify(verify, "/acceptance/0/verify", findings, "c1")
    probes[name] = findings

shape("omitted_setup", base)
for name, value in [
    ("verify_setup_empty", []),
    ("verify_setup_valid", ["{python} -m codist.ledger rotate --force"]),
    ("verify_setup_null", None),
    ("verify_setup_object", {}),
    ("verify_setup_nonportable", ["C:/Python/python.exe -m unittest"]),
]:
    verify = copy.deepcopy(base)
    verify["setup"] = value
    shape(name, verify)
verify = copy.deepcopy(base)
verify["cases"][0]["setup"] = ["{python} -m codist.ledger rotate --force"]
shape("case_setup_rejected", verify)
out["shape_probes"] = probes
# Exercise the public pure validation entry as well, avoiding file-writing CLI paths.
from codist import prd
sys.path.insert(0, str(ROOT))
from tests.support import sample_block
null_block = sample_block()
null_block["acceptance"][0] = {"ac_id": "AC-01", "criterion": "c1", "verify": dict(base, setup=None)}
out["null_setup_public_validation"] = prd.validate_machine(null_block, stage="list")
out["setup_resolution"] = prd_consistency.unreachable_acs({"acceptance": [{
    "ac_id": "AC-139", "verify": dict(base, setup=["{python} -m codist.no_such_setup_module"])
}]}, ROOT)

# Same claimed AC, no task step: compare command versus cases in the static checker.
block = {"tasks": [{"task_id": "T01", "traces": {"ac_refs": ["AC-01"]}, "steps": []}]}
out["static_step_coverage"] = {}
for name, verify in [("command", {"kind": "command", "cmd": cmd, "expect_exit": 0}),
                     ("cases", base)]:
    findings = []
    drawing_selfproof.check_deliverable_trace(
        block, {"acceptance": [{"ac_id": "AC-01", "verify": verify}]}, findings)
    out["static_step_coverage"][name] = findings

out["closure_cases_current_implementation"] = closure_model.l1_closure(
    {"tasks": [], "acs": [{"ac_id": "AC-01", "kind": "cases", "deferred": False}]},
    {"tasks": {}, "acs": {}},
)
out["deferred_cases_current_implementation"] = closure_model.l1_closure(
    {"tasks": [], "acs": [{"ac_id": "AC-01", "kind": "cases", "deferred": True,
                            "owner": "operator", "due_milestone": "M9", "destination": "M9"}]},
    {"tasks": {}, "acs": {}},
)

spec = importlib.util.spec_from_file_location("audit_fixes_review_probe", ROOT / "tests/test_audit_fixes.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
result = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromModule(module))
out["red_fixture"] = {
    "tests_run": result.testsRun, "errors": len(result.errors), "failures": len(result.failures),
    "skipped": len(result.skipped),
    "all_errors_not_implemented": all("NotImplementedError:" in trace for _, trace in result.errors),
}
out["case_method_mapping"] = []
for ac in body["acceptance"]:
    if ac["ac_id"] not in {f"AC-{n}" for n in range(132, 141)}:
        continue
    for case in ac["verify"]["cases"]:
        target = case["cmd"].split()[-1]
        cls, method = target.split(".")[-2:]
        out["case_method_mapping"].append({
            "ac_id": ac["ac_id"], "case_id": case["id"], "target": target,
            "exists": callable(getattr(getattr(module, cls, None), method, None)),
        })
assert out["artifact_hash"] == out["expected_hash"], out["artifact_hash"]
assert len(out["case_method_mapping"]) == result.testsRun
assert all(x["exists"] for x in out["case_method_mapping"])
target = HERE / "probe-results.json"
target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k not in {"case_method_mapping", "source_hashes"}}, ensure_ascii=False, indent=2))
