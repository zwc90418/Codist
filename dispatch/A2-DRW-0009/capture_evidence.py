import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "dispatch/A2-DRW-0009/run"
DRAWING = "drawings/DRW-0009.md"
JSON_CODE = re.compile(rb'"code"\s*:\s*"([EW]_[A-Z0-9_]+)"')
LIST_CODE = re.compile(rb'^([EW]_[A-Z0-9_]+) ', re.MULTILINE)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def capture(path, command):
    args = shlex.split(command)
    assert args.pop(0) == "python", command
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run([sys.executable, *args], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    output = result.stdout.replace(b"\r\n", b"\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(f"[cmd] {command}\n".encode() + output +
                     (b"\n" if output and not output.endswith(b"\n") else b"") +
                     f"[exit {result.returncode}]\n".encode())
    return result.returncode, output


def capture_steps(steps):
    summary = {}
    for step in steps:
        run = step["run"]
        command = run["cmd"].replace("{python}", "python", 1)
        exit_code, _output = capture(RUN / "dryrun" / f"{run['id']}.out", command)
        summary[run["id"]] = {"cmd": command, "exit": exit_code,
                              "expect_exit": run["expect_exit"],
                              "ok": exit_code == run["expect_exit"]}
    write_json(RUN / "dryrun/summary.json", summary)
    return summary


def capture_negatives(wiring):
    summary = {}
    for edge in wiring:
        negative = edge["negative"]
        command = negative["cmd"].replace("{python}", "python", 1)
        exit_code, output = capture(RUN / "negatives" / f"{edge['id']}.out", command)
        codes = sorted({match.decode("ascii") for match in JSON_CODE.findall(output)})
        observed = codes[0] if len(codes) == 1 else None
        declared = negative["error_code"]
        summary[edge["id"]] = {"cmd": command, "exit": exit_code,
                               "expect_exit": negative["expect_exit"],
                               "declared_code": declared, "observed_code": observed,
                               "ok": (exit_code == negative["expect_exit"]
                                      and observed == declared and declared in KNOWN_REJECT_CODES)}
    write_json(RUN / "negatives/summary.json", summary)
    return summary


def main():
    raw = (ROOT / DRAWING).read_bytes()
    block, findings = parse_document(raw.decode("utf-8"))
    assert block is not None and not findings, findings
    architecture = block["architecture"]
    steps = [step for task in block["tasks"] for step in task["steps"]]
    wiring = architecture["wiring"]
    step_summary = capture_steps(steps)
    negative_summary = capture_negatives(wiring)
    list_exit, list_output = capture(RUN / "01-check-list.out",
                                   f"python -m codist.drawing check --stage list {DRAWING}")
    test_exit, _output = capture(RUN / "02-target-tests.out",
                                 "python -m unittest tests.test_scaffold_gate")
    checks = {
        "list_exit": list_exit,
        "list_codes": [match.decode("ascii") for match in LIST_CODE.findall(list_output)],
        "target_tests_exit": test_exit,
        "drawing_hash": drawing_hash(block),
        "md_bytes": len(raw),
        "md_sha256": hashlib.sha256(raw).hexdigest(),
        "steps": len(steps),
        "wiring": len(wiring),
        "entrypoints": len(architecture["entrypoints"]),
    }
    write_json(RUN / "facts.json", checks)
    print(json.dumps(checks, indent=2))
    list_ok = list_exit == 0 or (list_exit == 2 and checks["list_codes"] == ["E_PLACEHOLDER_MISSING"])
    return int(not (list_ok and test_exit == 0 and all(
        item["ok"] for results in (step_summary, negative_summary) for item in results.values()
    )))


if __name__ == "__main__":
    raise SystemExit(main())
