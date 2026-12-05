import json
from pathlib import Path
p = Path(r"F:\codist\arch\ARCH-0001.md")
t = p.read_text(encoding="utf-8")
f = "```codist-arch"
start = t.index(f) + len(f)
end = t.index("\n```", start)
body = t[start:end].lstrip("\n")
b = json.loads(body)
old = b["confirmation"]["reason"]
assert "clock 与两个 IO 入口模块" in old
b["confirmation"]["reason"] = old.replace("clock 与两个 IO 入口模块", "clock 等 IO 模块")
p.write_text(t[:start] + "\n" + json.dumps(b, ensure_ascii=False, indent=2) + t[end:], encoding="utf-8")
print("fixed")
