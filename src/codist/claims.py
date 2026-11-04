"""``codist.claims``：条款覆盖门 CLI（REQ-76）。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import claims_check, claims_store, prd_parse


def _requirements(path: str) -> dict[str, list[str]]:
    block, findings = prd_parse.parse_document(Path(path).read_text(encoding="utf-8"))
    if block is None or findings:
        raise ValueError("PRD 机器块不可用；先跑 codist.prd check --stage list")
    return {
        item["req_id"]: [ref for ref in item.get("source_refs") or [] if isinstance(ref, str)]
        for item in block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.claims")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="逐条判定 + 覆盖闭包")
    check.add_argument("--prd", default="prd/PRD-0001.md")
    check.add_argument("--claims", default="reqdiscuss/codist/claims.json")
    check.add_argument("--project", default=None,
                       help="条款正文所在目录；缺省取 claims 文件的 project 字段，再退回 claims 文件父目录")
    check.add_argument("--strict", action="store_true",
                       help="条款级严判：拒 merged/waived、空/多 target、摘要漂移、未判定与 REQ 无人认领")
    check.add_argument("--json", action="store_true")
    init = sub.add_parser("init", help="按文档切出的条款生成 claims.json 骨架")
    init.add_argument("--project", default="reqdiscuss/codist")
    init.add_argument("--claims", default=None)
    init.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "init":
        directory = Path(args.project)
        target = Path(args.claims) if args.claims else directory / "claims.json"
        data = {
            "schema": claims_store.SCHEMA,
            "claims": {
                item["id"]: {"verdict": "undecided", "digest": item["digest"],
                             "anchor": item["anchor"]}
                for item in claims_store.document_claims(directory)
            },
        }
        if not args.write:
            print(f"将生成 {target}：{len(data['claims'])} 条条款；加 --write 落盘")
            return 0
        claims_store.save(target, data)
        print(f"{target}：{len(data['claims'])} 条条款，全部 undecided")
        return 0

    try:
        requirements = _requirements(args.prd)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"E_INPUT: {exc}")
        return 3
    claims_path = Path(args.claims)
    if not claims_path.is_file():
        print(f"E_CLAIM_SHAPE: {claims_path} 不存在；先跑 codist.claims init --write")
        return 2
    try:
        data = claims_store.load(claims_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"E_CLAIM_SHAPE: claims.json 不可用：{exc}")
        return 2
    if args.project:
        directory = Path(args.project)
    elif isinstance(data.get("project"), str) and data["project"].strip():
        directory = Path(data["project"])
    else:
        directory = claims_path.parent
    if not directory.is_dir():
        print(f"E_INPUT: 条款正文目录不存在：{directory}")
        return 3
    documents = claims_store.document_claims(directory)
    if args.strict:
        findings = claims_check.check_strict(data["claims"], documents, requirements)
    else:
        findings = claims_check.check(data["claims"], documents, requirements)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
            print(f"  fix: {item['fix']}")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
