"""Refresh C4-r9 evidence from the repo root with PYTHONPATH=src;."""

from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from codist import arch_clock, arch_register
from tests.test_arch_clock_shape import CLOCK_ALLOWLIST, clock_case
from tests.test_arch_v4_gates import put

from probe_r4 import CANDIDATE, ROOT, RUN, probe_clock, probe_completeness, probe_fields, probe_ratchet, real_candidate, save
from probe_r5 import layer_gaps, progression
from probe_r6 import ROOT_INIT, new_clock_probes
from probe_r7 import clock_probe, r7_clock_probes, target_tests


def r9_clock_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, _ = clock_case(root, ROOT_INIT)
        put(root, ROOT_INIT, "from datetime import date\nvalue = date.today()\nfrom datetime import timedelta as date\n")
        yield clock_probe("call-before-rebinding", path, root, [f"{ROOT_INIT}:2"], "date.today()")
        put(root, ROOT_INIT, "from datetime import timedelta as date\nvalue = date.today()\n")
        yield clock_probe("call-after-rebinding", path, root, [f"{ROOT_INIT}:2"], "date.today()")


def main():
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    assert len(pairs) == 49
    sources, findings = arch_clock.scan(ROOT)
    assert not findings and ROOT_INIT in sources
    allowlist = json.loads((ROOT / CLOCK_ALLOWLIST).read_text(encoding="utf-8"))
    hits = Counter((path, line) for path, calls in sources.items() for line, _ in calls)
    assert hits.total() == len(allowlist) == 12
    assert hits == Counter((row["path"], row["line"]) for row in allowlist)
    expired = arch_clock.check(ROOT, 21)
    assert all("已到期" in row["message"] for row in expired)
    candidate = list(real_candidate())
    report = arch_register.check_report(CANDIDATE, ROOT)
    assert Counter(row["code"] for row in report["warnings"]) == {
        "W_ARCH_BUDGET_UNCALIBRATED": 1, "W_ARCH_RATCHET_APPROVED": 5, "W_ARCH_REQ_UNCOVERED": 14,
    }
    previous = (RUN / "04-target-tests.out").read_text(encoding="utf-8").splitlines()[0].split()
    targets = [f"tests.{path.stem}" for path in sorted((ROOT / "tests").glob("test_arch_*.py"))]
    targets += [f"tests.test_{name}" for name in ("milestone_arch_gate", "drawing_arch_pin", "flow_note_codes",
                                                  "code_registry")]
    assert previous[7:] == targets and len(targets) == 32
    new_clock = [*new_clock_probes(), *r7_clock_probes(), *r9_clock_probes()]
    save("02-gate-probes.out", fields + completeness + ratchet + list(progression()) + list(layer_gaps())
         + new_clock + [row for row in clock if ": exit=" in row]
         + ["49 ARCH fixture negatives: check/register codes and warnings match; no event or snapshot.", *pairs])
    save("03-arch-check-after.out", candidate)
    save("05-clock-scan.out", clock + new_clock)
    return target_tests()


if __name__ == "__main__":
    raise SystemExit(main())
