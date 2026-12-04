"""骨架生成器收据（DRW-0009/T01）。"""

import io
import json
import os
from datetime import date
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout
from hashlib import sha256
from unittest.mock import patch

from codist import drawing, prd_parse, scaffold, scaffold_model
from codist.canonical import canonical_bytes, prd_digest, prd_hash, sha256_hex
from codist.drawing_graph import check_graph
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from tests import change_support
from tests.registration_support import fixture_append

PRD = {"requirements": [{"req_id": "REQ-1", "statement": "甲", "acceptance": ["AC-1"]},
                        {"req_id": "REQ-2", "statement": "乙", "acceptance": ["AC-2"]}]}
PLAN = {"requirement_milestone": {"REQ-1": "M2", "REQ-2": "M3"}}
ROOT = Path(__file__).resolve().parents[1]
M2_ARGS = ["propose", "--milestone", "M2"]


def _registered_artifacts() -> dict[str, str]:
    return {
        path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest()
        for directory in ("prd", "drawings", "ledger", "arch")
        for path in (ROOT / directory).rglob("*")
        if path.is_file()
    }


class ScaffoldTest(unittest.TestCase):
    def test_propose_from_plan(self) -> None:
        draft = scaffold_model.propose(PRD, PLAN, "M2")
        self.assertEqual([t["task_id"] for t in draft["tasks"]], ["T01"])
        self.assertEqual(draft["tasks"][0]["req_refs"], ["REQ-1"])
        self.assertEqual(draft["tasks"][0]["ac_refs"], ["AC-1"])

    def test_empty_milestone_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            scaffold_model.propose(PRD, PLAN, "M9")

    def test_deliverables_are_sorted_and_deduplicated_with_explicit_gaps(self) -> None:
        verifies = {
            "AC-01": {"kind": "command", "cmd": "{python} -m unittest tests.test_z"},
            "AC-02": {"kind": "command", "cmd": "python -m unittest 'test_a'"},
            "AC-03": {"kind": "command", "cmd": "{python} -m unittest tests.test_a"},
            "AC-04": {"kind": "command", "cmd": "{python} -m unittest discover"},
            "AC-05": {"kind": "file", "cmd": "{python} -m unittest tests.test_file"},
            "AC-06": {"kind": "command", "cmd": "{python} -m codist.scaffold"},
            "AC-07": {"kind": "command", "cmd": "python -m unittest 'tests.test_bad"},
            "AC-08": {"kind": "cases", "cases": [{"cmd": "{python} -m unittest tests.test_case"}]},
            "AC-09": {"kind": "command", "cmd": "python -m unittest pkg.test_a"},
            "AC-11": {"kind": "command", "cmd": "python -m unittest test_a"},
        }
        ac_refs = [*verifies, "AC-10"]
        prd = {
            "requirements": [{"req_id": "REQ-1", "acceptance": ac_refs},
                             {"req_id": "REQ-2", "acceptance": ["AC-04"]},
                             {"req_id": "REQ-3", "acceptance": ["AC-01"]},
                             {"req_id": "REQ-4"}],
            "acceptance": [{"ac_id": ac_id, "verify": verify} for ac_id, verify in verifies.items()],
        }
        plan = {"requirement_milestone": {req["req_id"]: "M2" for req in prd["requirements"]}}
        mixed, gaps_only, deliverables_only, empty = scaffold_model.propose(prd, plan, "M2")["tasks"]
        self.assertEqual(mixed["ac_refs"], ac_refs)
        self.assertEqual(mixed["deliverables"], [
            {"id": "D-01", "kind": "artifact", "name": "tests/test_a.py",
             "req_refs": ["REQ-1"], "ac_refs": ["AC-03", "AC-11"]},
            {"id": "D-02", "kind": "artifact", "name": "tests/test_z.py",
             "req_refs": ["REQ-1"], "ac_refs": ["AC-01"]},
        ])
        self.assertEqual(mixed["deliverable_gaps"], [
            f"{ac_id} 的 verify 命令无法推导交付物路径"
            for ac_id in ("AC-02", "AC-04", "AC-05", "AC-06", "AC-07", "AC-08", "AC-09", "AC-10")
        ])
        self.assertNotIn("deliverables", gaps_only)
        self.assertEqual(gaps_only["deliverable_gaps"], ["AC-04 的 verify 命令无法推导交付物路径"])
        self.assertNotIn("deliverable_gaps", deliverables_only)
        self.assertEqual(deliverables_only["deliverables"][0]["id"], "D-01")
        self.assertNotIn("deliverables", empty)
        self.assertNotIn("deliverable_gaps", empty)

    def test_deliverables_use_module_path_and_report_discovery_gap(self) -> None:
        commands = {
            "AC-01": "{python} -m unittest tests.test_x.TestClass.test_method",
            "AC-02": "{python} -m unittest discover -s tests",
        }
        prd = {
            "requirements": [{"req_id": "REQ-1", "acceptance": list(commands)}],
            "acceptance": [
                {"ac_id": ac_id, "verify": {"kind": "command", "cmd": command}}
                for ac_id, command in commands.items()
            ],
        }
        task = scaffold_model.propose(prd, PLAN, "M2")["tasks"][0]
        self.assertEqual([item["name"] for item in task["deliverables"]], ["tests/test_x.py"])
        self.assertEqual(task["deliverable_gaps"], ["AC-02 的 verify 命令无法推导交付物路径"])

    def test_deliverables_reject_backslash_in_module_name(self) -> None:
        prd = {
            "requirements": [{"req_id": "REQ-1", "acceptance": ["AC-01"]}],
            "acceptance": [{"ac_id": "AC-01", "verify": {
                "kind": "command", "cmd": r"{python} -m unittest tests\test_x",
            }}],
        }
        task = scaffold_model.propose(prd, PLAN, "M2")["tasks"][0]
        self.assertNotIn("deliverables", task)
        self.assertEqual(task["deliverable_gaps"], ["AC-01 的 verify 命令无法推导交付物路径"])

    def test_registered_m2_is_read_only_and_deterministic(self) -> None:
        plan_path = ROOT / "docs/plan.milestones.json"
        prd, findings = prd_parse.parse_document(
            (ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8")
        )
        self.assertEqual(findings, [])
        self.assertIsNotNone(prd)
        plan_bytes = plan_path.read_bytes()
        plan = json.loads(plan_bytes)
        self.assertIn("M2", {milestone["id"] for milestone in plan["milestones"]})
        events = Ledger(ROOT).verified_events()
        self.assertTrue(any(
            event["type"] == "prd.registered"
            and event["object"].get("rev") == prd["revision"]
            and event["object"]["id"] == prd["prd_id"]
            and event["payload"].get("prd_hash") == prd_hash(prd)
            for event in events
        ))
        self.assertTrue(any(
            event["type"] == "milestones.confirmed"
            and event["payload"].get("prd_rev") == prd["revision"]
            and event["payload"].get("plan_digest") == sha256_hex(canonical_bytes(plan))
            for event in events
        ))
        before = _registered_artifacts()
        command = [sys.executable, "-m", "codist.scaffold", *M2_ARGS]
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        first, second = [
            subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=60)
            for _attempt in range(2)
        ]
        for result in (first, second):
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(_registered_artifacts(), before)
        self.assertEqual(plan_path.read_bytes(), plan_bytes)
        draft = json.loads(first.stdout)
        self.assert_m2_draft(draft, prd, plan)
        task = next(task for task in draft["tasks"] if task["req_refs"] == ["REQ-67"])
        self.assertEqual(task["deliverables"], [
            {"id": "D-01", "kind": "artifact", "name": "tests/test_scaffold_gate.py",
             "req_refs": ["REQ-67"], "ac_refs": ["AC-86"]},
        ])
        print(f"AC-86 M2: stdout sha256={sha256(first.stdout).hexdigest()}; "
              f"checked {len(before)} registered-artifact tree files and plan for byte changes")
        print(f"AC-86 M2: raw stdout deliverables for REQ-67: {task['deliverables'][0]['name']}")

    def assert_m2_draft(self, draft: dict, prd: dict, plan: dict) -> None:
        self.assertEqual(draft["milestone"], "M2")
        reqs = sorted(req for req, milestone in plan["requirement_milestone"].items()
                      if milestone == "M2")
        self.assertGreaterEqual(len(reqs), 2)
        acceptance = {item["req_id"]: item["acceptance"] for item in prd["requirements"]}
        self.assertEqual([task["req_refs"] for task in draft["tasks"]], [[req] for req in reqs])
        for index, (task, req) in enumerate(zip(draft["tasks"], reqs), start=1):
            self.assertEqual(task["task_id"], f"T{index:02d}")
            self.assertEqual(task["ac_refs"], acceptance[req])
            self.assertEqual(task["depends_on"], [f"T{index - 1:02d}"] if index > 1 else [])

    def test_missing_model_dependency_rejected_by_graph(self) -> None:
        original_propose = scaffold_model.propose
        saved_dependency = []

        def with_missing_dependency(*args):
            draft = original_propose(*args)
            dependency = draft["tasks"][1]["depends_on"]
            self.assertEqual(dependency, ["T01"])
            saved_dependency.extend(dependency)
            draft["tasks"][1]["depends_on"] = []
            return draft

        stdout = io.StringIO()
        with patch.object(scaffold_model, "propose", side_effect=with_missing_dependency) as call:
            with redirect_stdout(stdout):
                self.assertEqual(scaffold.main(M2_ARGS), 0)
        call.assert_called_once()
        draft = json.loads(stdout.getvalue())
        graph = {"entry": "T01", "tasks": draft["tasks"]}
        findings = []
        check_graph(graph, findings)
        expected_paths = ["/tasks/1/depends_on", *(
            f"/tasks/{index}" for index in range(2, len(draft["tasks"]))
        )]
        self.assertEqual([item["path"] for item in findings], expected_paths)
        self.assertEqual({item["code"] for item in findings}, {"E_ENTRY_UNREACHABLE"})
        self.assertIn("T02", findings[0]["message"])

        draft["tasks"][1]["depends_on"] = saved_dependency
        repaired_findings = []
        check_graph(graph, repaired_findings)
        self.assertEqual(repaired_findings, [])
        print(json.dumps({"missing_dependency": findings[0],
                          "affected_tasks": len(findings), "repaired_graph": repaired_findings},
                         ensure_ascii=False, sort_keys=True))

    def test_completed_scaffold_registers_and_missing_dependency_is_refused(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory) / "complete"
            prd = change_support.tiny_prd()
            candidate = change_support.scope_candidate(
                change_support.base_block(prd), revision=1
            )
            for acceptance in prd["acceptance"]:
                acceptance["verify"] = {
                    "kind": "command", "cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0,
                }
            prd["confirmation"].update(
                digest=prd_digest(prd["requirements"], prd["acceptance"]),
                projection={"requirements": prd["requirements"], "acceptance": prd["acceptance"]},
            )
            change_support.seed_project(root, prd=prd)
            candidate["prd"]["hash"] = prd_hash(prd)
            milestone = candidate["milestone"]
            plan_path = root / "docs/plan.milestones.json"
            plan = json.loads(plan_path.read_bytes())
            plan["prd"] = candidate["prd"]
            plan["requirement_milestone"] = {
                item["req_id"]: milestone for item in prd["requirements"]
            }
            change_support.write_json(plan_path, plan)
            ledger = Ledger(root)
            fixture_append(ledger,
                "milestones.confirmed",
                {"role": "validator", "id": "codist.milestones"},
                {"kind": "milestone", "id": "PLAN", "rev": 1},
                {"prd_id": prd["prd_id"], "prd_rev": prd["revision"],
                 "milestone_count": len(plan["milestones"]),
                 "requirement_count": len(plan["requirement_milestone"]),
                 "plan_digest": sha256_hex(canonical_bytes(plan))},
            )
            before = ledger.verified_events()
            prd_path = f"prd/{prd['prd_id']}.md"
            command = [sys.executable, "-m", "codist.scaffold", "propose",
                       "--milestone", milestone, "--prd", prd_path]
            env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
                   "PYTHONPATH": str(ROOT / "src")}
            first, second = [subprocess.run(command, cwd=root, env=env,
                                            capture_output=True, timeout=60)
                             for _attempt in range(2)]
            for result in (first, second):
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
            draft = json.loads(first.stdout)
            with self.subTest(ac86="产出骨架，不写注册产物"):
                self.assertEqual(draft["milestone"], milestone)
                self.assertEqual([task["task_id"] for task in draft["tasks"]], ["T01", "T02"])
                self.assertEqual(draft["tasks"][1]["depends_on"], ["T01"])
                self.assertEqual(ledger.verified_events(), before)
                self.assertEqual(list((root / "drawings").glob("*")), [])
                for task in draft["tasks"]:
                    self.assertEqual(task["deliverables"], [
                        {"id": "D-01", "kind": "artifact", "name": "tests/test_demo.py",
                         "req_refs": task["req_refs"], "ac_refs": task["ac_refs"]},
                    ])
            with self.subTest(ac86="同输入逐字节相同"):
                self.assertEqual(first.stdout, second.stdout)

            for task, skeleton in zip(candidate["tasks"], draft["tasks"], strict=True):
                for field in ("task_id", "title", "depends_on"):
                    task[field] = skeleton[field]
                for field in ("req_refs", "ac_refs"):
                    task["traces"][field] = skeleton[field]
                task["traces"]["prd"] = candidate["prd"]
                task["deliverables"] = []
                for deliverable in skeleton["deliverables"]:
                    # @7 只在任务 traces 接受 ac_refs；草稿逐项回指已由 stdout 断言覆盖。
                    # 只补生成器无法派生的 shape（测试用途）和 infrastructure（既有夹具归属）。
                    registered = dict(deliverable)
                    self.assertEqual(registered.pop("ac_refs"), task["traces"]["ac_refs"])
                    registered["shape"] = "临时根用 unittest 模块验证候选"
                    registered["infrastructure"] = {
                        "owner": task["task_id"], "reason": "复用同一既有夹具测试模块",
                    }
                    task["deliverables"].append(registered)
            change_support.resign(candidate)
            drawing_id = candidate["drawing_id"]
            revision = candidate["revision"]
            artifact = Path("drawings") / f"{drawing_id}.rev{revision}.json"
            rejected_root = copytree(root, Path(directory) / "missing-dependency")

            with self.subTest(ac86="补齐后注册成功"):
                self.assertEqual(candidate["schema"], "codist/drawing@7")
                path = change_support.write_candidate(root, candidate)
                self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
                new_events = ledger.verified_events()[len(before):]
                self.assertEqual([event["type"] for event in new_events], ["drawing.validated"])
                validated = new_events[0]["payload"]
                self.assertEqual(validated["drawing_id"], drawing_id)
                self.assertEqual(validated["revision"], revision)
                self.assertEqual(validated["drawing_hash"], drawing_hash(candidate))
                self.assertEqual(validated["task_ids"], ["T01", "T02"])
                self.assertEqual(validated["json_hash"], sha256_hex((root / artifact).read_bytes()))
                print(f"AC-86 temporary registration: drawing.validated {drawing_id} rev{revision} "
                      f"drawing_hash={validated['drawing_hash']} json_hash={validated['json_hash']}")

            with self.subTest(ac86="缺依赖被拒并列出缺口"):
                candidate["tasks"][1]["depends_on"] = []
                change_support.resign(candidate)
                path = change_support.write_candidate(rejected_root, candidate)
                findings = drawing.check_file(path, root=rejected_root, today=date(2026, 11, 19))
                self.assertEqual([(item["code"], item["path"]) for item in findings],
                                 [("E_ENTRY_UNREACHABLE", "/tasks/1/depends_on")], findings)
                self.assertEqual(findings[0]["severity"], "block")
                self.assertIn("T02", findings[0]["message"])
                self.assertEqual(Ledger(rejected_root).verified_events(), before)
                self.assertFalse((rejected_root / artifact).exists())
                self.assertFalse((rejected_root / "drawings/REGISTRY.json").exists())
                print("AC-86 temporary registration refused: "
                      + json.dumps(findings[0], ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
