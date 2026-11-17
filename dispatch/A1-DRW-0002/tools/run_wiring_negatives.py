"""Run every wiring negative and record exit + first output line."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist.drawing import read_document  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
block, _ = read_document(str(ROOT / "drawings/DRW-0002.md"))
rows = []
for index, edge in enumerate(block["architecture"]["wiring"]):
    neg = edge.get("negative") or {}
    cmd = neg.get("cmd")
    if not cmd:
        rows.append({"i": index, "id": edge.get("id"), "cmd": None, "exit": None, "first": None})
        continue
    run = subprocess.run(
        cmd.replace("{python}", sys.executable),
        cwd=ROOT,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    text = run.stdout or run.stderr
    first = (text.splitlines() or [""])[0]
    rows.append(
        {
            "i": index,
            "id": edge.get("id"),
            "to": edge.get("to"),
            "cmd": cmd,
            "expect_exit": neg.get("expect_exit"),
            "exit": run.returncode,
            "first": first,
        }
    )
    print(f"[{index}] {edge.get('id')} exit={run.returncode} first={first[:110]}", flush=True)

(ROOT / "dispatch/A1-DRW-0002/tools/wiring-negatives.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
)
