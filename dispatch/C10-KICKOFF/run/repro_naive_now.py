"""只读探针（临时根上）：复现 naive --now 在 closure.check/confirm 库边界的行为。"""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from codist import closure, ledger_store
from tests.test_milestone_close import build_root


def events(root: Path) -> list[dict]:
    return list(ledger_store.Ledger(root).events())


def run_check(root: Path, now: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = closure.check("M1", root, now=now)
    return code, out.getvalue()


def run_confirm(root: Path, now: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = closure.confirm("M1", root, now=now)
    return code, out.getvalue()


print("local tz:", datetime.now().astimezone().tzinfo, "offset:",
      datetime.now().astimezone().utcoffset())
naive = "2026-11-18T20:00:00"
aware = "2026-11-18T20:00:00+08:00"
print("fromisoformat(naive).astimezone():", datetime.fromisoformat(naive).astimezone())
print("local-date interpretation:", datetime.fromisoformat(naive).astimezone().date())
print("UTC interpretation:",
      datetime.fromisoformat(naive).replace(tzinfo=timezone.utc).astimezone().date())

for label, value in (("naive", naive), ("aware+08", aware)):
    with tempfile.TemporaryDirectory() as tmp:
        root = build_root(tmp)
        before = len(events(root))
        code, text = run_check(root, value)
        first = text.strip().splitlines()[0] if text.strip() else ""
        print(f"check  {label}: exit={code} first={first!r} events={before}->{len(events(root))}")
        code, text = run_confirm(root, value)
        first = text.strip().splitlines()[0] if text.strip() else ""
        print(f"confirm {label}: exit={code} first={first!r} events={before}->{len(events(root))}")

# 带 grant 的夹具（test_audit_impact_grant_gate 已锁：naive 被 E_IMPACT_GRANT_SHAPE 拒）
print("done")
