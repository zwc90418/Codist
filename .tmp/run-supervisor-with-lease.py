from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from codist.supervisor_lease import LeaseStore

root = Path('.').resolve()
lease = LeaseStore(root).read()
if lease is None:
    raise SystemExit('no existing supervisor lease to resume')
os.environ['CODIST_SUPERVISOR_ROLE'] = 'supervisor'
os.environ['CODIST_SUPERVISOR_SESSION_ID'] = lease.session_id
os.environ['CODIST_SUPERVISOR_EPOCH'] = str(lease.epoch)
os.environ['CODIST_SUPERVISOR_LEASE_KEY'] = lease.lease_key
os.environ['CODIST_SUPERVISOR_ACTOR_ID'] = 'codist.supervisor'
raise SystemExit(subprocess.call([sys.executable, '-X', 'utf8', 'scripts/supervisor_watch.py'], cwd=str(root), env=os.environ))
