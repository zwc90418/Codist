"""Run a project script with the existing supervisor lease injected in memory."""

from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from codist import supervisor_lease

if len(sys.argv) != 2:
    raise SystemExit("usage: run_with_lease.py <script.py>")
store = supervisor_lease.LeaseStore(ROOT)
lease = store.read()
if lease is None:
    raise SystemExit("no active supervisor lease")
os.environ[supervisor_lease.ENV_ROLE] = "supervisor"
os.environ[supervisor_lease.ENV_SESSION] = lease.session_id
os.environ[supervisor_lease.ENV_EPOCH] = str(lease.epoch)
os.environ[supervisor_lease.ENV_KEY] = lease.lease_key
os.environ[supervisor_lease.ENV_ACTOR] = lease.session_id
store.verify(supervisor_lease.caller_from_env(), command="queue.add")
script = Path(sys.argv[1]).resolve()
if not script.is_relative_to(ROOT):
    raise SystemExit("script must be inside project root")
runpy.run_path(str(script), run_name="__main__")
