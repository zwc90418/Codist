"""Supervisor pre-check: would the proposed #39 rule turn any registered drawing red?

Rule (per dispatch/M4/A3/prompt.md section 2):
- only expected[].kind == "machine" whose bound steps[].run.expect_exit == 0 (green);
- reject run cmd that is --help/-h/--version, bare "-m codist.<module>", or unparsable;
- allow "-m unittest ..." / "-m pytest ..." / "-m codist.<module> <subcommand>".

This script only reads drawings; it does not import codist.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)
HELP_FLAGS = {"--help", "-h", "--version"}


def blocks(text: str) -> list[dict]:
    out = []
    for match in BLOCK.finditer(text):
        try:
            out.append(json.loads(match.group(1)))
        except json.JSONDecodeError as exc:  # pragma: no cover - diagnostic
            print(f"  !! unparsable block: {exc}")
    return out


def classify(cmd: str) -> str:
    """Return 'allow' or a reject reason."""
    try:
        parts = cmd.split()
    except Exception:  # pragma: no cover
        return "unparsable"
    if not parts:
        return "empty"
    # strip leading {python}
    if parts[0].startswith("{python}") or parts[0].endswith("python.exe") or parts[0].endswith("python"):
        parts = parts[1:]
    if not parts:
        return "empty"
    if parts[0] == "-m" and len(parts) >= 2:
        module = parts[1]
        rest = parts[2:]
        if module.startswith("unittest") or module.startswith("pytest"):
            return "allow"
        if module.startswith("codist."):
            if not rest:
                return "bare-module"
            if rest[0] in HELP_FLAGS:
                return "help-flag"
            return "allow"
        return "allow"  # other stdlib/test runners are out of scope of this check
    return "allow"


def main(root: Path) -> int:
    red = 0
    total_machine = 0
    for path in sorted(root.glob("drawings/DRW-*.md")):
        hits = []
        for block in blocks(path.read_text(encoding="utf-8")):
            for task in block.get("tasks", []):
                runs = {s["run"]["id"]: s["run"] for s in task.get("steps", []) if "run" in s}
                for exp in task.get("expected", []):
                    if exp.get("kind") != "machine":
                        continue
                    total_machine += 1
                    run = runs.get(exp.get("run"))
                    if run is None:
                        hits.append(f"{task.get('task_id')}/{exp.get('id')}: missing run")
                        continue
                    if run.get("expect_exit") != 0:
                        continue
                    verdict = classify(run.get("cmd", ""))
                    if verdict != "allow":
                        hits.append(f"{task.get('task_id')}/{exp.get('id')}: {verdict}: {run.get('cmd')}")
        if hits:
            red += 1
            print(f"{path.name}: {len(hits)} would-be red")
            for hit in hits:
                print(f"  - {hit}")
    print(f"\nmachine expected items: {total_machine}; drawings affected: {red}/13")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".")))
