"""Refresh C4-r6 evidence from the repo root with PYTHONPATH=src;."""

from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

from tests.test_arch_clock_shape import CLOCK_ALLOWLIST, HIT, UNIMPORTED, clock_case
from tests.test_arch_v4_gates import cli, put

from probe_r4 import ROOT, describe, probe_clock, probe_completeness, probe_fields, probe_ratchet, real_candidate, save
from probe_r5 import TARGETS, layer_gaps, progression

ROOT_INIT = "src/codist/__init__.py"


def clock_probe(name, path, root, expected_path=None, message=None):
    status, raw = cli(path, root)
    findings = json.loads(raw)["findings"]
    expected = [("E_ARCH_CLOCK_READ", expected_path)] if expected_path else []
    assert status == (2 if expected else 0), (name, status, raw)
    assert [(row["code"], row["path"]) for row in findings] == expected, (name, raw)
    if message:
        assert message in findings[0]["message"], (name, raw)
    detail = f" message={findings[0]['message']}" if findings else ""
    return f"{name}: exit={status} findings={describe(findings)}{detail}"


def new_clock_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, row = clock_case(root, ROOT_INIT)
        yield clock_probe("root-initializer-unlisted", path, root, f"{ROOT_INIT}:2")
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        yield clock_probe("root-initializer-allowed", path, root)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, row = clock_case(root)
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        yield clock_probe("unimported-single-call", path, root)
        put(root, UNIMPORTED, HIT.rstrip() + "; extra = date.today()\n")
        yield clock_probe("unimported-same-line-double-call", path, root, f"{UNIMPORTED}:2",
                          "同一行第 2 次调用，未登记")
        put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, reason="second legacy fixture")]))
        yield clock_probe("unimported-two-calls-two-exceptions", path, root)
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        put(root, UNIMPORTED, HIT + "extra = date.today()\n")
        yield clock_probe("unimported-unlisted-new-line", path, root, f"{UNIMPORTED}:3")


def target_tests():
    targets = [*(f"tests.test_{name}" for name in TARGETS), "tests.test_arch_clock_shape"]
    args = ["-B", "-X", "utf8", "-m", "unittest", "-b", *targets]
    completed = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8", check=False)
    save("04-target-tests.out", [f"python {' '.join(args)}", completed.stdout.rstrip(),
                                  f"[exit {completed.returncode}]"])
    print(completed.stdout, end="")
    return completed.returncode


def main():
    pairs = []
    fields = list(probe_fields(pairs))
    completeness = list(probe_completeness(pairs))
    clock = list(probe_clock(pairs))
    ratchet = list(probe_ratchet(pairs))
    assert len(pairs) == 49
    assert ROOT_INIT in clock[1].removeprefix("files=").split(",")
    new_clock = list(new_clock_probes())
    save("02-gate-probes.out", fields + completeness + ratchet + list(progression()) + list(layer_gaps())
         + new_clock + [row for row in clock if ": exit=" in row]
         + ["49 ARCH fixture negatives: check/register codes and warnings match; no event or snapshot.", *pairs])
    save("03-arch-check-after.out", real_candidate())
    save("05-clock-scan.out", clock + new_clock)
    return target_tests()


if __name__ == "__main__":
    raise SystemExit(main())
