import json
import pathlib

m8a = json.loads(pathlib.Path("dispatch/M8/M8A/drawing-block.json").read_text(encoding="utf-8"))
print("M8A module[0]:", json.dumps(m8a["architecture"]["modules"][0], ensure_ascii=False))
print("M8A module[6]:", json.dumps(m8a["architecture"]["modules"][6], ensure_ascii=False))
print("M8A EP-06:", json.dumps(m8a["architecture"]["entrypoints"][5], ensure_ascii=False))
print("M8A W-06:", json.dumps(m8a["architecture"]["wiring"][5], ensure_ascii=False))

m8b = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
for m in m8b["architecture"]["modules"]:
    print("M8B module:", json.dumps(m, ensure_ascii=False))
print("M8B EP-06:", json.dumps(m8b["architecture"]["entrypoints"][5], ensure_ascii=False))
t04 = next(t for t in m8b["tasks"] if t["task_id"] == "T04")
print("T04 declares:", json.dumps(t04["declarations"], ensure_ascii=False)[:400])
print("T04 deliverable names:", [d.get("name") for d in t04["deliverables"]])
