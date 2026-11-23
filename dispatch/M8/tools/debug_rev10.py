import pathlib
from datetime import datetime, timedelta, timezone

from codist import deferred_resume, ledger_core, ledger_store, ledger_view

root = pathlib.Path(".")
now = datetime.now(timezone(timedelta(hours=8)))
verified = [e for e in ledger_store.Ledger(root).verified_events()
            if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
events = [e for e in verified if (at := ledger_view._moment(e["at"])) is not None and at <= now]
drawing, registration, task_fact_drawings, valid_activations = ledger_view._drawing(events)
print("drawing", drawing, "registration", registration)
scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
for event in events:
    if event["seq"] < 365:
        continue
    kind = event["type"]
    payload = event["payload"]
    obj = event["object"]
    owner = payload.get("drawing_id") or (ledger_view._task_ref(obj.get("id"))[0] if obj.get("kind") == "task" and ledger_view._task_ref(obj.get("id")) else None)
    print(event["seq"], kind, payload.get("task_id"), "obj.rev", obj.get("rev"), "owner", owner,
          "scope", bool(scopes.get(event["seq"])), "valid_act", valid_activations.get(event["seq"]),
          "fact_drawing", (task_fact_drawings.get(event["seq"]) or {}).get("id") if task_fact_drawings.get(event["seq"]) else None)
