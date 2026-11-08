"""只读来源，探针结果只写本评审目录；以 -B 运行，避免写来源缓存。"""
from __future__ import annotations

import copy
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
from codist import prd_checks, prd_consistency, closure_model

body = json.loads(re.search(r"```codist-prd\s*(.*?)```", (ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8"), re.S).group(1))
old = json.loads((ROOT / "prd/PRD-0001.rev24.json").read_text(encoding="utf-8"))["machine"]
out = {"python": sys.version.split()[0], "prd_hash": prd_hash(body), "revision": body["revision"]}
for key, id_key in (("requirements", "req_id"), ("acceptance", "ac_id")):
    before = {x[id_key]: x for x in old[key]}
    after = {x[id_key]: x for x in body[key]}
    out[key + "_diff"] = {"changed": [k for k in before if k in after and before[k] != after[k]], "added": [k for k in after if k not in before], "removed": [k for k in before if k not in after]}

base = {"kind": "cases", "cases": [{"id": "c1", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c1_complete_record_accepted", "expect_exit": 0}]}
def shape(name, verify, criterion="c1"):
    findings = []
    prd_checks._check_verify(verify, "/acceptance/0/verify", findings, criterion)
    out.setdefault("shape_probes", {})[name] = findings

shape("bare_case_id_no_business_criterion", base)
shape("c1_not_bound_by_c10", base, "c10")
v = copy.deepcopy(base); v["setup"] = []
shape("verify_level_setup", v)
v = copy.deepcopy(base); v["cases"][0]["setup"] = []
shape("case_level_setup", v)
v = copy.deepcopy(base); v["cases"].append(copy.deepcopy(v["cases"][0]))
shape("duplicate_id", v)
v = copy.deepcopy(base); v["cases"][0]["expect_exit"] = True
shape("boolean_exit", v)
v = copy.deepcopy(base); v["cases"][0]["cmd"] = "{python} -m unittest --help"
shape("runner_help_no_assertions", v)
out["help_unreachable_findings"] = prd_consistency.unreachable_acs({"acceptance": [{"ac_id": "AC-01", "verify": v}]}, ROOT)
v = copy.deepcopy(base); v["cases"][0]["cmd"] = "{python} -m codist.prd --root=/tmp/absolute"
shape("embedded_absolute_path_option", v)

inputs = {"acs": [{"ac_id": "AC-01", "kind": "cases", "cases": base["cases"]}], "tasks": []}
out["current_cases_l1"] = closure_model.l1_closure(inputs, {"acs": {}, "tasks": {}})
inputs["acs"][0].update(deferred=True, owner="review-fixture", due_milestone="M2", destination="AC-01")
out["deferred_cases_l1"] = closure_model.l1_closure(inputs, {"acs": {}, "tasks": {}})

spec = importlib.util.spec_from_file_location("review_audit_fixes", ROOT / "tests/test_audit_fixes.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
out["red_fixture"] = {"run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped), "all_errors_not_implemented": all("NotImplementedError:" in tb for _, tb in result.errors), "successful": result.wasSuccessful()}

class EmptyGreen(unittest.TestCase):
    def test_nothing(self):
        pass

class SkippedGreen(unittest.TestCase):
    @unittest.skip("review demonstration")
    def test_nothing(self):
        pass

out["runner_semantics"] = {}
for cls in (EmptyGreen, SkippedGreen):
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    out["runner_semantics"][cls.__name__] = {"run": result.testsRun, "skipped": len(result.skipped), "successful": result.wasSuccessful()}

(HERE / "probe-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
