import json
from pathlib import Path

p = Path(r"F:\codist\docs\prd-contract-baseline.json")
raw = p.read_text(encoding="utf-8")
data = json.loads(raw)
for indent in (2, None, 4):
    for sort in (False, True):
        text = json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=sort)
        if text == raw or text + "\n" == raw:
            print("style match: indent=%s sort=%s trailing_newline=%s" % (indent, sort, text + "\n" == raw))
assert json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n" == raw, "unexpected style"
data["prd"]["revision"] = 41
data["prd"]["hash"] = "ccf7709df83952d0c761c6ea4a9ce7bca001a7028da24e1d0000bf3d1808c131"
data["frozen_at"] = "2026-11-27T13:35:00+08:00"
p.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("frozen:", data["prd"], data["frozen_at"], "items:", len(data["items"]))
