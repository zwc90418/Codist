"""Dispatch a construction worker: probe agy first, fall back to codex only on repeatable failure.

Why: agy is the primary worker channel (HANDOVER §2 ①), but a single transient auth failure
(`Eligibility check failed: ... userinfo: EOF`) must not silently demote the whole milestone to
codex. This wrapper probes agy with a tiny prompt, retries once, and only then falls back.

Usage:
    py -X utf8 dispatch/M9/dispatch_worker.py --prompt-file P --out O [--timeout 7200]
                                              [--agy-model ...] [--codex-model ...]
                                              [--skip-preflight 理由]

Exit code: 0 when a worker ran (either channel), 1 when both channels failed.
The decision + probe evidence land in `<out>.channel.json`.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from codist import supervisor_queue  # noqa: E402
AGY = ROOT / "dispatch/M8/tools/run_worker_agy.py"
CODEX = ROOT / "dispatch/M8/tools/run_worker.py"


def probe(channel: str, model: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        prompt = Path(tmp) / "probe.md"
        prompt.write_text("reply with the single word OK. Do not modify any file.\n", encoding="utf-8")
        out = Path(tmp) / "probe.out"
        if channel == "agy":
            cmd = [sys.executable, "-X", "utf8", str(AGY), "--prompt-file", str(prompt), "--out", str(out),
                   "--model", model, "--effort", "high", "--mode", "plan", "--cwd", str(ROOT), "--timeout", "120"]
        else:
            cmd = [sys.executable, "-X", "utf8", str(CODEX), "--prompt-file", str(prompt), "--out", str(out),
                   "--model", model, "--effort", "high", "--sandbox", "read-only", "--repo", str(ROOT),
                   "--timeout", "300", "--skip-preflight", "channel probe only"]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        detail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        ok = proc.returncode == 0 and out.exists() and out.read_bytes().strip() == b"OK"
        return ok, (detail[-1][:200] if detail else "")


def run(channel: str, model: str, args: argparse.Namespace) -> int:
    if channel == "agy":
        cmd = [sys.executable, "-X", "utf8", str(AGY), "--prompt-file", args.prompt_file, "--out", args.out,
               "--model", model, "--effort", "high", "--cwd", str(ROOT), "--timeout", str(args.timeout)]
    else:
        cmd = [sys.executable, "-X", "utf8", str(CODEX), "--prompt-file", args.prompt_file, "--out", args.out,
               "--model", model, "--effort", "high", "--sandbox", "workspace-write", "--repo", str(ROOT),
               "--timeout", str(args.timeout), "--skip-preflight", args.skip_preflight]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
    print("\n".join(tail[-6:]))
    return proc.returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=7200)
    ap.add_argument("--agy-model", default="gemini-4-neon-high")
    ap.add_argument("--codex-model", default="gpt-6.2-sol")
    ap.add_argument("--skip-preflight", default="worker brief creates its own test module (TDD red probe first)")
    args = ap.parse_args()

    attempts: list[dict[str, object]] = []
    for index in (1, 2):
        ok, detail = probe("agy", args.agy_model)
        attempts.append({"channel": "agy", "attempt": index, "ok": ok, "detail": detail})
        print(f"[probe] agy attempt {index}: {'ok' if ok else 'FAIL'} {detail[:120]}")
        if ok:
            break
    use_agy = bool(attempts and attempts[-1]["ok"])
    channel, model = ("agy", args.agy_model) if use_agy else ("codex", args.codex_model)
    code = run(channel, model, args)
    anchor = supervisor_queue.delegate_anchor()
    record = {
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "channel": channel,
        "model": model,
        "exit": code,
        "probe_attempts": attempts,
        "prompt_file": args.prompt_file,
        "out": args.out,
        "schema": "codist/worker-dispatch@1",
        **anchor,
    }
    Path(args.out + ".channel.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8", newline="\n")
    print(f"[dispatch] channel={channel} model={model} exit={code} record={args.out}.channel.json"
          f" delegated_to={anchor['delegated_to']} next_agent_action={anchor['next_agent_action']}")
    return 0 if code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
