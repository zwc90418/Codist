"""Run a lease-guarded `codist.supervisor` CLI command with console credentials.

The daemon is stopped while the operator changes the queue, so this helper reuses (or binds)
the project lease, exports the five CODIST_SUPERVISOR_* variables for the child, and forwards
stdout/stderr. Delete the lease file afterwards: the daemon bootstraps its own on start.

usage: py -X utf8 run/investigations/op_cli.py queue add DRW-0041 --repair --json
"""
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist import supervisor_lease as sl  # noqa: E402

from datetime import datetime, timezone

store = sl.LeaseStore(root)
record = store.read() or store.bind("operator-console", now=datetime.now(timezone.utc).replace(microsecond=0))
env = dict(
    os.environ,
    PYTHONPATH=str(root / "src"),
    CODIST_SUPERVISOR_ROLE="supervisor",
    CODIST_SUPERVISOR_SESSION_ID=record.session_id,
    CODIST_SUPERVISOR_EPOCH=str(record.epoch),
    CODIST_SUPERVISOR_LEASE_KEY=record.lease_key,
    CODIST_SUPERVISOR_ACTOR_ID="operator-console",
)
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.supervisor", *sys.argv[1:]], cwd=str(root), env=env)
print("exit", proc.returncode)
raise SystemExit(proc.returncode)
