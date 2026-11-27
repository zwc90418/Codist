"""``codist.scaffold``：只出候选，不判绿（REQ-67）。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import prd_parse, scaffold_model


def _skeleton(args: argparse.Namespace) -> int:
    from . import drawing_schema, next as codist_next, review_model, teaching_cards

    root, out = Path(args.root), Path(args.out)
    try:
        ident = review_model.identify("drawing", args.drawing)
        if ident is None or not re.fullmatch(drawing_schema.DRAWING_ID_PATTERN, ident[1]):
            raise ValueError("--drawing 必须指明图纸制品，如 drawings/DRW-0001.md")
        parts = out.parts[1:] if out.anchor else out.parts
        if out.suffix != ".skeleton" or out.is_reserved() or any(":" in part for part in parts):
            raise ValueError("--out 必须是一个尚不存在的 .skeleton 文件")
        facts = codist_next.collect_facts(root)
        axes = review_model.axes(root, "drawing", args.drawing)
        draft = teaching_cards.skeleton(facts, codist_next.recommendation(facts), axes)
        text = json.dumps(draft, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        with out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    except (OSError, ValueError, codist_next.NextError, review_model.AxisError) as exc:
        print(f"E_SCAFFOLD: {exc}", file=sys.stderr)
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.scaffold")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("propose")
    cmd.add_argument("--milestone", required=True)
    cmd.add_argument("--prd", default="prd/PRD-0001.md")
    cmd.add_argument("--plan", default="docs/plan.milestones.json")
    candidate = sub.add_parser("skeleton", help="生成派发前图纸候选，不校验、不注册")
    candidate.add_argument("--drawing", required=True, help="目标图纸路径（可带 .revN）")
    candidate.add_argument("--out", required=True, help="待新建的 .skeleton 文件；填好后仅取 drawing 作为机器块")
    candidate.add_argument("--root", default=".", help="读取派发路由与已注册 PRD/ARCH 的项目根")
    args = parser.parse_args(argv)
    if args.command == "skeleton":
        return _skeleton(args)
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
