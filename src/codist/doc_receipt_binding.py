"""文档执行包的元数据与原文读取授权。调用方提供首读的 JSON 和独立材料事实。"""
from __future__ import annotations

import json
import re
from dataclasses import InitVar, dataclass
from typing import Any, Mapping, Sequence

from . import doc_materials, review_schema, review_store
from .canonical import canonical_bytes, sha256_hex
from .doc_delta import ART_KEYS, check_content_shards, explicit_pin_problem, index_pins, is_hex64, is_int
from .doc_facts import REQUIRED_PIN_KINDS, missing_pin_kinds
from .doc_materials import VerifiedSnapshot

RECEIPT_SCHEMA = "codist/doc-review-receipt@1"
EXEC_SCHEMA = "codist/doc-review-exec@1"
PROMPT_FORMAT = "canonical-json-v2"
SHARD_METHOD = "utf8-prefix-v1"
DELTA_POLICY = "s4-object-v1"
REAL_READONLY_CHANNELS = frozenset({"codex", "agy", "custom-cli"})
READONLY_PROOFS = frozenset({"argv", "declared"})

_MATERIAL_PATH = "/input/doc_receipt/exec/upstream_materials"
_EVIDENCE_ROOT = r"reviews/evidence/[A-Z][A-Z0-9-]*\.rev[1-9][0-9]*\.[0-9a-f]{12}"
_SEAL_TOKEN = object()
_UNSET = object()


def evidence_root(artifact: Mapping[str, Any]) -> str:
    return f"reviews/evidence/{artifact['id']}.rev{artifact['rev']}.{artifact['sha256'][:12]}"


def snapshot_key(artifact: Mapping[str, Any]) -> str:
    return f"{evidence_root(artifact)}/snapshots/{artifact['sha256']}.raw"


def evidence_shard_key(artifact: Mapping[str, Any], index: int, digest: str) -> str:
    return f"{evidence_root(artifact)}/shards/shard-{index:03d}.{digest}.json"


def json_key_matches(path: Any, role: str, digest: Any) -> bool:
    if role not in ("receipts", "exec", "facts", "answers", "shards") or not isinstance(path, str) or not is_hex64(digest):
        return False
    prefix = r"shard-[0-9]{3,}\." if role in ("answers", "shards") else ""
    return re.fullmatch(rf"{_EVIDENCE_ROOT}/{role}/{prefix}{digest}\.json", path) is not None


@dataclass(frozen=True, slots=True)
class CheckedJSON:
    path: str
    raw: bytes


@dataclass(frozen=True, slots=True)
class HostBinding:
    artifact: Mapping[str, Any]
    exec_sha256: str | None
    author: Mapping[str, Any] | None
    raw: bytes | None
    history_mode: str | None = None
    prev_revs: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class MaterialEvidence:
    pins: Sequence[Mapping[str, Any]] | None
    snapshots: Mapping[str, VerifiedSnapshot]
    error: str = ""
    error_path: str = _MATERIAL_PATH
    upstream_excerpts: Mapping[str, list[tuple[int, str]]] | None = None
    block: Mapping[str, Any] | None = None
    scope: Mapping[str, list[str]] | None = None
    raw_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class Rejected:
    path: str
    message: str


@dataclass(frozen=True, slots=True)
class SealedBytes:
    """同一次核算的原文地址及固定的重放依据。"""

    key: InitVar[object]
    path: str
    sha256: str
    bytes_len: int
    report: bytes
    receipt: bytes
    execution: bytes
    pins: bytes
    materials: tuple[tuple[str, str], ...]
    answer_manifest: tuple[tuple[int, str, str, int, str], ...]

    def __post_init__(self, key: object) -> None:
        if key is not _SEAL_TOKEN:
            raise TypeError("原文读取凭据只能由 seal_prior_bytes 签发")


def resolve_cross_drawing_pins(
    session: Any, targets: Sequence[tuple[str, int | None]], declared_pins: Any, findings: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """跨图依赖的必需 pin：显式版本优先，否则取声明的已注册版本或最新版。"""
    declared = {
        pin["id"]: pin for pin in (declared_pins if isinstance(declared_pins, list) else ())
        if isinstance(pin, Mapping) and pin.get("kind") == "drawing" and explicit_pin_problem(pin) is None
    }
    extra: list[dict[str, Any]] = []
    for drawing_id, explicit_rev in targets:
        revision = explicit_rev
        try:
            revs, events = session.registered_revisions("drawing", drawing_id), session.events()
            review_store.ledger_hash_from_events(events, "drawing", drawing_id, 0)
            event_revs = {ev["payload"]["revision"] for ev in events if ev.get("type") == "drawing.validated" and isinstance(ev.get("payload"), Mapping) and ev["payload"].get("drawing_id") == drawing_id}
            known = set(revs) | event_revs
            if revision is None:
                if not known:
                    findings.append(review_schema.finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {drawing_id} 没有已注册版本：目标版本不可核"))
                    continue
                declared_pin = declared.get(drawing_id)
                revision = declared_pin["rev"] if (declared_pin is not None and declared_pin["rev"] in known) else max(known)
            elif revision not in known:
                findings.append(review_schema.finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {drawing_id} rev{revision} 未注册：必需上游 pin 无法确定"))
                continue
            digest = session.registered_content_hash_for("drawing", drawing_id, revision)
        except review_store.StoreError as exc:
            label = f"{drawing_id} rev{revision}" if revision is not None else drawing_id
            findings.append(review_schema.finding("E_REVIEW_RECORD_STALE", exc.path, f"跨图依赖 {label} 不可核（{exc.detail}）：必需上游 pin 无法确定"))
            continue
        extra.append({"kind": "drawing", "id": drawing_id, "rev": revision, "hash": digest})
    return extra


def _valid_artifact_for_key(artifact: Any) -> bool:
    return (isinstance(artifact, Mapping) and isinstance(artifact.get("id"), str) and bool(artifact["id"])
            and is_int(artifact.get("rev")) and artifact["rev"] >= 1 and is_hex64(artifact.get("sha256")))


def check_evidence_shards(shards: Any, ref: Mapping[str, Any], artifact: Mapping[str, Any] | None = None, summary: Any = _UNSET) -> Rejected | None:
    count = ref.get("shard_count")
    if not isinstance(shards, list) or not is_int(count) or count < 1 or len(shards) != count:
        return Rejected("/input/doc_receipt/evidence_shards", "证据分片数量非法或与主报告绑定不一致")
    digests, use_exact, tot_items, tot_cov, tot_miss = [], _valid_artifact_for_key(artifact), 0, 0, 0
    for idx, row in enumerate(shards):
        seq = idx + 1
        if not isinstance(row, Mapping):
            return Rejected(f"/input/doc_receipt/evidence_shards/{idx}", f"证据分片 {idx} 结构非法")
        path, digest, size = row.get("path"), row.get("sha256"), row.get("bytes_len")
        ic, cc, mc = row.get("item_count"), row.get("covered_count"), row.get("missing_count")
        exact = use_exact and isinstance(artifact, Mapping) and is_hex64(digest)
        path_ok = (path == evidence_shard_key(artifact, seq, digest)) if exact else (isinstance(path, str) and json_key_matches(path, "shards", digest) and path.rsplit("/", 1)[-1] == f"shard-{seq:03d}.{digest}.json")
        if (row.get("shard_id") != f"shard-{seq:03d}" or not is_int(row.get("index")) or row["index"] != seq
                or not is_int(row.get("total")) or row["total"] != count or not path_ok or not is_hex64(digest)
                or not is_int(size) or size < 2 or not all(is_int(v) and v >= 0 for v in (ic, cc, mc)) or cc + mc != ic):
            return Rejected(f"/input/doc_receipt/evidence_shards/{idx}", f"证据分片 {idx} 的元数据、路径、长度或计数非法")
        digests.append(digest)
        tot_items, tot_cov, tot_miss = tot_items + ic, tot_cov + cc, tot_miss + mc
    if sha256_hex(canonical_bytes(digests)) != ref.get("shards_sha256"):
        return Rejected("/input/doc_receipt/shards_sha256", "证据分片摘要非法或总哈希不一致")
    if summary is not _UNSET:
        vals = tuple(summary.get(k) for k in ("total_items", "covered_count", "missing_count", "inherited_count")) if isinstance(summary, Mapping) else ()
        if len(vals) != 4 or not all(is_int(v) and v >= 0 for v in vals) or vals[3] > vals[1] or vals[:3] != (tot_items, tot_cov, tot_miss):
            return Rejected("/input/doc_receipt/summary", "收据 summary 计数非法或与证据分片求和不一致")
    if not is_int(ref.get("covered_count")) or ref["covered_count"] != tot_cov:
        return Rejected("/input/doc_receipt/covered_count", "主报告 doc_receipt.covered_count 与证据分片不一致")
    if not is_int(ref.get("missing_count")) or ref["missing_count"] != tot_miss:
        return Rejected("/input/doc_receipt/missing_count", "主报告 doc_receipt.missing_count 与证据分片不一致")
    return None


def _answer_manifest(report, receipt, author, ev_root: str) -> tuple[tuple[int, str, str, int, str], ...] | Rejected:
    exits, shards = receipt.get("exits"), receipt["content_shards"]
    independence = receipt.get("independence")
    reviewers = independence.get("reviewers") if isinstance(independence, Mapping) else None
    base = "/input/doc_receipt"
    if not isinstance(exits, list):
        return Rejected(f"{base}/exits", "收据 exits 必须是数组")
    if not shards or not isinstance(reviewers, list) or len(reviewers) != len(shards):
        return Rejected(f"{base}/independence/reviewers", "执行证明列表缺失或与正文分片数不一致")
    wins: dict[int, Mapping[str, Any]] = {}
    indexes = range(1, len(shards) + 1)
    for pos, row in enumerate(exits):
        path = f"{base}/exits/{pos}"
        idx = row.get("shard_index") if isinstance(row, Mapping) else None
        if not is_int(idx) or idx not in indexes or not isinstance(row.get("ok"), bool) or (row.get("exit_code") is not None and not is_int(row["exit_code"])):
            return Rejected(path, "收据 exit 条目结构、ok、exit_code 或 shard_index 非法")
        if row["ok"] is not True:
            if row.get("terminal") == "succeeded":
                return Rejected(path, f"分片 {idx} 失败尝试却标 terminal=succeeded")
            continue
        channel, proof = row.get("channel"), row.get("read_only")
        if (row.get("terminal") != "succeeded" or row.get("exit_code") != 0 or idx in wins
                or not isinstance(channel, str) or channel not in REAL_READONLY_CHANNELS
                or not isinstance(proof, str) or proof not in READONLY_PROOFS
                or not is_int(row.get("group_index"))
                or not all(isinstance(row.get(key), str) and row[key].strip() for key in ("provider", "model"))
                or not all(is_hex64(row.get(key)) for key in ("request_hash", "answer_sha256", "prompt_sha256"))):
            return Rejected(path, f"分片 {idx} 成功尝试字段矛盾、重复或缺只读凭据")
        wins[idx] = row
    answers = receipt.get("answer_files")
    if not isinstance(answers, list) or len(answers) != len(shards):
        return Rejected(f"{base}/answer_files", "答卷清单缺失或与正文分片数不一致")
    by_index = {}
    for pos, answer in enumerate(answers):
        idx = answer.get("shard_index") if isinstance(answer, Mapping) else None
        if not is_int(idx) or idx not in indexes or idx in by_index:
            return Rejected(f"{base}/answer_files/{pos}", "答卷清单 shard_index 重复或越界")
        by_index[idx] = answer
    keys = ("shard_index", "channel", "provider", "model", "group_index", "read_only", "request_hash", "prompt_sha256")
    manifest = []
    for idx, proof in enumerate(reviewers, 1):
        win, answer = wins.get(idx), by_index[idx]
        path = f"{base}/answers/{idx}"
        if (win is None or not isinstance(proof, Mapping) or not all(type(proof.get(key)) is type(win.get(key)) and proof.get(key) == win.get(key) for key in keys)
                or answer.get("sha256") != win["answer_sha256"] or not is_int(answer.get("bytes_len"))
                or answer["bytes_len"] < 2 or answer.get("path") != f"{ev_root}/answers/shard-{idx:03d}.{answer['sha256']}.json"):
            return Rejected(path, f"分片 {idx} 缺少唯一真实只读成功尝试、执行证明或答卷绑定")
        if not review_schema.independence_from_proof(proof, author)[0]:
            return Rejected(f"{base}/independence", f"分片 {idx} 评审通道与作者通道相同或缺少独立凭据")
        manifest.append((idx, answer["path"], answer["sha256"], answer["bytes_len"], win["prompt_sha256"]))
    reviewer = report.get("reviewer")
    if not isinstance(reviewer, Mapping) or canonical_bytes(reviewer.get("channel")) != canonical_bytes(reviewers[-1]):
        return Rejected("/reviewer/channel", "主报告 reviewer.channel 与执行证明末片不一致")
    return tuple(manifest)


def _check_prior_source(psrc: Any, mode: str, revision: int, prev_revs: Sequence[int], base: str, historical: bool) -> Rejected | None:
    if psrc is None:
        return Rejected(f"{base}/prior_source", "历史 delta 收据缺少 prior_source") if (historical and mode == "delta") else None
    if mode != "delta" or not isinstance(psrc, Mapping) or set(psrc) - {"artifact_rev", "report_sha256", "receipt_sha256"}:
        return Rejected(f"{base}/prior_source", "prior_source 仅允许在 delta 模式且只含 artifact_rev/report_sha256/receipt_sha256")
    srev = psrc.get("artifact_rev")
    if not is_int(srev) or not (1 <= srev < revision) or (prev_revs and srev not in prev_revs):
        return Rejected(f"{base}/prior_source/artifact_rev", "prior_source.artifact_rev 非法、越界或不在已注册前版中")
    for key in ("report_sha256", "receipt_sha256"):
        if not is_hex64(psrc.get(key)):
            return Rejected(f"{base}/prior_source/{key}", f"prior_source.{key} 必须是 64 位小写十六进制")
    return None


def check_upstream_lines(
    upstream_lines: Any, expected_paths: set[str],
    expected_excerpts: Mapping[str, Sequence[tuple[Any, Any]]] | None = None,
    snapshots: Mapping[str, VerifiedSnapshot] | None = None,
) -> Rejected | None:
    base = "/input/doc_receipt/upstream_lines"
    if not isinstance(upstream_lines, Mapping) or upstream_lines.keys() != expected_paths:
        return Rejected(base, "收据上游展示清单的路径集合与已验材料不一致")
    snaps = snapshots or {}
    for path in sorted(upstream_lines):
        rows = upstream_lines[path]
        snap = snaps.get(path)
        max_line = len(snap.text.splitlines()) if snap is not None else None
        if (not isinstance(rows, list) or not rows
                or any(not is_int(ln) or ln < 1 or (max_line is not None and ln > max_line) for ln in rows)
                or any(prev >= curr for prev, curr in zip(rows, rows[1:]))):
            return Rejected(f"{base}/{path}", f"上游 {path} 展示行号必须是严格递增的正整数列表")
        if expected_excerpts is not None:
            auth = [ln for ln, _ in expected_excerpts.get(path, ())]
            if any(not is_int(ln) or ln < 1 for ln in auth) or rows != sorted(auth):
                return Rejected(f"{base}/{path}", f"上游 {path} 展示行号与权威材料重算不一致")
    return None


def _check_materials(report_input, receipt, execution, artifact, evidence, expected_pins, expected_materials) -> tuple[tuple[str, str], ...] | Rejected:
    rows = execution.get("upstream_materials")
    if not isinstance(rows, list):
        return Rejected(_MATERIAL_PATH, "宿主执行事实缺必填 upstream_materials")
    if evidence.error:
        return Rejected(evidence.error_path, evidence.error)
    authority = index_pins(evidence.pins)
    if authority is None or missing_pin_kinds(artifact["kind"], evidence.pins):
        return Rejected(_MATERIAL_PATH, "缺少本版权威上游 pins：摘录和声明不能核验整件")
    expected_rows = doc_materials.upstream_material_rows(evidence.snapshots)
    order = []
    paths = {artifact["path"]: artifact["sha256"]}
    for pos, row in enumerate(rows):
        if (not isinstance(row, Mapping) or not isinstance(row.get("kind"), str) or not isinstance(row.get("id"), str)
                or not is_int(row.get("rev")) or row["rev"] < 1 or not isinstance(row.get("path"), str) or not row["path"].strip()
                or not is_int(row.get("bytes_len")) or row["bytes_len"] < 0
                or not is_hex64(row.get("sha256")) or not is_hex64(row.get("content_hash"))):
            return Rejected(f"{_MATERIAL_PATH}/{pos}", "upstream_materials 条目形状非法")
        identity, path = (row["kind"], row["id"], row["rev"]), row["path"]
        if path in paths or (order and (*identity, path) <= order[-1]):
            return Rejected(f"{_MATERIAL_PATH}/{pos}", "upstream_materials 路径重复或身份排序非法")
        paths[path] = row["sha256"]
        order.append((*identity, path))
    if (len(expected_rows) != len(authority)
            or {(r["kind"], r["id"]): (r["rev"], r["content_hash"]) for r in expected_rows} != {k: (p["rev"], p["hash"]) for k, p in authority.items()}
            or rows != expected_rows):
        return Rejected(_MATERIAL_PATH, "upstream_materials 与必需上游 pins 或受信字节不一致")
    declarations = [report_input.get("pins"), receipt.get("pins")]
    if expected_pins is not None:
        declarations.append(expected_pins)
    if any(index_pins(pins) != authority or tuple(pins) != tuple(evidence.pins) for pins in declarations):
        return Rejected("/input/pins", "收据、主报告或调用方 pins 与权威 pins 的内容或顺序不一致")
    if report_input.get("materials") != paths or (expected_materials is not None and expected_materials != paths):
        return Rejected("/input/materials", "主报告或调用方 materials 与权威路径→原文 SHA 映射不一致")
    if rejection := check_upstream_lines(receipt.get("upstream_lines"), paths.keys() - {artifact["path"]}, evidence.upstream_excerpts, evidence.snapshots):
        return rejection
    return tuple(sorted(paths.items()))


def seal_prior_bytes(
    *, report: Mapping[str, Any], receipt: CheckedJSON, execution: CheckedJSON, host: HostBinding,
    materials: MaterialEvidence, expected_pins: Sequence[Mapping[str, Any]] | None = None,
    expected_materials: Mapping[str, str] | None = None,
) -> SealedBytes | Rejected:
    """按宿主、制品、材料和快照共同绑定的结果签发一个同操作凭据。"""
    historical = host.history_mode is not None
    base = "/input/prior" if historical else "/input/doc_receipt"
    report_input = report.get("input")
    ref = report_input.get("doc_receipt") if isinstance(report_input, Mapping) else None
    if (not is_hex64(host.exec_sha256) or not isinstance(host.author, Mapping)
            or not all(isinstance(host.author.get(key), str) and host.author[key].strip() for key in ("provider", "model"))):
        return Rejected(f"{base}/{'trusted_host' if historical else 'exec'}", "缺少宿主受信执行摘要或作者通道")
    try:
        rec, ex = json.loads(receipt.raw), json.loads(execution.raw)
        fixed_report, _ = canonical_bytes(dict(report)), canonical_bytes((rec, ex))
    except (TypeError, UnicodeError, ValueError):
        return Rejected(f"{base}/exec", "收据或执行事实不可解析")
    if (not isinstance(ref, Mapping) or ref.get("exec_sha256") != host.exec_sha256
            or sha256_hex(execution.raw) != host.exec_sha256 or not isinstance(ex, dict) or ex.get("schema") != EXEC_SCHEMA
            or ref.get("exec_path") != execution.path or ref.get("exec_bytes_len") != len(execution.raw)):
        return Rejected(f"{base}/exec", "宿主受信执行摘要与报告引用或执行事实不匹配")
    rec_sha = sha256_hex(receipt.raw)
    if (ref.get("schema") != RECEIPT_SCHEMA or not isinstance(rec, dict) or rec.get("schema") != RECEIPT_SCHEMA or ref.get("path") != receipt.path
            or ref.get("sha256") != rec_sha or ref.get("bytes_len") != len(receipt.raw)):
        return Rejected(base, "主报告引用与收据字节不匹配")
    identity = ex.get("artifact") if isinstance(ex.get("artifact"), Mapping) else {}
    host_keys = ("kind", "id", "rev") if historical else ART_KEYS
    report_artifact = report_input.get("artifact")
    kind, aid, revision = identity.get("kind"), identity.get("id"), identity.get("rev")
    digest, size = identity.get("sha256"), identity.get("bytes_len")
    if (identity.keys() != set(ART_KEYS) or not isinstance(kind, str) or kind not in REQUIRED_PIN_KINDS
            or not isinstance(aid, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]*", aid)
            or not is_int(revision) or revision < 1 or not is_int(size) or size < 0 or not is_hex64(digest)
            or not isinstance(identity.get("path"), str) or not identity["path"].strip()
            or not isinstance(report_artifact, Mapping) or {key: report_artifact.get(key) for key in ART_KEYS} != identity
            or not is_int(report_artifact.get("rev")) or not is_int(report_artifact.get("bytes_len"))
            or rec.get("artifact") != identity or not is_int(rec["artifact"].get("rev")) or not is_int(rec["artifact"].get("bytes_len"))
            or any(identity[key] != host.artifact.get(key) or type(identity[key]) is not type(host.artifact.get(key)) for key in host_keys)
            or report.get("type") != kind or rec.get("type") != kind
            or (host.raw is not None and (not isinstance(host.raw, bytes) or len(host.raw) != size or sha256_hex(host.raw) != digest))):
        return Rejected(f"{base}/artifact", "主报告、收据、执行事实与宿主的制品身份或字节绑定不一致")
    ev_root = evidence_root(identity)
    if receipt.path != f"{ev_root}/receipts/{rec_sha}.json":
        return Rejected(base, "收据路径不在本版规范证据目录内")
    if execution.path != f"{ev_root}/exec/{host.exec_sha256}.json":
        return Rejected(f"{base}/exec", "执行事实路径不在本版规范证据目录内")
    if (report.get("mode") not in ("baseline", "delta") or rec.get("mode") != report["mode"]
            or not isinstance(report.get("stage"), str) or not report["stage"]
            or rec.get("stage") != report.get("stage") or (historical and host.history_mode != report["mode"])):
        return Rejected(base, "主报告、收据或历史版本的 mode/stage 绑定冲突")
    if rec.get("prompt_format") != PROMPT_FORMAT:
        return Rejected(f"{base}/{'exec' if historical else 'prompt_format'}", "收据题面格式缺省或未知")
    independence = rec.get("independence")
    reviewers = independence.get("reviewers") if isinstance(independence, Mapping) else None
    same_exec = canonical_bytes([ex.get("exits"), ex.get("reviewers"), ex.get("prior_source"), ex.get("content_shards")]) == canonical_bytes([rec.get("exits"), reviewers, rec.get("prior_source"), rec.get("content_shards")])
    if not same_exec or ex.get("prompt_format") != PROMPT_FORMAT or ex.get("shard_method") != SHARD_METHOD or ex.get("delta_policy") != DELTA_POLICY:
        return Rejected(f"{base}/exec", "宿主执行事实与收据 exits/reviewers/prior_source/prompt_format/content_shards/delta_policy 不一致")
    if rejection := _check_prior_source(rec.get("prior_source"), report["mode"], revision, host.prev_revs, base, historical):
        return rejection
    facts = rec.get("facts_file")
    if not isinstance(facts, Mapping) or not is_hex64(ex.get("facts_sha256")) or ex["facts_sha256"] != facts.get("sha256"):
        return Rejected(f"{base}/exec", "宿主执行事实的 facts_sha256 缺失或与收据不一致")
    if not is_int(facts.get("bytes_len")) or facts["bytes_len"] < 2 or facts.get("path") != f"{ev_root}/facts/{facts['sha256']}.json":
        return Rejected("/input/doc_receipt/facts_file", "历史机器事实文件地址或长度非法")
    if shard_err := check_content_shards(rec.get("content_shards"), size, host.raw, digest):
        return Rejected(shard_err[0], shard_err[1])
    manifest = _answer_manifest(report, rec, host.author, ev_root)
    if isinstance(manifest, Rejected):
        return manifest
    if not is_int(ref.get("attempt_count")) or ref["attempt_count"] != len(ex["exits"]):
        return Rejected("/input/doc_receipt/attempt_count", "主报告 attempt_count 与受信执行记录尝试次数不一致")
    if report_input.get("rubric") != review_schema.RUBRIC or rec.get("rubric") != review_schema.RUBRIC:
        return Rejected("/input/rubric", f"主报告或收据 rubric 必须是 {review_schema.RUBRIC}")
    conclusion, verdict = report.get("conclusion"), rec.get("verdict")
    if conclusion not in review_schema.CONCLUSIONS or verdict != conclusion:
        return Rejected("/conclusion", "主报告 conclusion 与收据 verdict 非法或不一致")
    if not isinstance(independence.get("declared"), bool) or independence["declared"] is not report["reviewer"].get("independence_declared"):
        return Rejected("/reviewer/independence_declared", "主报告 independence_declared 与收据不一致")
    if historical and (verdict not in review_schema.PASSING_CONCLUSIONS or independence["declared"] is not True):
        return Rejected(base, "前报收据未通过或未独立，不得继承")
    material_paths = _check_materials(report_input, rec, ex, identity, materials, expected_pins, expected_materials)
    if isinstance(material_paths, Rejected):
        return material_paths
    if rejection := check_evidence_shards(rec.get("evidence_shards"), ref, identity, rec.get("summary")):
        return rejection
    path = snapshot_key(identity)
    snapshot = rec.get("snapshot")
    if snapshot != {"path": path, "sha256": digest, "bytes_len": size} or not is_int(snapshot.get("bytes_len")):
        return Rejected(f"{base}/{'artifact' if historical else 'snapshot'}", "收据原文快照地址、摘要或长度与规范制品绑定不一致")
    if problems := review_schema.validate_report(dict(report))[0]:
        return Rejected(problems[0]["path"], problems[0]["message"])
    return SealedBytes(_SEAL_TOKEN, path, digest, size, fixed_report, receipt.raw, execution.raw,
                       canonical_bytes(materials.pins), material_paths, manifest)
