"""文档执行包的元数据与原文读取授权。调用方提供首读的 JSON 和独立材料事实。"""
from __future__ import annotations

import json
import re
from dataclasses import InitVar, dataclass
from typing import Any, Mapping, Sequence

from . import review_schema
from .canonical import canonical_bytes, sha256_hex
from .doc_delta import ART_KEYS, explicit_pin_problem, is_hex64, is_int
from .doc_materials import VerifiedSnapshot

RECEIPT_SCHEMA = "codist/doc-review-receipt@1"
EXEC_SCHEMA = "codist/doc-review-exec@1"
PROMPT_FORMAT = "canonical-json-v2"
SHARD_METHOD = "utf8-prefix-v1"
DELTA_POLICY = "s4-object-v1"
REAL_READONLY_CHANNELS = frozenset({"codex", "agy", "custom-cli"})
READONLY_PROOFS = frozenset({"argv", "declared"})
REQUIRED_PIN_KINDS = {"prd": (), "arch": ("prd",), "drawing": ("prd", "arch"), "milestones": ("prd",)}

_MATERIAL_PATH = "/input/doc_receipt/exec/upstream_materials"
_EVIDENCE_ROOT = r"reviews/evidence/[A-Z][A-Z0-9-]*\.rev[1-9][0-9]*\.[0-9a-f]{12}"
_SEAL_TOKEN = object()


def evidence_root(artifact: Mapping[str, Any]) -> str:
    return f"reviews/evidence/{artifact['id']}.rev{artifact['rev']}.{artifact['sha256'][:12]}"


def snapshot_key(artifact: Mapping[str, Any]) -> str:
    return f"{evidence_root(artifact)}/snapshots/{artifact['sha256']}.raw"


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


@dataclass(frozen=True, slots=True)
class MaterialEvidence:
    pins: Sequence[Mapping[str, Any]] | None
    snapshots: Mapping[str, VerifiedSnapshot]
    error: str = ""
    error_path: str = _MATERIAL_PATH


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


def check_content_shards(shards: Any, size: int, raw: bytes | None) -> str:
    if not isinstance(shards, list) or (size and not shards) or (raw is not None and len(raw) != size):
        return "缺少正文分片清单或快照长度不匹配"
    cursor = 0
    for index, shard in enumerate(shards, 1):
        if not isinstance(shard, Mapping):
            return f"正文分片 {index} 结构非法"
        start, end = shard.get("start_byte"), shard.get("end_byte")
        if (not all(is_int(shard.get(key)) for key in ("index", "total", "start_byte", "end_byte"))
                or shard["index"] != index or shard["total"] != len(shards)
                or start != cursor or end < cursor or not is_hex64(shard.get("sha256"))
                or (raw is not None and sha256_hex(raw[start:end]) != shard["sha256"])):
            return f"正文分片 {index} 不连续、类型非法或 SHA-256 不匹配"
        cursor = end
    return "" if cursor == size else f"正文分片总字节 {cursor} != {size}"


def check_evidence_shards(shards: Any, ref: Mapping[str, Any]) -> Rejected | None:
    count = ref.get("shard_count")
    if not isinstance(shards, list) or not is_int(count) or len(shards) != count:
        return Rejected("/input/doc_receipt/evidence_shards", "证据分片数量与主报告绑定不一致")
    digests = [row.get("sha256") if isinstance(row, Mapping) else None for row in shards]
    if not all(is_hex64(digest) for digest in digests) or sha256_hex(canonical_bytes(digests)) != ref.get("shards_sha256"):
        return Rejected("/input/doc_receipt/shards_sha256", "证据分片摘要非法或总哈希不一致")
    return None


def _answer_manifest(report, receipt, author) -> tuple[tuple[int, str, str, int, str], ...] | Rejected:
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
        if not is_int(idx) or idx not in indexes or (row.get("exit_code") is not None and not is_int(row["exit_code"])):
            return Rejected(path, "收据 exit 条目结构、exit_code 或 shard_index 非法")
        if row.get("ok") is not True:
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
                or answer["bytes_len"] < 0 or not json_key_matches(answer.get("path"), "answers", answer["sha256"])
                or answer["path"].rsplit("/", 1)[-1] != f"shard-{idx:03d}.{answer['sha256']}.json"):
            return Rejected(path, f"分片 {idx} 缺少唯一真实只读成功尝试、执行证明或答卷绑定")
        if not review_schema.independence_from_proof(proof, author)[0]:
            return Rejected(f"{base}/independence", f"分片 {idx} 评审通道与作者通道相同或缺少独立凭据")
        manifest.append((idx, answer["path"], answer["sha256"], answer["bytes_len"], win["prompt_sha256"]))
    reviewer = report.get("reviewer")
    if not isinstance(reviewer, Mapping) or reviewer.get("channel") != reviewers[-1]:
        return Rejected("/reviewer/channel", "主报告 reviewer.channel 与执行证明末片不一致")
    return tuple(manifest)


def _index_pins(pins):
    if not isinstance(pins, (list, tuple)) or any(explicit_pin_problem(pin) for pin in pins):
        return None
    indexed = {(pin["kind"], pin["id"]): pin for pin in pins}
    return indexed if len(indexed) == len(pins) else None


def _check_materials(report_input, receipt, execution, artifact, evidence, expected_pins, expected_materials) -> tuple[tuple[str, str], ...] | Rejected:
    rows = execution.get("upstream_materials")
    if not isinstance(rows, list):
        return Rejected(_MATERIAL_PATH, "宿主执行事实缺必填 upstream_materials")
    if evidence.error:
        return Rejected(evidence.error_path, evidence.error)
    authority = _index_pins(evidence.pins)
    if authority is None or set(REQUIRED_PIN_KINDS[artifact["kind"]]) - {kind for kind, _ in authority}:
        return Rejected(_MATERIAL_PATH, "缺少本版权威上游 pins：摘录和声明不能核验整件")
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
        snap, pin = evidence.snapshots.get(path), authority.get(identity[:2])
        if (snap is None or pin is None or (row["rev"], row["content_hash"]) != (pin["rev"], pin["hash"])
                or (snap.kind, snap.artifact_id, snap.rev, snap.path) != (*identity, path)
                or (snap.raw_sha256, len(snap.raw), snap.content_hash) != (row["sha256"], row["bytes_len"], row["content_hash"])):
            return Rejected(_MATERIAL_PATH, f"上游 {path} 的身份或受信字节与 exec 不一致")
        paths[path] = snap.raw_sha256
        order.append((*identity, path))
    if len(order) != len(authority) or {identity[:2] for identity in order} != authority.keys():
        return Rejected(_MATERIAL_PATH, "upstream_materials 与必需上游 pins 不是一一对应")
    declarations = [report_input.get("pins"), receipt.get("pins")]
    if expected_pins is not None:
        declarations.append(expected_pins)
    if any(_index_pins(pins) != authority or tuple(pins) != tuple(evidence.pins) for pins in declarations):
        return Rejected("/input/pins", "收据、主报告或调用方 pins 与权威 pins 的内容或顺序不一致")
    if report_input.get("materials") != paths or (expected_materials is not None and expected_materials != paths):
        return Rejected("/input/materials", "主报告或调用方 materials 与权威路径→原文 SHA 映射不一致")
    upstream_lines = receipt.get("upstream_lines")
    if not isinstance(upstream_lines, Mapping) or upstream_lines.keys() != paths.keys() - {artifact["path"]}:
        return Rejected("/input/doc_receipt/upstream_lines", "收据上游展示清单的路径集合与已验材料不一致")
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
        fixed_report = canonical_bytes(dict(report))
    except (TypeError, UnicodeError, ValueError):
        return Rejected(f"{base}/exec", "收据或执行事实不可解析")
    if (not isinstance(ref, Mapping) or ref.get("exec_sha256") != host.exec_sha256
            or sha256_hex(execution.raw) != host.exec_sha256 or not isinstance(ex, dict) or ex.get("schema") != EXEC_SCHEMA
            or ref.get("exec_path") != execution.path or ref.get("exec_bytes_len") != len(execution.raw)):
        return Rejected(f"{base}/exec", "宿主受信执行摘要与报告引用或执行事实不匹配")
    if (ref.get("schema") != RECEIPT_SCHEMA or not isinstance(rec, dict) or rec.get("schema") != RECEIPT_SCHEMA or ref.get("path") != receipt.path
            or ref.get("sha256") != sha256_hex(receipt.raw) or ref.get("bytes_len") != len(receipt.raw)):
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
    if (report.get("mode") not in ("baseline", "delta") or rec.get("mode") != report["mode"]
            or not isinstance(report.get("stage"), str) or not report["stage"]
            or rec.get("stage") != report.get("stage") or (historical and host.history_mode != report["mode"])):
        return Rejected(base, "主报告、收据或历史版本的 mode/stage 绑定冲突")
    if rec.get("prompt_format") != PROMPT_FORMAT:
        return Rejected(f"{base}/{'exec' if historical else 'prompt_format'}", "收据题面格式缺省或未知")
    independence = rec.get("independence")
    reviewers = independence.get("reviewers") if isinstance(independence, Mapping) else None
    try:
        same_shards = canonical_bytes(ex.get("content_shards")) == canonical_bytes(rec.get("content_shards"))
    except (TypeError, UnicodeError, ValueError):
        return Rejected("/input/doc_receipt/content_shards", "正文分片元数据不可解析")
    if (ex.get("exits") != rec.get("exits") or ex.get("reviewers") != reviewers
            or ex.get("prior_source") != rec.get("prior_source") or ex.get("prompt_format") != PROMPT_FORMAT
            or ex.get("shard_method") != SHARD_METHOD or ex.get("delta_policy") != DELTA_POLICY
            or not same_shards):
        return Rejected(f"{base}/exec", "宿主执行事实与收据 exits/reviewers/prior_source/prompt_format/content_shards/delta_policy 不一致")
    facts = rec.get("facts_file")
    if not isinstance(facts, Mapping) or not is_hex64(ex.get("facts_sha256")) or ex["facts_sha256"] != facts.get("sha256"):
        return Rejected(f"{base}/exec", "宿主执行事实的 facts_sha256 缺失或与收据不一致")
    if not is_int(facts.get("bytes_len")) or facts["bytes_len"] < 0 or not json_key_matches(facts.get("path"), "facts", facts["sha256"]):
        return Rejected("/input/doc_receipt/facts_file", "历史机器事实文件地址或长度非法")
    if error := check_content_shards(rec.get("content_shards"), size, host.raw):
        return Rejected("/input/doc_receipt/content_shards", error)
    manifest = _answer_manifest(report, rec, host.author)
    if isinstance(manifest, Rejected):
        return manifest
    if historical and (not isinstance(rec.get("verdict"), str) or rec["verdict"] not in review_schema.PASSING_CONCLUSIONS
                       or rec["verdict"] != report.get("conclusion")
                       or independence.get("declared") is not True or report["reviewer"].get("independence_declared") is not True):
        return Rejected(base, "前报收据未通过或未独立，不得继承")
    material_paths = _check_materials(report_input, rec, ex, identity, materials, expected_pins, expected_materials)
    if isinstance(material_paths, Rejected):
        return material_paths
    if rejection := check_evidence_shards(rec.get("evidence_shards"), ref):
        return rejection
    path = snapshot_key(identity)
    snapshot = rec.get("snapshot")
    if snapshot != {"path": path, "sha256": digest, "bytes_len": size} or not is_int(snapshot.get("bytes_len")):
        return Rejected(f"{base}/{'artifact' if historical else 'snapshot'}", "收据原文快照地址、摘要或长度与规范制品绑定不一致")
    return SealedBytes(_SEAL_TOKEN, path, digest, size, fixed_report, receipt.raw, execution.raw,
                       canonical_bytes(materials.pins), material_paths, manifest)
