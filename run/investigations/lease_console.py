"""以「督导操作台」身份为当前仓库绑定一份租约，并把调用方要用的环境变量打印出来。

用途：守卫收紧成 fail-closed 之后，督导侧的 CLI（queue add 等）必须带租约凭据。
只读代码、只在 $CODIST_HOME/runtime/<项目>/ 下写租约，不碰仓库工作树。
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import supervisor_lease as sl  # noqa: E402

SESSION = sys.argv[1] if len(sys.argv) > 1 else "supervisor-console"
root = Path(".").resolve()
store = sl.LeaseStore(root)
now = datetime.now(timezone.utc)
try:
    record = store.bind(SESSION, supervisor_pid=os.getpid(), expected_epoch=None, now=now)
except sl.LeaseError as exc:
    print("bind failed:", exc, file=sys.stderr)
    record = store.read()
    if record is None:
        raise
doc = record.document() if hasattr(record, "document") else record
print(json.dumps(doc, ensure_ascii=False, default=str)[:800])
lease = doc.get("lease") if isinstance(doc, dict) and "lease" in doc else doc
print("PATH", store.path)
for key, value in {
    "CODIST_SUPERVISOR_ROLE": "supervisor",
    "CODIST_SUPERVISOR_SESSION_ID": str(lease.get("session_id")),
    "CODIST_SUPERVISOR_EPOCH": str(lease.get("epoch")),
    "CODIST_SUPERVISOR_LEASE_KEY": str(lease.get("lease_key")),
    "CODIST_SUPERVISOR_ACTOR_ID": "supervisor-console",
}.items():
    print(f"$env:{key}='{value}'")
