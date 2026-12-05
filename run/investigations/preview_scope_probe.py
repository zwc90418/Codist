"""Second-pass diagnosis: is the P2 snapshot scope entered once per preview, and does the cache hit?"""
import sys
import unittest
import contextlib

sys.path.insert(0, "F:/codist/src")
sys.path.insert(0, "F:/codist")
from codist import ledger_close, worker_prompt, ledger_view  # noqa: E402

events = []
orig_scope = ledger_close._p2_snapshot_scope
orig_cached = ledger_close._read_p2_cached


@contextlib.contextmanager
def traced_scope():
    events.append(("scope-enter", id(ledger_close._P2_CACHE.get())))
    try:
        with orig_scope():
            events.append(("scope-inner", id(ledger_close._P2_CACHE.get())))
            yield
    finally:
        events.append("scope-exit")


def traced_cached(root):
    cache = ledger_close._P2_CACHE.get()
    hit = cache is not None and root.resolve() in cache
    events.append(("read-cached", "hit" if hit else "miss", "cache" if cache is not None else "nocache"))
    return orig_cached(root)


ledger_close._p2_snapshot_scope = traced_scope
ledger_close._read_p2_cached = traced_cached
ledger_view.ledger_close._p2_snapshot_scope = traced_scope

suite = unittest.defaultTestLoader.loadTestsFromName(
    "tests.test_supervisor_preview.Preview.test_r22_f02_preview_shares_single_p2_debt_snapshot_and_propagates_errors")
unittest.TextTestRunner(verbosity=0).run(suite)
print("\nevents:")
for row in events:
    print(" ", row)
