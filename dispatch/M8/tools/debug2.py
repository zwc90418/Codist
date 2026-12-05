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
drawing_id = drawing["id"]
revisions = {}
activated_revisions = set()
for event in events:
    kind, payload = event["type"], event["payload"]
    if identity := valid_activations.get(event["seq"]):
        revisions[identity["id"]] = identity["rev"]
        if identity["id"] == drawing_id:
            activated_revisions.add(identity["rev"])
    event_drawing = task_fact_drawings.get(event["seq"])
    if kind not in ledger_view._TASK_EVENTS:
        continue
    obj = event["object"]
    explicit = ledger_view._task_ref(obj.get("id")) if obj["kind"] == "task" else None
    contextual_owner = obj.get("id") if obj["kind"] == "drawing" else event_drawing and event_drawing["id"]
    owner = payload.get("drawing_id") or (explicit[0] if explicit else contextual_owner)
    task_id = payload["task_id"]
    revision = ledger_view._task_revision(obj, drawing_id, revisions)
    if event["seq"] >= 350:
        print(event["seq"], kind, task_id, "owner", owner, "explicit", explicit, "revision", revision,
              "drawing_rev", drawing["rev"], "scope", scopes.get(event["seq"]))
