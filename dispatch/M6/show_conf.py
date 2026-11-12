"""Print PRD rev30 confirmation block + confirm CLI help."""
import json
import re
import subprocess

ROOT = r"F:\codist"
text = open(ROOT + r"\prd\PRD-0001.md", encoding="utf-8").read()
m = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
data = json.loads(m.group(1))
print("schema:", data.get("schema"), "revision:", data.get("revision"))
print("confirmation:", json.dumps(data.get("confirmation"), ensure_ascii=False, indent=1))
print("keys:", list(data.keys()))
