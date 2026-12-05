"""Compute the plan_digest for the current MILESTONES draft (read-only)."""
import io
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import milestones, canonical  # noqa: E402

text = io.open("docs/MILESTONES.draft.md", encoding="utf-8").read()
block, findings = milestones.parse_document(text)
if block is None:
    print("parse failed:", findings)
    raise SystemExit(1)
plan = milestones.plan_document(block)
print("plan_digest =", canonical.sha256_hex(canonical.canonical_bytes(plan)))
print("prd pin     =", block.get("prd"))
print("arch pin    =", block.get("arch"))
print("next_rev    =", milestones.next_rev(milestones.ledger_events()) if hasattr(milestones, "ledger_events") else "n/a")
