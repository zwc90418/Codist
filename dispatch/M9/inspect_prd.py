import json
import re
from pathlib import Path

raw = Path("prd/PRD-0001.md").read_text(encoding="utf-8")
m = re.search(r"```codist-prd\n(.*?)\n```", raw, re.S)
print("fence:", bool(m))
b = json.loads(m.group(1))
print("keys:", list(b.keys()))
print("schema:", b.get("schema"), "revision:", b.get("revision"))
print("confirmation:", json.dumps(b.get("confirmation"), ensure_ascii=False))
print("reqs:", len(b["requirements"]), "last:", b["requirements"][-1]["req_id"])
print("acs:", len(b["acceptance"]), "last:", b["acceptance"][-1]["ac_id"])
print("tail req:", json.dumps(b["requirements"][-1], ensure_ascii=False)[:300])
print("tail ac:", json.dumps(b["acceptance"][-1], ensure_ascii=False)[:300])
print("prose head:", raw[:400].replace("\n", " | ")[:400])
