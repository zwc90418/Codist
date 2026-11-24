"""Standard worker entry: route, dispatch, and hand terminal facts to the supervisor."""
import argparse
import io
import json
import os
import stat
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, suppress
from dataclasses import asdict
from hashlib import file_digest
from pathlib import Path
from uuid import uuid4

from . import (agents_config, arch_schema, arch_snapshot, channel_adapter, clock, config,
               drawing_parse, ledger_view, next as next_tool, prd_parse,
               sources_model, worker_notifier, worker_status)
from .canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from .codes import CODES, WORKER_CODES
from .drawing_arch_pin import arch_hash
from .ledger_core import LedgerError
from .next_model import STAGES

class WorkerError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)

_CONTEXT = "BLOCK_WORKER_CONTEXT"
_MISMATCH = "BLOCK_ROUTE_MISMATCH"
_DENY = "BLOCK_WORKER_DENYLIST"
_PLAN = "docs/plan.milestones.json"
_AXES = ("worker_type", "artifact_kind", "stage", "target")

def _read_block(path, parser):
    block, findings = parser(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise WorkerError(_CONTEXT, f"cannot read the machine block in {path.name}")
    return block

def _registered_prd(root, pin):
    path = root / "prd" / f"{pin['id']}.rev{pin['revision']}.json"
    block = json.loads(path.read_bytes())["machine"] if path.is_file() else _read_block(
        root / "prd" / f"{pin['id']}.md", prd_parse.parse_document)
    if (block.get("prd_id"), block.get("revision"), prd_hash(block)) != (pin["id"], pin["revision"], pin["hash"]):
        raise WorkerError(_CONTEXT, f"registered PRD pin does not match {path.name}")
    return block

def _registered_arch(root, pin):
    block, findings = arch_schema.parse(arch_snapshot.body_for(root, pin["id"], pin["revision"]) or "")
    if (block is None or findings or (block.get("arch_id"), block.get("revision"), arch_hash(block))
            != (pin["id"], pin["revision"], pin["hash"])):
        raise WorkerError(_CONTEXT, f"registered ARCH pin does not match {pin['id']}")
    return block

def _summary(block, keys, pin):
    return {"pin": pin, **{key: block[key] for key in keys if key in block}}

def _requirements(root, facts, prd):
    if not prd and (draft := facts.get("prd_document")):
        prd, _ = prd_parse.parse_document((root / draft).read_text(encoding="utf-8"))
        prd = prd or {}
    findings = sources_model.gate_findings(root, prd)
    outstanding = {item.get("anchor") for item in findings}
    anchors = []
    for directory in sources_model.project_dirs(root):
        coverage = sources_model.load_coverage(directory)
        ordered = sources_model.project_anchors(directory)
        for anchor, following in zip(ordered, [*ordered[1:], {}]):
            entry = coverage.get(anchor["id"])
            if anchor["id"] in outstanding or not isinstance(entry, dict) or entry.get("verdict") in (None, "pending", "to_prd"):
                text = (directory / anchor["file"]).read_text(encoding="utf-8").splitlines()
                end = following["line"] - 1 if following.get("file") == anchor["file"] else len(text)
                anchors.append(dict(anchor, body="\n".join(text[anchor["line"] - 1:end])))
    return {"anchors": anchors, "coverage_gaps": findings,
            "prd_summary": _summary(prd, ("title", "goal", "undecided"), facts["prd"])}

def _linked(prd, req_refs, ac_refs=()):
    requirements = [row for row in prd.get("requirements", ()) if row["req_id"] in req_refs]
    links = set(ac_refs) | {ref for row in requirements for ref in row.get("acceptance", ())}
    acceptance = [row for row in prd.get("acceptance", ()) if row["ac_id"] in links]
    if set(req_refs) != {row["req_id"] for row in requirements} or links != {row["ac_id"] for row in acceptance}:
        raise WorkerError(_CONTEXT, "linked REQ/AC not found in the registered PRD")
    return {"requirements": requirements, "acceptance": acceptance}

def _code_context(root, route, facts, l1):
    drawing = l1.get("active_drawing") or {}
    current = l1.get("current_task") or {}
    block, task = facts["active_contract"], facts["current_task"]
    if (current.get("state") != "current" or drawing != {"id": block["drawing_id"], "rev": block["revision"]}
            or current.get("id") != task["task_id"] or task["kind"] != route["task_kind"]):
        raise WorkerError(_MISMATCH, "next target is not the active current_task")
    pin, arch_pin = (l1["pins"][kind] for kind in ("prd", "arch"))
    prd = _registered_prd(root, {**pin, "revision": pin["rev"]})
    arch = _registered_arch(root, {"id": arch_pin["arch_id"], **arch_pin})
    traces = task["traces"]
    declarations = task["declarations"]
    paths = {row["path"] for key in ("modified", "created", "retires") for row in declarations.get(key, ())
             if "path" in row}
    paths.update(row["name"] for row in task.get("deliverables", ()) if row.get("kind") == "artifact")
    layout = block["architecture"]
    module_ids = {symbol.split("#", 1)[0] for symbol in declarations.get("authority_of", ())}
    local = [row for row in layout.get("modules", ()) if row["id"] in module_ids or any(
        name == row["path_prefix"] or name.startswith(row["path_prefix"].rstrip("/") + "/") for name in paths)]
    module_ids.update(row["id"] for row in local)
    modules = [row for row in arch["modules"] if row["id"] in module_ids]
    components = {row["component"] for row in modules}
    layers = {row["layer"] for row in modules + local}
    return {"current_task": task, **_linked(prd, traces.get("req_refs", ()), traces.get("ac_refs", ())),
            "module_constraints": {"drawing_modules": local, "arch_modules": modules,
                                   "components": [row for row in arch["components"] if row["id"] in components],
                                   "layers": [row for row in arch["layers"] if row["id"] in layers],
                                   "forbidden_edges": [row for row in layout.get("forbidden_edges", ())
                                                       if row.get("from") in layers | module_ids
                                                       or row.get("to") in layers | module_ids]}}

def _drawing_context(root, facts):
    plan = json.loads((root / _PLAN).read_bytes())
    confirmation = facts["milestones"]
    if content_hash(plan) != confirmation["plan_digest"]:
        raise WorkerError(_CONTEXT, "milestone plan no longer matches its confirmation")
    pins = {kind: {"id": plan[kind]["id"], "revision": plan[kind]["rev"], "hash": plan[kind]["hash"]}
            for kind in ("prd", "arch")}
    for kind, pin in pins.items():
        if pin != facts[kind]:
            raise WorkerError(_CONTEXT, f"stale {kind.upper()} pin in confirmed milestone plan; reconfirm the plan")
    if (confirmation["prd_id"], confirmation["prd_rev"], confirmation["arch"]) != (
            plan["prd"]["id"], plan["prd"]["rev"], plan["arch"]):
        raise WorkerError(_CONTEXT, "milestone plan pins do not match the confirmation event")
    prd = _registered_prd(root, pins["prd"])
    arch = _registered_arch(root, pins["arch"])
    milestone = facts["milestone"]
    req_refs = [key for key, value in plan["requirement_milestone"].items() if value == milestone]
    if not req_refs:
        raise WorkerError(_CONTEXT, f"confirmed plan has no PRD scope for {milestone}")
    pin = {"arch_id": arch["arch_id"], "revision": arch["revision"], "hash": pins["arch"]["hash"]}
    return {"milestone": milestone, **_linked(prd, req_refs), "module_table": arch["modules"],
            "skeleton": {"milestone": milestone, "prd": plan["prd"], "architecture": {"arch": pin},
                         "scope": {"req_refs": sorted(req_refs)}, "tasks": []}}

def _context(root, route, facts, l1):
    role = route["worker_type"]
    if role == "code":
        return _code_context(root, route, facts, l1)
    if route["artifact_kind"] == "drawing":
        return _drawing_context(root, facts)
    prd = _registered_prd(root, facts["prd"]) if facts["prd"] else {}
    if role == "requirements":
        return _requirements(root, facts, prd)
    arch = _registered_arch(root, facts["arch"]) if facts["arch"] else {}
    prd_summary = _summary(prd, ("title", "goal", "constraints", "out_of_scope"), facts["prd"])
    if role == "arch":
        working = arch or (_read_block(root / "arch" / f"{facts['arch_candidate']['id']}.md", arch_schema.parse)
                           if facts.get("arch_candidate") else None)
        return {"prd_summary": prd_summary, "current_arch": working,
                "directories": sorted(path.name for path in root.iterdir()
                                      if path.is_dir() and not path.name.startswith("."))}
    prd_summary["requirements"] = [{key: row[key] for key in ("req_id", "statement")} for row in prd["requirements"]]
    return {"prd_summary": prd_summary,
            "arch_summary": _summary(arch, ("title", "components", "target_state"), facts["arch"])}

_REGISTERED = {
    "prd.registered": ("prd", "prd_id", prd_parse.parse_document),
    "arch.registered": ("arch", "arch_id", arch_schema.parse),
    "drawing.validated": ("drawings", "drawing_id", drawing_parse.parse_document),
}

def _protected(root, events):
    paths, errors = {}, {}
    def walk_error(error):
        errors[Path(error.filename) if error.filename else root] = str(error)
    def cannot_walk(path):
        try:
            if not _link(path):
                return False
            if path == root or not path.resolve(strict=True).is_relative_to(root) or path.relative_to(root).parts[0].lower() in ("ledger", "reviews", "dispatch"):
                errors[path] = "linked directory is outside the audited tree or under a protected tree"
        except (OSError, RuntimeError) as exc:
            errors[path] = str(exc)
        return True
    if cannot_walk(root):
        return paths, errors
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        parent = Path(directory)
        paths.update((p, None) for n in dirs + files for p, t, c in ((parent / n, (parent / n).relative_to(root).parts[0].lower(), n.lower()),)
                     if t == "ledger" or c == "registry.json"
                     or (t == "reviews" and c.endswith(".placeholder.json")) or (t == "dispatch" and c == "dry-run.md"))
        dirs[:] = [name for name in dirs if not cannot_walk(parent / name)]
    for event in events:
        event_type, payload = event["type"], event["payload"]
        if event_type == "milestones.confirmed":
            paths[root / _PLAN] = None
        if not (contract := _REGISTERED.get(event_type)):
            continue
        folder, key, parser = contract
        base, name, version = root / folder, payload[key], payload["revision"]
        identity = (name, version)
        paths.setdefault(base / f"{name}.md", (key, parser, set(), False))[2].add(identity)
        archive = (arch_snapshot.snapshot_path(root, name, version) if folder == "arch"
                   else base / "archive" / f"{name}.rev{version}.md")
        paths[archive] = (key, parser, {identity}, True)
        if folder == "prd":
            paths[base / f"{name}.rev{version}.json"] = (key, None, {identity}, True)
    return paths, errors

def _link(path):
    facts = path.lstat()
    return stat.S_ISLNK(facts.st_mode) or bool(getattr(facts, "st_file_attributes", 0)
                                               & stat.FILE_ATTRIBUTE_REPARSE_POINT)

def _fingerprint(path, root, confirmation):
    for ancestor in reversed(path.relative_to(root).parents):
        if ancestor != Path(".") and _link(root / ancestor):
            raise ValueError(f"linked ancestor: {ancestor.as_posix()}")
    mode = path.lstat().st_mode
    if _link(path):
        raise ValueError("protected object is a link or reparse point")
    if stat.S_ISDIR(mode) and confirmation is None:
        return "directory"
    if not stat.S_ISREG(mode):
        raise ValueError("protected object is not a regular file")
    if path == root / _PLAN:
        return "plan:" + content_hash(json.loads(path.read_bytes()))
    if confirmation:
        key, parser, identities, fixed = confirmation
        text = path.read_text(encoding="utf-8")
        block, findings = parser(text) if parser else (json.loads(text)["machine"], [])
        if not isinstance(block, dict) or findings:
            raise ValueError("cannot decode the registered confirmation")
        if (identity := (block.get(key), block.get("revision"))) not in identities:
            if fixed:
                raise ValueError("confirmation identity does not match the registered revision")
            return None
        return "confirmation:" + content_hash([identity, {field: block[field] for field in ("confirmation",) if field in block}])
    with path.open("rb") as handle:
        return "file:" + file_digest(handle, "sha256").hexdigest()

def _snapshot(root, events):
    result = {}
    paths, errors = _protected(root, events)
    for path, confirmation in paths.items():
        try:
            if (value := _fingerprint(path, root, confirmation)) is not None:
                result[path.relative_to(root).as_posix()] = value
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
            errors[path] = str(exc)
    return result, [{"path": path.relative_to(root).as_posix(), "detail": errors[path]} for path in sorted(errors)]

def _verify(root, events, before, run_dir):
    after, errors = _snapshot(root, events)
    unverified = {item["path"] for item in errors}
    changes = [{"path": name, "change": "added" if name not in before else
                "deleted" if name not in after else "modified", "before": before.get(name), "after": after.get(name)}
               for name in sorted((before.keys() | after.keys()) - unverified) if before.get(name) != after.get(name)]
    audit = {"checked": len(before.keys() | after.keys() | unverified), "changes": changes, "errors": errors}
    name = "denylist.json"
    try:
        with (run_dir / name).open("xb") as receipt:
            receipt.write(canonical_bytes(audit))
    except OSError as exc:
        errors.append({"path": name, "detail": str(exc)})
        name = f"denylist-{uuid4().hex}.json"
        with (run_dir / name).open("xb") as receipt:
            receipt.write(canonical_bytes(audit))
    return bool(changes or errors), name

def _config(root):
    resolved = agents_config.resolve(root)
    output = io.StringIO()
    with redirect_stdout(output):
        exit_code = config.main(["read", "--root", str(root)])
    if exit_code or json.loads(output.getvalue())["config_digest"] != resolved.config_digest:
        raise WorkerError(_CONTEXT, "effective configuration failed CLI validation or changed during dispatch")
    return resolved

def _execute(group, request, status):
    offsets = {}
    def drain(path, *, finished=False):
        with suppress(FileNotFoundError), path.open("rb") as source:
            source.seek(offsets.get(path, 0))
            while chunk := source.read(65536):
                status.append(chunk)
                offsets[path] = source.tell()
                if not finished:
                    break
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(channel_adapter.execute, group, request)
        while not future.done():
            for path in sorted(request.log_dir.glob("channel-*/*std*.log")):
                drain(path)
            time.sleep(0.05)
        result = future.result()
    for path in filter(None, (result.stdout, result.stderr)):
        drain(path, finished=True)
    return result

def _run(args, now):
    if args.stage is not None and args.stage not in STAGES:
        raise WorkerError("E_FIELD_OUT_OF_RANGE", f"unknown stage {args.stage!r}")
    root = args.root.resolve(strict=True)
    facts = next_tool.collect_facts(root, events=(events := next_tool._events(root)))
    route = {key: value for key, value in next_tool.recommendation(facts).items() if key in (*_AXES, "task_kind")}
    if not route["worker_type"] or any(getattr(args, key) not in (None, route[key]) for key in _AXES):
        raise WorkerError(_MISMATCH, f"expected next route {route}")
    stamp = now()
    before, errors = _snapshot(root, events)
    if errors:
        raise WorkerError(_DENY, "; ".join(f"{issue['path']}: {issue['detail']}" for issue in errors))
    l1 = ledger_view.build_tier(root, 1, now=stamp)
    if len(l1) > 1024:
        raise WorkerError(_CONTEXT, f"L1 exceeds the 1 KiB dispatch contract ({len(l1)} bytes)")
    evidence = _context(root, route, facts, json.loads(l1))
    sections = [("Route", canonical_bytes(route)), ("L1", l1),
                ("L2", ledger_view.build_tier(root, 2, now=stamp)), ("Authority", canonical_bytes(evidence))]
    prompt = ("Follow the tool-provided route. Do not alter the ledger, registries, or registered confirmations. "
              "Do not change the current task or declare acceptance. If blocked, propose(repair | fix-only | continue).\n"
              + "".join(f"{key}: {value.decode()}\n" for key, value in sections if value is not None))
    resolved = _config(root)
    groups = resolved.worker[route["worker_type"]]
    if any(Path(group["project"]).resolve() != root for group in groups):
        raise WorkerError(_CONTEXT, "channel project must resolve to the audited root; set project to 'current'")
    group = next((group for group in groups if channel_adapter.probe(group).actual_index is not None), None)
    run_id = uuid4().hex
    run_dir = (args.run_dir or root / ".codist" / "runs" / run_id).resolve()
    if run_dir.is_relative_to(root / "ledger") or any(Path(part) == Path("REGISTRY.json") for part in run_dir.parts):
        raise WorkerError(_DENY, "run output must be outside protected paths")
    run_dir.mkdir(parents=True, exist_ok=False)
    channel, model = (group["channel"], group["model"]) if group else ("none", "none")
    status = worker_status.WorkerRunStatus(run_dir, run_id=run_id, task_id=route["target"] or route["artifact_kind"],
                                          worker_type=route["worker_type"], channel=channel, model=model, now=now)
    (run_dir / "denylist-before.json").write_bytes(canonical_bytes(before))
    result = channel_adapter.ExecResult(False, "deferred", "no_available_channel")
    if group is not None:
        status.set_phase(worker_status.Phase.EXECUTION)
        result = _execute(group, channel_adapter.ExecRequest(run_id, prompt, run_dir), status)
    if run_dir.resolve() != run_dir or (os.path.lexists(run_dir / "inbox") and _link(run_dir / "inbox")):
        raise WorkerError(_DENY, "run output directory or inbox was redirected")
    status.set_phase(worker_status.Phase.FINALIZING)
    reason = result.error or (result.terminal if not result.ok else "")
    states = worker_notifier.TerminalState
    deferred = result.terminal in (channel_adapter.TERMINAL_STATE_UNVERIFIABLE, "deferred")
    breached, receipt = (False, None) if deferred else _verify(root, events, before, run_dir)
    if deferred:
        terminal = states.CHANNEL_DEFERRED
    elif breached:
        terminal, reason = states.FAILED, _DENY
    else:
        outcomes = {("timed_out", False): states.TIMED_OUT, ("succeeded", True): states.READY_TO_ACCEPT}
        terminal = outcomes.get((result.terminal, result.ok), states.FAILED)
    worker_notifier.deliver(run_dir, worker_notifier.DoneEnvelope(
        run_id, terminal, (now() - stamp).total_seconds(), receipt, None, reason or "supervisor_verify_result"))
    print(json.dumps({"run_id": run_id, "run_dir": str(run_dir), "terminal_state": terminal, "reason": reason,
                      "l1_bytes": len(l1), "config_digest": resolved.config_digest,
                      "prompt_sha256": sha256_hex(prompt.encode("utf-8"))}, sort_keys=True))
    return 0 if terminal == states.READY_TO_ACCEPT else 2
def _watch(run_dir, once):
    watch, status = worker_status.StatusWatch(run_dir), None
    while True:
        update = watch.poll(max_bytes=65536)
        if update.status is not None:
            status = update.status
            print(json.dumps(asdict(status), sort_keys=True), flush=True)
        if update.appended:
            sys.stdout.buffer.write(update.appended)
            sys.stdout.buffer.flush()
        if once or (status and not update.appended and (run_dir / "inbox" / f"{status.run_id}.done.json").exists()):
            return
        time.sleep(0.25)

def main(argv=None, *, now=clock.utc_now) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.worker")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="dispatch the route selected by codist.next")
    run.add_argument("--root", type=Path, default=Path("."))
    run.add_argument("--run-dir", type=Path, help="fresh run output directory")
    for key in _AXES:
        run.add_argument("--" + key.replace("_", "-"), help="expected value to check against codist.next")
    commands.add_parser("status", help="read status").add_argument("--run-dir", type=Path, required=True)
    watch = commands.add_parser("watch", help="follow status and transcript")
    watch.add_argument("--run-dir", type=Path, required=True)
    watch.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return _run(args, now)
        if args.command == "status":
            print(json.dumps(asdict(worker_status.read_status(args.run_dir)), sort_keys=True))
        else:
            _watch(args.run_dir, args.once)
        return 0
    except (OSError, KeyError, TypeError, ValueError, LedgerError, next_tool.NextError) as exc:
        code = exc.code if isinstance(exc, WorkerError) else _CONTEXT
        print(f"{code}: {exc}; fix: {(WORKER_CODES.get(code) or CODES[code]).fix}", file=sys.stderr)
        return 2 if isinstance(exc, WorkerError) else 3

if __name__ == "__main__":
    raise SystemExit(main())
