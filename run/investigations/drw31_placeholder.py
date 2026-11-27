"""Write the DRW-0031 rev1 placeholder through make_placeholder (fixed prompt template)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist.review_placeholder import make_placeholder  # noqa: E402

ROOT = Path(r"F:\codist")
DIGEST = "0ec3dd1e1d19679ac34032422d91a91fec67ca399f0cc9e5cfb5186f79ff31d3"
doc = make_placeholder(
    "drawing", "DRW-0031", 1, DIGEST,
    reason="rev1 首次注册，独立 repair 图（REQ-173 压栈）：修督导验收与评审 P2 债口径三处断言。"
           "评审在注册后由 worker 对 T01 实施时发起，本占位仅满足注册门。",
    target_milestone="M9", created_by="supervisor", at="2026-11-27T15:30:00+08:00")
path = ROOT / "reviews/DRW-0031.rev1.placeholder.json"
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", path.name, path.stat().st_size)
