import json
import re

fence = chr(96) * 3
text = open("arch/ARCH-0001.md", encoding="utf-8").read()
block = json.loads(re.search(fence + r"codist-arch\n(.*?)\n" + fence, text, re.S).group(1))
print("module keys:", sorted({k for m in block["modules"] for k in m}))
want = ("review_schema", "supervisor_wake", "worker_prompt", "review_debt", "submit")
for m in block["modules"]:
    blob = json.dumps(m, ensure_ascii=False)
    if any(w in blob for w in want):
        print(blob[:400])
