from __future__ import annotations

import contextlib
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from codist import arch_impact, arch_register
from codist.canonical import prd_hash
from codist.ledger_store import Ledger
from tests import design_chain_support as support
from tests.test_milestone_close import build_root

CODE = re.compile(r"\b[EW]_[A-Z][A-Z_0-9]+\b")
BASELINE = Path(__file__).with_name("claims-baseline.json")


def cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, "-m", *arguments]
    print("[cli] " + subprocess.list2cmdline(["python", "-m", *arguments]), flush=True)
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", check=False, timeout=90)
    print(result.stdout, end="")
    print(result.stderr, end="")
    print(f"[cli exit {result.returncode}]")
    return result


def seed_impact(root: Path, level: str) -> None:
    prd = support.write_prd_history(root, revisions=(19,))
    pin = {"id": "PRD-0001", "rev": 19, "hash": prd_hash(prd)}
    support.append_arch(root, support.arch_block(revision=4, prd=pin))
    support.write_impact(root, level=level, arch_rev=4)


def impact_status() -> int:
    with tempfile.TemporaryDirectory(prefix="codist-rev3-impact-", dir=BASELINE.parent) as directory:
        root = Path(directory)
        seed_impact(root, "none")
        before = Ledger(root).verified_events()
        record, problems = arch_impact.latest_record(root, arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4))
        assert record is not None and not problems
        del record["evidence"]
        arch_impact.write_record(root, record)
        checked = cli("codist.impact", "status", "--root", root.relative_to(ROOT).as_posix())
        assert checked.returncode == 2, checked
        assert re.search(r"(?m)^E_IMPACT_SHAPE\b", checked.stdout + checked.stderr), checked
        assert Ledger(root).verified_events() == before
        return checked.returncode


def dispatch_case(case: str) -> int:
    with tempfile.TemporaryDirectory(prefix="codist-rev3-dispatch-", dir=BASELINE.parent) as directory:
        root = Path(directory)
        seed_impact(root, "none" if case == "green" else "major")
        (root / "prompt.md").write_text("Offline worker fixture\n", encoding="utf-8")
        spec = {
            "schema": "codist/dispatch-spec@1", "dispatch_id": "D-M4-0001",
            "kind": "worker", "target": "DRW-0009/T01",
            "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
            "timeout_s": 30, "prompt": {"path": "prompt.md"},
            "command": ["{python}", "-c", "print('offline worker returned')"],
        }
        (root / "dispatch.json").write_text(json.dumps(spec), encoding="utf-8")
        before = Ledger(root).verified_events()
        assert not any(event["type"] == "dispatch.requested" for event in before)
        args = ("codist.flow", "dispatch", "--once", "--root", root.relative_to(ROOT).as_posix())
        first = cli(*args)
        after = Ledger(root).verified_events()
        added = [event["type"] for event in after[len(before):]]
        print(f"initial_events={len(before)} first_added={added}")
        if case != "green":
            assert first.returncode == 2 and "E_IMPACT_HOLD" in first.stderr, first
            assert after == before
            return 0 if case == "assert-hold" else first.returncode
        assert first.returncode == 0 and "recorded" in first.stdout, first
        assert added.count("dispatch.requested") == 1, added
        repeat = cli(*args)
        repeated = Ledger(root).verified_events()
        assert repeat.returncode == 0 and "duplicate" in repeat.stdout, repeat
        assert repeated == after
        print("dispatch.requested: initial=0 first=1 duplicate=1")
        return 0


def closure_case(case: str) -> int:
    with tempfile.TemporaryDirectory(prefix="codist-rev3-closure-", dir=BASELINE.parent) as directory:
        root = build_root(directory)
        body = root / "prd/PRD-0001.md"
        original = body.read_bytes()
        seed_impact(root, "none")
        body.write_bytes(original)
        args = ("codist.closure", "check", "--milestone", "M1", "--json", "--root",
                root.relative_to(ROOT).as_posix())
        before = Ledger(root).verified_events()
        healthy = cli(*args)
        assert healthy.returncode == 0 and not json.loads(healthy.stdout)["gaps"], healthy
        assert Ledger(root).verified_events() == before
        if case == "green":
            return 0
        support.write_impact(root, level="major", arch_rev=4, revision=2)
        held = cli(*args)
        gaps = json.loads(held.stdout)["gaps"]
        assert held.returncode == 2, held
        assert len(gaps) == 1 and gaps[0]["code"] == "E_IMPACT_HOLD", gaps
        assert gaps[0]["subject"] == "impact" and gaps[0]["level"] == "L0", gaps
        assert Ledger(root).verified_events() == before
        print("ledger events unchanged for both closure checks")
        return 0 if case == "assert-hold" else held.returncode


def stale_plan() -> int:
    with tempfile.TemporaryDirectory(prefix="codist-rev3-plan-", dir=BASELINE.parent) as directory:
        root = Path(directory)
        shutil.copytree(ROOT / "tests/fixtures/plan/clean", root, dirs_exist_ok=True)
        relative = root.relative_to(ROOT).as_posix()
        args = ("codist.plan", "--check", "--root", relative)
        healthy = cli(*args)
        assert healthy.returncode == 0, healthy
        preview = cli("codist.plan", "--stdout", "--root", relative)
        target = root / "docs/PROGRESS.md"
        assert preview.returncode == 0 and target.read_text(encoding="utf-8") == preview.stdout
        with target.open("a", encoding="utf-8") as stream:
            stream.write("\nStale fixture.\n")
        rejected = cli(*args)
        assert rejected.returncode == 2 and "E_PROGRESS_STALE" in rejected.stderr, rejected
        return rejected.returncode


def plan_diff() -> int:
    preview = subprocess.run([sys.executable, "-m", "codist.plan", "--stdout"],
                             cwd=ROOT, capture_output=True, check=False, timeout=90)
    assert preview.returncode == 0, preview.stderr
    existing = (ROOT / "docs/PROGRESS.md").read_text(encoding="utf-8").splitlines()
    derived = preview.stdout.decode("utf-8").splitlines()
    print("[cli] python -m codist.plan --stdout")
    print("\n".join(difflib.unified_diff(existing, derived,
                fromfile="docs/PROGRESS.md", tofile="plan --stdout", n=0, lineterm="")))
    print(f"[cli exit {preview.returncode}]")
    return preview.returncode


def prd_pin() -> int:
    path = ROOT / "prd/PRD-0001.rev33.json"
    snapshot = json.loads(path.read_bytes())
    event = next(event for event in Ledger(ROOT).verified_events() if event["seq"] == 244)
    assert event["type"] == "prd.registered"
    payload, machine = event["payload"], snapshot["machine"]
    assert snapshot["schema"] == "codist/prd-artifact@1"
    assert snapshot["prd_id"] == machine["prd_id"] == payload["prd_id"] == "PRD-0001"
    assert snapshot["revision"] == machine["revision"] == payload["revision"] == 33
    assert prd_hash(machine) == snapshot["prd_hash"] == payload["prd_hash"]
    print(f"seq244 PRD-0001 rev33 prd_hash={payload['prd_hash']}")
    print(f"snapshot bytes sha256={hashlib.sha256(path.read_bytes()).hexdigest()}")
    return 0


def claims(*args: str) -> int:
    result = cli("codist.claims", "check", "--strict")
    rows = sorted(line.split(maxsplit=2)[:2] for line in result.stdout.splitlines()
                  if CODE.match(line))
    observed = {"exit": result.returncode, "codes": sorted({code for code, _ in rows}),
                "code_paths": rows}
    if args == ("--capture-baseline",):
        assert result.returncode == 2 and rows, result
        with BASELINE.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(observed, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        assert not args
        assert observed == json.loads(BASELINE.read_bytes()), observed
    print(f"claims baseline: exit={observed['exit']} codes={observed['codes']} rows={len(rows)}")
    return 0


def rebuild() -> int:
    result = cli("codist.arch", "rebuild", "--dry-run", "--json")
    assert result.returncode == 0, result
    derived = json.loads(result.stdout)
    assert derived["ok"] and not derived["written"]
    current = arch_register.arch_snapshot.load_registry(ROOT)
    identities = lambda rows: {(row["arch_id"], row["revision"], row["arch_hash"])
                               for row in rows}
    generated = identities(derived["registry"]["archs"])
    existing = identities(current["archs"])
    print(f"rebuildable={len(generated)} existing={len(existing)} equal={generated == existing}")
    print("existing projection differences:", sorted(generated - existing), sorted(existing - generated))
    return 0


def findings() -> int:
    counts = {}
    for severity in ("p0", "p1", "p2", "p3"):
        result = cli("codist.findings", "--severity", severity)
        assert result.returncode == 0, result
        rows = result.stdout.splitlines()
        counts[severity] = len(rows) - 1
    print(json.dumps(counts, sort_keys=True))
    return 0


def observe_test(name: str) -> int:
    observed: set[str] = set()

    def observing(original, actual_index):
        def wrapped(case, *args, **kwargs):
            original(case, *args, **kwargs)
            if len(args) >= 2:
                actual = set(CODE.findall(str(args[actual_index])))
                asserted = set(CODE.findall(str(args[1 - actual_index])))
                observed.update(actual & asserted)
        return wrapped

    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    assert suite.countTestCases() == 1 and not unittest.defaultTestLoader.errors
    methods = {"assertIn": 1, "assertEqual": 0, "assertRegex": 0, "assertCountEqual": 0}
    with contextlib.ExitStack() as stack:
        for method, actual_index in methods.items():
            original = getattr(unittest.TestCase, method)
            stack.enter_context(patch.object(unittest.TestCase, method,
                                             observing(original, actual_index)))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun != 1 or result.skipped:
        return 1
    for code in sorted(observed):
        print(f"[asserted actual] {code}")
    return 0


if __name__ == "__main__":
    probe, *args = sys.argv[1:]
    functions = {"closure": closure_case, "dispatch": dispatch_case, "stale-plan": stale_plan,
                 "prd-pin": prd_pin, "rebuild": rebuild, "test": observe_test,
                 "findings": findings, "claims": claims, "plan-diff": plan_diff,
                 "impact-status": impact_status}
    sys.exit(functions[probe](*args))
