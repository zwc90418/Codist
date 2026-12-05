"""督导独立核验：DRW-0016 rev4 的注册事实与 14 项合同改动。只读。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8-sig"))


block = load("drawings/DRW-0016.rev4.json")
print("== block ==")
print("drawing_id", block.get("drawing_id"), "revision", block.get("revision"),
      "schema", block.get("schema"), "milestone", block.get("milestone"))
prd = block.get("prd") or {}
arch = block.get("architecture", {}).get("arch") or {}
print("pin prd", prd.get("id"), prd.get("revision"), (prd.get("hash") or "")[:12])
print("pin arch", arch.get("id"), arch.get("revision"), (arch.get("hash") or "")[:12])
scope = block.get("scope") or {}
print("scope req", len(scope.get("req_refs") or []), "ac", len(scope.get("ac_refs") or []),
      "AC-141", "AC-141" in (scope.get("ac_refs") or []))
tasks = block.get("tasks") or []
steps = [s for t in tasks for s in (t.get("steps") or [])]
print("tasks", len(tasks), "steps", len(steps))
print("task ids", [t.get("task_id") for t in tasks])

# C-01 不得再作为步骤命令
bad = [(t.get("task_id"), s.get("step_id"), s.get("do"))
       for s in steps for t in tasks if False]
closure_steps = [(t.get("task_id"), s.get("step_id"), str(s.get("expect") or "")[:60])
                 for t in tasks for s in (t.get("steps") or [])
                 if "closure" in json.dumps(s, ensure_ascii=False)]
print("\n== closure 相关步骤（应只剩负例说明）==")
for row in closure_steps:
    print(row)

# C-05 / AC-141
t01 = next((t for t in tasks if t.get("task_id") == "T01"), {})
ac141 = [s for s in (t01.get("steps") or []) if "AC-141" in json.dumps(s, ensure_ascii=False)]
print("\n== T01 里点名 AC-141 的步骤 ==")
for s in ac141:
    print(s.get("step_id"), "|", (s.get("expect") or {}) if isinstance(s.get("expect"), dict) else s.get("expect"))
t01_traces = (t01.get("traces") or {}).get("ac_refs") or []
print("T01 traces.ac_refs", t01_traces)

# 前提 31
pre = [x for x in (block.get("prerequisites") or [])]
print("\nprerequisites", json.dumps(pre, ensure_ascii=False)[:400])

# T02 的 c1..c6
t02 = next((t for t in tasks if t.get("task_id") == "T02"), {})
t02json = json.dumps(t02, ensure_ascii=False)
print("\nT02 含 c5", "c5" in t02json, "含 c6", "c6" in t02json,
      "含 c1", "c1" in t02json)
print("T02 AC-132 出现次数", t02json.count("AC-132"))

# registry
reg = load("drawings/REGISTRY.json")
entries = [e for e in reg.get("entries") or [] if e.get("drawing_id") == "DRW-0016"]
print("\n== registry DRW-0016 ==")
for e in entries:
    print(e.get("revision"), (e.get("hash") or "")[:12], e.get("milestone"))

# ledger
lines = [l for l in (ROOT / "ledger/current.jsonl").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
last = json.loads(lines[-1])
print("\n== ledger tail ==")
print("seq", last.get("seq"), "type", last.get("type"), "obj", last.get("object"),
      "payload.revision", (last.get("payload") or {}).get("revision"),
      "reason", (last.get("payload") or {}).get("reason"))
head = load("ledger/HEAD.json")
print("HEAD last_seq", head.get("last_seq"), "last_hash", (head.get("last_hash") or "")[:12])
print("event hash", (last.get("hash") or "")[:12])
