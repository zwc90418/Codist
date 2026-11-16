"""只读探针：比较现有 @2 记录与注册快照/注册事件 scope 的差距（评审证据用）。"""
from __future__ import annotations

import glob
import json
import os

from codist.ledger_store import Ledger

events: dict[tuple[str, int], dict] = {}
for event in Ledger(".").verified_events():
    if event.get("type") == "drawing.validated":
        payload = event.get("payload") or {}
        events[(payload.get("drawing_id"), payload.get("revision"))] = payload

for path in sorted(glob.glob("reviews/*.review.json")):
    document = json.load(open(path, encoding="utf-8"))
    if document.get("schema") != "codist/review@2":
        continue
    artifact = document["input"]["artifact"]
    if artifact["kind"] != "drawing":
        continue
    key = (artifact["id"], artifact["rev"])
    event = events.get(key)
    snapshot_path = f"drawings/{artifact['id']}.rev{artifact['rev']}.json"
    if event is None or not os.path.exists(snapshot_path):
        print("MISSING", key)
        continue
    snapshot = json.load(open(snapshot_path, encoding="utf-8"))
    req: set[str] = set()
    ac: set[str] = set()
    for task in snapshot.get("tasks", []):
        traces = task.get("traces") or {}
        req |= {item for item in (traces.get("req_refs") or []) if isinstance(item, str)}
        ac |= {item for item in (traces.get("ac_refs") or []) if isinstance(item, str)}
    coverage = document.get("coverage", {})
    missing_tasks = set(event.get("task_ids") or []) - set(coverage.get("tasks") or [])
    missing_req = req - set(coverage.get("req_refs") or [])
    missing_ac = ac - set(coverage.get("ac_refs") or [])
    print(
        key,
        "event_prd", (event.get("prd") or {}).get("rev"),
        "record_prd", [p.get("rev") for p in document["input"]["pins"] if p.get("kind") == "prd"],
        "missing tasks", sorted(missing_tasks),
        "missing req", sorted(missing_req),
        "missing ac", sorted(missing_ac),
    )
