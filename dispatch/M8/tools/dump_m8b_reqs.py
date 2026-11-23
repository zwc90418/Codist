import json
import pathlib
import re

text = pathlib.Path("prd/PRD-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
wanted = ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17", "REQ-158", "REQ-159", "REQ-166"]
acs = {ac["ac_id"]: ac for ac in block.get("acceptance", [])}
for req in block.get("requirements", []):
    if req["req_id"] not in wanted:
        continue
    print("=" * 10, req["req_id"])
    print(req["statement"][:600])
    for ac in req.get("acceptance", []):
        item = acs.get(ac, {})
        print("  ", ac, "|", str(item.get("criterion", ""))[:260])
        verify = item.get("verify") or {}
        cases = verify.get("cases") or []
        for case in cases:
            print("     case", case.get("case_id"), str(case.get("text", ""))[:160])
