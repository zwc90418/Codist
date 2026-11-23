import json
import pathlib
from datetime import datetime, timezone, timedelta

from codist import deferred_resume, flow_model, ledger_core, ledger_store, ledger_view

root = pathlib.Path(".")
now = datetime.now(timezone(timedelta(hours=8)))
verified = [e for e in ledger_store.Ledger(root).verified_events()
            if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
events = [e for e in verified if (at := ledger_view._moment(e["at"])) is not None and at <= now]
drawing, registration, task_fact_drawings, valid_activations = ledger_view._drawing(events)
scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
event = next(e for e in events if e["seq"] == 362)
print("payload", event["payload"])
print("scope", scopes.get(362))
print("is_lifecycle", deferred_resume.is_lifecycle("task.activated", event["payload"]))
print("lifecycle_owner", deferred_resume.lifecycle_owner(event))
print("drawing", drawing, "revisions?", )
print("task_fact_drawings has 362:", 362 in task_fact_drawings, task_fact_drawings.get(362))
print("_task_ref(obj)", ledger_view._task_ref("DRW-0023/T07"))
print("drawing rev", drawing["rev"])
