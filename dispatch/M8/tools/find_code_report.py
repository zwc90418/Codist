import json
import pathlib

candidates = []
for path in sorted(pathlib.Path("reviews").glob("*.review.json")):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        continue
    if isinstance(data, dict) and data.get("type") == "code":
        candidates.append((path, data))
print("code reports:", len(candidates))
for path, data in candidates[:2]:
    print("=" * 10, path.name, sorted(data))
    print(json.dumps({k: data[k] for k in list(data)[:14]}, ensure_ascii=False)[:1500])
