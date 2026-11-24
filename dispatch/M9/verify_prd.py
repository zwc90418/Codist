"""督导独立核对 PRD 当前版：只读。

用法：py -X utf8 dispatch/M9/verify_prd.py [基线快照，如 prd/PRD-0001.rev39.json]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRD = ROOT / "prd" / "PRD-0001.md"
FENCE = re.compile(r"```codist-prd\n(.*?)\n```", re.S)


def current() -> dict:
    text = PRD.read_text(encoding="utf-8")
    return json.loads(FENCE.search(text).group(1))


def snapshot(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["machine"] if isinstance(data, dict) and "machine" in data else data


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    new = current()
    print(
        f"rev={new['revision']} reqs={len(new['requirements'])} "
        f"acs={len(new['acceptance'])} max_stmt={max(len(r['statement']) for r in new['requirements'])}"
    )
    bad = []
    for ac in new["acceptance"][-10:]:
        crit = {f"c{n}" for n in re.findall(r"\bc(\d+)\b", ac["criterion"])}
        ids = {c["id"] for c in ac["verify"].get("cases", [])}
        if crit != ids:
            bad.append((ac["ac_id"], sorted(crit), sorted(ids)))
    print("criterion/cases bijective:", not bad, bad)
    if argv:
        old = snapshot(Path(argv[0]))
        o = {r["req_id"]: r for r in old["requirements"]}
        n = {r["req_id"]: r for r in new["requirements"]}
        oa = {a["ac_id"]: a for a in old["acceptance"]}
        na = {a["ac_id"]: a for a in new["acceptance"]}
        print("baseline rev:", old.get("revision"))
        print("changed REQ:", [k for k in o if o[k] != n.get(k)])
        print("changed AC:", [k for k in oa if oa[k] != na.get(k)])
        for key in ("goal", "out_of_scope", "undecided", "schema", "prd_id", "title",
                    "constraints", "glossary"):
            if key in old or key in new:
                if old.get(key) != new.get(key):
                    print(f"top-level CHANGED: {key}")
        print("top-level fields otherwise same")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
