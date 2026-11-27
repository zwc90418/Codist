"""Diagnose how many times the preview reads P2-DEBT.json and from where (read-only)."""
import sys
import traceback
import unittest

sys.path.insert(0, "F:/codist/src")
sys.path.insert(0, "F:/codist")
from codist import review_debt  # noqa: E402

calls = []
orig = review_debt._p2_snap


def traced(root):
    stack = [f"{fr.name}:{fr.lineno}" for fr in traceback.extract_stack()[:-1]
             if "review_debt" not in fr.filename or "read_p2" in fr.name]
    calls.append(" <- ".join(reversed(stack[-6:])))
    return orig(root)


review_debt._p2_snap = traced

suite = unittest.defaultTestLoader.loadTestsFromName(
    "tests.test_supervisor_preview.Preview.test_r22_f02_preview_shares_single_p2_debt_snapshot_and_propagates_errors")
result = unittest.TextTestRunner(verbosity=0).run(suite)
print("\n_p2_snap calls:", len(calls))
seen = {}
for chain in calls:
    seen[chain] = seen.get(chain, 0) + 1
for chain, count in sorted(seen.items(), key=lambda kv: -kv[1]):
    print(f"\n[{count}x] {chain}")
