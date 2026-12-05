"""清掉陈旧队列项并为 DRW-0045 入队（用本机已存在的督导租约，凭据只在进程内）。"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import supervisor_lease  # noqa: E402

ROOT = Path(".").resolve()
lease_path = supervisor_lease.resolve_codist_home() / "runtime" / supervisor_lease.project_slug(ROOT) / "lease.json"
lease = json.loads(lease_path.read_text(encoding="utf-8"))
env = dict(os.environ)
env.update({
    "CODIST_SUPERVISOR_ROLE": "supervisor",
    "CODIST_SUPERVISOR_SESSION_ID": lease["session_id"],
    "CODIST_SUPERVISOR_EPOCH": str(lease["epoch"]),
    "CODIST_SUPERVISOR_LEASE_KEY": lease["lease_key"],
    "CODIST_SUPERVISOR_ACTOR_ID": "codist.supervisor",
})

def run(*args: str) -> None:
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.supervisor", "queue", *args,
                           "--root", str(ROOT), "--json"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    print(args, "->", proc.returncode, (proc.stdout or proc.stderr).strip()[:300])

for drawing_id in ("DRW-0042", "DRW-0043", "DRW-0044"):
    run("drop", drawing_id)
run("add", "DRW-0045")
print("pending now", [item["drawing_id"] for item in json.loads(
    (ROOT / "run/supervisor/queue.json").read_text(encoding="utf-8"))["pending"]])
