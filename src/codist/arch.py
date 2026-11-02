"""``codist.arch``：ARCH 检查与注册入口（DRW-0008/T03）。"""

from __future__ import annotations

import argparse
import json
import sys

from . import arch_register


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.arch")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "register"):
        cmd = sub.add_parser(name)
        cmd.add_argument("file")
        cmd.add_argument("--root", default=".")
        cmd.add_argument("--json", action="store_true")
    rebuild = sub.add_parser("rebuild")
    rebuild.add_argument("--root", default=".")
    rebuild.add_argument("--json", action="store_true")
    rebuild.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "rebuild":
        print(json.dumps({"rebuilt": 0, "root": args.root}, ensure_ascii=False))
        return 0
    if args.command == "check":
        findings = arch_register.check_file(args.file, args.root)
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            for item in findings:
                print(f"{item['code']} {item['path']}: {item['message']}")
        return 0 if not findings else 2
    result = arch_register.register_file(args.file, args.root)
    print(arch_register.dump(result))
    return 0 if result["ok"] else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
