import pathlib
from datetime import datetime, timedelta, timezone

from codist import deferred_resume, flow_model, ledger_core, ledger_store, ledger_view

root = pathlib.Path(".")
now = datetime.now(timezone(timedelta(hours=8)))
verified = [e for e in ledger_store.Ledger(root).verified_events()
            if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
events = [e for e in verified if (at := ledger_view._moment(e["at"])) is not None and at <= now]
drawing, registration, task_fact_drawings, valid_activations = ledger_view._drawing(events)
scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
print("drawing rev", drawing)

drawing_id = drawing["id"]
selected = None
states, blocks, recovered, requests, ended, revisions = {}, {}, {}, {}, {}, {}
activated_revisions = set()
for event in events:
    kind, payload = event["type"], event["payload"]
    if identity := valid_activations.get(event["seq"]):
        revisions[identity["id"]] = identity["rev"]
        if identity["id"] == drawing_id:
            activated_revisions.add(identity["rev"])
    if kind not in ledger_view._TASK_EVENTS:
        continue
    obj = event["object"]
    explicit = ledger_view._task_ref(obj.get("id")) if obj["kind"] == "task" else None
    contextual_owner = obj.get("id") if obj["kind"] == "drawing" else None
    owner = payload.get("drawing_id") or (explicit[0] if explicit else contextual_owner)
    task_id = payload["task_id"]
    revision = ledger_view._task_revision(obj, drawing_id, revisions)
    coordinates = scopes.get(event["seq"])
    if coordinates:
        if not coordinates[1]:
            print(event["seq"], "skip scope-false")
            continue
        registered = coordinates[0].registration
        owner, revision = registered["drawing_id"], registered["revision"]
    elif kind in deferred_resume.HINT_FACTS and (kind != "task.skipped" or flow_model.RESUME_AFTER in payload):
        print(event["seq"], "skip hint")
        continue
    if owner != drawing_id or (explicit is not None and explicit != (drawing_id, task_id)):
        print(event["seq"], "skip owner", owner, explicit)
        continue
    if revision != drawing["rev"]:
        print(event["seq"], "skip revision", revision)
        continue
    states[task_id] = ledger_view._TASK_TARGETS.get(kind, flow_model.PENDING)
    if kind in {"task.activated", "task.repairing"} or (kind == "task.unblocked" and states[task_id] == flow_model.CURRENT):
        selected = task_id
    print(event["seq"], kind, task_id, "->", states[task_id])
print("states", states, "selected", selected)
