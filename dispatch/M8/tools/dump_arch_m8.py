import json
import pathlib
import re

text = pathlib.Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
print("schema", block.get("schema"), "revision", block.get("revision"))
planned = [m for m in block["modules"] if m.get("status") == "planned"]
print("planned modules:", len(planned))
for m in planned:
    print("-", m["id"], "|", m.get("component"), "|", m.get("layer"))
print("--- M8 target_state ---")
for row in block.get("target_state", []):
    if row.get("id") in {"M8", "M9"}:
        print(row["id"], row.get("statement"))
        print("  modules:", row.get("modules"))
        print("  reqs:", row.get("req_refs"))
