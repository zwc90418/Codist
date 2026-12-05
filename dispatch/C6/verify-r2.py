"""Regenerate C6 evidence from the repo root with . and src on PYTHONPATH."""

import json
from itertools import chain
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from codist import arch_layers, arch_schema
from tests.test_arch_layer_imports import (
    import_cases, package_binding_cases, package_import_cases, package_initializer_cases, package_r6_cases,
    package_r7_cases, package_r8_cases, package_r9_cases, shadowed_import_cases,
)


def run_module(module, *args):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", module, *args],
                          capture_output=True, encoding="utf-8", check=False)


def inventory(arch):
    block, errors = arch_schema.parse(arch.read_text(encoding="utf-8"))
    assert block is not None and not errors
    edges = arch_layers.scan_imports(Path("."))
    forbidden = list(arch_layers.forbidden_imports(block, edges))
    baseline = json.loads(arch_layers.LAYER_ALLOWLIST.read_text(encoding="utf-8"))
    assert len(forbidden) == len(baseline) == 49
    assert [pair for pair, _, _ in forbidden] == [(row["from"], row["to"]) for row in baseline]
    assert all((row["owner"], row["due"]) == ("supervisor", "M3") for row in baseline)
    lines = [f"{block['arch_id']} rev{block['revision']}: {len(forbidden)} forbidden import edges"]
    for pair, target, allowed in forbidden:
        places = ", ".join(f"{path}:{line}" for path, line in edges[pair])
        lines.append(f"{' -> '.join(pair)} | {places} | target={target} | allowed={allowed}")
    return lines


def negative_results():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, exit_code, report in import_cases(root):
            codes = ",".join(row["code"] for row in report["findings"] + report["warnings"])
            yield f"{name}: exit={exit_code} findings={codes or 'none'}"
        for name, exit_code, report in chain(package_import_cases(root), shadowed_import_cases(root)):
            details = "; ".join(f"{row['code']} [{row['path']}] {row['message']}" for row in report["findings"])
            yield f"{name}: exit={exit_code} findings={details or 'none'}"
        for name, expected, exit_code, report in package_binding_cases(root):
            assert exit_code == 2
            row, = report["findings"]
            assert (row["code"], row["path"]) == expected
            yield f"{name}: exit={exit_code} findings={row['code']} [{row['path']}] {row['message']}"


def conclusion(line):
    return line.partition(" findings=")[0], re.findall(r"\b[EW]_ARCH_[A-Z_]+(?: \[[^\]]+\])?", line)


def initializer_results():
    with TemporaryDirectory() as tmp:
        for name, expected, detail, exit_code, report, root in package_initializer_cases(Path(tmp)):
            errors = report["findings"]
            if expected is None:
                assert exit_code == 0 and not errors
                assert ("arch_schema", "pkg.store") in arch_layers.scan_imports(root)
                result = "none; edge=arch_schema → pkg.store"
            else:
                assert exit_code == 2
                row, = errors
                assert (row["code"], row["path"]) == expected and detail in row["message"]
                result = f"{row['code']} [{row['path']}] {row['message']}"
            yield f"r5/{name}: exit={exit_code} findings={result}"


def package_results(cases, prefix):
    with TemporaryDirectory() as tmp:
        for name, expected, exit_code, report in cases(Path(tmp)):
            assert exit_code == 2
            row, = report["findings"]
            assert (row["code"], row["path"]) == expected
            yield f"{prefix}/{name}: exit={exit_code} findings={row['code']} [{row['path']}] {row['message']}"


def r9_results():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, expected, edges, exit_code, report in package_r9_cases(root):
            assert exit_code == (2 if expected else 0)
            errors = report["findings"]
            assert [(row["code"], row["path"]) for row in errors] == ([expected] if expected else [])
            if edges is not None:
                assert tuple(arch_layers.scan_imports(root / name)) == edges
            details = "; ".join(f"{row['code']} [{row['path']}] {row['message']}" for row in errors)
            edge_list = ", ".join(" → ".join(pair) for pair in edges or ())
            edge_details = "" if edges is None else f"; edges={edge_list or 'none'}"
            yield f"r9/{name}: exit={exit_code} findings={details or 'none'}{edge_details}"


def append_regression_results(negatives):
    prefix = negatives.read_bytes()
    previous = prefix.decode("utf-8").splitlines()
    group = [*negative_results(), *initializer_results(), *package_results(package_r6_cases, "r6")]
    changed = {"deleted-binding", "r6/read-before-del-with-child", "r6/read-before-del-same-line",
               "r6/read-before-binding-same-line", "r6/read-after-del", "r6/rebound-after-del"}
    controls = {"r5/all-only", "r5/annotation-only-clean", "r5/self-binding"}
    results = []
    for old, new in zip(previous[:len(group)], group, strict=True):
        old_name = old.partition(":")[0]
        name, _, details = new.partition(":")
        assert old_name == name
        if name in changed:
            assert details.startswith(" exit=2 findings=E_ARCH_LAYER_IMPORT_INPUT [pkg.store] ")
        else:
            assert conclusion(old) == conclusion(new)
        if name in changed or name in controls or name == "r6/read-before-del-no-child":
            results.append(f"r7/recheck-{name.rsplit('/', 1)[-1]}:{details}")
    results.extend(package_results(package_r7_cases, "r7"))
    results.extend(package_results(package_r8_cases, "r8"))
    results.extend(r9_results())
    recorded = previous[len(group):]
    assert recorded == results[:len(recorded)]
    if len(recorded) < len(results):
        with negatives.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write("\n".join(results[len(recorded):]) + "\n")
    assert negatives.read_bytes().startswith(prefix)


def main():
    evidence = Path(__file__).resolve().parent / "run"
    arch = Path("arch/ARCH-0001.md")
    assert arch.read_bytes() == arch.with_name("ARCH-0001.rev20.md").read_bytes()
    report = run_module("codist.arch", "check", str(arch), "--json")
    if report.returncode != 0:
        raise SystemExit(report.stdout + report.stderr)
    parsed = json.loads(report.stdout)
    stale = sum(row["code"] == "W_ARCH_LAYER_IMPORT_STALE" for row in parsed["warnings"])
    assert not parsed["findings"] and stale == 0
    warnings = [f"{row['code']} {row['path']}: {row['message']}" for row in parsed["warnings"]]
    warnings.append(f"exit={report.returncode} blocking={len(parsed['findings'])} W_ARCH_LAYER_IMPORT_STALE={stale}")

    inventory_path = evidence / "01-inventory.out"
    lines = inventory(arch)
    previous = inventory_path.read_bytes()
    assert lines == previous.decode("utf-8").splitlines()
    newline = "\r\n" if b"\r\n" in previous else "\n"
    inventory_path.write_text(newline.join(lines) + newline, encoding="utf-8", newline="")
    (evidence / "02-arch-check.out").write_text("\n".join(warnings) + "\n", encoding="utf-8", newline="\n")
    append_regression_results(evidence / "03-negatives.out")

    names = ("layer_imports", "layers", "layers_declared", "register", "v4_gates", "progression", "models_declared")
    tests = run_module("unittest", *(f"tests.test_arch_{name}" for name in names), "tests.test_drawing_codes_have_fix")
    summary = tests.stdout + tests.stderr + f"exit={tests.returncode}\n"
    (evidence / "04-target-tests.out").write_text(summary, encoding="utf-8", newline="\n")
    print(summary, end="")
    return tests.returncode


if __name__ == "__main__":
    raise SystemExit(main())
