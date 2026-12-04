"""Select and verify code delta predecessors from published reports and verified dispatches."""

from pathlib import Path
from typing import Any

from . import code_bundle, review_lenses as lenses, review_report, review_schema
from .ledger_core import DISPATCH_ENDED, DISPATCH_REQUESTED, DISPATCH_STARTED, LedgerError
from .ledger_store import Ledger


def _dispatch_order(events, task):
    launched = {event["payload"]["dispatch_id"] for event in events
                if event["type"] in (DISPATCH_STARTED, DISPATCH_ENDED)}
    requested = {event["payload"]["dispatch_id"]: event["seq"] for event in events
                 if event["type"] == DISPATCH_REQUESTED and event["payload"]["kind"] == "worker"
                 and event["payload"]["target"] == task}
    return requested, {dispatch_id: seq for dispatch_id, seq in requested.items() if dispatch_id in launched}


def _identity(document):
    section = lenses._object(document.get("input"))
    artifact = lenses._object(section.get("artifact"))
    verdict = lenses._object(lenses._object(document.get("rubric")).get("lenses"))
    return section.get("run_report"), artifact.get("id"), artifact.get("path"), verdict.get("dispatch_id"), verdict.get("round")


def _publication_index(root, task, artifact, order):
    """Index formal publications, including damaged ones still named by their candidate."""
    publications = {}
    paths = sorted((root / review_report.REPORT_DIR).glob("*.json"))
    locations = {path.relative_to(root).as_posix() for path in paths}

    def record(relative, document, coordinate=None):
        declared, target, bundle, owner, number = _identity(document)
        if (relative, task, artifact) != (declared, target, bundle) or not isinstance(owner, str) or owner not in order:
            return
        if type(number) is not int or number < 1:
            raise lenses.LensError(lenses.STALE, relative, "published report has an invalid round")
        key = owner, number
        if coordinate is None or key == coordinate:
            publications.setdefault(key, set()).add(relative)

    for relative in sorted(locations):
        try:
            raw = review_report.read_report(root, relative)
        except (OSError, lenses.LensError):
            continue
        record(relative, lenses.json_object(raw))
    for path in sorted((root / "dispatch" / task / "review-runs").glob("*/*/candidate.json")):
        owner, round_dir = path.parent.parent.name, path.parent.name
        if owner not in order or not round_dir.isascii() or not round_dir.isdecimal():
            continue
        document = lenses.json_object(review_report._publication_bytes(root, path))
        declared = _identity(document)[0]
        if isinstance(declared, str) and declared in locations:
            record(declared, document, (owner, int(round_dir)))
    return publications


def _latest_before(publications, order, limit):
    eligible = (key for key in publications if limit is None or order[key[0]] < limit)
    key = max(eligible, key=lambda item: (order[item[0]], item[1]), default=None)
    if key is None:
        return None
    paths = publications[key]
    if len(paths) != 1:
        raise lenses.LensError(lenses.STALE, "/input/prior", f"conflicting publications: {', '.join(sorted(paths))}")
    return next(iter(paths))


def _validate(document):
    problems, _ = review_report.validate_document(document)
    if problems:
        issue = problems[0]
        raise lenses.LensError(issue["code"], issue["path"], issue["message"])


def _verify_link(current, previous, path, publications, order):
    _, task, artifact, owner, number = _identity(current)
    _, prior_task, prior_artifact, prior_owner, prior_number = _identity(previous)
    if (prior_task, prior_artifact) != (task, artifact) or prior_number != number - 1:
        raise lenses.LensError(lenses.STALE, "/input/prior", "prior must be the immediately preceding round of this task")
    if prior_owner == owner:
        return
    if (owner not in order or prior_owner not in order or
            any(did == owner and rd < number for did, rd in publications) or
            path != _latest_before(publications, order, order[owner])):
        raise lenses.LensError(lenses.STALE, "/input/prior", "cross-dispatch delta skipped its required predecessor")


def _verify_run(root, document, candidate, answer, binding):
    """Verify a single persisted run with the same evidence checks used by code review."""
    run_report = document["input"].get("run_report")
    if not review_report.report_location(run_report) or not run_report.endswith(".json"):
        raise lenses.LensError(lenses.STALE, "/input/run_report", "missing formal run report")
    base = candidate.rsplit("/", 1)[0]
    read = review_report.evidence_path
    raw = read(root, f"{base}/code-bundle.json").read_bytes()
    diff = lenses.snapshot_diff(document, raw)
    snapshot = lenses.json_object(raw)
    _, task, artifact, _, _ = _identity(document)
    if (snapshot["schema"] != code_bundle.SCHEMA or
            f"{snapshot['drawing_id']}/{snapshot['task_id']}" != task or
            code_bundle.task_path(task) != artifact or snapshot["diff_hash"] != diff):
        raise lenses.LensError(lenses.STALE, "/input/artifact", "round bundle identity differs from report")
    if issues := review_report._blast_findings(document, snapshot["changed"], snapshot["declared"]):
        issue = issues[0]
        raise lenses.LensError(issue["code"], issue["path"], issue["message"])
    for path in sorted(snapshot["changed"]):
        sha = document["input"]["materials"][f"file:{path}"]
        lenses.source_bytes(read(root, f"{base}/sources/{sha}").read_bytes(), sha)
    lenses.verify_pins(document, read(root, answer["path"]).read_bytes(), binding, diff)
    probe = lenses._object(lenses._object(document["rubric"].get("run_channel")).get("probe"))
    group = lenses._object(probe.get("actual_group"))
    proof = lenses._object(document["reviewer"].get("channel"))
    if (not group or type(probe.get("actual_group_index")) is not int or
            probe["actual_group_index"] != proof.get("group_index") or
            any(group.get(key) != proof.get(key) for key in ("provider", "model"))):
        raise lenses.LensError(lenses.STALE, "/reviewer/channel", "review channel differs from probe")
    saved_raw = read(root, candidate).read_bytes()
    saved = lenses.json_object(saved_raw)
    _validate(saved)
    if (not review_report._same_run_receipt(saved, document) or
            review_report.read_report(root, run_report) != saved_raw):
        raise lenses.LensError(lenses.STALE, "/input/run_report", "formal publication differs from saved run")


def _verify_chain(root, document, publications, order):
    seen = set()
    while True:
        candidate, answer, prior, verdict = lenses.pins(document)
        if candidate in seen:
            raise lenses.LensError(lenses.STALE, "/input/prior", "cyclic review chain")
        seen.add(candidate)
        if not prior:
            if verdict["round"] != 1:
                raise lenses.LensError(lenses.STALE, "/input/prior", "round must bind its predecessor")
            review_report.verify_run_evidence(
                root, document, candidate, review_report.evidence_path(root, answer["path"]).read_bytes(), prior)
            return
        _, previous, _, binding = review_report.prior_receipt(root, prior["path"])
        _verify_link(document, previous, prior["path"], publications, order)
        _verify_run(root, document, candidate, answer, binding)
        document = previous


def select_cross_dispatch_prior(root: str | Path, spec, *,
                                explicit_path: str | None = None) -> dict[str, Any] | None:
    """Bind the latest published round preceding a new worker dispatch."""
    root = Path(root).resolve()
    task, dispatch_id = spec.target, spec.dispatch_id
    try:
        artifact = code_bundle.task_path(task)
        lenses.run_base(artifact, dispatch_id)
        requested, order = _dispatch_order(Ledger(root).verified_events(), task)
        publications = _publication_index(root, task, artifact, order)
        latest = _latest_before(publications, order, requested.get(dispatch_id))
        if explicit_path is not None and explicit_path != latest:
            raise lenses.LensError(lenses.INVALID, "/prior-review", f"latest report is {latest or '(none)'}")
        if latest is None:
            return None
        _, document, _, binding = review_report.prior_receipt(root, latest)
        declared, target, bundle, owner, number = _identity(document)
        if ((declared, target, bundle) != (latest, task, artifact) or owner not in order or
                latest not in publications.get((owner, number), ())):
            raise lenses.LensError(lenses.STALE, latest, "published report identity changed")
        _verify_chain(root, document, publications, order)
        return {**binding, "dispatch_id": owner, "round": number}
    except (OSError, LedgerError, code_bundle.BundleError, KeyError, TypeError, RecursionError) as exc:
        raise lenses.LensError(lenses.STALE, "/input/prior", str(exc)) from exc


def verify_prior_continuity(root, document, *, location, raw, expected, dispatch_id, events):
    """Check submitted code evidence, including continuity across worker dispatches."""
    if document.get("mode") != "delta":
        return review_report.check_document(
            root, document, location=location, raw=raw, blast=True, expected=expected, dispatch=dispatch_id)
    try:
        _validate(document)
        if not review_report.report_location(location):
            raise lenses.LensError("E_CAPABILITY", location, "report must be directly under reviews/")
        review_report.check_run_location(document, location)
        _, _, _, verdict = lenses.pins(document)
        if dispatch_id != verdict["dispatch_id"]:
            return [{"code": review_report.DISPATCH_MISMATCH, "path": "/rubric/lenses/dispatch_id",
                     "message": "报告不属于本次提交的派发"}]
        _, task, artifact, _, number = _identity(document)
        code_bundle.verify_bundle(root, expected[0], report_input=document["input"], expected=expected)
        _, order = _dispatch_order(events, task)
        _verify_chain(root, document, _publication_index(root, task, artifact, order), order)
        if number != review_report.latest_completed_round(root, expected[0], dispatch_id):
            raise lenses.LensError(lenses.STALE, "/rubric/lenses/round", "验收必须使用该派发最新已发布轮次")
        return []
    except (code_bundle.BundleError, lenses.LensError) as exc:
        return [review_report.evidence_finding(exc, missing_code=lenses.STALE)]
    except (OSError, KeyError, TypeError, ValueError, RecursionError) as exc:
        return [review_schema.finding(lenses.STALE, "/input", f"证据绑定无法核验：{exc}")]
