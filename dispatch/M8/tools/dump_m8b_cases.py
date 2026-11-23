import json
import pathlib
import re

text = pathlib.Path("prd/PRD-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
acs = {ac["ac_id"]: ac for ac in block["acceptance"]}
for ac_id in ["AC-19", "AC-20", "AC-21", "AC-23", "AC-24", "AC-25", "AC-184", "AC-185", "AC-192"]:
    ac = acs[ac_id]
    print("=" * 12, ac_id)
    print("criterion:", ac.get("criterion", "")[:200].replace("\n", " "))
    for case in (ac.get("verify") or {}).get("cases") or []:
        print("  ", case.get("id"), "|", case.get("cmd"), "| exit", case.get("expect_exit"))
