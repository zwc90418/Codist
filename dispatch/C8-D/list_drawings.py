import json
from pathlib import Path
root = Path(r"F:\codist")
rows = []
for p in sorted((root / "drawings").glob("DRW-*.md")):
    t = p.read_text(encoding="utf-8")
    fence = "```codist-drawing"
    if fence not in t:
        continue
    i = t.index(fence); j = t.index("```", i + 10)
    try:
        b = json.loads(t[i + len(fence):j])
    except Exception as exc:
        rows.append((p.stem, "PARSE-FAIL", str(exc)[:30]))
        continue
    rows.append((p.stem, b.get("revision"), b.get("status"), (b.get("prd") or {}).get("rev"), (b.get("architecture") or b.get("arch") or {}).get("rev")))
for r in rows:
    print(r)
print("count:", len(rows))
