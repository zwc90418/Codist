"""只读：把 impact r2 预览与已登记的 r1 做差集，确认只多出 DRW-0048。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path: Path) -> dict:
    raw = path.read_bytes()
    for encoding in ("utf-8", "utf-16", "utf-8-sig"):
        try:
            return json.loads(raw.decode(encoding))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    raise SystemExit(f"cannot decode {path}")


r1 = load(ROOT / "arch" / "impacts" / "PRD-0001.rev51__ARCH-0001.rev52.json")
r2 = load(ROOT / "dispatch" / "M10" / "impact-r2-preview.json")

out: dict[str, object] = {"revision": (r1["revision"], r2["revision"])}
for key in ("affected", "pair", "level"):
    out[key] = "SAME" if r1[key] == r2[key] else {"DIFF": True, "r1": r1[key], "r2": r2[key]}
for k in ("drawings", "tasks", "modules", "reqs", "acs"):
    a, b = set(r1["cone"]["first_order"].get(k) or ()), set(r2["cone"]["first_order"].get(k) or ())
    out[f"fo_{k}"] = {"added": sorted(b - a), "removed": sorted(a - b)}
for k in ("drawings", "tasks", "modules"):
    a, b = set(r1["cone"]["second_order"].get(k) or ()), set(r2["cone"]["second_order"].get(k) or ())
    out[f"so_{k}"] = {"added": sorted(b - a), "removed": sorted(a - b)}
out["cone_status"] = (r1["cone"]["status"], r2["cone"]["status"])
out["cone_ledger_seq"] = (r1["cone"].get("ledger_seq"), r2["cone"].get("ledger_seq"))
i1 = {json.dumps(e, sort_keys=True) for e in r1["cone"].get("inputs") or ()}
i2 = {json.dumps(e, sort_keys=True) for e in r2["cone"].get("inputs") or ()}
out["inputs_added"] = [json.loads(x) for x in sorted(i2 - i1)]
out["inputs_removed"] = [json.loads(x) for x in sorted(i1 - i2)]
out["defenses"] = len(r2["three_defenses"]["contract_break"])
out["capability_ref"] = r2.get("capability_ref")
out["source_callers_hint"] = (r1.get("source_callers_hint"), r2.get("source_callers_hint"))
print(json.dumps(out, ensure_ascii=False, indent=2))
