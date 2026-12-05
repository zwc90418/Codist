"""Refresh C4-r7 evidence from the repo root with PYTHONPATH=src;."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from codist import arch_clock
from tests.test_arch_clock_shape import CLOCK_ALLOWLIST, UNIMPORTED, clock_case
from tests.test_arch_v4_gates import cli, put

from probe_r4 import ROOT, describe, probe_clock, probe_completeness, probe_fields, probe_ratchet, real_candidate, save
from probe_r5 import layer_gaps, progression
from probe_r6 import ROOT_INIT, new_clock_probes


def clock_probe(name, path, root, locations, message):
    status, raw = cli(path, root)
    report = json.loads(raw)
    findings = report["findings"]
    assert status == (2 if locations else 0), (name, status, raw)
    assert [(row["code"], row["path"]) for row in findings] == [
        ("E_ARCH_CLOCK_READ", location) for location in locations
    ], (name, raw)
    assert not report["warnings"], (name, raw)
    assert all(message in row["message"] for row in findings), (name, raw)
    detail = f" message={findings[0]['message']}" if findings else ""
    return f"{name}: exit={status} findings={describe(findings)}{detail}"


def r7_clock_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, row = clock_case(root)
        put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, reason="second legacy fixture")]))
        yield clock_probe("single-two", path, root, ["/clock-allowlist/1"], "登记了 2 条但只命中 1 次")
        put(root, UNIMPORTED, "from datetime import date\nvalue = None\n")
        yield clock_probe("no-hit-duplicates", path, root, ["/clock-allowlist/0", "/clock-allowlist/1"],
                          "登记了 2 条但只命中 0 次")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, row = clock_case(root, ROOT_INIT)
        source = (root / ROOT_INIT).read_text(encoding="utf-8")
        put(root, ROOT_INIT, source + "def unused():\n    from datetime import timedelta as date\n")
        yield clock_probe("scope-local", path, root, [f"{ROOT_INIT}:2"], "未列入允许清单")
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        yield clock_probe("scope-control", path, root, [], "")


def target_tests():
    targets = [f"tests.{path.stem}" for path in sorted((ROOT / "tests").glob("test_arch_*.py"))]
    targets += [f"tests.test_{name}" for name in ("milestone_arch_gate", "drawing_arch_pin", "flow_note_codes",
                                                  "code_registry")]
    args = ["-B", "-X", "utf8", "-m", "unittest", "-b", *targets]
    completed = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8", check=False)
    save("04-target-tests.out", [f"python {' '.join(args)}", f"modules={len(targets)}",
                                  completed.stdout.rstrip(), f"[exit {completed.returncode}]"])
    print(completed.stdout, end="")
    return completed.returncode


def main():
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    assert len(pairs) == 49
    sources, failures = arch_clock.scan(ROOT)
    assert not failures and ROOT_INIT in sources
    allowlist = json.loads((ROOT / CLOCK_ALLOWLIST).read_text(encoding="utf-8"))
    assert sum(map(len, sources.values())) == len(allowlist) == 12
    expired = arch_clock.check(ROOT, 21)
    assert all("已到期" in row["message"] for row in expired)
    new_clock = [*new_clock_probes(), *r7_clock_probes()]
    save("02-gate-probes.out", fields + completeness + ratchet + list(progression()) + list(layer_gaps())
         + new_clock + [row for row in clock if ": exit=" in row]
         + ["49 ARCH fixture negatives: check/register codes and warnings match; no event or snapshot.", *pairs])
    save("03-arch-check-after.out", real_candidate())
    save("05-clock-scan.out", clock + new_clock)
    return target_tests()


if __name__ == "__main__":
    raise SystemExit(main())
