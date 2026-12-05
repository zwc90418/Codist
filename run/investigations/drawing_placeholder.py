"""Write a drawing placeholder through make_placeholder (fixed prompt template)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist.review_placeholder import make_placeholder  # noqa: E402

drawing, rev, digest, at, reason = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
doc = make_placeholder("drawing", drawing, rev, digest, reason=reason,
                       target_milestone="M9", created_by="supervisor", at=at)
path = Path(r"F:\codist") / f"reviews/{drawing}.rev{rev}.placeholder.json"
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", path.name, path.stat().st_size)
