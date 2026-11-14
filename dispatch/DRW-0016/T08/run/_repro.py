"""同一输入快照下两次生成 ``codist/review@2`` 报告：长度与 sha256 对照（T08 收据）。

走的是真实写报告路径：``review._run_report``（三轴来自 ``review_model.axes``）→
``review_schema.serialize_report``（上限/排序/序列化只在那一处）。两次都读同一份
夹具字节、同一组参数、同一个注入时点，因此字节必须逐字节相同。
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from codist import review, review_schema  # noqa: E402

ARTIFACT = "tests/fixtures/review/drawing/DRW-9901.md"
ROOT = "tests/fixtures/review/drawing"
AT = "2026-11-14T18:40:00+08:00"
CHANNEL = {
    "probe": {"actual_group": {"name": "c1"}, "prompt_sha256": "a" * 64},
    "reuse": {"reused": True},
}


def main() -> int:
    argv = [
        "run", "--type", "drawing", "--artifact", ARTIFACT, "--root", ROOT,
        "--at", AT,
    ]
    bodies = []
    for _ in range(2):
        args = review.build_parser().parse_args(argv)
        document, problems = review._run_report(  # noqa: SLF001 - 收据直接核写报告路径
            args, review.artifact_digest(ARTIFACT), CHANNEL,
        )
        if problems:
            print(f"problems={problems}")
            return 1
        body = review_schema.serialize_report(document)
        if not body:
            print("serialize_report 返回空字节")
            return 1
        bodies.append(body)
        print(
            f"axes type={document['type']} mode={document['mode']} "
            f"stage={document['stage']} revision={document['input']['artifact']['rev']}"
        )
    first, second = bodies
    print(
        f"bytes={len(first)} sha256={hashlib.sha256(first).hexdigest()} "
        f"identical={first == second}"
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
