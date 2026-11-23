import json
import pathlib
import re

text = pathlib.Path("prd/PRD-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
acs = {ac["ac_id"]: ac for ac in block["acceptance"]}
print(json.dumps(acs["AC-193"], ensure_ascii=False, indent=1)[:1200])
print("==== AC-18 ====")
print(json.dumps(acs["AC-18"], ensure_ascii=False, indent=1)[:2500])
