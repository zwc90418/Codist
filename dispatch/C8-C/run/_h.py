import json
from pathlib import Path
t = Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
fence = "```codist-arch"
i = t.index(fence); j = t.index("```", i+10)
b = json.loads(t[i+len(fence):j])
out = {"revision": b["revision"], "prd": b["prd"], "confirmation": b["confirmation"],
       "layers": [(l["id"], l["depends_on"]) for l in b["layers"]], "modules": len(b["modules"])}
Path(r"F:\codist\dispatch\C8-C\run\arch-head.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok")
