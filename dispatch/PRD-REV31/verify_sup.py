"""Verify rev31 machine block: AC-132 c5/c6, REQ-127/130 text, and diff vs rev30."""
import json

ROOT = r"F:\codist"
new = json.load(open(ROOT + r"\prd\PRD-0001.rev31.json", encoding="utf-8"))
old = json.load(open(ROOT + r"\prd\PRD-0001.rev30.json", encoding="utf-8"))
print("new keys:", list(new.keys()))
print("digest:", new.get("digest"))
nm, om = new["machine"], old["machine"]
print("revision:", om.get("revision"), "->", nm.get("revision"))
print("confirmation:", json.dumps(nm.get("confirmation"), ensure_ascii=False))

na = {a["ac_id"]: a for a in nm["acceptance"]}
oa = {a["ac_id"]: a for a in om["acceptance"]}
print("\n-- AC-132 --")
a = na["AC-132"]
print("criterion:", a["criterion"])
for c in a["verify"]["cases"]:
    print("  ", c["id"], c["cmd"], "expect", c.get("expect_exit"))

print("\n-- changed ACs --")
for k in nm["acceptance"]:
    aid = k["ac_id"]
    if json.dumps(k, sort_keys=True) != json.dumps(oa.get(aid), sort_keys=True):
        print("  AC changed:", aid)

print("\n-- changed REQs --")
nr = {r["req_id"]: r for r in nm["requirements"]}
orr = {r["req_id"]: r for r in om["requirements"]}
for rid, r in nr.items():
    if json.dumps(r, sort_keys=True) != json.dumps(orr.get(rid), sort_keys=True):
        print("  REQ changed:", rid)

print("\n-- other top-level diffs --")
for key in nm:
    if key in ("acceptance", "requirements", "confirmation", "revision"):
        continue
    if json.dumps(nm[key], sort_keys=True) != json.dumps(om.get(key), sort_keys=True):
        print("  key changed:", key)

print("\nREQ-127:", nr["REQ-127"]["statement"][:400])
print("\nREQ-130:", nr["REQ-130"]["statement"][:400])
