"""ARCH 内容快照与索引重建（REQ-96 / A4 G-1）。

注册产物是**不可清理的内容快照**：``arch register`` 先把**完整正文**原子写成
``arch/<arch_id>.rev<revision>.md``，再把 ``snapshot{path,sha256}`` 放进
``arch.registered`` payload。于是「只凭账本事件 + 快照」就能离线重建
``arch/REGISTRY.json`` 投影，并复核「事件里的 hash 就是快照内容」——不是只比字节，
而是重新解析快照里的机器块、按同一口径重算内容 hash。

三条硬约束：

- 快照文件先落盘、事件后 append；事件失败时快照是**可回收孤儿**，重建工具不删它。
- 缺快照 / 哈希不符 → **拒绝重建**（``E_ARCH_SNAPSHOT_MISSING`` / ``E_ARCH_SNAPSHOT_HASH``），
  不拿今天的正文猜历史版本。
- ``@2`` 及更早的历史事件没有 ``snapshot`` 键：按 legacy 处理（投影里 ``snapshot: null``），
  既不要求快照，也不伪造。
"""

from __future__ import annotations

import json, os, re
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from . import arch_layers, arch_schema, projection_lock, projection_publication
from .arch_schema import confirmation_of, content_digest, finding, parse as parse_arch, progression_mode_findings
from .canonical import canonical_bytes, sha256_hex
from .ledger_codes import LedgerError
from .ledger_core import (
    ARCH_MODULE_PROVISIONAL, LedgerBusy, PayloadSchemaError, ZERO_HASH,
    allowed_roles, effective_arch_registration, provisional_layer_violations, provisional_module_layers, verify_chain,
)
from .projection_publication import BootstrapResult, Endpoint

ARCH_DIR, REGISTRY, REGISTRY_SCHEMA = Path("arch"), Path("arch") / "REGISTRY.json", "codist/arch-registry@1"
SNAPSHOT_NAME = re.compile(r"(ARCH-\d{4})\.rev([0-9]+)\.md\Z")
HASH, _SEG_RE = re.compile(r"[0-9a-f]{64}"), re.compile(r"segment-([0-9]{6,})\.jsonl\Z")
_HEAD_KEYS = frozenset({"schema", "segment", "first_seq", "last_seq", "last_hash"})

def snapshot_rel(arch_id: str, revision: int) -> str:
    """快照的仓库相对 POSIX 路径（进事件 payload，不许出现盘符/绝对路径）。"""
    return f"{ARCH_DIR.as_posix()}/{arch_id}.rev{revision}.md"

def snapshot_path(root: str | Path, arch_id: str, revision: int) -> Path:
    return Path(root) / ARCH_DIR / f"{arch_id}.rev{revision}.md"

def digest_text(text: str) -> str:
    """快照字节的 sha256（UTF-8，不做换行归一）。"""
    return sha256_hex(text.encode("utf-8"))

def write_snapshot(root: str | Path, arch_id: str, revision: int, text: str) -> dict[str, str]:
    """原子写不可变快照（同字节复用、异字节拒绝，唯一临时文件 + fsync + os.replace）。"""
    base, data = Path(root), text.encode("utf-8")
    with projection_lock.sidecar_lock(base / ARCH_DIR / ".lock"):
        projection_publication.write_immutable_bytes_locked(snapshot_path(base, arch_id, revision), data, conflict_code="E_ARCH_REVISION_REWRITTEN")
    return {"path": snapshot_rel(arch_id, revision), "sha256": sha256_hex(data)}

def verify_bounded_snapshot(root: str | Path, rel_path: str, expected_sha256: str) -> tuple[bool, str]:
    return projection_publication.verify_bounded_sha256(Path(root) / rel_path, expected_sha256)

def bounded_snapshot_findings(root: str | Path, rel_path: str, expected_sha256: str) -> list[dict[str, str]]:
    """Phase B bounded snapshot check returning findings without parsing snapshot content."""
    ok, reason = verify_bounded_snapshot(root, rel_path, expected_sha256)
    if ok:
        return []
    missing = not (Path(root) / rel_path).exists()
    return [finding("E_ARCH_SNAPSHOT_MISSING" if missing else "E_ARCH_SNAPSHOT_HASH", "/snapshot/path" if missing else "/snapshot/sha256", reason)]

def only_confirmation_differs(snapshot_text: str, candidate_text: str) -> bool:
    """True iff prose/markers outside codist-arch and all non-confirmation block fields match."""
    if snapshot_text == candidate_text:
        return True
    s_m, c_m = list(arch_schema.BLOCK.finditer(snapshot_text)), list(arch_schema.BLOCK.finditer(candidate_text))
    if len(s_m) != 1 or len(c_m) != 1 or snapshot_text[:s_m[0].start(1)] != candidate_text[:c_m[0].start(1)] or snapshot_text[s_m[0].end(1):] != candidate_text[c_m[0].end(1):]:
        return False
    s_blk, s_err = parse_arch(snapshot_text)
    c_blk, c_err = parse_arch(candidate_text)
    if s_blk is None or c_blk is None or s_err or c_err:
        return False
    return canonical_bytes({k: v for k, v in s_blk.items() if k != "confirmation"}) == canonical_bytes({k: v for k, v in c_blk.items() if k != "confirmation"})

def _registered_payloads(events: Iterable[dict[str, Any]]) -> list[tuple[int | None, dict[str, Any]]]:
    return [(ev["seq"] if isinstance(ev.get("seq"), int) else None, ev["payload"]) for ev in (events or ())
            if isinstance(ev, dict) and ev.get("type") == "arch.registered" and isinstance(ev.get("payload"), dict)]

def verify_payload(root: str | Path, payload: dict[str, Any]) -> list[dict[str, str]]:
    """核对一条 ``arch.registered`` 的快照：存在、哈希一致、内容 hash 一致。"""
    return _verified_block(root, payload)[1]

def pinned_mode_findings(root: str | Path, payload: dict[str, Any]) -> list[dict[str, str]]:
    block, findings = _verified_block(root, payload)
    if payload.get("snapshot") is None and payload.get("schema") == "codist/arch@3":
        return [finding("E_ARCH_SNAPSHOT_MISSING", "/arch", "已注册 ARCH 缺少快照")]
    return [dict(item, path="/arch") for item in findings] if block is None else progression_mode_findings(block)

def _verified_block(root: str | Path, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    arch_id, revision, snapshot = payload.get("arch_id"), payload.get("revision"), payload.get("snapshot")
    if snapshot is None:
        return None, []
    if not isinstance(snapshot, dict) or not isinstance(path := snapshot.get("path"), str) or not isinstance(digest := snapshot.get("sha256"), str) or not HASH.fullmatch(digest):
        return None, [finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot", "snapshot 必须写全 path 与 64 位小写十六进制 sha256")]
    try:
        data = (Path(root) / path).read_bytes()
    except OSError:
        return None, [finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot/path", f"快照不存在：{path}；先 arch register 再重建（不猜内容）")]
    if sha256_hex(data) != digest:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/sha256", f"{path} 的 sha256 与事件记录不符：快照被改过")]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash", f"{path} 不是合法 UTF-8")]
    block, parse_findings = parse_arch(text)
    if block is None or parse_findings:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash", f"{path} 里没有可解析的 codist-arch 机器块")]
    if block.get("arch_id") != arch_id or block.get("revision") != revision:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/path", f"{path} 是 {block.get('arch_id')} rev{block.get('revision')}，与事件 {arch_id} rev{revision} 不符")]
    if content_digest(block) != payload.get("arch_hash"):
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash", f"{path} 重算的内容 hash 与事件 arch_hash 不符：快照不是注册内容")]
    return block, []

def _arch_row(seq: int | None, payload: dict[str, Any], *, legacy: bool) -> dict[str, Any]:
    snap = payload.get("snapshot")
    return {"arch_id": payload["arch_id"], "revision": payload["revision"], "arch_hash": payload.get("arch_hash"),
            "prd": payload.get("prd"), "confirmation": payload.get("confirmation"), "rollback_of": payload.get("rollback_of"),
            "seq": seq, "snapshot": snap if isinstance(snap, dict) else None, "legacy": legacy}

def registry_document(root: str | Path, events: Iterable[dict[str, Any]], *, hidden_events: Iterable[dict[str, Any]] = ()) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """由事件 + 快照重建投影（纯函数：不删任何快照，只读盘核对）。"""
    findings, rows = [], {}
    for seq, payload in _registered_payloads(events):
        arch_id, revision = payload.get("arch_id"), payload.get("revision")
        if not isinstance(arch_id, str) or not isinstance(revision, int):
            findings.append(finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot", f"seq={seq} 的 arch.registered 缺 arch_id/revision"))
            continue
        snapshot = payload.get("snapshot")
        legacy = snapshot is None and payload.get("schema") != "codist/arch@3"
        if snapshot is None and payload.get("schema") == "codist/arch@3":
            findings.append(finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot", f"{arch_id} rev{revision} 是 @3 事件却没有 snapshot：不能当 legacy 放过"))
        if not legacy and snapshot is not None:
            findings.extend(verify_payload(root, payload))
        if legacy and (mat := Path(root) / ARCH_DIR / f"{arch_id}.rev{revision}.md").is_file():
            try:
                text = mat.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                findings.append(finding("E_ARCH_SNAPSHOT_HASH", "/snapshot", f"{mat.name} 读不动：{exc}"))
                text = ""
            body, body_findings = parse_arch(text) if text else (None, [{}])
            if body is None or body_findings:
                findings.append(finding("E_ARCH_SNAPSHOT_HASH", "/snapshot", f"{mat.name} 不是可解析的 ARCH 正文（空文件也算不合法）"))
            elif content_digest(body) != payload.get("arch_hash"):
                findings.append(finding("E_ARCH_SNAPSHOT_HASH", "/snapshot", f"{mat.name} 的内容 hash 与事件 {payload.get('arch_hash')} 不符：历史正文被改过"))
        key, row = (arch_id, revision), _arch_row(seq, payload, legacy=legacy)
        if (prev := rows.get(key)) is not None and prev.get("arch_hash") != row["arch_hash"]:
            findings.append(finding("E_ARCH_SNAPSHOT_HASH", "/snapshot", f"{arch_id} rev{revision} 有两条 hash 不同的 arch.registered：{prev.get('arch_hash')} vs {row['arch_hash']}"))
        rows[key] = row
    hidden_keys = {(p["arch_id"], p["revision"]) for _, p in _registered_payloads(hidden_events) if isinstance(p.get("arch_id"), str) and type(p.get("revision")) is int}
    document: dict[str, Any] = {"schema": REGISTRY_SCHEMA, "archs": [rows[key] for key in sorted(rows)]}
    if orphans := _orphans(root, set(rows) | hidden_keys):
        document["orphans"] = orphans
    return document, findings

def _hidden_arch_names(hidden_events: Iterable[dict[str, Any]]) -> set[str]:
    return {name for _, p in _registered_payloads(hidden_events) if isinstance(p.get("arch_id"), str) and type(p.get("revision")) is int for name in (f"{p['arch_id']}.rev{p['revision']}.md", f"ratchet-baselines/{p['arch_id']}.rev{p['revision']}.json")}

def strip_hidden_orphans(result: dict[str, Any], hidden_events: Iterable[dict[str, Any]]) -> dict[str, Any]:
    if result.get("ok") and isinstance(reg := result.get("registry"), dict) and "orphans" in reg:
        if kept := [item for item in reg["orphans"] if item not in _hidden_arch_names(hidden_events)]:
            reg["orphans"] = kept
        else:
            reg.pop("orphans", None)
    return result

def _orphans(root: str | Path, registered: set[tuple[str, int]]) -> list[str]:
    directory = Path(root) / ARCH_DIR
    return sorted(p.name for p in directory.glob("ARCH-*.rev*.md") if (m := SNAPSHOT_NAME.fullmatch(p.name)) and (m.group(1), int(m.group(2))) not in registered) if directory.is_dir() else []

def _arch_truth_rows(events: Sequence[dict[str, Any]]) -> tuple[list[dict[str, Any]], Endpoint]:
    rows, last_ep = {}, Endpoint(0, None)
    for ev in events:
        if not isinstance(ev, dict) or ev.get("type") != "arch.registered" or not isinstance(p := ev.get("payload"), dict):
            continue
        if not isinstance(p.get("arch_id"), str) or type(p.get("revision")) is not int:
            continue
        if type(ev.get("seq")) is int and isinstance(ev.get("hash"), str):
            last_ep = Endpoint(ev["seq"], ev["hash"])
        rows[(p["arch_id"], p["revision"])] = _arch_row(ev.get("seq"), p, legacy=p.get("snapshot") is None and p.get("schema") != "codist/arch@3")
    return [rows[k] for k in sorted(rows)], last_ep

def _read_existing_archs(base: Path) -> tuple[str, list[dict[str, Any]], str]:
    reg_path = base / REGISTRY
    if not os.path.lexists(reg_path):
        return "missing", [], ""
    try:
        projection_publication.reject_unsafe_file(reg_path)
        doc = json.loads(reg_path.read_bytes().decode("utf-8"))
    except (LedgerError, OSError, UnicodeDecodeError, ValueError) as exc:
        return "corrupt", [], f"arch/REGISTRY.json 损坏：{exc}"
    return ("ok", doc["archs"], "") if isinstance(doc, dict) and doc.get("schema") == REGISTRY_SCHEMA and isinstance(doc.get("archs"), list) else ("corrupt", [], "arch/REGISTRY.json 结构非法")

def _bootstrap_arch_endpoint(base: Path, physical: Sequence[dict[str, Any]]) -> BootstrapResult:
    state, existing, err = _read_existing_archs(base)
    if state != "ok":
        return BootstrapResult(state, detail=err)
    truth, last_ep = _arch_truth_rows(physical)
    status, detail = projection_publication.check_existing_rows(existing, truth, key_fn=lambda r: (r.get("arch_id"), r.get("revision")), label="arch/REGISTRY.json")
    return BootstrapResult("unique", last_ep) if status == "exact" else BootstrapResult("ambiguous" if status == "subset" else "orphan_or_conflict", detail=detail)

def _read_verified_ledger_readonly(base: Path) -> list[dict[str, Any]]:
    """Read-only verified physical ledger fallback (domain-only deps; zero ledger_store/ratchet_inputs import)."""
    ldir, cur = base / "ledger", base / "ledger" / "current.jsonl"
    if not ldir.exists():
        return []
    if not cur.is_file():
        if any(p.name != ".lock" or p.is_symlink() or not p.is_file() for p in ldir.iterdir()):
            raise LedgerError("current.jsonl seq=1: 当前段缺失", code="E_SEGMENT_TAMPERED")
        return []
    if cur.is_symlink():
        raise LedgerError("current.jsonl seq=1: 段不能是符号链接", code="E_SEGMENT_TAMPERED")
    names: list[str] = []
    if (arch_dir := ldir / "archive").exists():
        if not arch_dir.is_dir() or arch_dir.is_symlink():
            raise LedgerError("archive seq=1: 归档目录无效", code="E_SEGMENT_TAMPERED")
        for p in sorted(arch_dir.iterdir(), key=lambda x: x.name):
            if (m := _SEG_RE.fullmatch(p.name)) is None or int(m[1]) <= 0 or p.name != f"segment-{int(m[1]):06d}.jsonl" or not p.is_file() or p.is_symlink():
                raise LedgerError(f"archive/{p.name} seq=1: 归档段名或文件无效", code="E_SEGMENT_TAMPERED")
            names.append(f"archive/{p.name}")
        names.sort(key=lambda s: int(_SEG_RE.fullmatch(s[8:])[1]))
    names.append("current.jsonl")
    try:
        head = json.loads((ldir / "HEAD.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        head = {}
    if isinstance(head, dict) and set(head) == _HEAD_KEYS and head.get("schema") == "codist/ledger-head@1" and head.get("segment") not in names:
        raise LedgerError(f"{head.get('segment')}: HEAD 所指段缺失", code="E_SEGMENT_TAMPERED")
    events, expected, prev_hash, arch_hist = [], 1, ZERO_HASH, {}
    for seg in names:
        seg_start = len(events)
        try:
            with (ldir / seg).open("r", encoding="utf-8", newline="") as fh:
                for line in fh:
                    ev = json.loads(line)
                    if not isinstance(ev, dict) or type(ev.get("seq")) is not int or ev["seq"] != expected:
                        raise LedgerError(f"{seg} seq={expected}: 事件或 seq 非法", code="E_SEGMENT_TAMPERED")
                    verify_chain([ev], first_seq=expected, prev_hash=prev_hash)
                    if ev["type"] == "arch.registered":
                        h = arch_hist.setdefault(ev["payload"]["arch_id"], [])
                        h.append(ev)
                        effective_arch_registration(h, ev["payload"]["arch_id"])
                    elif ev["type"] == ARCH_MODULE_PROVISIONAL:
                        obj, pay = ev["object"], ev["payload"]
                        h = arch_hist.setdefault(obj["id"], [])
                        reg = effective_arch_registration(h, obj["id"])
                        if reg is None or reg["actor"]["role"] not in allowed_roles("arch.registered") or obj.get("rev") != reg["payload"]["revision"] or reg["payload"].get("snapshot") is None:
                            raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: invalid registration anchor", code="E_LEDGER_SCHEMA")
                        blk, errs = _verified_block(base, reg["payload"])
                        if blk is None or errs:
                            raise LedgerError(f"{ARCH_MODULE_PROVISIONAL}: snapshot mismatch", code="E_SEGMENT_TAMPERED")
                        ml = {row["id"]: row["layer"] for row in blk["modules"]} | provisional_module_layers(h, reg)
                        if issues := provisional_layer_violations(pay["module"], pay["layer"], layers=arch_layers.declared_layers(blk), module_layers=ml):
                            raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {'; '.join(issues)}", code="E_LEDGER_SCHEMA")
                        h.append(ev)
                    events.append(ev)
                    prev_hash, expected = ev["hash"], expected + 1
        except LedgerError:
            raise
        except (OSError, ValueError, UnicodeError, TypeError, KeyError) as exc:
            raise LedgerError(f"{seg} seq={expected}: {exc}", code="E_SEGMENT_TAMPERED") from exc
        if seg != "current.jsonl" and (len(events) == seg_start or seg != f"archive/segment-{events[seg_start]['seq']:06d}.jsonl"):
            raise LedgerError(f"{seg}: 归档段名与首 seq 不符", code="E_SEGMENT_TAMPERED")
    return events

def _serialize_registry(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")

def _build_arch_doc(base: Path, selected: list[dict[str, Any]], hidden: list[dict[str, Any]], *, additional_orphans: Iterable[str],
                    prepare_hook: Callable[[Path, list[dict[str, Any]], list[dict[str, Any]]], tuple[Iterable[str], list[dict[str, str]]]] | None) -> tuple[dict[str, Any] | None, list[str], list[dict[str, str]]]:
    extra_orphans: Iterable[str] = ()
    if prepare_hook is not None:
        extra_orphans, hook_findings = prepare_hook(base, selected, hidden)
        if hook_findings:
            return None, [], hook_findings
    document, findings = registry_document(base, selected, hidden_events=hidden)
    if findings:
        return None, [], findings
    orphans = sorted((set(document.get("orphans", ())) | set(additional_orphans) | set(extra_orphans)) - _hidden_arch_names(hidden))
    if orphans:
        document["orphans"] = orphans
    else:
        document.pop("orphans", None)
    return document, orphans, []

def rebuild(root: str | Path, events: Iterable[dict[str, Any]], *, dry_run: bool = False, additional_orphans: Iterable[str] = (),
            read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None) -> dict[str, Any]:
    """重建 ``arch/REGISTRY.json``；findings 非空时**不写**（fail-closed）。"""
    ev_list = list(events)
    if dry_run:
        document, findings = registry_document(root, ev_list)
        if findings:
            return {"ok": False, "findings": findings, "registry": None, "written": False}
        if orphans := sorted(set(document.get("orphans", ())) | set(additional_orphans)):
            document["orphans"] = orphans
        return {"ok": True, "findings": [], "registry": document, "written": False}
    if findings := registry_document(root, ev_list)[1]:
        return {"ok": False, "findings": findings, "registry": None, "written": False}
    return publish_registry_from_events(root, ev_list, additional_orphans=additional_orphans, read_verified_ledger=read_verified_ledger)

def publish_registry_from_events(root: str | Path, events: Iterable[dict[str, Any]] | None = None, *,
    min_cutoff: datetime | None = None, read_clock: Callable[[], datetime] | None = None, additional_orphans: Iterable[str] = (),
    prepare_hook: Callable[[Path, list[dict[str, Any]], list[dict[str, Any]]], tuple[Iterable[str], list[dict[str, str]]]] | None = None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None) -> dict[str, Any]:
    """Phase C and explicit rebuild unified publish of arch/REGISTRY.json via publication record."""
    base, caller = Path(root), (None if events is None else list(events))
    try:
        with projection_lock.sidecar_lock(base / ARCH_DIR / ".lock"):
            plan = projection_publication.prepare_plan(
                base, "arch", caller, min_cutoff=min_cutoff, read_clock=read_clock,
                read_verified_ledger=read_verified_ledger or _read_verified_ledger_readonly, bootstrap_fn=_bootstrap_arch_endpoint,
            )
            document, orphans, doc_findings = _build_arch_doc(base, plan.selected, plan.hidden, additional_orphans=additional_orphans, prepare_hook=prepare_hook)
            if doc_findings or document is None:
                return {"ok": False, "findings": doc_findings, "registry": None, "written": False}
            if plan.has_trusted_record:
                ex_state, ex_rows, _ = _read_existing_archs(base)
                if ex_state == "ok":
                    row_status, row_detail = projection_publication.check_existing_rows(ex_rows, document["archs"], key_fn=lambda r: (r.get("arch_id"), r.get("revision")), label="arch/REGISTRY.json")
                    if row_status == "orphan_or_conflict":
                        return {"ok": False, "findings": [finding("E_ARCH_SNAPSHOT_HASH", "/registry", row_detail)], "registry": None, "written": False}
            def _verify_old(rec: dict[str, Any]) -> dict[str, str]:
                old_sel, old_hid = plan.physical[:rec["endpoint"]["seq"]], plan.physical[rec["endpoint"]["seq"]:]
                if rec["state"] == "prepared":
                    old_doc, old_orphans, old_errs = _build_arch_doc(base, old_sel, old_hid, additional_orphans=additional_orphans, prepare_hook=prepare_hook)
                    if old_errs or old_doc is None or rec["input"]["orphans"] != old_orphans:
                        raise LedgerError("ARCH prepared 发布记录旧端点清单或 orphans 与重算结果不符", code="E_HEAD_MISMATCH")
                else:
                    old_doc, old_errs = registry_document(base, old_sel, hidden_events=old_hid)
                    if old_errs or any(name in {f"{r['arch_id']}.rev{r['revision']}.md" for r in old_doc["archs"]} for name in rec["input"]["orphans"]):
                        raise LedgerError("ARCH committed 发布记录旧端点核验失败", code="E_HEAD_MISMATCH")
                    if rec["input"]["orphans"]:
                        old_doc["orphans"] = rec["input"]["orphans"]
                    else:
                        old_doc.pop("orphans", None)
                return {REGISTRY.as_posix(): sha256_hex(_serialize_registry(old_doc))}
            snapshots = [(row["snapshot"]["path"], row["snapshot"]["sha256"]) for row in document["archs"] if isinstance(row.get("snapshot"), dict)]
            projection_publication.commit_publication(base, plan, [(REGISTRY.as_posix(), _serialize_registry(document))], snapshots, extra_input={"orphans": orphans}, verify_existing_targets=_verify_old)
            return {"ok": True, "findings": [], "registry": document, "written": True}
    except LedgerBusy:
        raise
    except LedgerError as exc:
        return {"ok": False, "findings": [finding(exc.code, "/registry", str(exc))], "registry": None, "written": False}

def event_payload(block: dict[str, Any], digest: str, snapshot: dict[str, str] | None) -> dict[str, Any]:
    payload: dict[str, Any] = {"schema": "codist/arch@3", "arch_id": block["arch_id"], "revision": block["revision"], "arch_hash": digest,
        "prd": block.get("prd"), "component_count": len(block.get("components") or []), "module_count": len(block.get("modules") or []), "snapshot": snapshot}
    if (conf := confirmation_of(block)) is not None:
        payload["confirmation"] = conf
    if "rollback_of" in block:
        payload["rollback_of"] = block["rollback_of"]
    return payload

def load_registry(root: str | Path) -> dict[str, Any]:
    """读投影（只是缓存，不是真值）；缺失时返回空投影，不报错。"""
    try:
        data = json.loads((Path(root) / REGISTRY).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {"schema": REGISTRY_SCHEMA, "archs": []}
    return data if isinstance(data, dict) else {"schema": REGISTRY_SCHEMA, "archs": []}

def body_for(root: str | Path, arch_id: str, revision: int) -> str | None:
    """取某个已注册 revision 的正文：先快照，再 ``arch/<id>.md``（仅当 revision 相符）。"""
    try:
        return snapshot_path(root, arch_id, revision).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        pass
    try:
        text = (Path(root) / ARCH_DIR / f"{arch_id}.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_arch(text)
    return text if block is not None and not findings and block.get("revision") == revision else None

def read_working_block(root: str | Path, arch_id: str) -> dict[str, Any] | None:
    try:
        block, findings = parse_arch((Path(root) / ARCH_DIR / f"{arch_id}.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    return None if block is None or findings else block

__all__ = ["ARCH_DIR", "REGISTRY", "REGISTRY_SCHEMA", "body_for", "digest_text", "load_registry", "rebuild",
           "registry_document", "read_working_block", "snapshot_path", "snapshot_rel", "verify_payload", "write_snapshot"]
