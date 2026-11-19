import hashlib, json
from pathlib import Path
p = Path(r"F:\codist\docs\MILESTONES.draft.md")
b = p.read_bytes()
print("file sha256", hashlib.sha256(b).hexdigest(), "bytes", len(b))
t = b.decode("utf-8")
f = "```codist-milestones"
i = t.index(f); j = t.index("```", i + 10)
blk = json.loads(t[i + len(f):j])
print("block keys", list(blk))
print("revision", blk.get("revision"))
print("prd", blk.get("prd"))
print("arch", blk.get("arch"))
