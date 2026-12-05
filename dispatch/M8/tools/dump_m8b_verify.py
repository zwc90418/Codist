import json
import pathlib
import re

text = pathlib.Path("prd/PRD-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
acs = {ac["ac_id"]: ac for ac in block["acceptance"]}
for ac_id in ["AC-19", "AC-20", "AC-21", "AC-23", "AC-24", "AC-25"]:
    print("=" * 12, ac_id)
    print(json.dumps(acs[ac_id].get("verify"), ensure_ascii=False)[:600])
