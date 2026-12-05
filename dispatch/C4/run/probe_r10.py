"""Refresh C4-r10 evidence from the repo root with PYTHONPATH=src;."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from codist import arch_clock
from tests.test_arch_clock_shape import CLOCK_ALLOWLIST, NON_SHAPES, SHAPES, clock_case
from tests.test_arch_v4_gates import cli, put

from probe_r4 import CANDIDATE, ROOT, describe, probe_clock, probe_completeness, probe_fields, probe_ratchet, real_candidate, save
from probe_r5 import layer_gaps, progression
from probe_r6 import ROOT_INIT, new_clock_probes
from probe_r7 import clock_probe, r7_clock_probes, target_tests


def real_clock_receipts():
    sources, findings = arch_clock.scan(ROOT)
    assert not findings and ROOT_INIT in sources, (len(sources), findings)
    raw = (ROOT / CLOCK_ALLOWLIST).read_bytes()
    rows = json.loads(raw)
    hits = Counter((path, line) for path, calls in sources.items() for line, _ in calls)
    registered = Counter((row["path"], row["line"]) for row in rows)
    assert hits == registered and hits.total() == len(rows) == 12, (hits - registered, registered - hits)
    yield f"files={len(sources)} hits={hits.total()} allowlist_rows={len(rows)} exact_position_counts=true"
    yield f"allowlist sha256={sha256(raw).hexdigest()}"

    status, output = cli(CANDIDATE, ROOT)
    report = json.loads(output)
    assert status == 0 and not report["findings"], output
    assert Counter(row["code"] for row in report["warnings"]) == {
        "W_ARCH_BUDGET_UNCALIBRATED": 1, "W_ARCH_RATCHET_APPROVED": 5, "W_ARCH_REQ_UNCOVERED": 14,
    }
    yield f"actual-rev20 arch check: exit={status} blocking=0 warnings={len(report['warnings'])}"

    with TemporaryDirectory() as tmp:
        candidate = Path(tmp) / CANDIDATE.name
        text = CANDIDATE.read_text(encoding="utf-8")
        assert text.count('  "revision": 20,') == 1
        candidate.write_text(text.replace('  "revision": 20,', '  "revision": 21,', 1), encoding="utf-8")
        status, output = cli(candidate, ROOT)
    report = json.loads(output)
    expired = [row for row in report["findings"] if row["code"] == "E_ARCH_CLOCK_READ"]
    assert status == 2 and Counter(row["path"] for row in expired) == {
        f"{path}:{line}": count for (path, line), count in hits.items()
    }, output
    assert all("例外已到期（rev20）" in row["message"] for row in expired), output
    other = Counter(row["code"] for row in report["findings"] if row["code"] != "E_ARCH_CLOCK_READ")
    yield f"temporary-rev21 arch check: exit={status} expired={len(expired)} other={dict(sorted(other.items()))}"
    yield describe(expired)


def r10_clock_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, _ = clock_case(root, ROOT_INIT)
        for source in SHAPES:
            put(root, ROOT_INIT, source + "\n")
            call = source.partition("(")[0] + "()"
            yield clock_probe(source, path, root, [f"{ROOT_INIT}:1"], f"{call} 形似系统时钟读取")
        put(root, ROOT_INIT, "\n".join(NON_SHAPES) + "\n")
        yield clock_probe("non-clock-shapes", path, root, [], "")
        put(root, ROOT_INIT, "from time import time as wall_time\nwall_time()\n")
        yield clock_probe("bare-renamed-time (contract boundary)", path, root, [], "")
        put(root, ROOT_INIT, "def check(ctx):\n    return ctx['today']\n")
        yield clock_probe("injected-today-subscript", path, root, [], "")


def main(*, refresh_clock=True):
    real_clock = list(real_clock_receipts())
    candidate = list(real_candidate())
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    assert len(pairs) == 49
    targets = sorted((ROOT / "tests").glob("test_arch_*.py"))
    assert len(targets) + 4 == 32
    new_clock = [*new_clock_probes(), *r7_clock_probes(), *r10_clock_probes()]
    save("02-gate-probes.out", fields + completeness + ratchet + list(progression())
         + list(layer_gaps(previous_lines={"G-LAYER-EDGE-3": 42}))
         + new_clock + [row for row in clock if ": exit=" in row]
         + ["49 ARCH fixture negatives: check/register codes and warnings match; no event or snapshot.", *pairs])
    save("03-arch-check-after.out", candidate)
    if refresh_clock:
        save("05-clock-scan.out", clock + real_clock + new_clock)
    return target_tests()


if __name__ == "__main__":
    raise SystemExit(main())
