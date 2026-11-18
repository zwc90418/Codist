"""Rerun C4-r4 evidence from the repo root with PYTHONPATH=src."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from codist import arch_clock, arch_ratchet, arch_register, arch_schema
from codist.ledger_store import Ledger
from tests.test_arch_models_declared import case, mutations
from tests.test_arch_register import write_arch, write_prd_registry
from tests.test_arch_v4_gates import cli, evidence, field_mutations, minimal, put

ROOT = Path(__file__).resolve().parents[3]
RUN = Path(__file__).resolve().parent
CANDIDATE = ROOT / "arch/ARCH-0001.md"


def save(name, rows):
    (RUN / name).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def codes(rows):
    return sorted({row["code"] for row in rows})


def describe(rows):
    return ",".join(f"{row['code']}@{row['path']}" for row in rows) or "[]"


def probe(name, path, root, expected, pairs, warnings=()):
    exit_code, raw = cli(path, root)
    report = json.loads(raw)
    assert exit_code == (2 if expected else 0), (name, exit_code, report)
    assert codes(report["findings"]) == sorted(expected), (name, report)
    assert set(warnings) <= set(codes(report["warnings"])), (name, report)
    if expected:
        before = Ledger(root).verified_events()
        checked = arch_register.check_file(path, root)
        result = arch_register.register_file(path, root, require_review_record=False)
        assert not result["ok"] and checked == result["findings"] + result["warnings"], (name, result)
        assert codes(result["findings"]) == codes(report["findings"])
        assert codes(result["warnings"]) == codes(report["warnings"])
        assert before == Ledger(root).verified_events() == []
        assert not list((root / "arch").glob("*.rev*.md"))
        pairs.append(f"{name}: check_file=register_file={describe(result['findings'])} "
                     f"warnings={describe(result['warnings'])} events=0 snapshots=0")
    return f"{name}: exit={exit_code} findings={describe(report['findings'])} warnings={describe(report['warnings'])}"


def probe_fields(pairs):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        original = case(root)
        original["migrations"].append(dict(id="T2", step=2, owner="supervisor", retire_at="M3"))
        original["violations"] = []
        put(root, "dispatch/C4/prompt.md", "not a code file\n")
        put(root, "DOCS/M2-INPUT-GAPS.md", "not a code file\n")
        yield probe("valid-candidate", write_arch(root, original), root, [], pairs)
        for name, mutate, expected in field_mutations():
            block = deepcopy(original)
            block["drivers"][0]["calibrated"] = False
            mutate(block)
            yield probe(name, write_arch(root, block), root, [expected], pairs)
        artifact = "docs/plan.milestones.json"
        put(root, artifact, (ROOT / artifact).read_text(encoding="utf-8"))
        evidence(original).update(path=artifact, kind="artifact")
        yield probe("materialized-plan-artifact", write_arch(root, original), root, [], pairs)
        minimal(original)
        yield probe("minimal-valid", write_arch(root, original), root, [], pairs)
        original["drivers"][0]["calibrated"] = False
        path = write_arch(root, original)
        assert cli(path, root) == cli(path, root)
        yield probe("uncalibrated-budget", path, root, [], pairs, ["W_ARCH_BUDGET_UNCALIBRATED"]) + " same_bytes=true"


def probe_completeness(pairs):
    for name, mutate, expected in mutations():
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            mutate(block)
            yield probe(name, write_arch(root, block), root, expected, pairs)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        block = case(root)
        evidence(block).update(path="prd/REGISTRY.json", kind="artifact")
        for row in block["modules"]:
            row["status"] = "planned"
        block["target_state"][0]["modules"] = [row["id"] for row in block["modules"]]
        path = write_arch(root, block)
        alternate = root / "alternate"
        alternate.mkdir()
        write_prd_registry(alternate)
        for state in ("missing", "empty", "initializer-only"):
            expected = ["E_ARCH_MODULE_UNREADABLE"]
            if state != "initializer-only":
                expected.append("E_ARCH_CLOCK_READ")
            row = probe(f"all-planned-{state}-source-root", path, alternate, expected, pairs)
            assert "E_ARCH_MODULE_UNREADABLE@/modules" in row
            yield row
            if state == "missing":
                (alternate / "src/codist").mkdir(parents=True)
            elif state == "empty":
                (alternate / "src/codist/__init__.py").touch()


def probe_clock(pairs):
    sources, failures = arch_clock.scan(ROOT)
    assert not failures
    yield f"files={len(sources)} hits={sum(map(len, sources.values()))}"
    yield "files=" + ",".join(sorted(sources))
    allowlist = json.loads((ROOT / "arch/clock-allowlist.json").read_text(encoding="utf-8"))
    hits = Counter((path, line) for path, calls in sources.items() for line, _ in calls)
    assert hits == Counter((row["path"], row["line"]) for row in allowlist)
    assert hits.total() == len(allowlist) == 12
    for row in sorted(allowlist, key=lambda row: (row["path"], row["line"])):
        yield f"allowed {row['path']}:{row['line']} due={row['due']} reason={row['reason']}"
    assert arch_clock.check(ROOT, 20) == []
    expired = arch_clock.check(ROOT, 21)
    assert len(expired) == hits.total() and codes(expired) == ["E_ARCH_CLOCK_READ"]
    assert all("例外已到期（rev20）" in row["message"] for row in expired)
    yield f"actual-rev20 allowed={hits.total()}; actual-rev21 expired={len(expired)}"
    clock = "from datetime import date\ncheck = date.today()\n"
    for name, expected, text, due, reason in [
        ("allowed-unimported-clock", [], clock, 1, "legacy fixture"),
        ("new-unimported-clock", ["E_ARCH_CLOCK_READ"], clock, None, ""),
        ("expired-unimported-clock", ["E_ARCH_CLOCK_READ"], clock, 0, "legacy fixture"),
        ("missing-allowlist-reason", ["E_ARCH_CLOCK_READ"], clock, 1, " "),
        ("unparseable-unimported-module", ["E_ARCH_CLOCK_READ"], "pass\ndef broken(\n", None, ""),
        ("missing-import-target", [], "from .missing import check\n", None, ""),
        ("injected-today", [], "def check(ctx):\n    return ctx.today\n", None, ""),
    ]:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            leaf = "src/codist/namespace/clock_leaf.py"
            put(root, leaf, text)
            if due is not None:
                row = dict(path=leaf, line=2, owner="supervisor", due=max(1, due), reason=reason)
                put(root, "arch/clock-allowlist.json", json.dumps([row]))
                if due == 0:
                    block["revision"] = 2
            yield probe(name, write_arch(root, block), root, expected, pairs)


def probe_ratchet(pairs):
    for name, actual, limit, due, cap, ref, expected in [
        ("listed", 401, 401, 20, None, "", []),
        ("new", 401, None, 20, None, "", ["E_ARCH_RATCHET_NEW"]),
        ("growth", 402, 401, 20, None, "", ["E_ARCH_RATCHET_GROWTH"]),
        ("insufficient-approval", 402, 401, 20, 401, "fixture", ["E_ARCH_RATCHET_GROWTH"]),
        ("blank-capability", 402, 401, 20, 402, " ", ["E_ARCH_RATCHET_GROWTH"]),
        ("approved", 402, 401, 20, 402, "fixture", []),
        ("overdue", 401, 401, 19, None, "", ["E_ARCH_RATCHET_OVERDUE"]),
        ("approved-but-overdue", 402, 401, 19, 402, "fixture", ["E_ARCH_RATCHET_OVERDUE"]),
        ("paid", 400, 401, 19, None, "", []),
    ]:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            block["revision"] = 20
            source = "src/codist/sibling.py"
            put(root, source, "pass\n" * actual)
            row = dict(lines=limit, due=due, owner="supervisor")
            if cap is not None:
                row["approval"] = dict(by="operator", at="2026-11-18T19:35+08:00", capability_ref=ref, lines=cap)
            put(root, "arch/ratchet.json", json.dumps({source: row} if limit else {}))
            warnings = ["W_ARCH_RATCHET_APPROVED"] if cap == actual and ref.strip() else []
            yield probe(f"ratchet-{name}", write_arch(root, block), root, expected, pairs, warnings)


def ratchet_baseline():
    baseline = json.loads((ROOT / "arch/ratchet.json").read_text(encoding="utf-8"))
    yield "path HEAD_lines baseline_lines measured_lines approval"
    for path, row in sorted(baseline.items()):
        original = subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=ROOT)
        head_lines = len(original.decode("utf-8").splitlines())
        actual = len((ROOT / path).read_text(encoding="utf-8").splitlines())
        historical = path == "src/codist/ownership.py"
        assert row["lines"] == (898 if historical else head_lines)
        approval = row.get("approval")
        assert (actual > row["lines"]) == bool(approval)
        if approval:
            assert approval["lines"] == actual and approval["capability_ref"].endswith("#ratchet-growth")
        yield f"{path} {head_lines} {row['lines']} {actual} {json.dumps(approval, ensure_ascii=False)}"
    at_due = arch_ratchet.check_repository(ROOT, 20)
    after_due = arch_ratchet.check_repository(ROOT, 21)
    assert codes(at_due) == ["W_ARCH_RATCHET_APPROVED"]
    ownership = [row for row in after_due if row["path"] == "/ratchet/src/codist/ownership.py"]
    assert codes(ownership) == ["E_ARCH_RATCHET_OVERDUE", "W_ARCH_RATCHET_APPROVED"]
    yield f"ownership.py: due=20 rev21={describe(ownership)}"


def real_candidate():
    for extra, expected in [((), []), (("--placeholder",), ["E_PLACEHOLDER_MISSING"])]:
        args = ["-B", "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md", *extra]
        first, second = (subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True) for _ in range(2))
        assert (first.stdout, first.stderr, first.returncode) == (second.stdout, second.stderr, second.returncode)
        assert first.returncode == (2 if expected else 0) and not first.stderr
        report = arch_register.check_report(CANDIDATE, ROOT, require_review_record=bool(extra))
        assert [row["code"] for row in report["findings"]] == expected
        yield f"$ python {' '.join(args)}"
        yield first.stdout.decode("utf-8").rstrip()
        yield (f"exit={first.returncode} same_bytes=true blocking={codes(report['findings'])} "
               f"warnings={dict(sorted(Counter(row['code'] for row in report['warnings']).items()))}")
    raw = CANDIDATE.read_bytes()
    block, errors = arch_schema.parse(raw.decode("utf-8"))
    assert not errors
    modules = Counter(row["status"] for row in block["modules"])
    yield f"arch_hash={arch_schema.content_digest(block)} bytes={len(raw)} sha256={sha256(raw).hexdigest()}"
    yield f"components={len(block['components'])} modules={len(block['modules'])} status={dict(sorted(modules.items()))}"


def main():
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    save("02-gate-probes.out", fields + completeness + ratchet + [row for row in clock if ": exit=" in row])
    save("03-arch-check-after.out", real_candidate())
    save("05-clock-scan.out", clock)
    save("06-module-completeness.out", completeness)
    save("07-pair-through-entry.out", pairs + [f"{len(pairs)} negatives: blocking codes match; warnings also match."])
    save("10-ratchet-baseline.out", ratchet_baseline())


if __name__ == "__main__":
    main()
