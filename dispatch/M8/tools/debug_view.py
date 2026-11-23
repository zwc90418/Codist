import json
import pathlib
from datetime import datetime, timezone, timedelta

from codist import deferred_resume, ledger_core, ledger_store, ledger_view, plan_model

root = pathlib.Path(".")
now = datetime.now(timezone(timedelta(hours=8)))
verified = [e for e in ledger_store.Ledger(root).verified_events()
            if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
events = [e for e in verified if (at := ledger_view._moment(e["at"])) is not None and at <= now]
drawing, registration, task_fact_drawings, valid_activations = ledger_view._drawing(events)
print("drawing", drawing)
scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
task, states, blocks, recovered = ledger_view._task_snapshot(
    events, drawing, scopes, task_fact_drawings, valid_activations)
print("task", task, "states", states)
print("task_ref DRW-0023/T07 ->", ledger_view._task_ref("DRW-0023/T07"))
print("split_ref ->", plan_model.split_ref("DRW-0023/T07", None))
print("TASK_TARGETS", ledger_view._TASK_TARGETS.get("task.activated"))
print("TERMINAL", ledger_view.flow_model.TERMINAL_STATES)
