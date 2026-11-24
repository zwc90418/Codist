"""Check bind_inputs for PRD rev40 record against the current (LF) file."""

import io
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import review_checks  # noqa: E402

data = json.load(io.open("reviews/PRD-0001.rev40.review.json", encoding="utf-8"))
print("schema:", data.get("schema"))
print("bound sha256:", (data.get("input") or {}).get("artifact", {}).get("sha256"))
print("verdict:", data.get("verdict") or data.get("result"))
print("bind_inputs:", review_checks.bind_inputs(".", data, None))
