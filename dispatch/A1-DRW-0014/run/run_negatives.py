"""Run all DRW-0014 rev2 wiring negatives, capture exit/output, emit summary.json."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "drawings" / "DRW-0014.md"
OUT = ROOT / "dispatch" / "A1-DRW-0014" / "run" / "negatives"
SUMMARY = OUT / "summary.json"


def main() -> None:
    sys.path.insert(0, str(ROOT / "src"))
    from codist.drawing import read_document

    block, findings = read_document(MD)
    if findings:
        raise SystemExit(f"parse findings: {findings}")
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
    rows = []
    for edge in block["architecture"]["wiring"]:
        negative = edge.get("negative") or {}
        cmd = str(negative.get("cmd") or "").replace("{python}", sys.executable)
        completed = subprocess.run(
            cmd, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600, shell=False,
        )
        body = (completed.stdout or "") + (completed.stderr or "")
        name = f"{edge['id']}.out"
        (OUT / name).write_text(
            "$ " + str(negative.get("cmd")) + "\n" + f"[exit {completed.returncode}]\n" + body,
            encoding="utf-8", newline="\n",
        )
        rows.append({
            "id": edge["id"],
            "cmd": negative.get("cmd"),
            "expected_exit": negative.get("expect_exit"),
            "exit": completed.returncode,
            "error_code": negative.get("error_code"),
            "output": name,
            "tail": body.strip().splitlines()[-2:],
        })
        print(edge["id"], completed.returncode, negative.get("error_code"), flush=True)
    SUMMARY.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")
    print("negatives", len(rows), "mismatch",
          [row["id"] for row in rows if row["exit"] != row["expected_exit"]])


if __name__ == "__main__":
    main()
