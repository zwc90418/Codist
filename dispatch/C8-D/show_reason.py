import json
from pathlib import Path
t = Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
f = "```codist-arch"
i = t.index(f); j = t.index("```", i + 10)
b = json.loads(t[i + len(f):j])
print(b["confirmation"]["reason"])
