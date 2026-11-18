import contextlib
import io
import json
import tempfile
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from codist import arch, arch_drivers, arch_layers, arch_model, drawing
from codist.drawing_schema import drawing_hash
from tests.test_arch_drivers import BLOCK
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry


def check(root, block):
    path = write_arch(root, block)
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        exit_code = arch.main(["check", str(path), "--root", str(root), "--json"])
    raw = stdout.getvalue().encode("utf-8")
    return exit_code, raw, [(row["code"], row["path"]) for row in json.loads(raw)]


def main():
    path = Path("drawings/DRW-0008.md")
    raw = path.read_bytes()
    block = drawing._read_markdown_block(path)
    print("unchanged drawing:", json.dumps({
        "revision": block["revision"], "schema": block["schema"],
        "drawing_hash": drawing_hash(block), "md_bytes": len(raw),
        "md_sha256": sha256(raw).hexdigest(),
        "steps": sum(len(task["steps"]) for task in block["tasks"]),
        "wiring": len(block["architecture"]["wiring"]),
        "entrypoints": len(block["architecture"]["entrypoints"]),
    }))
    baseline = deepcopy(SAMPLE)
    baseline.update({key: deepcopy(BLOCK[key]) for key in ("drivers", "conflict_rule")})
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_prd_registry(root)
        first, raw_first, _ = check(root, baseline)
        second, raw_second, _ = check(root, baseline)
        print(f"AC-101.5 identical CLI bytes: exits={first},{second} "
              f"equal={raw_first == raw_second} stdout={raw_first!r}")
        plan = root / "docs" / "plan.md"
        plan.parent.mkdir()
        plan.write_text("Planned for the future; not yet implemented.\n", encoding="utf-8")
        checker = root / "src" / "codist" / "sample_checker.py"
        checker.parent.mkdir(parents=True)
        checker.write_text("from datetime import date\n\ndef check():\n    return date.today()\n",
                           encoding="utf-8")
        variants = {name: deepcopy(baseline) for name in (
            "no_gap", "no_retirement_date", "plan_only", "no_priority", "no_conflict_rule",
            "uncalibrated_budget", "system_clock_checker", "new_violation_with_owner_due",
            "no_component_boundary_negative", "empty_layer_rejects", "line_out_of_range",
        )}
        variants["no_gap"].update(target_state=["target"], migrations=[{"retire_at": "2027-01-01"}])
        variants["no_retirement_date"].update(target_state=["target"], gaps=["gap"],
                                              migrations=[{"owner": "core"}])
        variants["plan_only"]["current_state"][0]["evidence"] = [{"path": "docs/plan.md", "line": 1}]
        del variants["no_priority"]["drivers"][0]["priority"]
        del variants["no_conflict_rule"]["conflict_rule"]
        variants["uncalibrated_budget"]["drivers"][0].update(budget="unmeasured", calibrated=False)
        variants["system_clock_checker"]["modules"][0]["id"] = "sample_checker"
        variants["new_violation_with_owner_due"]["violations"] = [
            {"module": "arch_schema", "owner": "core", "due": "2027-01-01"},
        ]
        variants["empty_layer_rejects"]["layers"][0]["rejects"] = []
        variants["line_out_of_range"]["current_state"][0]["evidence"][0]["line"] = 2
        for name, variant in variants.items():
            exit_code, _, findings = check(root, variant)
            print(f"{name}: arch check exit={exit_code} findings={findings}")
            if name in {"no_priority", "no_conflict_rule", "uncalibrated_budget"}:
                drivers = [(row["code"], row["severity"]) for row in arch_drivers.check(variant)]
                print(f"  direct arch_drivers.check: {drivers}")
            elif name == "new_violation_with_owner_due":
                print(f"  direct arch_layers.check: {arch_layers.check(variant)}")
        reduced = deepcopy(baseline)
        reduced["modules"].clear()
        print(f"empty mapping: arch_model.check={arch_model.check(reduced)} "
              f"arch check exit={check(root, reduced)[0]}")
        missing_budget = deepcopy(baseline)
        missing_budget["drivers"][0]["budget"] = ""
        print(f"empty budget direct check: {[(row['code'], row['severity']) for row in arch_drivers.check(missing_budget)]}")


if __name__ == "__main__":
    main()
