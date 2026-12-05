"""Drive the milestone and drawing CLIs against the same pinned ARCH contract."""

from __future__ import annotations

import ast
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from codist import arch_schema, drawing, milestones
from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing_checks import check_wiring_negative_codes
from codist.drawing_schema import drawing_hash
from tests import design_chain_support as support
from tests.drawing_support import drawing_markdown
from tests.support import ROOT
from tests.test_arch_v4_gates import minimal
from tests.test_drawing_contract import at3_signed, fake_checkers, prepare_root


def case_block(case: str) -> tuple[dict, str | None]:
    path = ROOT / "arch/ARCH-0001.md"
    block, errors = arch_schema.parse(path.read_text(encoding="utf-8"))
    assert block is not None and not errors and block["mode"] == "standard"
    block["confirmation"] = {"by": "operator", "at": support.FIXED_AT}
    if case == "standard-rev20":
        return block, None
    if case == "mode-missing":
        del block["mode"]
        return block, "E_ARCH_MODE"
    minimal(block)
    block["components"] = [row for row in block["components"] if row["id"] in {"ledger", "gates", "spec-prd"}]
    if case == "minimal-four-components":
        block["components"].append({"id": "fixture", "req_refs": ["REQ-01"], "rejects": ["夹具"]})
    if case == "minimal-four-components":
        assert len(block["components"]) == 4
        return block, "E_ARCH_MINIMAL_LIMIT"
    if case == "minimal-missing-reason":
        del block["minimal_waiver"]["reason"]
        return block, "E_ARCH_MINIMAL_WAIVER"
    assert case == "minimal-valid"
    return block, None


CASES = ("minimal-four-components", "minimal-missing-reason", "mode-missing",
         "standard-rev20", "minimal-valid")
CODE_MODULES = ("arch_contract", "arch_model", "arch_clock", "arch_ratchet", "arch_register")


def source_codes() -> set[str]:
    result = set()
    for name in CODE_MODULES:
        source = ROOT / "src/codist" / f"{name}.py"
        result.update(node.value for node in ast.walk(ast.parse(source.read_text(encoding="utf-8")))
                      if isinstance(node, ast.Constant) and isinstance(node.value, str)
                      and node.value.startswith(("E_ARCH_", "W_ARCH_")) and node.value.isidentifier())
    return result | {"E_ARCH_PRIORITY", "W_ARCH_BUDGET_UNCALIBRATED",
                     "W_ARCH_RATCHET_APPROVED", "E_ARCH_RATCHET_GROWTH"}


def milestone_cli(root: Path, block: dict) -> tuple[int, str]:
    prd = block["prd"]
    prd_path = ROOT / "prd" / f"{prd['id']}.rev{prd['rev']}.json"
    machine = json.loads(prd_path.read_text(encoding="utf-8"))["machine"]
    support.write_prd_block(root, machine)
    support.append_prd(root, prd["rev"], digest=prd["hash"])
    installed = support.append_arch(root, block)
    support.write_impact(root, prd_rev=prd["rev"], arch_rev=block["revision"])
    requirements = [item["req_id"] for item in machine["requirements"]]
    plan = support.milestones_block(
        {"id": block["arch_id"], "rev": block["revision"], "hash": installed["digest"]},
        prd, groups=[requirements[::2], requirements[1::2]],
    )
    plan["prd"] = prd
    support.write_plan_draft(root, plan)
    support.write_plan_placeholder(root, plan)
    before = support.events(root)
    output = StringIO()
    with redirect_stdout(output):
        result = milestones.main(["confirm", "--root", str(root), "--now", support.FIXED_AT, "--json"])
    assert (root / "docs/plan.milestones.json").is_file() == (result == 0)
    assert len(support.events(root)) == len(before) + (result == 0)
    return result, output.getvalue()


def drawing_cli(root: Path, block: dict) -> tuple[int, str]:
    root.mkdir()
    path = prepare_root(root)
    installed = support.append_arch(root, block)
    draft = at3_signed()
    support.write_impact(root, prd_rev=draft["prd"]["rev"], arch_rev=block["revision"])
    draft["architecture"]["arch"] = {"arch_id": block["arch_id"], "revision": block["revision"],
                                     "hash": installed["digest"]}
    architecture = draft["architecture"]
    for module, edge, name in zip(architecture["modules"], architecture["wiring"],
                                  ("canonical", "arch"), strict=True):
        module["id"] = name
        edge["to"] = f"{name}#run"
    declarations = draft["tasks"][0]["declarations"]
    declarations["authority_of"] = [edge["to"] for edge in architecture["wiring"]]
    declarations["created"].append(
        {"path": "src/codist/demo.py", "reason": "Fixture CLI source"},
    )
    digest = drawing_hash(draft)
    draft["confirmation"]["drawing_hash"] = digest
    support.write_placeholder(root, kind="drawing", artifact_id=draft["drawing_id"],
                              revision=draft["revision"], digest=digest)
    path.write_text(drawing_markdown(draft), encoding="utf-8")
    before = support.events(root)
    output = StringIO()
    with fake_checkers(), redirect_stdout(output):
        result = drawing.main(["register", str(path), "--root", str(root),
                               "--now", support.FIXED_AT, "--json"])
    assert (root / "drawings/DRW-0001.rev1.json").is_file() == (result == 0)
    assert len(support.events(root)) == len(before) + (result == 0)
    return result, output.getvalue()


def observe(case: str) -> tuple[str | None, tuple[int, str], tuple[int, str]]:
    block, expected = case_block(case)
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        return expected, milestone_cli(root / "milestones", deepcopy(block)), drawing_cli(root / "drawing", block)


class ArchProgressionTest(unittest.TestCase):
    def assert_case(self, case: str) -> None:
        expected, milestone, drawing_result = observe(case)
        for command, (status, raw) in (("milestones confirm", milestone), ("drawing register", drawing_result)):
            with self.subTest(command=command):
                self.assertEqual(status, 2 if expected else 0, raw)
                if expected:
                    findings = json.loads(raw)
                    self.assertEqual([(row["code"], row["path"]) for row in findings], [(expected, "/arch")])
                    draft = at3_signed()
                    draft["architecture"]["wiring"][0]["negative"]["error_code"] = findings[0]["code"]
                    wiring_findings = []
                    check_wiring_negative_codes(draft, wiring_findings, known_codes=KNOWN_REJECT_CODES)
                    self.assertEqual(wiring_findings, [])

    def test_four_components(self) -> None:
        self.assert_case("minimal-four-components")

    def test_missing_reason(self) -> None:
        self.assert_case("minimal-missing-reason")

    def test_missing_mode(self) -> None:
        self.assert_case("mode-missing")

    def test_real_standard(self) -> None:
        self.assert_case("standard-rev20")

    def test_valid_minimal(self) -> None:
        self.assert_case("minimal-valid")

    def test_arch_source_codes_are_registered(self) -> None:
        self.assertEqual(source_codes() - KNOWN_REJECT_CODES, set())
