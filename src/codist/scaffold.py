"""``codist.scaffold``：只出候选，不判绿（REQ-67）。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import prd_parse, scaffold_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.scaffold")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("propose")
    cmd.add_argument("--milestone", required=True)
    cmd.add_argument("--prd", default="prd/PRD-0001.md")
    cmd.add_argument("--plan", default="docs/plan.milestones.json")
    args = parser.parse_args(argv)
    block, findings = prd_parse.parse_document(Path(args.prd).read_text(encoding="utf-8"))
    if block is None or findings:
        print(json.dumps(findings, ensure_ascii=False))
        return 2
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    try:
        draft = scaffold_model.propose(block, plan, args.milestone)
    except ValueError as exc:
        print(f"E_SCAFFOLD: {exc}")
        return 2
    print(json.dumps(draft, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
