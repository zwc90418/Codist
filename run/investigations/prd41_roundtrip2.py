import json
import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
m = list(re.finditer(r"```codist-prd\n(.*?)\n```", t, re.S))
print("blocks:", len(m))
body = m[0].group(1)
obj = json.loads(body)
print("rev:", obj["revision"], "reqs:", len(obj["requirements"]), "acs:", len(obj["acceptance"]))
dumped = json.dumps(obj, ensure_ascii=False, indent=2)
print("roundtrip equal:", dumped == body, len(body), len(dumped))
if dumped != body:
    a, b = body.splitlines(), dumped.splitlines()
    print("lines", len(a), len(b))
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            print("diff at", i, repr(x[:160]), "||", repr(y[:160]))
            break
