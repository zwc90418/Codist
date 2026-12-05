import json
import re
from pathlib import Path

text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print("keys", list(block))
print("revision", block.get("revision"))
print("confirmation", json.dumps(block.get("confirmation"), ensure_ascii=False)[:400])
print("prd", json.dumps(block.get("prd"), ensure_ascii=False)[:300])
print("ratchet", json.dumps(block.get("ratchet"), ensure_ascii=False)[:400])
print("prose lines before fence:", text[: match.start()].count("\n"))
print("--- baselines ---")
for path in sorted(Path("arch/ratchet-baselines").glob("*.json"))[-4:]:
    print(path.name, path.stat().st_size)
print("--- marker ---")
marker = Path("arch/ratchet-marker.json")
print(marker.exists(), marker.read_text(encoding="utf-8")[:300] if marker.exists() else "")
for candidate in ("arch/ratchet.json", "arch/ratchet-baselines/ARCH-0001.rev47.json"):
    data = json.loads(Path(candidate).read_text(encoding="utf-8"))
    print(candidate, "keys", list(data)[:6], "n", len(data))
