"""Extract / locate the ARCH-0001 machine JSON block (read-only helper)."""
import json
import re
import sys

PATH = "arch/ARCH-0001.md"


def blocks(text):
    out = []
    fence = "`" * 3 + "json"
    for m in re.finditer(re.escape(fence) + r"\n(.*?)\n" + re.escape("`" * 3), text, re.S):
        out.append((m.start(1), m.end(1), m.group(1)))
    return out


def main() -> int:
    text = open(PATH, encoding="utf-8").read()
    bs = blocks(text)
    print(f"json blocks: {len(bs)}")
    for start, end, body in bs:
        try:
            doc = json.loads(body)
        except Exception as exc:  # noqa: BLE001
            print(f"  block@{start} not json: {exc}")
            continue
        print(f"  block@{start} keys={sorted(doc)[:8]} schema={doc.get('schema')} revision={doc.get('revision')}")
        if doc.get("schema", "").startswith("codist/arch"):
            print("---- machine block ----")
            print(json.dumps({k: doc[k] for k in ("schema", "arch_id", "revision", "title", "prd", "confirmation") if k in doc}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
