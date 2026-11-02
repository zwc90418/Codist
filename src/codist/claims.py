"""``codist.claims``：条款覆盖门 CLI（REQ-76）。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import claims_check, claims_store, prd_parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.claims")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--prd", default="prd/PRD-0001.md")
    check.add_argument("--claims", default="reqdiscuss/codist/claims.json")
    check.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    block, parse_findings = prd_parse.parse_document(Path(args.prd).read_text(encoding="utf-8"))
    if block is None or parse_findings:
        print(json.dumps(parse_findings, ensure_ascii=False, indent=2))
        return 2
    claims = claims_store.load(args.claims)["claims"]
    findings = claims_check.check(claims, [item["req_id"] for item in block["requirements"]])
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
