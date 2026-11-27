import json
import re

fence = chr(96) * 3
text = open("drawings/DRW-0028.md", encoding="utf-8").read()
block = json.loads(re.search(fence + r"codist-drawing\n(.*?)\n" + fence, text, re.S).group(1))
task = block["tasks"][0]
for key in ("kind", "depends_on", "order_reason", "prerequisite", "declarations", "done_when", "expected"):
    print("###", key)
    print(json.dumps(task.get(key), ensure_ascii=False, indent=1)[:1500])
print("### steps[0]")
print(json.dumps(task["steps"][0], ensure_ascii=False, indent=1)[:1200])
print("### deliverables[0]")
print(json.dumps(task["deliverables"][0], ensure_ascii=False, indent=1)[:800])
print("### traces")
print(json.dumps(task["traces"], ensure_ascii=False, indent=1)[:800])
print("### touches")
print(json.dumps(task.get("touches"), ensure_ascii=False)[:300])
print("### forbidden")
print(json.dumps(block["forbidden"], ensure_ascii=False, indent=1))
print("### handover")
print(json.dumps(block.get("handover"), ensure_ascii=False, indent=1)[:800])
print("### architecture.modules")
print(json.dumps(block["architecture"]["modules"], ensure_ascii=False, indent=1)[:1500])
print("### architecture keys", list(block["architecture"]))
print("### ceilings", json.dumps(block["architecture"]["ceilings"], ensure_ascii=False))
print("### entrypoints", len(block["architecture"]["entrypoints"]), "wiring", len(block["architecture"]["wiring"]))
print("### confirmation", json.dumps(block["confirmation"], ensure_ascii=False))
