import json
import sys

path = "F:/codist/ledger/current.jsonl"
lo = int(sys.argv[1]) if len(sys.argv) > 1 else 760
rows = []
for line in open(path, encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if ev.get("seq", 0) >= lo:
        rows.append(ev)
for ev in rows:
    p = ev.get("payload") or {}
    bits = [str(ev.get("seq")), ev.get("at", ""), ev.get("type", "")]
    if p.get("task_id"):
        bits.append(f"{p.get('drawing_id')}/{p['task_id']}")
    if p.get("drawing_id") and not p.get("task_id"):
        bits.append(str(p["drawing_id"]))
    if p.get("dispatch_id"):
        bits.append(p["dispatch_id"][:14])
    if p.get("review_id"):
        bits.append("rid=" + str(p["review_id"])[:26])
    if p.get("scope"):
        bits.append("scope=" + ",".join(p["scope"]))
    print(" ".join(bits))
