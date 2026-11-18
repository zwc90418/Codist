from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = Path(__file__).resolve().parent
MD = ROOT / "drawings/DRW-0014.md"
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document

PLAN_CHECK = "{python} -m codist.plan --check"
PLAN_STDOUT = "{python} -m codist.plan --stdout"
PLAN_BASELINE = RUN / "plan-baseline.json"
REVIEW_STEP = "T08-C-11"
REVIEW_PENDING = "review-not-landed"
REVIEW_MISSING = "E_PLACEHOLDER_MISSING"
PLAN_ROWS = ("M4", "DRW-0014")


def selected_steps(value: str | None, allowed: frozenset[str], option: str) -> set[str]:
    if value is None:
        return set()
    values = value.split(",")
    selected = set(values)
    if len(values) != len(selected) or not selected <= allowed:
        raise ValueError(f"{option} accepts only {', '.join(sorted(allowed))}, without duplicates")
    return selected


def step_runs(drawing: dict) -> dict:
    return {f"{task['task_id']}-{step['run']['id']}": step["run"]
            for task in drawing["tasks"] for step in task["steps"]}


def write_plan_baseline() -> None:
    prior = (RUN / "04-plan-diff.out").read_text(encoding="utf-8")
    approved = []
    for label in PLAN_ROWS:
        row_pattern = rf"(?m)^([+-])(\| {re.escape(label)} \|[^\n]*)$"
        changes = re.findall(row_pattern, prior)
        if [sign for sign, _ in changes] != ["-", "+"]:
            raise ValueError(f"approved pre-registration plan evidence has no single pair for {label}")
        approved.append({"before": changes[0][1], "after": changes[1][1]})
    PLAN_BASELINE.write_text(json.dumps(approved, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8", newline="\n")


def matches_plan_baseline(existing: bytes, derived: bytes, changes: list) -> bool:
    if len(changes) != len(PLAN_ROWS):
        return False
    lines = existing.splitlines(keepends=True)
    for label, change in zip(PLAN_ROWS, changes, strict=True):
        before, after = (change[key] for key in ("before", "after"))
        prefix = f"| {label} |"
        if before == after or any(not row.startswith(prefix) or len(row.splitlines()) != 1
                                  for row in (before, after)):
            return False
        old, new = ((row + "\n").encode("utf-8") for row in (before, after))
        if lines.count(old) != 1:
            return False
        lines[lines.index(old)] = new
    return b"".join(lines) == derived


def block() -> dict:
    drawing, findings = read_document(MD)
    if findings or drawing.get("revision") != 3:
        raise ValueError((drawing.get("revision"), findings))
    return drawing


def run_command(command: str) -> subprocess.CompletedProcess:
    words = shlex.split(command)
    if words[:1] != ["{python}"]:
        raise ValueError(command)
    env = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONOPTIMIZE", None)
    return subprocess.run([sys.executable, *words[1:]], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120, check=False)


def execute(command: str, output: Path) -> tuple[int | None, str]:
    display = subprocess.list2cmdline(["python", *shlex.split(command)[1:]])
    try:
        result = run_command(command)
        code, body = result.returncode, result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    except subprocess.TimeoutExpired as exc:
        code = None
        body = (exc.stdout or b"").decode("utf-8", errors="replace")
    output.parent.mkdir(parents=True, exist_ok=True)
    end = f"[exit {code}]" if code is not None else "[timeout; no exit status]"
    output.write_text(f"[cmd] {display}\n{body.rstrip()}\n{end}\n",
                      encoding="utf-8", newline="\n")
    return code, body


def check_plan_diff(baseline: bytes) -> bool:
    try:
        preview = run_command(PLAN_STDOUT)
    except subprocess.TimeoutExpired:
        return False
    return preview.returncode == 0 and matches_plan_baseline(
        (ROOT / "docs/PROGRESS.md").read_bytes(), preview.stdout, json.loads(baseline))


def review_codes(body: str) -> list[str]:
    return re.findall(r"(?m)^([EW]_[A-Z0-9_]+) /", body)


def review_is_pending(row: dict) -> bool:
    return (row.get("pending") == REVIEW_PENDING and row.get("ok") is False
            and row.get("exit") == 2 and row.get("expect_exit") == 0
            and row.get("review_codes") == [REVIEW_MISSING])


def write_summary(path: Path, summary: dict, pending: set[str] | None = None) -> int:
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    deferred = [key for key, row in summary.items() if key in (pending or ()) and review_is_pending(row)]
    failed = [key for key, row in summary.items() if not row["ok"] and key not in deferred]
    print(f"total={len(summary)} failed={len(failed)} {failed}" + (f" pending={deferred}" if pending else ""))
    return int(bool(failed))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pending")
    args = parser.parse_args()
    try:
        pending = selected_steps(args.pending, frozenset({REVIEW_STEP}), "--pending")
    except ValueError as exc:
        parser.error(str(exc))
    out = RUN / "dryrun"
    summary = {}
    for key, run in step_runs(block()).items():
        output = out / f"{key}.out"
        code, body = execute(run["cmd"], output)
        row = {"cmd": run["cmd"], "exit": code, "expect_exit": run["expect_exit"],
               "ok": code == run["expect_exit"],
               "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
        if key == REVIEW_STEP:
            row["review_codes"] = review_codes(body)
            if key in pending and code == 2 and REVIEW_MISSING in row["review_codes"]:
                row["pending"] = REVIEW_PENDING
        summary[key] = row
    return write_summary(out / "summary.json", summary, pending)


if __name__ == "__main__":
    sys.exit(main())
