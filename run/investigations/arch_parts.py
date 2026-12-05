import json
import re

fence = chr(96) * 3
text = open("arch/ARCH-0001.md", encoding="utf-8").read()
block = json.loads(re.search(fence + r"codist-arch\n(.*?)\n" + fence, text, re.S).group(1))
print("ARCH rev", block.get("revision"), "prd", block.get("prd"))
print("TOP", list(block))
for m in block["modules"]:
    if m.get("path_prefix", "").split("/")[-1] in {
        "review_schema.py", "supervisor_wake.py", "worker_prompt.py", "review_debt.py", "submit.py"}:
        print(json.dumps(m, ensure_ascii=False))
print("layers:", json.dumps(block["layers"], ensure_ascii=False)[:600])
print("components:", [c.get("id") for c in block.get("components", [])])
print("ceilings:", json.dumps(block["architecture"]["ceilings"], ensure_ascii=False) if "architecture" in block else "n/a")
