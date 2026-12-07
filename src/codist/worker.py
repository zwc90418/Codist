"""Standard worker entry: route, dispatch, and hand terminal facts to the supervisor."""
import argparse, io, json, os, re, stat, sys, time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, suppress
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from hashlib import file_digest
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from . import (agents_config, arch_schema, arch_snapshot, channel_adapter, clock, config, doctor, drawing_parse, ledger_time_view, ledger_view,
               next as next_tool, next_model, prd_parse, review_channel, review_lenses, review_report, review_schema, worker_notifier,
               supervisor_converge, supervisor_judge, supervisor_loop, worker_prompt, worker_receipt, worker_runtime, worker_status)
from .canonical import canonical_bytes, content_hash, sha256_hex
from .codes import CODES, WORKER_CODES
from .ledger_core import DISPATCH_ENDED, DISPATCH_REQUESTED, LedgerError
from .ledger_store import Ledger
from .next_model import STAGES
from .worker_prompt import (
    WorkerError, _CONTEXT, _MISMATCH, _PLAN, _code_context as _base_code_context, _context as _base_context,
    _drawing_context, _linked, _read_block, _registered_arch, _registered_prd, _requirements, _summary,
)

_DENY, _AXES = "BLOCK_WORKER_DENYLIST", ("worker_type", "artifact_kind", "stage", "target")
_REGISTERED = {"prd.registered": ("prd", "prd_id", prd_parse.parse_document),
               "arch.registered": ("arch", "arch_id", arch_schema.parse),
               "drawing.validated": ("drawings", "drawing_id", drawing_parse.parse_document)}

class WorkerBriefDenylist:
    PREFIX, CODE = ("dispatch", "briefs"), _DENY
    @staticmethod
    def matches(parts): return len(parts) > 1 and parts[0].lower() == "dispatch" and parts[1].lower() == "briefs"

def _protected(root, events):
    paths, errors = {}, {}
    runtime = root / "run"
    def record_os_error(path, error):
        if not path.is_relative_to(runtime): errors[path] = str(error)
    def walk_error(error): record_os_error(Path(error.filename) if error.filename else root, error)
    def cannot_walk(path):
        try:
            if not _link(path): return False
            if path == root or not path.resolve(strict=True).is_relative_to(root) or path.relative_to(root).parts[0].lower() in ("ledger", "reviews", "dispatch"):
                errors[path] = "linked directory is outside the audited tree or under a protected tree"
        except OSError as exc: record_os_error(path, exc)
        except RuntimeError as exc: errors[path] = str(exc)
        return True
    if cannot_walk(root): return paths, errors
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        parent = Path(directory)
        paths.update((p, None) for n in dirs + files for p, r, c in ((parent / n, (parent / n).relative_to(root).parts, n.lower()),)
                     if (t := r[0].lower()) == "ledger" or c == "registry.json" or WorkerBriefDenylist.matches(r)
                     or (t == "reviews" and c.endswith(".placeholder.json")) or (t == "dispatch" and c == "dry-run.md"))
        dirs[:] = [name for name in dirs if not cannot_walk(parent / name)]
    for event in events:
        event_type, payload = event["type"], event["payload"]
        if event_type == "milestones.confirmed": paths[root / _PLAN] = None
        if not (contract := _REGISTERED.get(event_type)): continue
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
    if _link(path): raise ValueError("protected object is a link or reparse point")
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

def _verify(root, events, before, run_dir, *, target=None):
    after, errors = _snapshot(root, events)
    unverified = {item["path"] for item in errors}
    changes = [{"path": name, "change": "added" if name not in before else
                "deleted" if name not in after else "modified", "before": before.get(name), "after": after.get(name)}
               for name in sorted((before.keys() | after.keys()) - unverified) if before.get(name) != after.get(name)]
    ledger_append_files = {"ledger/current.jsonl", "ledger/HEAD.json"}
    if any(change["path"] in ledger_append_files for change in changes):
        try:
            if not ledger_append_files & unverified and worker_receipt.verify_ledger_append(Ledger(root), events, target, before.get("ledger/current.jsonl")):
                changes = [change for change in changes if change["path"] not in ledger_append_files]
        except (next_tool.NextError, LedgerError, OSError) as exc:
            errors.append({"path": "ledger/current.jsonl", "detail": str(exc)})
    audit = {"checked": len(before.keys() | after.keys() | unverified), "changes": changes, "errors": errors}
    name = "denylist.json"
    try:
        with (run_dir / name).open("xb") as receipt: receipt.write(canonical_bytes(audit))
    except OSError as exc:
        errors.append({"path": name, "detail": str(exc)})
        name = f"denylist-{uuid4().hex}.json"
        with (run_dir / name).open("xb") as receipt: receipt.write(canonical_bytes(audit))
    return bool(changes or errors), name

def _config(root):
    resolved = agents_config.resolve(root)
    output = io.StringIO()
    with redirect_stdout(output):
        exit_code = config.main(["read", "--root", str(root)])
    if exit_code or json.loads(output.getvalue())["config_digest"] != resolved.config_digest:
        raise WorkerError(_CONTEXT, "effective configuration failed CLI validation or changed during dispatch")
    return resolved

def _execute(group, request, status, control=None, bridge=None):
    offsets = {}
    def drain(path, *, finished=False):
        with suppress(FileNotFoundError), path.open("rb") as source:
            source.seek(offsets.get(path, 0))
            while chunk := source.read(65536):
                status.append(chunk)
                offsets[path] = source.tell()
                if not finished:
                    break
    def drain_logs(*, finished=False):
        for directory in sorted(request.log_dir.glob("channel-*")):
            for name in channel_adapter.LOG_NAMES:
                drain(directory / name, finished=finished)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool, (bridge or suppress()):
            adapter = channel_adapter.execute if control is None or group["channel"] == "fake" else channel_adapter.ChannelAdapter(runner=control.runner).execute
            future = pool.submit(adapter, group, request)
            while not future.done():
                drain_logs()
                time.sleep(0.05)
            return future.result()
    finally:
        drain_logs(finished=True)

@dataclass(frozen=True)
class PreparedRun:
    root: Path
    run_dir: Path
    run_id: str
    route: dict
    prompt: str
    group: dict | None
    config_digest: str
    l1_bytes: int
    gates: tuple
    dispatch_id: str | None
    head_hash: str | None
    exec_config_digests: tuple[str, str] | None = None
    code_commit: str | None = None

def _code_context(root, route, facts, l1):
    evidence = _base_code_context(root, route, facts, l1)
    forbidden = sorted(set(facts["active_contract"].get("forbidden", ())))
    value = l1.get("forbidden")
    ok = (isinstance(value, list) and all(type(item) is str for item in value) and value == forbidden) or (
        bool(forbidden) and isinstance(value, dict) and set(value) == {"count", "sha256"}
        and type(value["count"]) is int and value["count"] == len(forbidden) and value["sha256"] == content_hash(forbidden))
    if not ok:
        raise WorkerError(_CONTEXT, "L1 forbidden summary does not match the active drawing contract")
    return {**evidence, "forbidden": forbidden}

def _context(root, route, facts, l1):
    return _code_context(root, route, facts, l1) if route["worker_type"] == "code" else _base_context(root, route, facts, l1)

def prepare(root, now, *, dispatch_id, run_id, guidance="", dispatch_target=None, redispatch_candidate=None, pre_probe=None):
    if (dispatch_target is None) != (redispatch_candidate is None):
        raise WorkerError(doctor.PREFLIGHT_CODE, "resident redispatch requires both an explicit target and its selected row")
    args = SimpleNamespace(root=root, run_dir=root / "run" / "workers" / run_id, dispatch_target=dispatch_target, **dict.fromkeys(_AXES))
    return _prepare(args, now, dispatch_id=dispatch_id, run_id=run_id, guidance=guidance, redispatch_candidate=redispatch_candidate, pre_probe=pre_probe)

def _cooled_priorities(events, target, at):
    requests = {row["payload"]["dispatch_id"] for row in events
                if row["type"] == DISPATCH_REQUESTED and row["payload"]["target"] == target}
    return {row["payload"]["excerpt"]["cooled_priority"] for row in events
            if row["type"] == DISPATCH_ENDED and row["payload"]["dispatch_id"] in requests
            and "cooled_priority" in row["payload"]["excerpt"]
            and not ledger_time_view.elapsed_at_least(row["at"], at=at, duration=timedelta(seconds=900))}

def _dispatch_route(root, target, facts, events, *, now, candidate=None):
    path = supervisor_judge.REDISPATCH_PATH
    if not re.fullmatch(r"DRW-[0-9]+/T[0-9]+", target):
        raise WorkerError(doctor.PREFLIGHT_CODE, "--dispatch-target must have the form <DRW>/<T>")
    if candidate is None:
        try:
            raw = supervisor_loop._read_safe_bytes(root, supervisor_judge.REDISPATCH_LIST, path, code=doctor.PREFLIGHT_CODE)
        except (OSError, supervisor_loop.SupervisorLoopError) as exc:
            raise WorkerError(doctor.PREFLIGHT_CODE, f"cannot read {path} (entries and ancestors must not be links): {exc}") from exc
        if raw is None:
            raise WorkerError(doctor.PREFLIGHT_CODE, f"cannot read {path}: obtain the T03 redispatch list from the supervisor")
        try:
            candidate = supervisor_judge.redispatch_entry(raw[0], target)
        except supervisor_judge.JudgeError as exc:
            raise WorkerError(exc.code, f"{path}: {exc.detail}") from exc
    if candidate is None:
        raise WorkerError(doctor.PREFLIGHT_CODE, f"{path} has 0 entries for {target}; expected exactly one")
    if (candidate.get("drawing_id"), candidate.get("task_id")) != tuple(target.split("/")):
        raise WorkerError(doctor.PREFLIGHT_CODE, f"{path}: injected row does not match {target}")
    try:
        supervisor_judge.judge_redispatch(candidate, facts, events, now=now)
    except supervisor_judge.JudgeError as exc:
        raise WorkerError(exc.code, f"{target}: redispatch judge rejected: {exc.detail}") from exc
    supervisor_converge.ConvergenceAuthorityGate().guard_dispatch(events, target=target, now=now)
    return {"stage": "dispatch", **next_model.route_fields("dispatch", facts)}

def _prepare(args, now, *, dispatch_id=None, run_id=None, guidance="", redispatch_candidate=None, pre_probe=None):
    explicit = getattr(args, "dispatch_target", None)
    if explicit is not None and args.target is not None:
        raise WorkerError(doctor.PREFLIGHT_CODE, "--dispatch-target and --target are mutually exclusive; use only one")
    if args.stage is not None and args.stage not in STAGES:
        raise WorkerError("E_FIELD_OUT_OF_RANGE", f"unknown stage {args.stage!r}")
    root = args.root.resolve(strict=True)
    events = next_tool._events(root)
    stamp = now()
    visible = ledger_time_view.visible_prefix(events, stamp)
    facts = next_tool.collect_facts(root, events=visible)
    selection = (_dispatch_route(root, explicit, facts, visible, now=stamp, candidate=redispatch_candidate) if explicit is not None
                 else next_tool.recommendation(facts))
    route = {key: value for key, value in selection.items() if key in (*_AXES, "task_kind")}
    result = doctor.preflight(root, "worker", now=stamp)
    if not result["ok"]:
        failures = [check for check in result["checks"] if not check["ok"]]
        details = [check["detail"] for check in failures]
        if any(check["id"] == "write-set-margin" for check in failures):
            limit = result["line_limit"]
            details.append(f"preflight line_limit={limit['value']}, source={limit['source']}")
        raise WorkerError(doctor.PREFLIGHT_CODE, "; ".join(details))
    _, scan_errors = _protected(root, events)
    if scan_errors:
        raise WorkerError(_DENY, "; ".join(f"{path.relative_to(root).as_posix()}: {scan_errors[path]}" for path in sorted(scan_errors)))
    if not route["worker_type"] or any(getattr(args, key) not in (None, route[key]) for key in _AXES):
        raise WorkerError(_MISMATCH, f"expected next route {route}")
    l1 = ledger_view.build_tier(root, 1, now=stamp)
    if len(l1) > 1024:
        raise WorkerError(_CONTEXT, f"L1 exceeds the 1 KiB dispatch contract ({len(l1)} bytes)")
    l2 = ledger_view.build_tier(root, 2, now=stamp)
    after = next_tool._events(root)
    if len(after) != len(events) or (after and after[-1]["hash"] != events[-1]["hash"]):
        raise WorkerError(_CONTEXT, "ledger changed while preparing worker context")
    l1_obj = json.loads(l1)
    l1_def, l2_def = l1_obj.get("deferred"), (json.loads(l2) if l2 is not None else {}).get("deferred")
    if l1_def is not None or l2_def is not None:
        valid = (isinstance(l2_def, list) and bool(l2_def)
                 and all(isinstance(h, dict) and type(h.get("drawing_id")) is str and type(h.get("task_id")) is str for h in l2_def))
        same = valid and ((isinstance(l1_def, list) and canonical_bytes(l1_def) == canonical_bytes(l2_def)) or (
            isinstance(l1_def, dict) and set(l1_def) == {"sha256", "tasks"} and isinstance(l1_def["tasks"], list)
            and all(type(x) is str for x in l1_def["tasks"]) and l1_def["tasks"] == [f"{h['drawing_id']}/{h['task_id']}" for h in l2_def]
            and l1_def["sha256"] == content_hash(l2_def)))
        if not same:
            raise WorkerError(_CONTEXT, "L1 deferred summary does not match L2")
    evidence = _context(root, route, facts, l1_obj)
    resolved = _config(root)
    groups = resolved.worker[route["worker_type"]]
    cooled = _cooled_priorities(events, route["target"], stamp) if dispatch_id else set()
    if any(Path(group["project"]).resolve() != root for group in groups):
        raise WorkerError(_CONTEXT, "channel project must resolve to the audited root; set project to 'current'")
    def probe_group():
        return next((group for group in groups if group["priority"] not in cooled
                     and channel_adapter.probe(group).actual_index is not None), None)
    group = probe_group() if pre_probe is None else None
    run_id = run_id or uuid4().hex
    run_dir = (args.run_dir or root / ".codist" / "runs" / run_id).resolve()
    if run_dir.is_relative_to(root / "ledger") or (run_dir.is_relative_to(root) and WorkerBriefDenylist.matches(run_dir.relative_to(root).parts)) or any(Path(part) == Path("REGISTRY.json") for part in run_dir.parts):
        raise WorkerError(_DENY, "run output must be outside protected paths")
    gates = tuple(step["run"] for step in (facts.get("current_task") or {}).get("steps", ()) if step.get("run"))
    rel_dir = run_dir.relative_to(root).as_posix() if dispatch_id is not None else None
    prompt = worker_prompt.render_worker_prompt(route, l1, l2, evidence, dispatch_id=dispatch_id, run_id=run_id, rel_run_dir=rel_dir, gates=gates, guidance=guidance)
    digests = review_channel.exec_config_digests(root, resolved)
    commit = review_channel.pin_code_commit(root)
    if pre_probe is not None:
        pre_probe()
        group = probe_group()
    return PreparedRun(root, run_dir, run_id, route, prompt, group, resolved.config_digest, len(l1), gates, dispatch_id, events[-1]["hash"] if events else None, digests, commit)

gate_receipts = worker_receipt.gate_receipts

_ROUND_SUFFIX, _AUTO_REPORT = re.compile(r"[1-9][0-9]*"), re.compile(r"reviews/RV-code-[0-9a-f]{12}\.json")
def _round_report(run, *, bridge=None):
    matched, prefix = [], f"{run.dispatch_id}-r"
    for path in sorted((run.root / "reviews").glob("*.json")):
        candidate = path.relative_to(run.root).as_posix()
        try:
            if path.stat().st_size > review_schema.MAX_REPORT_BYTES: continue
            raw = review_report.read_report(run.root, candidate)
            report = json.loads(raw)
            if (report.get("schema") == review_schema.SCHEMA and report.get("type") == "code" and report["input"]["artifact"]["id"] == run.route["target"]
                    and report["rubric"]["lenses"]["dispatch_id"] == run.dispatch_id
                    and review_channel.bridge_report_allowed(run.root, run.route["target"], run.dispatch_id, getattr(run, "run_id", None), candidate, report_sha256=sha256_hex(raw), bridge=bridge)):
                at, rd, stem = report.get("at"), report["rubric"]["lenses"].get("round"), path.stem
                moment = datetime.fromisoformat(at.replace("Z", "+00:00")) if review_schema.is_offset_time(at) else None
                suffix = 1 if stem == run.dispatch_id else (int(stem[len(prefix):]) if stem.startswith(prefix) and _ROUND_SUFFIX.fullmatch(stem[len(prefix):]) else None)
                matched.append(((candidate, raw, report), moment, rd if type(rd) is int and rd >= 1 else None, suffix))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, review_lenses.LensError):
            continue
    if len(matched) <= 1: return matched[0][0] if matched else None
    pool = matched
    for index in (1, 2, 1, 3):
        if all(entry[index] is not None for entry in pool):
            latest = max(entry[index] for entry in pool)
            pool = [entry for entry in pool if entry[index] == latest]
            if len(pool) == 1: return pool[0][0]
    stamped = [e for e in pool if e[0][0] == worker_notifier.report_destination(run.dispatch_id) and e[1] is not None]
    if all(e[2] is not None for e in pool) and len(stamped) == 1 and all(_AUTO_REPORT.fullmatch(e[0][0]) and e[1] is None for e in pool if e is not stamped[0]): return stamped[0][0]
    raise WorkerError(_CONTEXT, f"cannot order @2 reports for {run.dispatch_id}: {', '.join(e[0][0] for e in pool)}")

def _release_evidence(run, requested, started, ended_at, audit, *, bridge=None):
    receipt, notes = None, []
    evidence = {"audit": sha256_hex((run.run_dir / audit).read_bytes())}
    try:
        if (matched := _round_report(run, bridge=bridge)) is None:
            return None, None, ["no @2 report binds this dispatch and task"], evidence
    except WorkerError as exc:
        return None, None, [f"{exc.code}: {exc}"], evidence
    path, raw, report = matched
    evidence["report"] = sha256_hex(raw)
    try:
        raw = worker_receipt.code_receipt(report, evidence["report"], gate_receipts(run.run_dir, run.gates), [],
                                          requested=requested, started=started, ended_at=ended_at)
        with (run.run_dir / "receipt.json").open("xb") as output:
            output.write(raw)
        receipt = (run.run_dir / "receipt.json").relative_to(run.root).as_posix()
        evidence["receipt"] = sha256_hex(raw)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        notes.append(f"submit receipt unavailable: {exc}")
    return path, receipt, notes, evidence

def execute_prepared(run, now, *, started=None, control=None):
    root, run_dir, run_id, route, prompt, group = run.root, run.run_dir, run.run_id, run.route, run.prompt, run.group
    stamp = now() if started is None else ledger_time_view.require_at(started["at"])
    events = next_tool._events(root)
    requested = None
    if started is not None:
        lifecycle = worker_runtime.dispatch_events(events, run.dispatch_id)
        requested = lifecycle.requested
        if (requested is None or lifecycle.started != started or lifecycle.ended is not None
                or requested["payload"]["target"] != route["target"]
                or requested["payload"]["runner"].get("run_id") != run_id
                or requested["payload"]["prompt"]["sha256"] != sha256_hex(prompt.encode("utf-8"))):
            raise WorkerError(_CONTEXT, "cannot verify the supervisor dispatch context")
    before, errors = _snapshot(root, events)
    if errors:
        raise WorkerError(_DENY, "; ".join(f"{issue['path']}: {issue['detail']}" for issue in errors))
    if started is None:
        run_dir.mkdir(parents=True, exist_ok=False)
    channel, model = (group["channel"], group["model"]) if group else ("none", "none")
    status = worker_status.WorkerRunStatus(run_dir, run_id=run_id, task_id=route["target"] or route["artifact_kind"],
                                          worker_type=route["worker_type"], channel=channel, model=model, now=now)
    (run_dir / "denylist-before.json").write_bytes(canonical_bytes(before))
    result, bridge = channel_adapter.ExecResult(False, "deferred", "no_available_channel"), None
    if group is not None:
        status.set_phase(worker_status.Phase.EXECUTION)
        with channel_adapter.round_temp_env(root, prefix="codist-dispatch-") as env:
            result = _execute(group, channel_adapter.ExecRequest(run_id, prompt, run_dir, env=env), status, control, bridge := review_channel.HostReview.for_run(run, now=now))
    if run_dir.resolve() != run_dir or (os.path.lexists(run_dir / "inbox") and _link(run_dir / "inbox")):
        raise WorkerError(_DENY, "run output directory or inbox was redirected")
    status.set_phase(worker_status.Phase.FINALIZING)
    reason = result.error or (result.terminal if not result.ok else "")
    states = worker_notifier.TerminalState
    deferred = result.terminal in (channel_adapter.TERMINAL_STATE_UNVERIFIABLE, "deferred")
    breached, receipt = (False, None) if deferred else _verify(root, events, before, run_dir, target=route["target"])
    if deferred:
        terminal = states.CHANNEL_DEFERRED
    elif breached:
        terminal, reason = states.FAILED, _DENY
    elif started and (pending := worker_notifier.declared_pause(run_dir, run.dispatch_id, run_id)):
        terminal = pending
    elif result.terminal in worker_notifier.PENDING_STATES:
        terminal = states(result.terminal)
    else:
        outcomes = {("timed_out", False): states.TIMED_OUT, ("succeeded", True): states.READY_TO_ACCEPT}
        terminal = outcomes.get((result.terminal, result.ok), states.FAILED)
    ended = ledger_time_view.completion_at(stamp, now()).astimezone(stamp.tzinfo)
    report_path, notes, evidence = None, (), None
    if terminal == states.READY_TO_ACCEPT:
        if started is None:
            notes = ("no supervisor dispatch identity available for report binding",)
        else:
            report_path, receipt, notes, evidence = _release_evidence(run, requested, started, ended.isoformat(), receipt, bridge=bridge)
    worker_notifier.deliver(root / "run" if started else run_dir, worker_notifier.DoneEnvelope(
        run_id, terminal, (ended.astimezone(UTC) - stamp.astimezone(UTC)).total_seconds(), receipt, report_path,
        reason or "supervisor_verify_result", run.dispatch_id, tuple(notes), evidence))
    return {"run_id": run_id, "run_dir": str(run_dir), "terminal_state": terminal, "reason": reason,
            "l1_bytes": run.l1_bytes, "config_digest": run.config_digest, "prompt_sha256": sha256_hex(prompt.encode("utf-8"))}

def _run(args, now):
    result = execute_prepared(_prepare(args, now), now)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["terminal_state"] == worker_notifier.TerminalState.READY_TO_ACCEPT else 2
def _watch(run_dir, once):
    watch, status = worker_status.StatusWatch(run_dir), None
    while True:
        update = watch.poll(max_bytes=65536)
        if update.status is not None:
            status = update.status
            print(json.dumps(asdict(status), sort_keys=True), flush=True)
        if update.appended:
            sys.stdout.buffer.write(update.appended); sys.stdout.buffer.flush()
        if once or (status and not update.appended and (run_dir / "inbox" / f"{status.run_id}.done.json").exists()):
            return
        time.sleep(0.25)

def main(argv=None, *, now=clock.utc_now) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.worker")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="dispatch the route selected by codist.next")
    run.add_argument("--root", type=Path, default=Path(".")); run.add_argument("--run-dir", type=Path, help="fresh run output directory")
    for key in _AXES:
        run.add_argument("--" + key.replace("_", "-"), help="expected value to check against codist.next")
    run.add_argument("--dispatch-target", help="dispatch a supervisor-authorized <DRW>/<T> from the redispatch list")
    commands.add_parser("status", help="read status").add_argument("--run-dir", type=Path, required=True)
    watch = commands.add_parser("watch", help="follow status and transcript")
    watch.add_argument("--run-dir", type=Path, required=True); watch.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "run": return _run(args, now)
        if args.command == "status": print(json.dumps(asdict(worker_status.read_status(args.run_dir)), sort_keys=True))
        else: _watch(args.run_dir, args.once)
        return 0
    except supervisor_converge.ConvergenceError as exc:
        print(f"{exc.code}: {exc.detail}; fix: {exc.fix}", file=sys.stderr)
        return 2
    except (OSError, KeyError, TypeError, ValueError, LedgerError, next_tool.NextError) as exc:
        code = exc.code if isinstance(exc, WorkerError) else _CONTEXT
        print(f"{code}: {exc}; fix: {(WORKER_CODES.get(code) or CODES[code]).fix}", file=sys.stderr)
        return 2 if isinstance(exc, WorkerError) else 3

if __name__ == "__main__":
    raise SystemExit(main())
