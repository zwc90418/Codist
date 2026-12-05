import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import arch_schema  # noqa: E402


def main() -> int:
    text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
    block, findings = arch_schema.parse(text)
    print("findings", findings)
    print("revision", block.get("revision"))
    for m in block.get("modules", []):
        if "channel" in (m.get("id") or "") or "channel" in (m.get("path_prefix") or ""):
            print(json.dumps(m, ensure_ascii=False, indent=1))
    for c in block.get("components", []) or []:
        if "channel" in json.dumps(c, ensure_ascii=False):
            print("component:", json.dumps(c, ensure_ascii=False)[:400])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
