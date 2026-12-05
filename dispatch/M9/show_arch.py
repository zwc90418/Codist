import json
import re
from pathlib import Path

text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print("revision", block.get("revision"))
for module in block.get("modules", []):
    print("M", module.get("id"), module.get("layer"), module.get("status"))
print("--- components ---")
for comp in block.get("components", []):
    refs = comp.get("req_refs") or []
    print("C", comp.get("id"), len(refs), refs[:6])
print("--- pending/planned ---")
for key in ("pending", "planned", "backlog"):
    if key in block:
        print(key, json.dumps(block[key], ensure_ascii=False)[:400])
