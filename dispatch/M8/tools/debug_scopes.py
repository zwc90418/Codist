import pathlib
from datetime import datetime, timedelta, timezone

from codist import deferred_resume, ledger_core, ledger_store, ledger_view

root = pathlib.Path(".")
now = datetime.now(timezone(timedelta(hours=8)))
verified = [e for e in ledger_store.Ledger(root).verified_events()
            if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
events = [e for e in verified if (at := ledger_view._moment(e["at"])) is not None and at <= now]
scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
for event in events:
    if event["seq"] < 365:
        continue
    coordinates = scopes.get(event["seq"])
    if not coordinates:
        continue
    registration, flag = coordinates
    print(event["seq"], event["type"], event["payload"].get("task_id"),
          "flag", flag, "reg_rev", registration.registration.get("revision"),
          "reg_seq", registration.registration_seq)
