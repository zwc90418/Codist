"""Dry-run the DRW-0002 steps; write per-step outputs and a summary JSON."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document  # noqa: E402

OUT = ROOT / "dispatch" / "A1-DRW-0002" / "run" / "dryrun"
OUT.mkdir(parents=True, exist_ok=True)

# Commands that write the real repo or need the dry-run/review record: run in the copy.
WRITE_OR_GATED = (
    "sources baseline --write",
)


def needs_copy(cmd: str) -> bool:
    if "{python} -m codist.drawing check" in cmd and "--stage list" not in cmd:
        return True
    if "{python} -m codist.drawing check --stage list" in cmd:
        return True  # needs dry-run token + review record
    return any(marker in cmd for marker in WRITE_OR_GATED)


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    only = sys.argv[2:] if len(sys.argv) > 2 else []
    block, _ = read_document(str(ROOT / "drawings" / "DRW-0002.md"))
    results = []
    started = time.time()
    for task in block["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            run = step["run"]
            run_id = run["id"]
            key = f"{task_id}/{run_id}"
            if only and key not in only:
                continue
            cmd = run["cmd"]
            skip = mode == "pre" and needs_copy(cmd)
            path = OUT / f"{task_id}-{run_id}.out"
            if skip:
                results.append(
                    {
                        "task": task_id,
                        "run": run_id,
                        "cmd": cmd,
                        "expect_exit": run["expect_exit"],
                        "exit": None,
                        "mode": "deferred-copy",
                    }
                )
                path.write_text(f"CMD: {cmd}\nEXIT: DEFERRED (copy)\n", encoding="utf-8")
                print(f"[defer] {key}", flush=True)
                continue
            began = time.time()
            proc = subprocess.run(
                cmd.replace("{python}", sys.executable),
                cwd=ROOT,
                shell=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2400,
            )
            elapsed = round(time.time() - began, 1)
            text = (
                f"CMD: {cmd}\nEXIT: {proc.returncode}\n\nSTDOUT:\n{proc.stdout}\n\nSTDERR:\n{proc.stderr}\n"
            )
            path.write_text(text, encoding="utf-8")
            results.append(
                {
                    "task": task_id,
                    "run": run_id,
                    "cmd": cmd,
                    "expect_exit": run["expect_exit"],
                    "exit": proc.returncode,
                    "mode": "real",
                    "seconds": elapsed,
                    "summary": (proc.stdout or proc.stderr).strip().splitlines()[:3],
                }
            )
            print(f"[{proc.returncode}] {key} ({elapsed}s)", flush=True)
    payload = {
        "mode": mode,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(started)),
        "elapsed_s": round(time.time() - started, 1),
        "results": results,
    }
    (OUT / f"{mode}-results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("DONE", len(results), f"{payload['elapsed_s']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
