import json
from pathlib import Path
p = Path(r"F:\codist\arch\ARCH-0001.md")
t = p.read_text(encoding="utf-8")
fence = "```codist-arch"
i = t.index(fence); start = i + len(fence)
j = t.index("\n```", start)
body = t[start:j].lstrip("\n")
b = json.loads(body)
re = json.dumps(b, ensure_ascii=False, indent=2)
print("roundtrip equal:", re == body)
print("len body", len(body), "len re", len(re))
if re != body:
    for n, (x, y) in enumerate(zip(body.splitlines(), re.splitlines())):
        if x != y:
            print("first diff line", n + 1, repr(x), "->", repr(y)); break
