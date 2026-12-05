import json
from pathlib import Path
files = [p.stem for p in Path("src/codist").glob("*.py") if p.name != "__init__.py"]
t = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
f = "```codist-arch"
i = t.index(f); j = t.index("```", i + 10)
b = json.loads(t[i + len(f):j])
ex = [m["id"] for m in b["modules"] if m["status"] == "existing"]
print("py files:", len(files), "existing mapped:", len(ex), "total modules:", len(b["modules"]))
print("missing from ARCH:", sorted(set(files) - set(ex)))
print("mapped but no file:", sorted(set(ex) - set(files)))
