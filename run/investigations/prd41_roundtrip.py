import json
import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
blocks = list(re.finditer(r"```json\n(.*?)\n```", t, re.S))
print("fenced json blocks:", len(blocks))
for b in blocks:
    body = b.group(1)
    try:
        obj = json.loads(body)
    except Exception as exc:
        print("not json:", exc)
        continue
    print("len body:", len(body), "keys:", list(obj)[:8])
    dumped = json.dumps(obj, ensure_ascii=False, indent=2)
    print("roundtrip equal:", dumped == body)
    if dumped != body:
        for i, (a, c) in enumerate(zip(body.splitlines(), dumped.splitlines())):
            if a != c:
                print("first diff line", i, repr(a[:120]), "|", repr(c[:120]))
                break
        print("line counts", len(body.splitlines()), len(dumped.splitlines()))
