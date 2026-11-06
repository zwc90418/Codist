"""List exact (drawing, rev, task, expected id, step run id, cmd) for #39 legacy hits."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)
HELP_FLAGS = {"--help", "-h", "--version"}


def classify(cmd: str) -> str:
    parts = cmd.split()
    if parts and parts[0].startswith("{python}"):
        parts = parts[1:]
    if len(parts) >= 2 and parts[0] == "-m":
        module, rest = parts[1], parts[2:]
        if module.startswith(("unittest", "pytest")):
            return "allow"
        if module.startswith("codist."):
            if not rest:
                return "bare-module"
            if rest[0] in HELP_FLAGS:
                return "help-flag"
            return "allow"
    return "allow"


def main() -> int:
    for path in sorted(Path("drawings").glob("DRW-*.md")):
        text = path.read_text(encoding="utf-8")
        for match in BLOCK.finditer(text):
            doc = json.loads(match.group(1))
            meta = doc.get("drawing", {})
            did = meta.get("id") or meta.get("drawing_id") or path.stem
            rev = meta.get("revision") or meta.get("rev")
            for task in doc.get("tasks", []):
                runs = {s["run"]["id"]: s["run"] for s in task.get("steps", []) if "run" in s}
                for exp in task.get("expected", []):
                    if exp.get("kind") != "machine":
                        continue
                    run = runs.get(exp.get("run"))
                    if not run or run.get("expect_exit") != 0:
                        continue
                    verdict = classify(run.get("cmd", ""))
                    if verdict != "allow":
                        print(
                            json.dumps(
                                {
                                    "drawing": did,
                                    "rev": rev,
                                    "task": task.get("task_id"),
                                    "expected": exp.get("id"),
                                    "run": run.get("id"),
                                    "cmd": run.get("cmd"),
                                    "why": verdict,
                                },
                                ensure_ascii=False,
                            )
                        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
