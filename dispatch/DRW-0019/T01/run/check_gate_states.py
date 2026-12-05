"""T01 收口门三态证据：只读四个夹具根，不跑 closure、不碰真实根。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))

from codist import review_debt  # noqa: E402

BASE = Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "review" / "p2-debt"
for name in ("p2-open", "p2-closed", "p3-prose-only", "p2-malformed", "closed"):
    root = BASE / name
    findings = review_debt.closure_gate(root)
    codes = sorted({item["code"] for item in findings})
    print(f"{name}: findings={len(findings)} codes={codes}")
    for item in findings:
        print(f"  {item['code']} {item['path']}: {item['message']}")
