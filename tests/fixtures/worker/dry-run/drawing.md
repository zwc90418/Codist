# Dry-run fixture

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-9910",
  "revision": 1,
  "title": "dry-run fixture drawing",
  "milestone": "M7",
  "prd": {"id": "PRD-fixture", "rev": 1, "hash": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},
  "scope": {"req_refs": ["REQ-144"], "ac_refs": ["AC-169"]},
  "entry": "dry-run fixture",
  "architecture": {"layers": [], "modules": [], "forbidden_edges": [], "ceilings": {}, "entrypoints": [], "wiring": []},
  "tasks": [
    {
      "task_id": "T01",
      "title": "dry-run task",
      "kind": "code",
      "depends_on": [],
      "order_reason": "fixture",
      "prerequisite": [],
      "steps": [],
      "done_when": {"evidence": []},
      "traces": {"req_refs": ["REQ-144"], "ac_refs": ["AC-169"]},
      "touches": [],
      "declarations": {}
    },
    {
      "task_id": "T02",
      "title": "second dry-run task",
      "kind": "code",
      "depends_on": ["T01"],
      "order_reason": "fixture",
      "prerequisite": [],
      "steps": [],
      "done_when": {"evidence": ["fixture check"]},
      "traces": {"req_refs": ["REQ-144"], "ac_refs": ["AC-169"]},
      "touches": [],
      "declarations": {}
    }
  ],
  "forbidden": [],
  "handover": [],
  "confirmation": {"at": "2026-11-18T00:00:00+08:00"}
}
```
