"""Independent audit probes. No original files, ledgers or sessions are written.

Run with PYTHONPATH pointing to the audited tool and python -B.
Filesystem mutations are restricted to this directory; tool persistence is
replaced by in-memory sinks, explicitly identified in each probe's output.
"""
from __future__ import annotations

import copy
import importlib
import json
import os
import sys
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = Path(r"E:\codist_test")
SOURCE = Path(r"F:\codist\src\codist")


def guard(event, args):
    if event == "open":
        path, mode, flags = args
        writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        )
        if writes and isinstance(path, (str, bytes, os.PathLike)):
            target = Path(os.fsdecode(path)).resolve()
            if not target.is_relative_to(HERE) or "ledger" in target.parts:
                raise RuntimeError(f"AUDIT refused write: {target}")
    if event in {"subprocess.Popen", "os.system"}:
        raise RuntimeError(f"AUDIT refused process execution: {event}")


sys.addaudithook(guard)

from codist import (  # noqa: E402
    arch_register, arch_schema, arch_snapshot, canonical, drawing, drawing_parse,
    flow_model, milestones, next_model, prd_parse, prd_registration, prd_revision,
    sources, sources_model,
)
from codist.ledger_store import Ledger  # noqa: E402

NEXT = importlib.import_module("codist.next")


def codes(items):
    return [x["code"] for x in items]


def read_prd():
    block, findings = prd_parse.parse_document((ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8"))
    assert not findings
    return block


def read_drawing():
    block, findings = drawing_parse.parse_document((ROOT / "drawings/DRW-0001.md").read_text(encoding="utf-8"))
    assert not findings
    return block


def source_baseline():
    directory = ROOT / "reqdiscuss/codist"
    anchors = sources_model.project_anchors(directory)
    coverage = sources_model.load_coverage(directory)
    block = read_prd()
    baseline = sources._read_baseline(ROOT / sources.BASELINE_NAME)
    counts = Counter(v.get("target") for v in coverage.values() if v.get("verdict") == "prd")
    selected = next(a for a in anchors if coverage[a["id"]].get("verdict") == "prd"
                    and counts[coverage[a["id"]].get("target")] > 1)
    aid = selected["id"]
    anchors = [a for a in anchors if a["id"] != aid]
    del coverage[aid]
    for req in block["requirements"]:
        req["source_refs"] = [ref for ref in req["source_refs"] if ref != aid]
    with patch.object(sources_model, "project_anchors", return_value=anchors), \
         patch.object(sources_model, "load_coverage", return_value=coverage):
        gate = sources_model.gate_findings(ROOT, block)
    return {"deleted_anchor": aid, "standalone_baseline": codes(sources.check_baseline(baseline, anchors, coverage)),
            "registration_coverage_gate": codes(gate), "method": "in-memory source and PRD mutation; real gate_findings"}


def confirmation():
    block = read_prd()
    block["revision"] += 1
    block["requirements"][0]["statement"] += " [audit changed requirement]"
    path = HERE / "confirmation-rev2.md"
    path.write_text("```codist-prd\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
    before = path.read_bytes()
    try:
        result = prd_registration.write_confirmation(path, at="2026-11-08T00:00:00Z")
    except prd_registration.ConfirmationMismatch as exc:
        result = {"exception": type(exc).__name__, "message": str(exc)}
    return {"revision": block["revision"], "result": result, "unchanged": before == path.read_bytes()}


def milestone_prd():
    block = read_prd()
    original_hash = canonical.prd_hash(block)
    block["requirements"][0]["statement"] += " [audit unregistered change]"
    proposal, findings = milestones.parse_document((ROOT / "docs/MILESTONES.draft.md").read_text(encoding="utf-8"))
    assert not findings
    proposal["prd"]["hash"] = canonical.prd_hash(block)
    events = Ledger(ROOT).verified_events()
    return {"registered_hash": original_hash, "edited_hash": proposal["prd"]["hash"],
            "same_revision": block["revision"],
            "content_gate": codes(milestones.check(proposal, block, [r["req_id"] for r in block["requirements"]], registering=True)),
            "upstream_gate": codes(milestones.arch_gate(proposal, ROOT, events)),
            "method": "real check(registering=True) and arch_gate; no review bypass or writes"}


def bootstrap():
    original = read_drawing()
    original["milestone"] = "M2"
    results = {}
    for did in ("DRW-0002", "DRW-0003", "DRW-0004"):
        block = copy.deepcopy(original)
        block["drawing_id"] = did
        findings = []
        prd_revision.check_milestone(block, findings, ROOT)
        results[did] = codes(findings)
    return {"closed_milestones": sorted(prd_revision.closed_milestones(ROOT)),
            "same_input_except_drawing_id": results,
            "method": "real milestone checker; unrelated scope findings are retained"}


def next_states():
    facts = {"prd": {}, "arch": {}, "milestones": {},
             "drawing": {"id": "DRW-9000", "tasks": [
                 {"task_id": "T01", "depends_on": []},
                 {"task_id": "T02", "depends_on": ["T01"]}]}}
    rows = []
    for state in ("current", "blocked", "completed", "reviewing", "skipped", "accepted"):
        facts["task_states"] = {"T01": state}
        rows.append({"T01": state,
                     "domain_dependency_gate": flow_model.dependency_gate([state]),
                     "next_default": NEXT._local_action(NEXT._local_stage(facts), facts),
                     "next_preflight": next_model.unique_action(next_model.select_stage(facts), facts)})
    return rows


def plan_authority():
    original_read = Path.read_text
    target = ROOT / "docs/plan.milestones.json"
    plan = json.loads(target.read_text(encoding="utf-8"))
    events = Ledger(ROOT).verified_events()
    original_next = NEXT.collect_facts(ROOT)["milestone"]
    changed = copy.deepcopy(plan)
    changed["milestones"][0], changed["milestones"][1] = changed["milestones"][1], changed["milestones"][0]
    def overlay(path, *args, **kwargs):
        if path == target:
            return json.dumps(changed)
        return original_read(path, *args, **kwargs)
    with patch.object(Path, "read_text", overlay):
        altered_facts = NEXT.collect_facts(ROOT)
        result = next_model.preflight_document(altered_facts)
    scope_probe = read_drawing()
    scope_probe["drawing_id"] = "DRW-9000"
    foreign_req = next(req for req, owner in plan["requirement_milestone"].items() if owner == "M2")
    scope_probe["scope"]["req_refs"] = [foreign_req]
    before_scope = []
    prd_revision.check_milestone(scope_probe, before_scope, ROOT)
    changed = copy.deepcopy(plan)
    changed["requirement_milestone"][foreign_req] = "M1"
    with patch.object(Path, "read_text", overlay):
        after_scope = []
        prd_revision.check_milestone(scope_probe, after_scope, ROOT)
    return {"confirmed_payload": [e["payload"] for e in events if e["type"] == "milestones.confirmed"][-1],
            "before_current_milestone": original_next,
            "after_current_milestone": altered_facts["milestone"],
            "after_next": result,
            "scope_probe_req": foreign_req,
            "scope_gate_before": codes(before_scope), "scope_gate_after": codes(after_scope),
            "method": "two independent read overlays: swap plan order, or change one requirement owner; real events unchanged"}


def full_check():
    commits = []
    def sink(*args, **kwargs):
        commits.append("would_commit")
    # All content, signature and registration checks are real; only locking
    # (which creates a lock file) and the final write are replaced.
    with patch.object(drawing.Ledger, "locked", return_value=nullcontext()), \
         patch.object(drawing, "_commit", side_effect=sink):
        findings = drawing.check_file(ROOT / "drawings/DRW-0001.md", root=ROOT, stage="full")
    return {"findings": codes(findings), "commit_boundary": commits,
            "tests_directory_exists": (ROOT / "tests").exists(),
            "method": "real full checks, write sink, audit hook rejects subprocesses"}


def arch_race():
    # Deterministic interleaving of two successful checks before either append.
    # The actual registration function and snapshot verifier run unchanged;
    # ledger and snapshot persistence are in-memory substitutes.
    import threading
    from concurrent.futures import ThreadPoolExecutor

    path = ROOT / "arch/ARCH-0001.md"
    original_text = path.read_text(encoding="utf-8")
    first, findings = arch_register.load(path)
    assert not findings
    second = copy.deepcopy(first)
    second["confirmation"]["at"] = "2026-11-07T15:35:39Z"
    second_text = original_text.replace(first["confirmation"]["at"], second["confirmation"]["at"])
    assert arch_schema.content_digest(first) == arch_schema.content_digest(second)
    check_barrier = threading.Barrier(2)
    write_barrier = threading.Barrier(2)
    io_lock = threading.Lock()
    local = threading.local()
    events = []
    snapshots = {}
    raw_read_text, raw_read_bytes = Path.read_text, Path.read_bytes

    class MemoryLedger:
        def __init__(self, root):
            pass

        def verified_events(self):
            check_barrier.wait(timeout=10)
            return []

        def append(self, kind, actor, obj, payload):
            with io_lock:
                event = {"type": kind, "actor": actor, "object": obj, "payload": payload, "seq": len(events) + 1}
                events.append(event)
                return event

    def text_overlay(p, *args, **kwargs):
        if p == path:
            return local.text
        return raw_read_text(p, *args, **kwargs)

    def memory_snapshot(root, aid, rev, text):
        rel = arch_snapshot.snapshot_rel(aid, rev)
        with io_lock:
            snapshots[Path(root) / rel] = text.encode("utf-8")
        write_barrier.wait(timeout=10)
        return {"path": rel, "sha256": canonical.sha256_hex(text.encode("utf-8"))}

    def bytes_overlay(p):
        return snapshots[p] if p in snapshots else raw_read_bytes(p)

    def worker(text):
        local.text = text
        return arch_register.register_file(path, ROOT)

    with patch.object(arch_register, "Ledger", MemoryLedger), \
         patch.object(Path, "read_text", text_overlay), \
         patch.object(arch_snapshot, "write_snapshot", memory_snapshot), \
         patch.object(Path, "read_bytes", bytes_overlay):
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker, text) for text in (original_text, second_text)]
            results = [future.result(timeout=20) for future in futures]
        verification = [codes(arch_snapshot.verify_payload(ROOT, event["payload"])) for event in events]
    return {"registrations": [{"ok": r["ok"], "already": r.get("already")} for r in results],
            "appended_events": len(events), "snapshot_verification": verification,
            "method": "two real register_file calls with in-memory IO and deterministic race barriers; same content digest, different valid signatures"}


PROBES = {"source_baseline": source_baseline, "confirmation": confirmation,
          "milestone_prd": milestone_prd, "bootstrap": bootstrap,
          "next_states": next_states, "plan_authority": plan_authority,
          "full_check": full_check, "arch_race": arch_race}

if __name__ == "__main__":
    selected = sys.argv[1:] or list(PROBES)
    results = {}
    for name in selected:
        try:
            results[name] = PROBES[name]()
        except Exception as exc:
            results[name] = {"probe_error": type(exc).__name__, "message": str(exc)}
    rendered = json.dumps(results, ensure_ascii=False, indent=2)
    (HERE / "audit-evidence.json").write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
