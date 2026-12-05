"""Run every task step of a rev2 drawing in an isolated %TEMP% copy.

Never writes the real ledger: all commands run with cwd = temp copy and
``PYTHONPATH=src`` relative to that copy.  The real ledger bytes are hashed
before/after as evidence.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = pathlib.Path.cwd()
COPY_DIRS = (
    "src", "tests", "prd", "arch", "ledger", "drawings", "reviews",
    "docs", "skills", "reqdiscuss", "dispatch/DRW-0020", "dispatch/DRW-0021",
)
IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.pyc", "run", ".tmp-*", "*.log", "node_modules",
)


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_steps(name: str) -> list[dict[str, object]]:
    text = (ROOT / "drawings" / f"{name}.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    block = json.loads(match.group(1))
    rows: list[dict[str, object]] = []
    for task in block["tasks"]:
        for step in task.get("steps") or []:
            run = step.get("run") or {}
            rows.append(
                {
                    "task": task["task_id"],
                    "kind": task.get("kind"),
                    "n": step.get("n"),
                    "intent": step.get("intent"),
                    "cmd": run.get("cmd"),
                    "expect": run.get("expect_exit"),
                }
            )
    return rows


def summarise(stdout: str, stderr: str, limit: int = 1200) -> str:
    text = (stdout + "\n" + stderr).replace("\r\n", "\n").strip()
    lines = [line for line in text.splitlines() if line.strip()]
    tail = "\n".join(lines[-6:])
    return tail[-limit:]


def main() -> int:
    stamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S")
    temp_root = pathlib.Path(tempfile.gettempdir()) / f"codist-dryrun-{stamp}"
    temp_root.mkdir(parents=True, exist_ok=False)
    for relative in COPY_DIRS:
        source = ROOT / relative
        target = temp_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, target, ignore=IGNORE)
    shutil.copy2(ROOT / "pyproject.toml", temp_root / "pyproject.toml")

    real_ledger = ROOT / "ledger" / "current.jsonl"
    temp_ledger = temp_root / "ledger" / "current.jsonl"
    before = {"real_ledger": sha(real_ledger), "temp_ledger": sha(temp_ledger)}
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    all_rows: dict[str, list[dict[str, object]]] = {}
    for name in ("DRW-0020", "DRW-0021"):
        rows = []
        for step in load_steps(name):
            cmd = str(step["cmd"]).replace("{python}", "py -B")
            argv = cmd.split()
            started = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
            proc = subprocess.run(
                argv,
                cwd=temp_root,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=120,
            )
            output = summarise(proc.stdout, proc.stderr)
            rows.append(
                {
                    **step,
                    "argv": argv,
                    "exit": proc.returncode,
                    "expect_met_is_shape": (
                        (step["intent"] == "red" and proc.returncode == 1)
                        or (step["intent"] == "green" and proc.returncode == 0)
                    ),
                    "output": output,
                    "started": started,
                }
            )
            print(f"{name} {step['task']}/{step['n']} {step['intent']} exit={proc.returncode} expect={step['expect']}")
        all_rows[name] = rows

    after = {"real_ledger": sha(real_ledger), "temp_ledger": sha(temp_ledger)}
    result = {
        "temp_root": str(temp_root),
        "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "ledger": {"before": before, "after": after, "real_unchanged": before["real_ledger"] == after["real_ledger"]},
        "rows": all_rows,
    }
    out = ROOT / "dispatch" / "DRW-0020-REV2" / "run" / "dryrun-results.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("TEMP_ROOT", temp_root)
    print("REAL_LEDGER_UNCHANGED", result["ledger"]["real_unchanged"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
