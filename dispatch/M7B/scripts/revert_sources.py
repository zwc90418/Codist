import subprocess
from pathlib import Path

for name in ("DRW-0008", "DRW-0016"):
    path = Path(f"drawings/{name}.md")
    raw = subprocess.check_output(["git", "show", f"HEAD:drawings/{name}.md"])
    path.write_bytes(raw)
    print(name, len(raw))
    placeholder = Path(f"reviews/{name}.rev6.placeholder.json")
    if placeholder.exists():
        placeholder.unlink()
        print("removed", placeholder)
