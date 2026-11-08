"""Read-only review of rev27; writes evidence only beside this script."""
from __future__ import annotations

import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from codist.canonical import prd_hash
from codist.closure_model import l0_closure, l1_closure
from codist.drawing_selfproof import check_deliverable_trace, command_key, _covers


def read(rev):
    return json.loads((ROOT / "prd" / f"PRD-0001.rev{rev}.json").read_text(encoding="utf-8"))


old, new = read(26), read(27)
a, b = old["machine"], new["machine"]
delta = {}
for field, key in [("requirements", "req_id"), ("acceptance", "ac_id")]:
    before = {x[key]: x for x in a[field]}
    after = {x[key]: x for x in b[field]}
    changed = [k for k in after if before.get(k) != after[k]]
    delta[field] = {"total": len(after), "changed": changed,
                    "unchanged": sum(before.get(k) == v for k, v in after.items()),
                    "removed": sorted(before.keys() - after.keys()),
                    "added": sorted(after.keys() - before.keys()),
                    "details": {k: {"before": before.get(k), "after": after[k]} for k in changed}}
delta["other_changed_machine_keys"] = [k for k in sorted(a.keys() | b.keys())
    if k not in ("requirements", "acceptance") and a.get(k) != b.get(k)]

cmd1 = "{python} -m unittest tests.test_x.Example.test_c1"
cmd2 = "{python} -m unittest tests.test_x.Example.test_c2"
prd = {"requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
       "acceptance": [{"ac_id": "AC-01", "verify": {"kind": "cases", "cases": [
           {"id": "c1", "cmd": cmd1, "expect_exit": 0},
           {"id": "c2", "cmd": cmd2, "expect_exit": 0}]}}]}
drawing = {"scope": {"req_refs": ["REQ-01"]}, "tasks": [{"task_id": "T01",
    "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
    "deliverables": [{"req_refs": ["REQ-01"]}],
    "steps": [{"run": {"id": "S1", "cmd": cmd1, "expect_exit": 0}}]}]}
findings = []
check_deliverable_trace(drawing, prd, findings)
control = copy.deepcopy(prd)
control["acceptance"][0]["verify"] = {"kind": "command", "cmd": cmd2, "expect_exit": 0}
control_findings = []
check_deliverable_trace(drawing, control, control_findings)
cases = prd["acceptance"][0]["verify"]["cases"]
missing = [c["id"] for c in cases if not any(
    _covers(command_key(s["run"]["cmd"]), command_key(c["cmd"]), None)
    for s in drawing["tasks"][0]["steps"])]

targets = [c["cmd"].split(" -m unittest ", 1)[1]
           for ac in b["acceptance"] if int(ac["ac_id"].split("-")[1]) >= 132
           for c in ac["verify"].get("cases", [])]
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(t) for t in targets)
stream = io.StringIO()
red = unittest.TextTestRunner(stream=stream).run(suite)
output = {
    "python": sys.version.split()[0],
    "hash": {"expected": "7b6cda073dbb4f1e0bc72891fb942e5edecd142f4ae010f2c8dc5df5cbea93c4",
             "actual": prd_hash(b), "stored": new.get("prd_hash")},
    "version_comparison": delta,
    "snapshot_sha256": hashlib.sha256((HERE / "extraction.json").read_bytes()).hexdigest(),
    "current_implementation_probes": {
        "partial_case_coverage": {"l0": l0_closure(
            {"milestone": "M1", "requirement_milestone": {"REQ-01": "M1"}}, prd, [drawing], {}),
            "static_findings": findings, "command_control_findings": control_findings},
        "l1_cases_not_implemented": l1_closure({"acs": [{"ac_id": "AC-01", "kind": "cases"}]}, {}),
        "l1_deferred_still_precedes_kind": l1_closure({"acs": [{"ac_id": "AC-01", "kind": "cases", "deferred": True,
            "owner": "review-fixture", "due_milestone": "M2", "destination": "next milestone"}]}, {})},
    "contract_feasibility_example": {
        "note": "枚举每个 case 并复用既有命令覆盖函数的可判性演示，不是声称生产 checker 已实现。",
        "missing_case_ids": missing,
        "execution_oracle": "非空 setup S1,S2 和声明 c2,c1：执行轨迹必须 S1,S2,c2,c1；拒绝 S1,S2,c2,S1,S2,c1、c2,S1,S2,c1、S1,S2,c1,c2；收据 case 顺序必须 c2,c1。"},
    "red_fixture": {"targets": len(targets), "tests_run": red.testsRun,
        "errors": len(red.errors), "failures": len(red.failures), "skipped": len(red.skipped),
        "all_errors_not_implemented": all("NotImplementedError:" in trace for _, trace in red.errors),
        "error_test_ids": [test.id() for test, _ in red.errors]},
    "reviewed_file_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [ROOT / "prd" / "PRD-0001.rev26.json", ROOT / "prd" / "PRD-0001.rev27.json",
                  ROOT / "src/codist/closure_model.py", ROOT / "src/codist/drawing_selfproof.py",
                  ROOT / "tests/test_audit_fixes.py"]},
    "limits": ["纯函数探针不证明整图注册成功；L0 输入假定已由调用方筛过注册事实。",
               "仅运行已读明为 _pending 的 41 个测试，未运行注册、确认或实际收口。",
               "当前 cases 未施工与 PRD 可实现性分别判定；红夹具沿用 RV-24 p2。"]}
assert output["hash"]["actual"] == output["hash"]["expected"]
(HERE / "probe-results.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"hash_verified": True, "changed": {k: delta[k]["changed"] for k in ("requirements", "acceptance")},
                  "red_fixture": {k: v for k, v in output["red_fixture"].items() if k != "error_test_ids"},
                  "probes": output["current_implementation_probes"], "missing_case_ids": missing}, ensure_ascii=False, indent=2))
