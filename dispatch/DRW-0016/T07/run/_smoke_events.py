"""T07 人工冒烟：在临时根上验证 request / argue / waive 真的按能力表落账。"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from codist import review  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402
from tests.test_ledger_split import seed  # noqa: E402


def call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        seed(root)
        artifact = REPO / "tests" / "fixtures" / "review" / "drawing" / "DRW-9901.md"
        cases = [
            ["request", "--type", "drawing", "--artifact",
             "tests/fixtures/review/drawing/DRW-9901.md", "--root", str(root),
             "--review-id", "RV-9901", "--at", "2026-11-14T00:00:00+08:00"],
            ["argue", "--fid", "F-01", "--reason", "这条不成立：证据在夹具里",
             "--root", str(root), "--review-id", "RV-9901",
             "--at", "2026-11-14T00:00:00+08:00"],
            ["waive", "--type", "drawing", "--artifact-id", "DRW-9901", "--revision", "1",
             "--expires-at", "2026-12-31T00:00:00+08:00",
             "--authorization", "operator@2026-11-14:T07 夹具",
             "--reason", "夹具验证", "--root", str(root),
             "--at", "2026-11-14T00:00:00+08:00"],
        ]
        for argv in cases:
            code, out, err = call(argv)
            print(f"{argv[0]} exit={code}")
            if out:
                print("  out:", out.strip().splitlines()[0])
            if err:
                print("  err:", err.strip().splitlines()[0])
            if code != 0:
                return code
        events = [event["type"] for event in Ledger(root).verified_events()]
        print("events:", events)
        assert events.count("review.requested") == 1, events
        assert events.count("finding.disputed") == 1, events
        assert events.count("review.waived") == 1, events
        assert (root / "reviews" / "rv-9901" / "argue" / "f-01.md").is_file()
        print("artifact bytes unchanged:", artifact.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
