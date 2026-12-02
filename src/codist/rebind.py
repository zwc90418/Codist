"""Plan repairs without re-running historical reviews, approvals or registrations."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from . import drawing_prd, drawing_relations, dry_run, ledger_store, plan_inputs, plan_render, prd_registry
from .canonical import prd_hash
from .drawing_codes import is_blocking
from .drawing_parse import FENCE_CLOSE, FENCE_OPEN, parse_document_bytes
from .drawing_registry import REGISTRY_PATH, load_registry
from .drawing_rituals import replace_bytes, safe_path

_PROGRESS = Path("docs/PROGRESS.md")
_PIN = "E_PRD_HASH_MISMATCH"
_DRY_RUN = "E_DRY_RUN_OPEN"
_PROGRESS_CODES = {"E_PROGRESS_STALE", "E_PROGRESS_MISSING"}
_WAIVERS = {
    "E_REVIEW_RECORD_STALE": "重评审",
    "E_PLACEHOLDER_MISSING": "重评审或补占位记录",
    "E_CONFIRMATION_MISSING": "重确认",
    "E_CONFIRMATION_STALE": "重确认",
    "E_ARCH_STALE": "重注册",
    "E_PRD_NOT_REGISTERED": "重注册",
    "E_DRY_RUN_MISSING": "重做干跑",
}


@dataclass(frozen=True)
class Change:
    path: Path
    before: bytes | None
    after: bytes


def _draft(root: Path, source: Path, events: list[dict]) -> tuple[bytes, dict]:
    rel = source.relative_to(root)
    if len(rel.parts) < 3 or rel.parts[0] != "dispatch" or source.suffix != ".md":
        raise ValueError("only separate, unconfirmed drawing candidates under dispatch may be rebound")
    raw = safe_path(root, source).read_bytes()
    block, findings = parse_document_bytes(raw)
    if not block or findings or not isinstance(owner := block.get("drawing_id"), str) or not re.fullmatch(r"DRW-[0-9]+", owner):
        raise ValueError("invalid drawing candidate")
    if type(revision := block.get("revision")) is not int or revision < 1 or rel.parts[1] != owner:
        raise ValueError("drawing candidate must match its dispatch directory and declare a revision")
    safe_path(root, root / REGISTRY_PATH)
    if any(entry.get("drawing_id") == owner and entry["revision"] >= revision for entry in load_registry(root)):
        raise ValueError("registered or orphaned drawing entries cannot be rebound")
    if any(event["type"] == "drawing.validated" and event["payload"].get("drawing_id") == owner
           and event["payload"].get("revision") >= revision for event in events):
        raise ValueError("historical drawing revisions are immutable")
    return raw, block


def _pin(root: Path, source: Path, events: list[dict]) -> Change:
    raw, block = _draft(root, source, events)
    if block.get("confirmation"):
        raise ValueError("changing the pin would invalidate the confirmation")
    pin = block.get("prd")
    if not isinstance(pin, dict) or not isinstance(pin.get("id"), str) or not re.fullmatch(r"PRD-[0-9]+", pin["id"]) or type(pin.get("rev")) is not int:
        raise ValueError("a pure pin repair requires fixed PRD id and revision")
    for target in (root / "prd" / f"{pin['id']}.md", root / "prd" / f"{pin['id']}.rev{pin['rev']}.json", root / "prd" / "REGISTRY.json"):
        safe_path(root, target)
    prd, findings = drawing_prd.read_prd_block(root, block)
    if not prd or findings:
        raise ValueError("the pinned PRD revision cannot be verified")
    old_pin = dict(pin)
    pin["hash"] = prd_hash(prd)
    for task in block["tasks"]:
        traces = task["traces"]
        if traces.get("prd") not in (old_pin, pin):
            raise ValueError("task pin is not a pure copy of the drawing pin")
        traces["prd"] = dict(pin)
    findings = []
    drawing_prd.check_prd_consistency(block, prd, events, root / "prd", prd_registry.load_registry(root), findings)
    if is_blocking(findings):
        raise ValueError("PRD body, registry, artifact and ledger do not agree on this pin")
    content = raw.decode("utf-8").splitlines(keepends=True)
    start = next(index for index, line in enumerate(content) if line.strip() == FENCE_OPEN)
    end = next(index for index in range(start + 1, len(content)) if content[index].strip() == FENCE_CLOSE)
    ending = "\r\n" if content[start].endswith("\r\n") else "\n"
    after = raw if old_pin == pin else "".join(content[:start + 1] + [json.dumps(block, ensure_ascii=False, indent=2).replace("\n", ending) + ending] + content[end:]).encode("utf-8")
    return Change(source, raw, after)


def _dry_run_switch(root: Path, source: Path, events: list[dict]) -> Change:
    _, block = _draft(root, source, events)
    path = safe_path(root, root / "dispatch" / block["drawing_id"] / "dry-run.md")
    raw = path.read_bytes()
    before = raw.decode("utf-8")
    gaps = dry_run._gaps(before)
    if not gaps or tuple(dry_run.unresolved_gaps(before, gaps)):
        raise ValueError("the dry-run has no complete disposition evidence")
    after, changed = re.subn(r"(?m)^结论：有缺口(?=\r?$)", "结论：无缺口", before)
    if changed != 1 or dry_run.reports_open_gaps(after):
        raise ValueError("the dry-run does not contain one mechanical conclusion switch")
    findings: list[dict] = []
    drawing_relations._check_dry_run(block, findings, root, path, after)
    if is_blocking(findings):
        raise ValueError("dry-run hash, timestamp or disposition evidence did not pass the registration gate")
    return Change(path, raw, after.encode("utf-8"))


def _plan(root: Path, source: Path | None, requested: list[str]) -> tuple[dict, list[Change]]:
    report = {"mechanical": [], "waiver_todo": [], "operator": []}
    changes = []
    for code in sorted(set(requested)):
        if code in _WAIVERS:
            report["waiver_todo"].append({"code": code, "reason": _WAIVERS[code]})
            continue
        try:
            if code in _PROGRESS_CODES:
                path = safe_path(root, root / _PROGRESS)
                if not path.parent.is_dir():
                    raise ValueError("missing docs directory")
                if not plan_inputs.load_events(root):
                    raise ValueError("progress requires a non-empty verified ledger")
                change = Change(path, path.read_bytes() if path.exists() else None,
                                plan_render.render(plan_inputs.derive(root)).encode("utf-8"))
            elif code in (_PIN, _DRY_RUN) and source is not None:
                if code == _DRY_RUN and _PIN in requested:
                    raise ValueError("verify dry-run evidence again after pin recomputation")
                old = ledger_store.Ledger(root).verified_events()
                change = (_pin if code == _PIN else _dry_run_switch)(root, source, old)
            else:
                raise ValueError("no mechanically verified remedy for this finding and input")
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, StopIteration) as exc:
            reason = str(exc)
            group = "waiver_todo" if code == _PIN and reason == "changing the pin would invalidate the confirmation" else "operator"
            report[group].append({"code": code, "reason": reason})
            continue
        report["mechanical"].append({"code": code, "path": change.path.relative_to(root).as_posix(),
                                      "changed": change.before != change.after})
        if change.before != change.after:
            changes.append(change)
    return report, changes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.rebind")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--apply", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--drawing", type=Path, help="separate drawing candidate relative to --root")
    parser.add_argument("--finding", action="append", required=True, help="finding code; repeat to classify several")
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        source = root / args.drawing if args.drawing else None
        report, changes = _plan(root, source, args.finding)
        if args.apply and changes:
            store = ledger_store.Ledger(root, retry_busy=True)
            if not safe_path(root, store.lock_path).is_file():
                raise ValueError("mechanical apply requires an existing ledger lock")
            with store.locked():
                report, checked = _plan(root, source, args.finding)
                if changes != checked:
                    raise ValueError("mechanical plan changed while acquiring the ledger lock; retry dry-run")
                for change in changes:
                    replace_bytes(change.path, change.after)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, ledger_store.LedgerError) as exc:
        print(f"{getattr(exc, 'code', 'E_INPUT')}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
