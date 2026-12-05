"""Regenerate the historical rev41/rev42 placeholders through make_placeholder (fixed prompt template)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist.review_placeholder import make_placeholder  # noqa: E402

ROOT = Path(r"F:\codist")
rows = {
    41: ("2026-11-27T13:42:00+08:00",
         "ccf7709df83952d0c761c6ea4a9ce7bca001a7028da24e1d0000bf3d1808c131",
         "rev41 已被 rev42/rev43 取代。rev41 已评审：r1 判 fail（3 条 P1 + 1 条 P2），原报在 "
         "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md；此前由督导误建的同名 pass 收据已撤回，不作任何依据。"),
    42: ("2026-11-27T13:55:00+08:00",
         "442085f355afec584398ef44debed11cad47d555bf4e36f76738d11e393cdc18",
         "rev42 已被 rev43 取代。rev42 已评审：r2 判 fail（3 条 P1），原报在 "
         "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md；三条 P1 由 rev43 逐条纠正。"),
}
for rev, (at, digest, reason) in rows.items():
    doc = make_placeholder("prd", "PRD-0001", rev, digest, reason=reason,
                           target_milestone="M9", created_by="supervisor", at=at)
    path = ROOT / f"reviews/PRD-0001.rev{rev}.placeholder.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("rewritten:", path.name, path.stat().st_size)
