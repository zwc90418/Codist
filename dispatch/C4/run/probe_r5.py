"""Rerun C4-r5 evidence from the repository root with PYTHONPATH=src;."""

from __future__ import annotations

import ast
import json
import subprocess
import sys

from codist import arch_clock, arch_ratchet, arch_schema
from codist.code_registry import is_known_reject_code
from tests.test_arch_progression import CASES, observe, source_codes

from probe_r4 import (
    CANDIDATE, ROOT, codes, describe, probe_clock, probe_completeness, probe_fields,
    probe_ratchet, real_candidate, save,
)

TARGETS = """
    arch_schema arch_schema_versions arch_evidence arch_drivers arch_layers arch_layers_declared
    arch_register arch_models_declared arch_v4_gates arch_cli_json arch_review arch_e2e
    arch_confirmation arch_build_buy arch_rollback arch_snapshot arch_selection arch_impact_gate
    arch_novice milestone_arch_gate drawing_arch_pin flow_note_codes arch_progression code_registry
""".split()


def ratchet_baseline():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    baseline = json.loads((ROOT / "arch/ratchet.json").read_text(encoding="utf-8"))
    yield f"HEAD={head}"
    yield "path HEAD_lines baseline_lines measured_lines approval"
    grown = []
    for path, row in sorted(baseline.items()):
        original = subprocess.check_output(["git", "show", f"{head}:{path}"], cwd=ROOT)
        head_lines = len(original.decode("utf-8").splitlines())
        actual = len((ROOT / path).read_text(encoding="utf-8").splitlines())
        approval = row.get("approval")
        assert row["lines"] == head_lines and (actual > head_lines) == bool(approval), path
        if approval:
            assert approval["lines"] == actual and approval["capability_ref"].endswith("#ratchet-growth")
            grown.append(f"/ratchet/{path}")
        yield f"{path} {head_lines} {row['lines']} {actual} {json.dumps(approval or 'none')}"
    at_due = arch_ratchet.check_repository(ROOT, 20)
    assert codes(at_due) == ["W_ARCH_RATCHET_APPROVED"]
    assert sorted(row["path"] for row in at_due) == grown
    ownership_path = "src/codist/ownership.py"
    ownership = [row for row in arch_ratchet.check_repository(ROOT, 21)
                 if row["path"] == f"/ratchet/{ownership_path}"]
    assert baseline[ownership_path]["due"] == 20
    assert baseline[ownership_path]["lines"] == 1207 and "approval" not in baseline[ownership_path]
    assert codes(ownership) == ["E_ARCH_RATCHET_OVERDUE"]
    yield f"rev20 approved_growth={len(grown)}; ownership due=20 rev21={describe(ownership)}"


def progression():
    for case in CASES:
        expected, milestone, drawing = observe(case)
        checks = []
        for name, (status, output) in (("milestones confirm", milestone), ("drawing check", drawing)):
            assert status == (2 if expected else 0), (case, name, status, output)
            findings = json.loads(output) if expected else []
            if expected:
                assert [(row["code"], row["path"]) for row in findings] == [(expected, "/arch")]
            checks.append(f"{name} exit={status} findings={describe(findings)}")
        writes = "no event or artifact in either root" if expected else "expected fixture artifacts written"
        yield f"{case}: {'; '.join(checks)}; {writes}"


def layer_gaps(*, previous_lines=None, removed=()):
    block, failures = arch_schema.parse(CANDIDATE.read_text(encoding="utf-8"))
    assert block is not None and not failures and "confirmation" not in block
    gaps = {gap["id"]: gap for gap in block["gaps"]}
    layers = {row["id"]: row["layer"] for row in block["modules"]}
    for index, (source, target, symbol, layer) in enumerate((
        ("drawing_checks", "code_registry", "is_known_reject_code", "service"),
        ("review_channel", "code_registry", "is_known_reject_code", "io"),
        ("arch_clock", "drawing", "CHECK_MODULES", "io"),
    ), 1):
        source_path = f"src/codist/{source}.py"
        tree = ast.parse((ROOT / source_path).read_text(encoding="utf-8"))
        edges = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                 and node.level == 1 and node.module == target
                 and any(alias.name == symbol for alias in node.names)]
        gap_id = f"G-LAYER-EDGE-{index}"
        gap = gaps[gap_id]
        assert layers[source] == layer and layers[target] == "cli"
        assert (gap["owner"], gap["retire_at"]) == ("supervisor", "M3")
        if gap_id in removed:
            assert not edges and f"{source_path}:{previous_lines[gap_id]}" in gap["from"]
            yield f"{gap_id}: import removed; candidate keeps historical line {previous_lines[gap_id]}"
            continue
        (edge,) = edges
        declared_line = (previous_lines or {}).get(gap_id, edge.lineno)
        assert f"{source_path}:{declared_line}" in gap["from"]
        note = f"; candidate keeps historical line {declared_line}" if declared_line != edge.lineno else ""
        yield f"{gap_id}: {source_path}:{edge.lineno} {layer}->cli .{target} import {symbol}; supervisor/M3{note}"


def registry():
    for code in sorted(source_codes()):
        known = is_known_reject_code(code)
        assert known, code
        yield f"{code} is_known_reject_code={known}"


def target_tests() -> int:
    args = ["-B", "-X", "utf8", "-m", "unittest", "-b", *(f"tests.test_{name}" for name in TARGETS)]
    completed = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8", check=False)
    save("04-target-tests.out", [f"python {' '.join(args)}", completed.stdout.rstrip(),
                                  f"[exit {completed.returncode}]"])
    print(completed.stdout, end="")
    return completed.returncode


def main() -> int:
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    assert len(pairs) == 49
    advancement = list(progression())
    sources, errors = arch_clock.scan(ROOT)
    task = "src/codist/drawing_task.py"
    assert not errors and sources[task] == [(61, "date.today"), (379, "date.today")]
    save("02-gate-probes.out", fields + completeness + ratchet + advancement + list(layer_gaps()))
    save("03-arch-check-after.out", real_candidate())
    save("05-clock-scan.out", [*clock[:2], f"drawing_task scanned={task in sources}; hits={sources[task]}",
                               *clock[2:]])
    save("06-module-completeness.out", completeness)
    save("07-pair-through-entry.out", [*pairs, "49 ARCH negatives: codes and warnings match; no writes.",
                                      *advancement])
    save("10-ratchet-baseline.out", ratchet_baseline())
    save("11-code-registry.out", registry())
    return target_tests()


if __name__ == "__main__":
    raise SystemExit(main())
