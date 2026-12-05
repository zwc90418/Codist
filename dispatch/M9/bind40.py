"""Run the golden helper's per-record logic for the PRD rev40 record (read-only)."""

import json
import sys

sys.path.insert(0, "src")
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from codist import review_checks  # noqa: E402
from tests.test_slice_digest_backfill import _independent_scope  # noqa: E402

data = json.load(open("reviews/PRD-0001.rev40.review.json", encoding="utf-8"))
art = data.get("input", {}).get("artifact", {})
print("record input.artifact:", {k: art.get(k) for k in ("kind", "id", "rev", "path", "sha256", "bytes_len")})
scope = _independent_scope(".", data)
print("scope:", None if scope is None else {k: len(v) for k, v in scope.items()})
res = review_checks.bind_inputs(".", data, scope)
print("ok:", res["ok"], "code:", res.get("code"), "stale:", res.get("stale"))
for f in res.get("findings") or []:
    print("  ", f["code"], f["path"], f["message"][:120])
