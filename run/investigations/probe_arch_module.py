import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```",
                            (ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"), re.S).group(1))
print("keys:", sorted(block))
for key in ("current_state", "target_state"):
    value = block.get(key)
    print(key, "type:", type(value).__name__)
    if isinstance(value, dict):
        print("   keys:", sorted(value))
        mods = value.get("modules")
        if isinstance(mods, list):
            print("   sample:", json.dumps(mods[:3], ensure_ascii=False)[:300])
            ids = [m for m in mods if isinstance(m, dict) and "preview" in str(m.get("id"))]
            print("   preview entries:", json.dumps(ids, ensure_ascii=False)[:400])
mods = block.get("modules")
preview = [m for m in mods if isinstance(m, dict) and "preview" in str(m.get("id"))]
print("modules[] preview:", json.dumps(preview, ensure_ascii=False)[:600])
print("modules count:", len(mods))
