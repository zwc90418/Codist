"""Same bind check, but with the absolute ROOT used by tests.support."""

import json
import sys

sys.path.insert(0, "src")
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from codist import review_checks  # noqa: E402
from tests.support import ROOT  # noqa: E402
from tests.test_slice_digest_backfill import _independent_scope  # noqa: E402

print("ROOT =", ROOT)
data = json.load((ROOT / "reviews" / "PRD-0001.rev40.review.json").open(encoding="utf-8"))
scope = _independent_scope(ROOT, data)
res = review_checks.bind_inputs(ROOT, data, scope)
print("ok:", res["ok"], "code:", res.get("code"), "stale:", res.get("stale"))
for f in (res.get("findings") or [])[:6]:
    print("  ", f["code"], f["path"], f["message"][:110])
