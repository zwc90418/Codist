"""Refresh whole-package clock and gate evidence in the current worktree."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from codist import arch_clock, arch_schema
from tests.test_arch_clock_shape import (
    CLOCK_ALLOWLIST, ENCODED_HIT, HIT, NON_SHAPES, PROBE_DIR, SHAPES, UNIMPORTED,
    clock_case, link_probe_dir, unavailable_source_case,
)
from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch
from tests.test_arch_v4_gates import cli, put

from probe_r4 import (
    CANDIDATE, ROOT, describe, probe_clock, probe_completeness, probe_fields, probe_ratchet, real_candidate, save,
)
from probe_r5 import layer_gaps, progression


def clock_receipt():
    sources, findings = arch_clock.scan(ROOT)
    assert not findings and set(sources) == {
        path.relative_to(ROOT).as_posix() for path in (ROOT / "src/codist").rglob("*.py") if path.is_file()
    }, findings
    rows = json.loads((ROOT / CLOCK_ALLOWLIST).read_bytes())
    hits = Counter((path, line) for path, calls in sources.items() for line, _ in calls)
    registered = Counter((row["path"], row["line"]) for row in rows)
    assert len(sources) == 100 and hits == registered and hits.total() == len(rows) == 12, (
        len(sources), hits - registered, registered - hits,
    )
    yield (f"files={len(sources)} hits={hits.total()} allowlist_rows={len(rows)} "
           "exact_position_counts=true")
    for (path, line), count in sorted(hits.items()):
        shapes = ",".join(f"{call}()" for hit_line, call in sources[path] if hit_line == line)
        yield f"{path}:{line} hits={count} registrations={registered[path, line]} calls={shapes}"


def clock_probe(name, path, root, locations=(), messages=(), *, module_unreadable=False):
    status, raw = cli(path, root)
    report = json.loads(raw)
    expected = [("E_ARCH_CLOCK_READ", location) for location in locations]
    if module_unreadable:
        expected.insert(0, ("E_ARCH_MODULE_UNREADABLE", "/modules"))
    findings = report["findings"]
    assert status == (2 if expected else 0) and not report["warnings"], (name, raw)
    assert [(row["code"], row["path"]) for row in findings] == expected, (name, raw)
    details = [row["message"] for row in findings if row["code"] == "E_ARCH_CLOCK_READ"]
    assert len(messages) == len(details) and all(part in detail for part, detail in zip(messages, details)), (name, raw)
    return f"{name}: exit={status} findings={describe(findings)} messages={details}"


def clock_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, row = clock_case(root)
        location = f"{UNIMPORTED}:2"
        yield clock_probe("unimported-new-call", path, root, [location], ["date.today()"])
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        yield clock_probe("one-hit-one-registration", path, root)
        put(root, UNIMPORTED, HIT.rstrip() + "; extra = date.today()\n")
        yield clock_probe("two-hits-one-registration", path, root, [location], ["第 2 次调用，未登记"])
        put(root, UNIMPORTED, HIT)
        put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, reason="second fixture")]))
        yield clock_probe("one-hit-two-registrations", path, root, ["/clock-allowlist/1"], ["只命中 1 次"])
        put(root, UNIMPORTED, "value = None\n")
        put(root, CLOCK_ALLOWLIST, json.dumps([row]))
        yield clock_probe("zero-hits-one-registration", path, root, ["/clock-allowlist/0"], ["只命中 0 次"])
        put(root, UNIMPORTED, HIT)
        put(root, CLOCK_ALLOWLIST, json.dumps([dict(row, due=row["due"] - 1)]))
        yield clock_probe("expired-exception", path, root, [location], ["例外已到期（rev1）"])
        put(root, CLOCK_ALLOWLIST, "[]")
        put(root, UNIMPORTED, "\n".join(NON_SHAPES) + "\n")
        yield clock_probe("non-clock-shapes", path, root)
        put(root, UNIMPORTED, "\n".join((*SHAPES, *NON_SHAPES)) + "\n")
        yield clock_probe("clock-shapes", path, root, [f"{UNIMPORTED}:{line}" for line in range(1, 5)],
                          ["date.today()", "clock.now()", "time.time()", "time()"])
    with TemporaryDirectory() as tmp:
        path, root = unavailable_source_case(Path(tmp))
        yield clock_probe("missing-source-root", path, root, ["/"], ["无法遍历 src/codist"], module_unreadable=True)
        put(root, "src/codist/notes.txt", "date.today()\n")
        yield clock_probe("zero-python-files", path, root, ["/"], ["没有 .py 文件"], module_unreadable=True)
    yield from link_and_encoding_probes()


def link_and_encoding_probes():
    for name, junction in (("directory-symlink", False), ("directory-junction", True)):
        if junction and os.name != "nt":
            continue
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, case(root))
            reason = link_probe_dir(root, junction=junction)
            if reason is not None:
                yield f"{name}: SKIP ({reason})"
            else:
                yield clock_probe(name, path, root, [PROBE_DIR], ["目录是链接，静态扫描不跟随"])
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = f"{PROBE_DIR}/leaf.py"
        path, _ = clock_case(root, source)
        yield clock_probe("plain-directory", path, root, [f"{source}:2"], ["date.today()"])
        (root / source).write_bytes(ENCODED_HIT)
        yield clock_probe("declared-unicode-escape", path, root, [f"{source}:3"], ["date.today()"])
        put(root, source, HIT.rstrip() + "  # 普通 UTF-8\n")
        yield clock_probe("plain-utf8", path, root, [f"{source}:2"], ["date.today()"])


def run_tests(args):
    completed = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf-8", check=False)
    print(completed.stdout, end="")
    return completed


def target_tests():
    targets = [f"tests.{path.stem}" for path in sorted((ROOT / "tests").glob("test_arch_*.py"))]
    targets += [f"tests.test_{name}" for name in ("milestone_arch_gate", "drawing_arch_pin", "flow_note_codes",
                                                  "code_registry")]
    assert len(targets) == 32
    focus = ["-B", "-X", "utf8", "-m", "unittest", "-v", "tests.test_arch_clock_shape", "tests.test_arch_v4_gates",
             "tests.test_arch_register"]
    focused = run_tests(focus)
    args = ["-B", "-X", "utf8", "-m", "unittest", "-b", *targets]
    completed = run_tests(args)
    save("04-target-tests.out", [f"python {' '.join(args)}", f"modules={len(targets)}",
                                "scope=worktree", completed.stdout.rstrip(),
                                f"$ python {' '.join(focus)}", focused.stdout.rstrip(),
                                f"focused_exit={focused.returncode}", f"[exit {completed.returncode}]"])
    return focused.returncode or completed.returncode


def main():
    allowlist = ROOT / CLOCK_ALLOWLIST
    allowlist_raw = allowlist.read_bytes()
    test_exit = target_tests()
    raw = CANDIDATE.read_bytes()
    block, findings = arch_schema.parse(raw.decode("utf-8"))
    assert not findings
    assert (arch_schema.content_digest(block), len(raw), sha256(raw).hexdigest()) == (
        "52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57", 105746,
        "c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65",
    )
    candidate = list(real_candidate())
    warnings = "warnings={'W_ARCH_BUDGET_UNCALIBRATED': 1, 'W_ARCH_RATCHET_APPROVED': 5, 'W_ARCH_REQ_UNCOVERED': 14}"
    assert sum(line.endswith(warnings) for line in candidate) == 2
    assert CANDIDATE.read_bytes() == raw
    save("03-arch-check-after.out", candidate)
    clock = list(clock_probes())
    save("05-clock-scan.out", [*clock_receipt(), *clock, f"allowlist_sha256={sha256(allowlist_raw).hexdigest()}"])
    pairs = []
    gates = [*probe_fields(pairs), *probe_completeness(pairs), *probe_ratchet(pairs)]
    clock_pairs = [row for row in probe_clock(pairs) if ": exit=" in row]
    assert len(pairs) == 49
    gates += [*progression(),
             *layer_gaps(previous_lines={"G-LAYER-EDGE-3": 42}, removed={"G-LAYER-EDGE-3"})]
    save("02-gate-probes.out", [*gates, *clock_pairs, *clock,
                                f"{len(pairs)} ARCH fixture negatives: no event or snapshot.", *pairs])
    assert CANDIDATE.read_bytes() == raw and allowlist.read_bytes() == allowlist_raw
    return test_exit


if __name__ == "__main__":
    raise SystemExit(main())
