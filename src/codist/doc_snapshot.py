"""文档评审的操作级取数权：唯一物理读点、单次注册表解析与三态材料（DRW-0056/T02 R33）。

一次文档评审只构造一个 :class:`SnapshotSession`：同一路径的字节只读一次；缺件、
I/O 故障与身份冲突是三件不同的事；注册表与账本各只解析一次。事实派生在
:mod:`codist.doc_facts`，纯证明在 :mod:`codist.doc_delta`，本模块只回答“字节是什么”。
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping, NamedTuple

from . import arch_schema, doc_facts, doc_materials, drawing_parse, prd_parse, review_model, review_schema, review_store
from .canonical import canonical_bytes, sha256_hex
from .doc_delta import finding, is_hex64, is_int, stale
from .doc_materials import VerifiedSnapshot
from .ledger_store import Ledger

PLAN_LABEL = review_store.PLAN_LABEL
_PIN_HASH = re.compile(r"[0-9a-f]{64}\Z")


class ReadResult(NamedTuple):
    """三态读结果：``ok`` / ``missing`` / ``io_error``，调用方必须穷尽消费。"""

    status: str
    raw: bytes | None
    detail: str


def _ref_parts(ref: Mapping[str, Any] | tuple[Any, ...]) -> tuple[str, str, Any]:
    if isinstance(ref, Mapping):
        return str(ref["kind"]), str(ref["id"]), ref["rev"]
    return str(ref[0]), str(ref[1]), ref[2]


def _normalize(rel: Any) -> str:
    return rel.as_posix() if isinstance(rel, Path) else str(rel).replace("\\", "/")


def parse_doc_block(kind: str, rel_path: str, text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """按 kind 解析机器块（里程碑解析的唯一实现在 :mod:`codist.doc_facts`）。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if rel_path.endswith(".json"):
        try:
            data = json.loads(text)
        except ValueError as exc:
            return None, [finding("E_TYPE_MISMATCH", "/artifact", f"JSON 候选不可解析: {exc}")]
        if not isinstance(data, dict):
            return None, [finding("E_TYPE_MISMATCH", "/artifact", "候选 JSON 顶层必须是对象")]
        for key in ("machine", "block"):
            if isinstance(data.get(key), dict):
                return data[key], []
        return data, []
    parsers = {"prd": prd_parse.parse_document, "arch": arch_schema.parse, "drawing": drawing_parse.parse_document, "milestones": doc_facts.parse_milestones}
    block, problems = parsers[kind](text)
    return (block if isinstance(block, dict) else None), [dict(item) for item in (problems or ())]


class SnapshotSession:
    """一次操作的一份索引：字节、注册表、已验事件视图与计划首读状态都只取一次。"""

    __slots__ = ("root", "snaps", "files", "candidate", "_events", "_registries", "_plan")

    def __init__(self, root: Path, candidate: tuple[str, str, int, str] | None = None, *, events: list[dict[str, Any]] | None = None) -> None:
        self.root = Path(root)
        self.snaps: dict[tuple[Any, ...], tuple[VerifiedSnapshot | None, list[dict[str, str]]]] = {}
        self.files: dict[str, ReadResult] = {}
        self.candidate = candidate
        self._events: list[dict[str, Any]] | None = list(events) if events is not None else None
        self._registries: dict[str, Any] = {}
        self._plan: dict[str, Any] | None = None

    @property
    def session(self) -> "SnapshotSession":
        return self

    # ---- 唯一物理读点 -------------------------------------------------------
    def read_once(self, rel: Any) -> ReadResult:
        key = _normalize(rel)
        if key in self.files:
            return self.files[key]
        path = self.root / key
        try:
            raw = path.read_bytes()
        except (FileNotFoundError, NotADirectoryError):
            result = ReadResult("missing", None, "")
        except OSError as exc:
            result = ReadResult("io_error", None, f"{type(exc).__name__}: {exc}")
        else:
            result = ReadResult("ok", raw, "")
        self.files[key] = result
        return result

    def cached(self, rel: Any) -> bool:
        return self.files.get(_normalize(rel), ReadResult("missing", None, "")).status == "ok"

    def remember(self, rel: Any, raw: bytes) -> None:
        self.files.setdefault(_normalize(rel), ReadResult("ok", raw, ""))

    # ---- 一次操作一份账本/注册表/计划 --------------------------------------
    def events(self) -> list[dict[str, Any]]:
        if self._events is None:
            try:
                self._events = Ledger(self.root).verified_events()
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                raise review_store.StoreError("E_FIELD_MISSING", f"账本不可读/不可验证（{type(exc).__name__}: {exc}）：注册事实无从确认", path="/input/pins") from exc
        return self._events

    def registry(self, kind: str) -> Any:
        if kind not in self._registries:
            self._registries[kind] = review_store.registry_document(self.root, kind)
        return self._registries[kind]

    def registry_entry(self, kind: str, artifact_id: str, revision: int) -> Any:
        return review_store.registry_entry_from(self.registry(kind), kind, artifact_id, revision)

    def registered_revisions(self, kind: str, artifact_id: str) -> list[int]:
        if kind == "milestones":
            revisions: set[int] = set()
            for event in self.events():
                if event.get("type") != "milestones.confirmed":
                    continue
                obj = event.get("object")
                if not isinstance(obj, Mapping) or obj.get("kind") != "milestone":
                    raise review_store.StoreError("E_FIELD_MISSING", "milestones.confirmed 缺 object{kind,id,rev}：注册版本无从确认", path="/registry")
                revision = obj.get("rev")
                if not is_int(revision) or revision < 1:
                    raise review_store.StoreError("E_FIELD_MISSING", f"milestones.confirmed.object.rev 不合法：{revision!r}", path="/registry")
                revisions.add(revision)
            return sorted(revisions)
        entries = self.registry(kind)
        return sorted(entry["revision"] for entry in review_store.registry_entries(entries, kind) if entry[review_store.ID_KEY[kind]] == artifact_id)

    def latest_revision(self, kind: str, artifact_id: str) -> int | None:
        revisions = self.registered_revisions(kind, artifact_id)
        return max(revisions) if revisions else None

    def drawing_hashes(self, drawing_id: str) -> dict[int, str]:
        """该图纸已注册版本的 ``revision -> drawing_hash``（来自本操作的一次注册表解析）。"""
        try:
            entries = review_store.registry_entries(self.registry("drawing"), "drawing")
        except review_store.StoreError:
            return {}
        return {entry["revision"]: entry["drawing_hash"] for entry in entries if entry.get("drawing_id") == drawing_id and is_hex64(entry.get("drawing_hash"))}

    def registered_content_hash_for(self, kind: str, artifact_id: str, revision: int) -> str:
        """注册内容哈希（账本事件优先、注册投影兜底），**不读制品字节**。"""
        ledger_hash = review_store.ledger_hash_from_events(self.events(), kind, artifact_id, revision)
        entry = None
        try:
            entry = self.registry_entry(kind, artifact_id, revision)
        except review_store.StoreError:
            entry = None
        return review_store.content_hash_from_facts(kind, artifact_id, revision, None, entry, ledger_hash)

    def content_hash(self, kind: str, artifact_id: str, revision: int, raw: bytes, *, path: str | None = None) -> str:
        ledger_hash = review_store.ledger_hash_from_events(self.events(), kind, artifact_id, revision)
        entry = None
        try:
            entry = self.registry_entry(kind, artifact_id, revision)
        except review_store.StoreError:
            entry = None
        return review_store.content_hash_from_facts(kind, artifact_id, revision, raw, entry, ledger_hash, events=self.events(), path=path)

    def plan(self) -> dict[str, Any]:
        """计划的首读状态：``{status, detail, data, milestones, present}``，只读一次。"""
        if self._plan is None:
            result = self.read_once(PLAN_LABEL)
            data = None
            if result.status == "ok" and result.raw is not None:
                try:
                    data = json.loads(result.raw.decode("utf-8"))
                except (UnicodeError, ValueError):
                    data = None
            milestones = [item["id"] for item in (data.get("milestones") if isinstance(data, dict) else None) or [] if isinstance(item, Mapping) and isinstance(item.get("id"), str)]
            self._plan = {"status": result.status, "detail": result.detail, "data": data, "milestones": milestones, "present": result.status == "ok"}
        return self._plan

    # ---- 覆盖判定的目录枚举（读点仍在会话） --------------------------------
    def coverage_paths(self) -> list[Path]:
        """``reqdiscuss/*/coverage.json`` 的路径枚举；目录探测也只在本会话发生一次。"""
        root = self.root / "reqdiscuss"
        return sorted(root.glob("*/coverage.json")) if root.is_dir() else []

    # ---- 已验快照 -----------------------------------------------------------
    def verified_snapshot(self, ref: Mapping[str, Any] | tuple[Any, ...], binding: Mapping[str, Any] | None = None) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        kind, artifact_id, revision = _ref_parts(ref)
        if not is_int(revision) or revision < 1:
            return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/prior/artifact", f"快照 revision 必须是 ≥1 的整数，实际 {revision!r}")]
        bnd = dict(binding or {})
        role = str(bnd.get("role", "registered"))
        require_digest = bool(bnd.get("require_digest", False))
        effective_role = "registered" if (role == "doc" and kind == "arch" and bnd.get("raw") is None) else role
        cache_key = (kind, artifact_id, revision, effective_role, require_digest if kind == "milestones" else False)
        if cache_key in self.snaps:
            cached, findings = self.snaps[cache_key]
            if cached is None or findings:
                return None, list(findings)
            return self._admit(cache_key, cached, bnd)
        try:
            snap, findings = self._load(kind, artifact_id, revision, role, effective_role, require_digest, bnd)
        except (review_store.StoreError, UnicodeError, ValueError, TypeError) as exc:
            snap, findings = None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"{kind} {artifact_id} rev{revision} 不可核: {getattr(exc, 'detail', str(exc))}")]
        self.snaps[cache_key] = (snap, list(findings))
        if snap is None or findings:
            return snap, list(findings)
        return self._admit(cache_key, snap, bnd)

    def _admit(self, cache_key: tuple[Any, ...], base: VerifiedSnapshot, binding: Mapping[str, Any]) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        """首读与命中共用：先核全部绑定，再按材料角色建受信索引；失败不升级、不污染缓存。"""
        errors = _check_binding(base, binding)
        if errors:
            return None, errors
        snapshot = base
        if base.tinfo is None and binding.get("raw_sha256") == base.raw_sha256:
            index = doc_materials.text_info(base.kind, base.text, base.path, source_kind=base.source_kind)
            snapshot = replace(base, tinfo=index, raw_trusted=True)
        self.snaps[cache_key] = (snapshot, [])
        return snapshot, []

    def _load(self, kind: str, artifact_id: str, revision: int, role: str, effective_role: str, require_digest: bool, binding: Mapping[str, Any]) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        if effective_role == "registered":
            return self._load_registered(kind, artifact_id, revision)
        if kind == "drawing":
            return doc_materials.load_drawing(self, artifact_id, revision, binding)
        if kind == "milestones":
            return self._load_milestones(revision, require_digest)
        if kind == "prd":
            return self._load_prd(artifact_id, revision)
        return None, []

    def _load_registered(self, kind: str, artifact_id: str, revision: int) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        paths = review_store.candidate_paths(self.root, kind, artifact_id, revision)
        cached_rel = next((rel for rel in paths if self.cached(rel)), None)
        if cached_rel is not None:
            result = self.read_once(cached_rel)
            if result.status == "io_error":
                return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"已注册快照 {cached_rel} 读取失败（{result.detail}）：I/O 故障不得降级为缺件")]
            if result.raw is None:
                return None, []
            rel, raw = cached_rel, result.raw
            content_hash = self.content_hash(kind, artifact_id, revision, raw, path=rel)
        else:
            outcomes = [self.read_once(candidate) for candidate in paths]
            errors = [outcome for outcome in outcomes if outcome.status == "io_error"]
            if errors:
                return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"已注册快照读取失败（{errors[0].detail}）：I/O 故障不得降级为缺件")]
            chosen = next((candidate for candidate, outcome in zip(paths, outcomes) if outcome.status == "ok"), None)
            if chosen is None:
                return None, []
            result = self.read_once(chosen)
            if result.raw is None:
                return None, []
            rel, raw = chosen, result.raw
            content_hash = self.content_hash(kind, artifact_id, revision, raw, path=rel)
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"已注册快照 {rel} 不是 UTF-8")]
        block, problems = parse_doc_block(kind, rel, text)
        declared = review_model._DECLARED_ID
        identity_bad = kind in declared and (block is None or block.get(declared[kind]) != artifact_id or block.get("revision") != revision)
        if block is None or problems or identity_bad or (kind == "drawing" and block.get("drawing_hash") != content_hash):
            return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"已注册快照 {rel} 身份或机器块与注册绑定矛盾")]
        source_kind = doc_materials.material_source_kind(kind, rel)
        return VerifiedSnapshot(kind, artifact_id, revision, rel, source_kind, raw, sha256_hex(raw), content_hash, text, block, doc_materials.text_info(kind, text, rel, source_kind=source_kind), raw_trusted=(source_kind == "source")), []

    def _load_milestones(self, revision: int, require_digest: bool) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        findings: list[dict[str, str]] = []
        plan = self.plan()
        if plan["status"] == "io_error":
            return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"{PLAN_LABEL} 读取失败（{plan['detail']}）：I/O 故障不得降级为缺件")]
        if (require_digest and not verify_milestone_confirmed(self, revision, None, findings)) or not plan["present"] or plan["data"] is None:
            return None, findings
        raw = self.read_once(PLAN_LABEL).raw
        if raw is None:
            return None, findings
        try:
            text = raw.decode("utf-8")
            data = json.loads(text)
        except (UnicodeError, ValueError) as exc:
            return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", f"{PLAN_LABEL} 不是合法 JSON: {exc}")]
        if not isinstance(data, dict) or (require_digest and not verify_milestone_confirmed(self, revision, data, findings)):
            return None, findings
        return VerifiedSnapshot("milestones", review_store.PLAN_ID, revision, PLAN_LABEL, "projection", raw, sha256_hex(raw), sha256_hex(canonical_bytes(data)), text, data, None, raw_trusted=False), []

    def _load_prd(self, artifact_id: str, revision: int) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
        snap, findings = self.verified_snapshot(("prd", artifact_id, revision), {"role": "registered"})
        if findings:
            missing = all(self.read_once(candidate).status == "missing" for candidate in review_store.candidate_paths(self.root, "prd", artifact_id, revision))
            return (None, []) if missing else (None, findings)
        if snap is None:
            return None, []
        return VerifiedSnapshot("prd", artifact_id, revision, snap.path, "source", snap.raw, snap.raw_sha256, snap.content_hash, snap.text, snap.block, None, raw_trusted=False), []

    def _registered_drawing_hash(self, artifact_id: str, revision: int) -> str | None:
        try:
            ledger_hash = review_store.ledger_hash_from_events(self.events(), "drawing", artifact_id, revision)
            entry = self.registry_entry("drawing", artifact_id, revision)
        except review_store.StoreError:
            return None
        entry_hash = entry.get("drawing_hash") if isinstance(entry, Mapping) else None
        if ledger_hash is not None:
            if entry is not None and entry_hash != ledger_hash:
                return None
            return ledger_hash
        return entry_hash if isinstance(entry_hash, str) and _PIN_HASH.fullmatch(entry_hash) else None


def _check_binding(snapshot: VerifiedSnapshot, binding: Mapping[str, Any]) -> list[dict[str, str]]:
    checks = (
        ("path", snapshot.path, "/input/materials", f"快照路径冲突: {snapshot.path!r}"),
        ("pin_hash", snapshot.content_hash, "/input/pins", f"pin {snapshot.artifact_id} rev{snapshot.rev} hash 与已注册快照不符"),
        ("raw_sha256", snapshot.raw_sha256, "/input/materials", f"快照 {snapshot.path} 原文 SHA 与受信绑定矛盾"),
        ("bytes_len", len(snapshot.raw), "/input/materials", f"快照 {snapshot.path} 长度与受信绑定矛盾"),
        ("raw", snapshot.raw, "/input/materials", f"快照 {snapshot.path} 字节与受信绑定矛盾"),
    )
    for key, current, path, message in checks:
        expected = binding.get(key)
        if expected is not None and current != expected:
            return [review_schema.finding("E_REVIEW_RECORD_STALE", path, message)]
    return []


def open_operation(root: str | Path, candidate: tuple[str, str, int, str] | None = None, *, events: list[dict[str, Any]] | None = None) -> SnapshotSession:
    """一次文档评审的唯一会话工厂：材料、注册表、事件视图与计划首读都挂在它上面。"""
    return SnapshotSession(Path(root), candidate, events=events)


def load_snapshot(root: str | Path, ref: Mapping[str, Any] | tuple[Any, ...], binding: Mapping[str, Any] | None = None, *, store: SnapshotSession | None = None) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
    """公开兼容适配：转调会话的 :meth:`SnapshotSession.verified_snapshot`。"""
    session = store if store is not None else open_operation(root)
    return session.verified_snapshot(ref, binding)


def milestone_confirmation(session: SnapshotSession, revision: int, plan_doc: Mapping[str, Any] | None, findings: list[dict[str, str]], path: str) -> Mapping[str, Any] | None:
    """取唯一的里程碑确认事件，并核对已有的计划正文摘要。"""
    from .canonical import canonical_bytes

    try:
        events = [event for event in session.events() if event.get("type") == "milestones.confirmed" and event.get("object") == {"kind": "milestone", "id": review_store.PLAN_ID, "rev": revision}]
    except Exception as exc:
        stale(findings, path, f"无法核对里程碑 rev{revision} 确认事件: {exc}")
        return None
    if len(events) != 1 or not isinstance(events[0].get("payload"), Mapping):
        stale(findings, path, f"里程碑 rev{revision} 缺少唯一匹配的确认事件 plan_digest，不得继承")
        return None
    expected = events[0]["payload"].get("plan_digest")
    if not is_hex64(expected) or (plan_doc is not None and sha256_hex(canonical_bytes(plan_doc)) != expected):
        stale(findings, path, f"里程碑 rev{revision} 缺少唯一匹配的确认事件 plan_digest，不得继承")
        return None
    return events[0]["payload"]


def verify_milestone_confirmed(session: SnapshotSession, revision: int, plan_doc: Mapping[str, Any] | None, findings: list[dict[str, str]], path: str = "/input/prior/artifact") -> bool:
    """里程碑确认事件与计划正文摘要的唯一核对（事件来自本操作的已验视图）。"""
    return milestone_confirmation(session, revision, plan_doc, findings, path) is not None


def receipt_machine(kind, path, raw):
    if not isinstance(kind, str) or kind not in ("prd", "arch", "drawing", "milestones") or not isinstance(path, str) or not isinstance(raw, bytes):
        return None
    try:
        block, problems = parse_doc_block(kind, path, raw.decode("utf-8"))
    except (UnicodeError, KeyError, TypeError, ValueError):
        return None
    return block if not problems else None


def coverage_documents(operation: Any) -> tuple[dict[str, dict[str, Any]], list[dict[str, str]]]:
    """``reqdiscuss/*/coverage.json`` 的锚点判定（目录枚举由会话负责）。"""
    documents: dict[str, dict[str, Any]] = {}
    problems: list[dict[str, str]] = []
    for path in operation.coverage_paths():
        rel = path.relative_to(operation.root).as_posix()
        result = operation.read_once(rel)
        if result.status == "io_error":
            problems.append(doc_facts.facts_problem(rel, f"锚点判定文件读取失败（{result.detail}）：覆盖判定不可核，候选集缺项"))
            continue
        data: Any = None
        if result.raw is not None:
            try:
                data = json.loads(result.raw.decode("utf-8"))
            except (UnicodeError, ValueError):
                data = None
        if not isinstance(data, dict):
            problems.append(doc_facts.facts_problem(rel, "锚点判定文件读不了：覆盖判定不可核，候选集缺项"))
            continue
        documents[rel] = data
    return documents, problems
