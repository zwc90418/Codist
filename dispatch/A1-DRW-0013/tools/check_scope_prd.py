"""只读：核对本图 scope 的 8 REQ / 8 AC 在 PRD rev17 与 rev33 上是否逐字相同。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REQ_IDS = ["REQ-63", "REQ-66", "REQ-68", "REQ-78", "REQ-79", "REQ-80", "REQ-81", "REQ-89"]
AC_IDS = ["AC-82", "AC-85", "AC-87", "AC-97", "AC-98", "AC-99", "AC-100", "AC-108"]


def block_of(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    fence = "```codist-prd\n"
    start = text.index(fence) + len(fence)
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def pick(machine: dict, key: str, id_key: str, ids: list[str]) -> dict:
    index = {}
    for item in machine.get(key) or []:
        if isinstance(item, dict) and item.get(id_key) in ids:
            index[item[id_key]] = item
    return index


def main() -> None:
    old = json.loads((ROOT / "prd/PRD-0001.rev17.json").read_text(encoding="utf-8"))["machine"]
    new = block_of(ROOT / "prd/PRD-0001.md")
    req_old = pick(old, "requirements", "req_id", REQ_IDS)
    req_new = pick(new, "requirements", "req_id", REQ_IDS)
    ac_old = pick(old, "acceptance", "ac_id", AC_IDS)
    ac_new = pick(new, "acceptance", "ac_id", AC_IDS)
    ok = True
    for req_id in REQ_IDS:
        same = req_old.get(req_id) == req_new.get(req_id)
        ok = ok and same
        print("REQ", req_id, "same" if same else "DIFF")
    for ac_id in AC_IDS:
        same = ac_old.get(ac_id) == ac_new.get(ac_id)
        ok = ok and same
        print("AC ", ac_id, "same" if same else "DIFF")
    print("all_same", ok)
    print("rev17 counts", len(old.get("requirements") or []), len(old.get("acceptance") or []))
    print("rev33 counts", len(new.get("requirements") or []), len(new.get("acceptance") or []))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
