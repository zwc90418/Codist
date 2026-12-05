import json
import pathlib

for n in range(1, 7):
    d = pathlib.Path(f"dispatch/DRW-0023/T{n:02d}")
    reviews = sorted(d.glob("review-r*.json"), key=lambda p: int(p.stem.split("-r")[1]))
    print(f"T{n:02d}")
    for p in reviews:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            print("  ", p.name, "unparsable:", exc)
            continue
        keys = {k: data[k] for k in ("verdict", "round", "p0", "p1", "p2") if k in data}
        counts = {k: len(v) for k, v in data.items() if isinstance(v, list) and k in ("p0", "p1", "p2", "findings")}
        print("  ", p.name, keys, counts)
