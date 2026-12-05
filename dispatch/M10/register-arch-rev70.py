"""ARCH rev70 占位与登记。

用法：py -X utf8 dispatch/M10/register-arch-rev70.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist import arch_schema, review_placeholder  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "dispatch" / "M10" / "ARCH-0001.rev70.final.md"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    text = CAND.read_text(encoding="utf-8")
    body = text.split("```codist-arch\n", 1)[1].split("\n```", 1)[0]
    block = json.loads(body)
    digest = arch_schema.content_digest(block)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    placeholder = review_placeholder.make_placeholder(
        "arch", "ARCH-0001", 70, digest,
        reason="DRW-0056/T02 rev2：doc_snapshot/doc_delta 两个 service 模块入册；0058 已落盘模块按事实转 existing。",
        target_milestone="M10B", created_by="supervisor", at=now,
    )
    print(json.dumps({"digest": digest, "placeholder": str(review_placeholder.placeholder_path(ROOT, "ARCH-0001", 70))}, ensure_ascii=False))
    if not args.write:
        print("preview only")
        return 0
    review_placeholder.write_placeholder(ROOT, placeholder)
    print("placeholder written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
