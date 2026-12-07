"""Input readers used by the review model."""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass, replace
from datetime import datetime
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import channel_adapter, prd_parse, review_schema, ledger_time_view
from .canonical import canonical_bytes, prd_hash

def code_handoff_issue(receipt: dict, findings: Sequence[str]) -> str | None:
    if not findings:
        return None
    review = receipt.get("review")
    if not isinstance(review, dict) or not isinstance(handoff := review.get("handoff"), list):
        return "receipt.review.handoff must be a list"
    if len(set(findings)) != len(findings):
        return "duplicate open P2 finding id"
    listed = {item.strip() for item in handoff if isinstance(item, str) and item.strip()}
    if missing := [fid for fid in findings if fid not in listed]:
        return f"receipt.review.handoff missing open P2: {', '.join(missing)}"
    return None


_PRD_ID = re.compile(r"PRD-[0-9]+\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
DOC_POLICY_SCOPE = "doc_review_effective@1"
DOC_HOST_SCOPE = "doc_review_host@1"
DOC_TYPES = frozenset({"prd", "arch", "drawing", "milestones"})
NATIVE_DOC_CHANNELS = frozenset({"codex", "agy"})
_HOST_ARTIFACT_KEYS = ("kind", "id", "rev", "sha256")
_HOST_SCOPE_KEYS = {"kind", "artifact", "provider", "model", "exec_sha256"}


@dataclass(frozen=True, slots=True)
class EffectivePolicy:
    effective_at: str
    kinds: frozenset[str] = DOC_TYPES
    trusted_source: str = ""


def requires_doc_receipt(policy: EffectivePolicy | None, *, kind: str, object_at: str | None = None) -> bool:
    """Switchover seam for T03: accepts only host-trusted EffectivePolicy, never report flags."""
    if policy is None:
        return False
    if not isinstance(policy, EffectivePolicy):
        raise TypeError("policy must be an EffectivePolicy from trusted host state")
    if not review_schema.is_offset_time(policy.effective_at):
        raise ValueError("policy.effective_at must be an offset-aware ISO-8601 timestamp")
    if kind not in policy.kinds:
        return False
    if not review_schema.is_offset_time(object_at):
        return True
    return ledger_time_view.is_at_or_before(policy.effective_at, object_at)


def _host_artifact_shape(artifact):
    return (
        isinstance(artifact, Mapping)
        and isinstance(artifact.get("kind"), str) and artifact["kind"] in review_schema.TYPES and artifact["kind"] != "code"
        and isinstance(artifact.get("id"), str) and bool(artifact["id"].strip())
        and type(artifact.get("rev")) is int and artifact["rev"] > 0
        and isinstance(artifact.get("sha256"), str) and bool(_HEX64.fullmatch(artifact["sha256"]))
    )


def _document_overrides(events):
    for event in events:
        if event["type"] != "operator.override" or event["actor"]["role"] != "supervisor":
            continue
        scope = event["payload"].get("scope")
        if isinstance(scope, dict) and review_schema.is_offset_time(event["at"]):
            yield event["at"], scope


def _document_host_binding(events, artifact, cutoff, exec_sha256):
    if not _host_artifact_shape(artifact):
        return None, None
    executions, authors = set(), set()
    for at, scope in _document_overrides(events):
        if scope.get("kind") != DOC_HOST_SCOPE or scope.keys() - _HOST_SCOPE_KEYS:
            continue
        if ledger_time_view.is_before(cutoff, at):
            continue
        binding = scope.get("artifact")
        if not _host_artifact_shape(binding):
            continue
        if any(binding[k] != artifact[k] for k in _HOST_ARTIFACT_KEYS):
            continue
        provider, model = scope.get("provider"), scope.get("model")
        if not all(isinstance(value, str) and value.strip() for value in (provider, model)):
            continue
        digest = scope.get("exec_sha256")
        if "exec_sha256" in scope and (not isinstance(digest, str) or not _HEX64.fullmatch(digest)):
            continue
        authors.add((provider.strip().casefold(), model.strip().casefold()))
        if digest is not None:
            executions.add(digest)
    author = dict(zip(("provider", "model"), next(iter(authors)))) if len(authors) == 1 else None
    return author, exec_sha256 if isinstance(exec_sha256, str) and exec_sha256 in executions else None


@dataclass(frozen=True, slots=True)
class DocumentReceiptPolicy:
    applies: bool
    required: bool
    require_native: bool
    need_exec: bool
    trusted_exec: str | None
    author: Mapping[str, Any] | None


def resolve_document_policy(
    events: Sequence[Mapping[str, Any]], artifact: Mapping[str, Any], object_at: str | None,
    caller_trusted_exec: str | None = None, caller_author: Mapping[str, Any] | None = None, *,
    claimed_exec: Any = None, policy: EffectivePolicy | None = None,
) -> DocumentReceiptPolicy:
    """生效与否只看对象时点。绑定来源只看生效与否。

    时点不可判定时按‘已生效但无法证明’处理：一律 stale，绝不采信调用方绑定。
    """
    effective_at = min((at for at, scope in _document_overrides(events) if scope == {"kind": DOC_POLICY_SCOPE}),
                       key=datetime.fromisoformat, default=None)
    ledger_policy = EffectivePolicy(effective_at) if effective_at else None
    kind = str(artifact.get("kind") or "")
    ledger_required = requires_doc_receipt(ledger_policy, kind=kind, object_at=object_at)
    applies = ledger_required
    required = ledger_required or requires_doc_receipt(policy, kind=kind, object_at=object_at)
    if applies:
        author, trusted_exec = None, None
        if review_schema.is_offset_time(object_at):
            author, trusted_exec = _document_host_binding(events, artifact, datetime.fromisoformat(object_at), claimed_exec)
    else:
        author, trusted_exec = caller_author, caller_trusted_exec
    need_exec = required or trusted_exec is not None or author is not None
    return DocumentReceiptPolicy(applies, required, required, need_exec, trusted_exec, author)


def document_review_effective(events, *, kind: str, at: str | None) -> bool:
    """Apply the ledger document policy to the candidate registration time."""
    return resolve_document_policy(events, {"kind": kind}, at).required


def _prior_registration_at(events, artifact):
    """Use the previous object's verified registration time for the cutover."""
    if not _host_artifact_shape(artifact):
        return None
    kind = artifact["kind"]
    event_type = {"drawing": "drawing.validated", "milestones": "milestones.confirmed"}.get(kind, f"{kind}.registered")
    object_id = "PLAN" if kind == "milestones" else artifact["id"]
    object_kind = "milestone" if kind == "milestones" else kind
    identity = {"kind": object_kind, "id": object_id, "rev": artifact["rev"]}
    for event in events:
        if event["type"] == event_type and event["object"] == identity:
            return event["at"]
    return None


def prior_document_policy(events, artifact, report, caller_trusted_exec=None, caller_author=None):
    """Use the registered predecessor's time; the report only supplies the claimed digest."""
    ref = report["input"].get("doc_receipt")
    claimed_exec = ref.get("exec_sha256") if isinstance(ref, Mapping) else None
    return resolve_document_policy(events, artifact, _prior_registration_at(events, artifact),
                                   caller_trusted_exec, caller_author, claimed_exec=claimed_exec)


def prior_document_loader(root):
    """Find a trusted predecessor and retain independently pinned earlier links for T02 replay."""
    def read(path):
        file = _safe_repo_file(root, path)
        if file is None or file.stat().st_nlink != 1:
            raise OSError(f"unsafe or missing review evidence: {path}")
        return file.read_bytes()

    def load(events, artifact, revisions):
        chain = {}
        for revision in revisions:
            try:
                report = json.loads(read(f"reviews/{artifact['id']}.rev{revision}.review.json"))
                obj = report["input"]["artifact"]
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if not isinstance(obj, dict) or any(obj.get(key) != artifact[key] for key in ("kind", "id")) or obj.get("rev") != revision:
                continue
            resolved = prior_document_policy(events, obj, report)
            if resolved.author and resolved.trusted_exec:
                chain[revision] = {"report": report, "file_reader": read}
        return chain

    return load


def prior_claim(chain, revision):
    entry = chain.get(revision)
    if entry is None:
        return None, None, "unsupplied", None, None, None
    return (entry["report"], revision, "rejected", entry["file_reader"],
            entry.get("trusted_exec_sha256"), entry.get("author_channel"))


def merge_direct_claim(direct: Mapping[str, Any], chained: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """同一版本由直接前报与链节点分别给出的单侧字段归并（双侧矛盾列出）。"""
    merged, conflicts = dict(direct), []
    try:
        same_report = canonical_bytes(direct["report"]) == canonical_bytes(chained["report"])
    except (KeyError, TypeError, ValueError, RecursionError):
        same_report = False
    if not same_report:
        conflicts.append("report")
    if direct.get("file_reader") is None and "file_reader" in chained:
        merged["file_reader"] = chained["file_reader"]
    for key, label in (("raw", "显式 raw"), ("facts", "facts")):
        left, right = direct.get(key), chained.get(key)
        if left is None and right is not None:
            merged[key] = right
        elif left is not None and right is not None and left != right:
            conflicts.append(label)
    for key in ("trusted_exec_sha256", "author_channel"):
        if key in chained and direct.get(key) != chained[key]:
            conflicts.append(key)
    return merged, conflicts


def document_replay_options(root, artifact, raw, build_inputs, prior_loader):
    """Recompute current-vs-inherited scope from registered history before replay."""
    inputs = build_inputs(root, artifact["kind"], artifact["path"], raw, prior_loader=prior_loader)
    if inputs["ok"] is not True:
        return {}, inputs
    return {
        "expected_inherited": inputs.get("inherited", {}),
        "expected_missing": inputs.get("delta_missing", {}),
        "expected_facts": inputs.get("machine_facts"),
    }, None


def execute_document(group, request):
    """Trust the native fresh-session launcher and its request-bound terminal receipt."""
    if group["channel"] not in NATIVE_DOC_CHANNELS or group.get("read_only") is not True or request.read_only is not True:
        return channel_adapter.ExecResult(False, "rejected", "readonly_policy_unverified")
    if group["channel"] == "agy" and group["provider"] != "google":
        return channel_adapter.ExecResult(False, "rejected", "provider_unverified")
    result = channel_adapter.execute(group, request)
    if result.ok and (result.exit_code != 0 or result.session_terminal != "succeeded" or not _HEX64.fullmatch(result.receipt_hash)):
        return replace(result, ok=False, terminal="failed", error="session_proof_unverified")
    return result


def document_failures(result, channel, findings, *, schema):
    """Publish failed attempts with their own reasons, plus the overall failure if any."""
    receipt = result.receipt
    attempts = [row for row in receipt.get("exits", ()) if not row["ok"]]
    if findings:
        attempts.append(None)
    if not attempts:
        return {}
    token = uuid4().hex
    files = {}
    for index, attempt in enumerate(attempts, 1):
        problems = findings
        if attempt is not None:
            message = attempt["reason"] or attempt["error"] or attempt["terminal"]
            problems = [review_schema.finding("E_FIELD_MISSING", f"/shards/{attempt['shard_index']}", message)]
        report = {"schema": schema, "type": receipt.get("type"),
                  "verdict": "fail", "artifact": receipt.get("artifact"), "attempt": attempt,
                  "at": result.report.get("at") or (result.failure_report or {}).get("at"),
                  "reviewer": {"independence_declared": False},
                  "findings": problems, "rubric": {"run_channel": channel}}
        files[f"reviews/attempts/{token}.{index:03d}.fail.json"] = canonical_bytes(report) + b"\n"
    return files


def _artifact_path(root: str | Path, artifact: str) -> Path:
    path = Path(artifact)
    return path if path.is_absolute() else Path(root) / path


def read_draft_text(root: str | Path, artifact: str) -> str:
    return _artifact_path(root, artifact).read_text(encoding="utf-8")


def _is_reparse_link(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        return os.name == "nt" and bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _safe_repo_file(root: Path, relative: str) -> Path | None:
    resolved_root = root.resolve()
    path = resolved_root / relative
    if not path.is_relative_to(resolved_root) or ".." in path.parts:
        return None
    if any(_is_reparse_link(item) for item in (path, *path.parents) if item.is_relative_to(resolved_root)):
        return None
    try:
        if not path.is_file() or not path.resolve().is_relative_to(resolved_root):
            return None
    except (OSError, RuntimeError):
        return None
    return path


def _read_prd_block(root: Path, prd_id: str, prd_rev: Any, expected_hash: str) -> Mapping[str, Any] | None:
    if not isinstance(prd_id, str) or not _PRD_ID.fullmatch(prd_id):
        return None
    if type(prd_rev) is not int or prd_rev < 1:
        return None
    if not isinstance(expected_hash, str) or not _HEX64.fullmatch(expected_hash):
        return None
    candidates = ((f"prd/{prd_id}.rev{prd_rev}.json", True), (f"prd/{prd_id}.md", False))
    for relative, is_json in candidates:
        path = _safe_repo_file(root, relative)
        if path is None:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if is_json:
            try:
                data = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            if not isinstance(data, dict):
                continue
            if "prd_hash" in data and data["prd_hash"] != expected_hash:
                continue
            block = data.get("machine") if isinstance(data.get("machine"), dict) else data
        else:
            try:
                block, findings = prd_parse.parse_document(raw)
            except (TypeError, ValueError):
                continue
            if not isinstance(block, dict) or findings:
                continue
        if block.get("prd_id") != prd_id or type(block.get("revision")) is not int or block["revision"] != prd_rev:
            continue
        try:
            if prd_hash(block) != expected_hash:
                continue
        except (TypeError, ValueError, RecursionError):
            continue
        return block
    return None


def trace_anchors(root: str | Path, traces: Any, drawing: Any = None) -> tuple[str, ...]:
    """Resolve verified PRD source_refs anchors bound to drawing.prd; return () on any miss, mismatch, or bad shape."""
    if not isinstance(traces, Mapping) or not isinstance(drawing, Mapping):
        return ()
    raw_reqs = traces.get("req_refs")
    if not isinstance(raw_reqs, list) or not raw_reqs or any(not isinstance(item, str) or not item.strip() for item in raw_reqs):
        return ()
    req_refs = {item.strip() for item in raw_reqs}
    drawing_prd = drawing.get("prd")
    if not isinstance(drawing_prd, Mapping) or type(drawing_prd.get("rev")) is not int or drawing_prd["rev"] < 1:
        return ()
    if "prd" in traces:
        trace_prd = traces["prd"]
        if not isinstance(trace_prd, Mapping) or any(
            type(trace_prd.get(key)) is not type(drawing_prd.get(key)) or trace_prd.get(key) != drawing_prd.get(key)
            for key in ("id", "rev", "hash")
        ):
            return ()
    block = _read_prd_block(Path(root), drawing_prd.get("id", ""), drawing_prd.get("rev"), drawing_prd.get("hash", ""))
    if not isinstance(block, Mapping):
        return ()
    requirements = block.get("requirements")
    if not isinstance(requirements, list):
        return ()
    anchors: set[str] = set()
    for req in requirements:
        if not isinstance(req, Mapping):
            return ()
        req_id = req.get("req_id")
        if not isinstance(req_id, str) or not req_id.strip():
            return ()
        if req_id not in req_refs:
            continue
        refs = req.get("source_refs")
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            return ()
        anchors.update(ref.strip() for ref in refs)
    return tuple(sorted(anchors))
