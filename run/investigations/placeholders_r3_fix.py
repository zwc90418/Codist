"""Make the historical rev41/rev42 placeholders say what actually happened (Astra r3 P3-3)."""
import json
from pathlib import Path

ROOT = Path(r"F:\codist")
rows = {
    "PRD-0001.rev41.placeholder.json": (
        "rev41 已被 rev42/rev43 取代。**rev41 已评审**：r1 判 fail（3 条 P1 + 1 条 P2），原报在 "
        "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md；此前由督导误建的同名 pass 收据已撤回，不作任何依据。"
    ),
    "PRD-0001.rev42.placeholder.json": (
        "rev42 已被 rev43 取代。**rev42 已评审**：r2 判 fail（3 条 P1），原报在 "
        "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md；三条 P1 由 rev43 逐条纠正。"
    ),
}
for name, reason in rows.items():
    path = ROOT / "reviews" / name
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["reason"] = reason
    doc["prompt"] = ("历史占位（该版本已被取代）：不建议据此放行；结论以原报为准，见 dispatch/M9/REVIEW-PRD41/。")
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("updated:", name, path.stat().st_size)
