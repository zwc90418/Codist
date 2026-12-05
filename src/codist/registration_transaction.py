"""Hold the ledger writer lock from candidate review through registration."""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from . import arch_impact, arch_schema, clock, declarations, doc_facts, drawing_arch_pin, drawing_parse, ledger_core, prd_parse, review_inputs, review_model, review_record_gate
from .canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from .drawing_codes import is_blocking
from .drawing_registry import artifact_bytes
from .ledger_core import CapabilityError, LedgerError, REGISTRATION_EVENTS, ZERO_HASH, _registration_permit
from .ledger_store import Ledger
from .review_schema import finding


_RECEIPT_TARGET = {
    "arch.registered": ("arch", "arch", ledger_core.ARCH_ID, ledger_core.ARCH_REVISION, ledger_core.ARCH_HASH),
    "prd.registered": ("prd", "prd", ledger_core.PRD_ID, ledger_core.PRD_REVISION, ledger_core.PRD_HASH),
    "drawing.validated": ("drawing", "drawing", ledger_core.DRAWING_ID, ledger_core.DRAWING_REVISION, ledger_core.DRAWING_HASH),
    "milestones.confirmed": ("milestones", "milestone", ledger_core.PLAN_PRD_ID, ledger_core.PLAN_PRD_REVISION, ledger_core.PLAN_DIGEST),
}
_CANDIDATE_BLOCK = {
    "arch": (arch_schema.parse, arch_schema.content_digest),
    "prd": (prd_parse.parse_document, prd_hash),
    "drawing": (drawing_parse.parse_document, declarations.drawing_hash),
}


def _denied() -> CapabilityError:
    return CapabilityError("注册事件需要本次候选的有效收据核验许可", path="/registration")


def _head(event: dict | None) -> str:
    return event["hash"] if event is not None else ZERO_HASH


def _stale_candidate() -> list[dict[str, str]]:
    return [finding("E_REVIEW_RECORD_STALE", "/artifact/path", "收据核验对象与本次候选文件不一致")]


def prd_review_required(events: list[dict], at: str | None) -> bool:
    return (review_inputs.document_review_effective(events, kind="prd", at=at)
            or arch_impact.adoption_seq(events) is not None)


class _Transaction:
    def __init__(self, root: Path, ledger: Ledger) -> None:
        self._root, self._ledger = root, ledger
        self._moment = clock.utc_now()
        self._events = ledger.verified_events()
        self._head = _head(self._events[-1] if self._events else None)
        self._active = True
        self._approved: tuple[str, str, int, str, dict] | None = None
        self._review_policy: str | None = None

    @property
    def moment(self) -> datetime:
        return self._moment

    @property
    def events(self) -> list[dict]:
        return deepcopy(self._events)

    def candidate_path(self, path: str | Path | None) -> Path:
        """Resolve an explicit project-local file while the transaction is active."""
        if not self._active:
            raise _denied()
        try:
            if path is None:
                raise ValueError("未提供候选路径")
            target = Path(path).resolve(strict=True)
            target.relative_to(self._root)
            if not target.is_file():
                raise ValueError("候选路径不是文件")
        except (OSError, TypeError, ValueError) as exc:
            raise review_record_gate.GateInputsUnreadable([
                finding("E_FIELD_MISSING", "/artifact/path", f"无法定位项目内的候选文件（{exc}）"),
            ]) from exc
        return target

    def verify_receipt(self, *, kind: str, artifact_id: str, revision: int, digest: str,
                       path: str | Path | None = None, snapshot: bytes | None = None,
                       pins: Any = None, scope: Any = None, pin_only: bool = False,
                       arch_fixture: bool = False, legacy_required: bool = True,
                       legacy_fix: str = "") -> list[dict[str, str]]:
        """Check the actual candidate using the shared registration policy and receipt gate."""
        self._approved = None
        try:
            target = self.candidate_path(path)
            if not isinstance(snapshot, bytes) or not snapshot:
                return [finding("E_FIELD_MISSING", "/artifact/path", "缺本次候选的原文字节")]
            if target.read_bytes() != snapshot:
                return _stale_candidate()
        except review_record_gate.GateInputsUnreadable as exc:
            return exc.findings
        except OSError as exc:
            return [finding("E_FIELD_MISSING", "/artifact/path", f"读不到本次候选（{exc}）")]
        if kind == "milestones":
            try:
                block, problems = doc_facts.parse_milestones(snapshot.decode("utf-8"))
                if (problems or block is None or artifact_id != review_model.MILESTONES_ID
                        or revision != review_model.milestone_candidate(self._events)[1]
                        or content_hash(doc_facts.plan_projection(block)) != digest):
                    return _stale_candidate()
            except (UnicodeError, KeyError, TypeError, AttributeError):
                return _stale_candidate()
            legacy_required = block.get("schema") == doc_facts.MILESTONES_SCHEMA
        elif kind in _CANDIDATE_BLOCK:
            parse, hash_block = _CANDIDATE_BLOCK[kind]
            try:
                block, problems = parse(snapshot.decode("utf-8"))
            except UnicodeError:
                return _stale_candidate()
            if (block is None or problems or block.get(f"{kind}_id") != artifact_id
                    or block.get("revision") != revision or hash_block(block) != digest):
                return _stale_candidate()
            if kind == "drawing":
                version = drawing_arch_pin.schema_version(block.get("schema"))
                legacy_required = legacy_required or (
                    version is not None and version >= 6 and drawing_arch_pin.arch_pin_of(block) is not None
                    and arch_impact.adoption_seq(self._events) is not None
                )
        else:
            return _stale_candidate()

        at = self.moment.isoformat()
        effective = review_inputs.document_review_effective(self._events, kind=kind, at=at)
        self._review_policy = None
        if kind == "arch" and arch_fixture:
            findings = review_record_gate.arch_fixture_findings(effective)
        elif kind == "prd" and not prd_review_required(self._events, at):
            findings = []  # Before either policy applied, PRD had no review prerequisite.
        elif kind in ("drawing", "milestones") and not effective and not legacy_required:
            findings = []
            self._review_policy = "pre-effective"
        else:
            findings = review_record_gate.gate(
                self._root, kind=kind, artifact_id=artifact_id, revision=revision, digest=digest,
                path=target, snapshot=snapshot, pins=pins, scope=scope, pin_only=pin_only, now=at,
                legacy_fix=legacy_fix,
            )
        if not is_blocking(findings):
            self._approved = (kind, artifact_id, revision, digest, block)
        return findings

    def append(self, event_type: str, actor: dict, obj: dict, payload: dict, *,
               cause_seq: int | None = None) -> dict:
        return self._commit(event_type, actor, obj, payload, cause_seq)

    def _check_binding(self, event_type: str, obj: dict, payload: dict, approval: tuple) -> None:
        kind, object_kind, id_field, rev_field, digest_field = _RECEIPT_TARGET[event_type]
        _, owner, revision, _, block = approval
        if kind == "milestones":
            object_id = review_model.PLAN_ID
            payload_id, payload_rev = block["prd"]["id"], block["prd"]["rev"]
        else:
            object_id = payload_id = owner
            payload_rev = revision
        if (approval[:4] != (kind, owner, obj.get("rev"), payload.get(digest_field))
                or obj.get("kind") != object_kind or obj.get("id") != object_id
                or type(obj.get("rev")) is not int
                or payload.get(id_field) != payload_id or payload.get(rev_field) != payload_rev
                or type(payload.get(rev_field)) is not int):
            raise _denied()
        if kind == "drawing":
            candidate_tasks = {task.get("task_id") for task in block.get("tasks", ()) if isinstance(task, dict)
                               and isinstance(task.get("task_id"), str)}
            task_ids = payload.get(ledger_core.DRAWING_TASK_IDS, [])
            if (not isinstance(task_ids, list)
                    or any(not isinstance(task, str) for task in task_ids)
                    or not candidate_tasks.issuperset(task_ids)
                    or payload.get(ledger_core.DRAWING_JSON_HASH) != sha256_hex(artifact_bytes(block))):
                raise _denied()

    def _commit(self, event_type: str, actor: dict, obj: dict, payload: dict, cause_seq: int | None) -> dict:
        """Bind a one-use capability to the exact writer, head and append arguments."""
        if not self._active or event_type not in REGISTRATION_EVENTS or self._approved is None:
            raise _denied()
        if self._approved is not None:
            self._check_binding(event_type, obj, payload, self._approved)
        self._approved = None
        if self._review_policy:
            actor = {**actor, "document_review_policy": self._review_policy}
        at = self.moment.isoformat()
        request = canonical_bytes([event_type, actor, obj, payload, cause_seq, at])

        def consume(writer, kind, who, target, body, cause, locked, stamp):
            nonlocal request
            if writer is not self._ledger or not locked or request != canonical_bytes([kind, who, target, body, cause, stamp]):
                return False
            request = None
            if _head(self._ledger.last(locked=True)) != self._head:
                raise LedgerError("注册期间账本链尾已改变", code="E_HEAD_MISMATCH")
            return True

        token = _registration_permit.set(consume)
        try:
            return self._ledger.append(event_type, actor, obj, payload, locked=True, at=at, cause_seq=cause_seq)
        finally:
            request = None
            _registration_permit.reset(token)


@contextmanager
def begin(root: str | Path, ledger: Ledger) -> Iterator[_Transaction]:
    """Open the registration transaction and capture its timestamp under the ledger lock."""
    base = Path(root).resolve()
    if base != ledger.dir.parent.resolve():
        raise _denied()
    with ledger.locked():
        tx = _Transaction(base, ledger)
        try:
            yield tx
        finally:
            tx._active = False
