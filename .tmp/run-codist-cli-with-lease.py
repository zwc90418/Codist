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
env = os.environ.copy()
env.update({
    'CODIST_SUPERVISOR_ROLE': 'supervisor',
    'CODIST_SUPERVISOR_SESSION_ID': lease.session_id,
    'CODIST_SUPERVISOR_EPOCH': str(lease.epoch),
    'CODIST_SUPERVISOR_LEASE_KEY': lease.lease_key,
    'CODIST_SUPERVISOR_ACTOR_ID': 'codist.supervisor',
    'PYTHONPATH': str(root / 'src') + os.pathsep + str(root),
    'PYTHONDONTWRITEBYTECODE': '1',
})
raise SystemExit(subprocess.call([sys.executable, '-X', 'utf8', '-m', *sys.argv[1:]], cwd=str(root), env=env))
