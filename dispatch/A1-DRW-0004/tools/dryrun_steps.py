"""Run DRW-0004 rev6 steps for the dry-run receipt (except C-02, run separately)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRAWING = ROOT / "drawings" / "DRW-0004.md"
OUT = ROOT / "dispatch" / "A1-DRW-0004" / "run" / "dryrun"
OUT.mkdir(parents=True, exist_ok=True)


def block() -> dict:
    text = DRAWING.read_text(encoding="utf-8")
    start = text.index("```codist-drawing")
    end = text.index("```", start + len("```codist-drawing"))
    return json.loads(text[start + len("```codist-drawing"):end])


def run(cmd: str, cwd: Path) -> tuple[int, str]:
    argv = [sys.executable if token == "{python}" else token for token in cmd.split()]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
    result = subprocess.run(
        argv, cwd=cwd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def main() -> int:
    records: list[tuple[str, str, int, str]] = []
    for task in block()["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            run_id = step["run"]["id"]
            cmd = step["run"]["cmd"]
            if run_id == "C-02":
                continue  # needs the placeholder; run in a temp copy after dry-run lands.
            if run_id in {"C-12", "C-13"}:
                with tempfile.TemporaryDirectory() as tmp:
                    fixture = Path(tmp) / "close-cycle"
                    shutil.copytree(
                        ROOT / "tests" / "fixtures" / "close-cycle", fixture,
                        ignore=shutil.ignore_patterns(".lock", "__pycache__"),
                    )
                    mapped = cmd.replace(
                        "tests/fixtures/close-cycle", fixture.as_posix()
                    )
                    if run_id == "C-13":
                        close_cmd = next(
                            item["run"]["cmd"] for item in task["steps"]
                            if item["run"]["id"] == "C-12"
                        ).replace("tests/fixtures/close-cycle", fixture.as_posix())
                        close_code, close_out = run(close_cmd, ROOT)
                        if close_code != 0:
                            raise SystemExit(f"C-12 precondition failed: {close_out}")
                    code, output = run(mapped, ROOT)
                    note = (
                        f"映射：tests/fixtures/close-cycle → {fixture.as_posix()}（只读副本；"
                        "真夹具不被改写）"
                    )
                    records.append((run_id, mapped, code, note + "\n" + output))
            else:
                code, output = run(cmd, ROOT)
                records.append((run_id, cmd, code, output))
            print(f"{task_id}/{run_id} exit={code}")
            (OUT / f"{task_id}-{run_id}.out").write_text(
                f"cmd: {records[-1][1]}\nexit: {code}\n{records[-1][3]}\n",
                encoding="utf-8", newline="\n",
            )
    bad = [(run_id, code) for run_id, _cmd, code, _out in records if code != 0]
    print("bad:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
