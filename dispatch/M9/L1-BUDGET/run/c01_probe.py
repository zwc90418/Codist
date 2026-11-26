"""C-01 probe: measure L1 byte size and worker.prepare across all 16 M9 tasks."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema, arch_snapshot, drawing_parse, ledger_view, prd_parse, prd_registry, worker
from codist.canonical import canonical_bytes, content_hash, prd_hash
from codist.drawing_arch_pin import arch_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

AT = "2026-11-26T00:00:00Z"
NOW = datetime(2026, 11, 26, 8, 0, 0, tzinfo=timezone.utc)


def seed_workspace(root: Path, drawing: dict, prd: dict, arch: dict, task_id: str) -> None:
    def write_doc(rel: str, fence: str, block: dict) -> None:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"```{fence}\n{json.dumps(block, ensure_ascii=False)}\n```\n", encoding="utf-8")

    home = root / "isolated-home"
    home.mkdir(parents=True, exist_ok=True)
    (home / "agents.json").write_text(json.dumps({
        "defaults": [{"channel": "fake", "provider": "offline", "model": "fixture",
                      "effort": "high", "timeout_s": 1, "priority": 1}],
        "max_self_review_rounds": 3,
    }), encoding="utf-8")

    store = Ledger(root)

    def add(ev_type: str, payload: dict, obj_kind: str, obj_id: str, *, role: str = "supervisor", rev: int = 1):
        return store.append(ev_type, {"role": role, "id": "offline"},
                            {"kind": obj_kind, "id": obj_id, "rev": rev}, payload, at=AT)

    p_hash, p_rev = prd_hash(prd), prd["revision"]
    p_pin = {"id": prd["prd_id"], "rev": p_rev, "hash": p_hash}
    write_doc(f"prd/{prd['prd_id']}.md", "codist-prd", prd)
    prd_registry.artifact_path(root, prd).write_bytes(prd_registry.artifact_bytes(prd, p_hash, "d" * 64))
    add("prd.registered", {
        "prd_id": prd["prd_id"], "revision": p_rev, "prd_hash": p_hash, "digest": "d" * 64,
        "title": prd["title"], "req_count": len(prd["requirements"]), "ac_count": len(prd["acceptance"]),
        "confirmed_by": "operator", "confirmed_at": AT,
    }, "prd", prd["prd_id"], role="validator", rev=p_rev)

    a_hash, a_rev = arch_hash(arch), arch["revision"]
    a_pin = {"id": arch["arch_id"], "rev": a_rev, "hash": a_hash}
    write_doc(f"arch/{arch['arch_id']}.md", "codist-arch", arch)
    snap = arch_snapshot.snapshot_path(root, arch["arch_id"], a_rev)
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_bytes((root / f"arch/{arch['arch_id']}.md").read_bytes())
    add("arch.registered", {
        "arch_id": arch["arch_id"], "revision": a_rev, "arch_hash": a_hash, "prd": p_pin,
    }, "arch", arch["arch_id"], role="validator", rev=a_rev)

    plan = {"prd": p_pin, "arch": a_pin, "milestones": [{"id": drawing["milestone"]}],
            "requirement_milestone": {r["req_id"]: drawing["milestone"] for r in prd["requirements"]}}
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
    add("milestones.confirmed", {
        "prd_id": prd["prd_id"], "prd_rev": p_rev, "arch": a_pin, "plan_digest": content_hash(plan),
        "requirement_count": len(prd["requirements"]), "milestone_count": 1,
    }, "milestone", "PLAN", role="validator")

    drw_id, drw_rev = drawing["drawing_id"], drawing["revision"]
    write_doc(f"drawings/{drw_id}.md", "codist-drawing", drawing)
    add("drawing.validated", {
        "drawing_id": drw_id, "revision": drw_rev, "prd": drawing["prd"],
        "drawing_hash": drawing_hash(drawing), "json_hash": "c" * 64,
        "milestone": drawing["milestone"], "task_ids": [t["task_id"] for t in drawing["tasks"]],
    }, "drawing", drw_id, role="validator", rev=drw_rev)
    add("drawing.activated", {"drawing": {"id": drw_id, "rev": drw_rev}}, "drawing", drw_id, rev=drw_rev)
    for idx in range(2):
        add("review.requested", {"review_id": f"R-amb-{idx}", "dispatch_id": "legacy",
                                 "package": {}, "channels": [], "rubric": "code", "checklist": {}},
            "review", f"R-amb-{idx}")
    add("task.activated", {"task_id": task_id, "drawing_id": drw_id}, "task", f"{drw_id}/{task_id}", rev=drw_rev)


def main() -> int:
    rows = []
    for drw_id in ("DRW-0027", "DRW-0028", "DRW-0029", "DRW-0030"):
        drawing, findings = drawing_parse.parse_document((ROOT / "drawings" / f"{drw_id}.md").read_text(encoding="utf-8"))
        assert not findings, findings
        prd_pin = drawing["prd"]
        prd_block = json.loads((ROOT / "prd" / f"{prd_pin['id']}.rev{prd_pin['rev']}.json").read_bytes())["machine"]
        assert prd_hash(prd_block) == prd_pin["hash"], f"PRD pin mismatch for {drw_id}"
        arch_pin = drawing["architecture"]["arch"]
        arch_text = arch_snapshot.body_for(ROOT, arch_pin["arch_id"], arch_pin["revision"])
        assert arch_text is not None, f"missing snapshot for {arch_pin}"
        arch_block, arch_findings = arch_schema.parse(arch_text)
        assert not arch_findings, arch_findings
        expected_forbidden = sorted(set(drawing.get("forbidden", ())))
        for task in drawing["tasks"]:
            tid = task["task_id"]
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                seed_workspace(root, drawing, prd_block, arch_block, tid)
                with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                    l1_raw = ledger_view.build_tier(root, 1, now=NOW)
                    prepared = worker.prepare(root, lambda: NOW, dispatch_id=f"D-{drw_id}-{tid}", run_id=f"r-{tid}")
                    assert prepared.l1_bytes == len(l1_raw), f"{drw_id}/{tid} l1_bytes mismatch"
                    sections = {line.partition(": ")[0]: json.loads(line.partition(": ")[2])
                                for line in prepared.prompt.splitlines()
                                if line.partition(": ")[0] in ("L1", "Authority")}
                    l1_sec, auth_sec = sections["L1"], sections["Authority"]
                    assert canonical_bytes(l1_sec["active_drawing"]) == canonical_bytes({"id": drw_id, "rev": drawing["revision"]})
                    assert canonical_bytes(l1_sec["milestone"]) == canonical_bytes(drawing["milestone"])
                    assert canonical_bytes(l1_sec["pins"]) == canonical_bytes({"prd": prd_pin, "arch": arch_pin})
                    assert canonical_bytes(l1_sec["current_task"]["id"]) == canonical_bytes(tid)
                    assert canonical_bytes(l1_sec["current_task"]["state"]) == canonical_bytes("current")
                    assert canonical_bytes(auth_sec["current_task"]["task_id"]) == canonical_bytes(tid)
                    assert canonical_bytes(auth_sec["current_task"]["title"]) == canonical_bytes(task["title"])
                    assert canonical_bytes(auth_sec["forbidden"]) == canonical_bytes(expected_forbidden)
                    compacted = isinstance(l1_sec["forbidden"], dict)
                    missing = [p for p in expected_forbidden if p not in prepared.prompt]
                    assert not missing, f"{drw_id}/{tid} missing forbidden: {missing}"
                    rows.append((drw_id, drawing["revision"], tid, len(l1_raw), compacted, len(prepared.prompt.encode("utf-8"))))
    print(f"{'Task':<14} {'Rev':>3} {'L1 Bytes':>8} {'<=1024':>6} {'Compacted':>9} {'Prompt Bytes':>12}")
    print("-" * 58)
    for drw_id, rev, tid, l1_len, compacted, p_len in rows:
        ok = "YES" if l1_len <= 1024 else "NO"
        print(f"{drw_id + '/' + tid:<14} {rev:>3} {l1_len:>8} {ok:>6} {str(compacted):>9} {p_len:>12}")
    max_row = max(rows, key=lambda r: r[3])
    print("-" * 58)
    print(f"Total tasks checked: {len(rows)} | Max L1 bytes: {max_row[3]} ({max_row[0]}/{max_row[2]}) | All <= 1024: {all(r[3] <= 1024 for r in rows)}")
    return 0 if len(rows) == 16 and all(r[3] <= 1024 for r in rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
