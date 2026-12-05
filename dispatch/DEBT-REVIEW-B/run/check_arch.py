import hashlib
import json
import re

text = open("arch/ARCH-0001.md", encoding="utf-8").read()
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print(
    {
        key: block.get(key)
        for key in ("schema", "arch_id", "revision", "prd")
    }
)
print("module_count", len(block.get("modules") or []))
print("arch file bytes sha", hashlib.sha256(open("arch/ARCH-0001.md", "rb").read()).hexdigest())
print("block keys", sorted(block))

registry = json.load(open("arch/REGISTRY.json", encoding="utf-8-sig"))
entries = registry["archs"]
print("registered revisions", [(e["arch_id"], e["revision"], e.get("seq")) for e in entries])
