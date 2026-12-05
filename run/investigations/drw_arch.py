import json
import re

fence = chr(96) * 3
text = open("drawings/DRW-0028.md", encoding="utf-8").read()
b = json.loads(re.search(fence + r"codist-drawing\n(.*?)\n" + fence, text, re.S).group(1))
a = b["architecture"]
for key in ("arch", "layers", "ceilings"):
    print("###", key)
    print(json.dumps(a[key], ensure_ascii=False, indent=1)[:1600])
print("### modules")
print(json.dumps(a["modules"], ensure_ascii=False, indent=1)[:2000])
print("### forbidden_edges")
print(json.dumps(a["forbidden_edges"], ensure_ascii=False, indent=1)[:600])
print("### entrypoints", json.dumps(a["entrypoints"], ensure_ascii=False)[:400])
print("### wiring0", json.dumps(a["wiring"][:1], ensure_ascii=False)[:600])
