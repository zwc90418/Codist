"""纯内存的同版归并、逐跳证明与确定性分片（DRW-0056/T02 R33/R34）。

本模块是评审管线的**纯证明端**：没有 ``Path``、没有会话、没有账本；历史注册事实、
正文索引与 pin map 全部由外层传入。判据沿用 ``approval-s4.md``（S4）：来源版必须证明
独立评审确实看见并引用该证据，且每跳同一业务对象与该证据消费的相关输入原文逐字节未变。
原文区间索引本体在 :mod:`codist.doc_materials`（本模块不再持有 json/Path）。
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from . import doc_facts, review_schema, slice_digest
from .canonical import sha256_hex

ART_KEYS = ("kind", "id", "rev", "path", "sha256", "bytes_len")
INHERIT_SHAS = ("report_sha256", "receipt_sha256", "shard_sha256", "artifact_sha256", "item_digest")
_PIN_KINDS = frozenset({"prd", "arch", "drawing", "milestones"})


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return review_schema.finding(code, path, message)


def stale(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(review_schema.finding("E_REVIEW_RECORD_STALE", path, message))


def scope_pairs(scope: Mapping[str, Any]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for field in review_schema.COVERAGE_FIELDS:
        items = scope.get(field) or ()
        for key in sorted({item for item in items if isinstance(item, str) and item.strip()}):
            pairs.append((field, key))
    return pairs


def explicit_pin_problem(pin: Any) -> str | None:
    """显式必需 pin 形状判定；坏形状给可读原因，不进集合查找。"""
    if not isinstance(pin, Mapping):
        return "每条必需 pin 必须是 {kind,id,rev,hash} 对象"
    if missing := [key for key in ("kind", "id", "rev", "hash") if key not in pin]:
        return f"必需 pin 缺 {missing}"
    if not isinstance(pin["kind"], str) or pin["kind"] not in _PIN_KINDS:
        return f"必需 pin 的 kind 必须是 {sorted(_PIN_KINDS)}，实际 {pin['kind']!r}"
    if not isinstance(pin["id"], str) or not pin["id"].strip():
        return "必需 pin 的 id 必须是非空字符串"
    revision = pin["rev"]
    if not is_int(revision) or revision < 1:
        return "必需 pin 的 rev 必须是 ≥1 的整数（布尔不算）"
    if not is_hex64(pin["hash"]):
        return "必需 pin 的 hash 必须是 64 位小写十六进制"
    return None

def index_pins(pins: Any) -> dict[tuple[str, str], Mapping[str, Any]] | None:
    if not isinstance(pins, (list, tuple)) or any(explicit_pin_problem(pin) for pin in pins):
        return None
    indexed = {(pin["kind"], pin["id"]): pin for pin in pins}
    return indexed if len(indexed) == len(pins) else None


def validated_inherited(mode: str, art: Mapping[str, Any], expected_pairs: Sequence[tuple[str, str]], inputs: Mapping[str, Any]) -> tuple[dict[tuple[str, str], dict[str, Any]], dict[tuple[str, str], str], list[tuple[str, str]], list[dict[str, str]]]:
    """三类分流（current / inherited / missing）互斥且覆盖完整 scope；纯内存判定。"""
    expected_set, pcheck = set(expected_pairs), inputs.get("prior_check")
    raw_inh, raw_miss, raw_cur = inputs.get("inherited"), inputs.get("delta_missing"), inputs.get("delta_current")
    p_verified = isinstance(pcheck, Mapping) and pcheck.get("supplied") is True and pcheck.get("ok") is True and pcheck.get("receipt_verified") is True
    missing_prior: dict[tuple[str, str], str] = {}
    if mode == "delta" and isinstance(raw_miss, Mapping):
        missing_prior = {pair: str(reason) for pair, reason in raw_miss.items() if pair in expected_set and isinstance(reason, str) and reason.strip()}
    unverified_prior = isinstance(pcheck, Mapping) and pcheck.get("supplied") and pcheck.get("ok") and not pcheck.get("receipt_verified") and not pcheck.get("missing_snapshot")
    has_raw_inh = isinstance(raw_inh, Mapping) and bool(raw_inh)
    cur_set = None
    if mode == "delta" and isinstance(raw_cur, Sequence) and not isinstance(raw_cur, (str, bytes)):
        cur_set = {tuple(pair) for pair in raw_cur if isinstance(pair, (list, tuple)) and len(pair) == 2}
    inh_keys = set(raw_inh) if isinstance(raw_inh, Mapping) else set()
    split_bad = mode == "delta" and (cur_set is None or bool(cur_set & inh_keys) or bool(cur_set & set(missing_prior)) or bool(inh_keys & set(missing_prior)) or (cur_set | inh_keys | set(missing_prior)) != expected_set)
    if split_bad or unverified_prior or (has_raw_inh and (mode != "delta" or not p_verified)):
        if mode == "delta" and has_raw_inh:
            missing_prior.update({pair: "prior_receipt_unverified" for pair in raw_inh if pair in expected_set and pair not in missing_prior and (cur_set is None or pair not in cur_set)})
        if cur_set is not None and not split_bad:
            pending = [pair for pair in expected_pairs if pair in cur_set]
        else:
            pending = [pair for pair in expected_pairs if pair not in missing_prior]
        message = "delta 三类分流不互斥或未覆盖完整 scope，不得按伪造来源派题" if split_bad else "前报收据未经重放验证，不得继承覆盖"
        return {}, missing_prior, pending, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/prior", message)]
    if not has_raw_inh:
        if cur_set is not None:
            return {}, missing_prior, [pair for pair in expected_pairs if pair in cur_set], []
        return {}, missing_prior, [pair for pair in expected_pairs if pair not in missing_prior], []
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for pair, row in raw_inh.items():
        if pair not in expected_set or not isinstance(row, Mapping):
            continue
        source = row.get("inherited_from")
        valid_source = isinstance(source, Mapping) and all(is_hex64(source.get(hash_key)) for hash_key in INHERIT_SHAS) and is_int(source.get("artifact_rev")) and 1 <= source["artifact_rev"] < art["rev"]
        if row.get("status") == "covered" and row.get("source") == "inherited" and row.get("verdict") == "clear" and valid_source:
            out[pair] = dict(row)
            missing_prior.pop(pair, None)
        elif pair not in missing_prior:
            missing_prior[pair] = "invalid_inherited_metadata"
    if cur_set is not None:
        pending = [pair for pair in expected_pairs if pair in cur_set]
    else:
        pending = [pair for pair in expected_pairs if pair not in out and pair not in missing_prior]
    return out, missing_prior, pending, []


# --------------------------------------------------------------------------- #
# 项摘要与逐跳比较
# --------------------------------------------------------------------------- #


def _obj_raw_bytes(tinfo: Any, oid: tuple[Any, ...], *, excl_pin: bool = False) -> tuple[bytes, ...]:
    span = tinfo[7][0].get(oid)
    if span is None:
        return ()
    start, end, raw_json = span[0], span[1], tinfo[3]
    exclusion = tinfo[7][1].get(oid)
    if excl_pin and exclusion is not None:
        return (raw_json[start : exclusion[0]].encode("utf-8"), raw_json[exclusion[1] : end].encode("utf-8"))
    return (raw_json[start:end].encode("utf-8"),)


def _compare_objects(left: Any, right: Any, oids: Sequence[tuple[Any, ...]], *, excl_pin: bool = False) -> str:
    for oid in dict.fromkeys(oids):
        left_bytes = _obj_raw_bytes(left, oid, excl_pin=excl_pin)
        right_bytes = _obj_raw_bytes(right, oid, excl_pin=excl_pin)
        if not left_bytes and not right_bytes:
            return "unverifiable"
        if left_bytes != right_bytes:
            return "changed"
    return "ok"


def _compare_prd_pair(left: Any, right: Any, pair: tuple[str, str]) -> str:
    left_deps, right_deps = left[5].get(pair), right[5].get(pair)
    if not left_deps or not right_deps:
        return "unverifiable"
    if left_deps != right_deps:
        return "changed"
    return _compare_objects(left, right, left_deps)


def hop_objects_status(left_node: Mapping[str, Any], right_node: Mapping[str, Any], pair: tuple[str, str], evidence: Mapping[str, Any], bound_indexes: Mapping[str, Any]) -> str:
    """同一业务对象与她消费的相关输入在相邻两跳之间是否逐字节未变。"""
    left_tinfo, right_tinfo = left_node.get("tinfo"), right_node.get("tinfo")
    if left_tinfo is None or right_tinfo is None or not left_tinfo[6] or not right_tinfo[6]:
        return "unverifiable"
    left_deps, right_deps = left_tinfo[5].get(pair), right_tinfo[5].get(pair)
    if not left_deps or not right_deps:
        return "unverifiable"
    if left_deps != right_deps:
        return "changed"
    target, cited_oid = evidence["target"], evidence["oid"]
    cites_pin = bool(evidence.get("cites_pin"))
    kind = bound_indexes.get("kind")
    left_map, right_map = left_node.get("pin_map") or {}, right_node.get("pin_map") or {}
    prd_key = next((key for key in left_map if key[0] == "prd"), None)
    excl_pin = kind == "drawing" and prd_key is not None and left_map.get(prd_key) != right_map.get(prd_key) and not (target == ("self",) and cites_pin)
    status = _compare_objects(left_tinfo, right_tinfo, (*left_deps, *((cited_oid,) if target == ("self",) else ())), excl_pin=excl_pin)
    if status != "ok":
        return status
    if target[0] == "up":
        upstream_key = (target[1], target[2])
        if upstream_key not in left_map or upstream_key not in right_map:
            return "unverifiable"
        left_up, right_up = left_node.get("upstream", {}).get(upstream_key), right_node.get("upstream", {}).get(upstream_key)
        if left_up is None or right_up is None:
            return "unverifiable"
        if upstream_key[0] == "prd" and cited_oid[0] == "req":
            status = _compare_prd_pair(left_up["tinfo"], right_up["tinfo"], ("req_refs", cited_oid[1]))
        else:
            status = _compare_objects(left_up["tinfo"], right_up["tinfo"], (cited_oid,))
        if status != "ok":
            return status
    if prd_key is not None and prd_key in right_map and left_map[prd_key] != right_map[prd_key]:
        task = next((item for item in (right_node.get("block", {}).get("tasks") or ()) if isinstance(item, Mapping) and item.get("task_id") == pair[1]), None)
        traces = task.get("traces") if isinstance(task, Mapping) else None
        if kind == "drawing" and pair[0] == "tasks" and isinstance(traces, Mapping):
            consumers = [("req_refs", req) for req in (traces.get("req_refs") or ()) if isinstance(req, str)]
            consumers += [("ac_refs", ac) for ac in (traces.get("ac_refs") or ()) if isinstance(ac, str)]
        elif pair[0] in ("req_refs", "ac_refs") and kind in ("drawing", "arch", "milestones"):
            consumers = [pair]
        else:
            consumers = []
        if consumers:
            left_up, right_up = left_node.get("upstream", {}).get(prd_key), right_node.get("upstream", {}).get(prd_key)
            if left_up is None or right_up is None:
                return "unverifiable"
            for key in consumers:
                status = _compare_prd_pair(left_up["tinfo"], right_up["tinfo"], key)
                if status != "ok":
                    return status
    return "ok"


def pins_status(kind: str, block: Mapping[str, Any], current_map: Mapping[tuple[str, str], Mapping[str, Any]] | None, prior_map: Mapping[tuple[str, str], Mapping[str, Any]] | None, current_upstream: Mapping[Any, Any] | None, prior_upstream: Mapping[Any, Any] | None) -> str:
    """相邻两跳的完整 pin 集合是否等价（换钉不等价只按切片/严格比较判）。"""
    if current_map is None or prior_map is None:
        return "unverifiable"
    if set(current_map) != set(prior_map):
        return "changed"
    changed = False
    for key, current_pin in current_map.items():
        prior_pin = prior_map[key]
        if current_pin["rev"] == prior_pin["rev"]:
            changed = changed or current_pin["hash"] != prior_pin["hash"]
            continue
        left, right = (prior_upstream or {}).get(key), (current_upstream or {}).get(key)
        if left is None or right is None:
            return "unverifiable"
        verdict = slice_digest.verify_upstream_pin(key[0], left["block"], right["block"], slice_digest.consumer_subscription(kind, block, key[0], key[1]))
        if not verdict.equivalent:
            if verdict.reason not in ("slice_changed", "strict_mismatch"):
                return "unverifiable"
            changed = True
    return "changed" if changed else "eq"


def prove_hops(nodes: Sequence[Mapping[str, Any]], evidence: Mapping[str, Any] | None, edge_cache: dict[tuple[int, int], str] | None = None, *, kind: str = "") -> str:
    """逐跳证明：项摘要、pin 等价与对象原文在整条链上都不变，才算 ``ok``。"""
    pair = evidence.get("pair") if isinstance(evidence, Mapping) else None
    if pair is None:
        return "unverifiable"
    for index, (left, right) in enumerate(zip(nodes, nodes[1:])):
        is_last = index == len(nodes) - 2
        digest = (left.get("digests") or {}).get(pair)
        if not digest or digest != (right.get("digests") or {}).get(pair):
            return "cur_changed" if is_last else "mid_changed"
        edge_key = (left["rev"], right["rev"])
        if edge_cache is None or edge_key not in edge_cache:
            status = pins_status(kind, right.get("block") or {}, right.get("pin_map"), left.get("pin_map"), right.get("upstream"), left.get("upstream"))
            if edge_cache is not None:
                edge_cache[edge_key] = status
        else:
            status = edge_cache[edge_key]
        if status != "eq":
            if status == "unverifiable":
                return "pins_unverifiable"
            return "cur_changed" if is_last else "mid_changed"
    if not isinstance(evidence.get("target"), tuple) or evidence.get("oid") is None:
        return "unverifiable"
    for index, (left, right) in enumerate(zip(nodes, nodes[1:])):
        status = hop_objects_status(left, right, pair, evidence, {"kind": kind})
        if status != "ok":
            if status == "changed":
                return "cur_changed" if index == len(nodes) - 2 else "mid_changed"
            return "unverifiable"
    return "ok"


# --------------------------------------------------------------------------- #
# 确定性分片与行映射（纯内存；只对已读字节或已冻结分片工作）
# --------------------------------------------------------------------------- #
def shard_text(text: str, *, max_bytes: int = 48 * 1024, _count_prefix: bool = False) -> list[dict[str, Any]]:
    """Deterministic, lossless UTF-8 sharding covering exact byte range 0..len(text.encode('utf-8'))."""
    if not is_int(max_bytes) or max_bytes < 16:
        raise ValueError("max_bytes must be an integer >= 16")
    if not text:
        return [{"index": 1, "total": 1, "start_line": 1, "end_line": 1, "start_byte": 0, "end_byte": 0, "sha256": sha256_hex(b""), "text": "", "lines": [(1, "")]}]
    pieces: list[tuple[int, str, int]] = []
    for line_number, line in enumerate(text.splitlines(keepends=True), 1):
        prefix = len(f"L{line_number}: ".encode("utf-8")) + 1 if _count_prefix else 0
        capacity = max(1, max_bytes - prefix)
        encoded_length = len(line.encode("utf-8"))
        if encoded_length <= capacity:
            pieces.append((line_number, line, encoded_length + prefix))
            continue
        buffer: list[str] = []
        size = 0
        for char in line:
            char_length = len(char.encode("utf-8"))
            if buffer and size + char_length > capacity:
                pieces.append((line_number, "".join(buffer), size + prefix))
                buffer, size = [], 0
            buffer.append(char)
            size += char_length
        if buffer:
            pieces.append((line_number, "".join(buffer), size + prefix))
    chunks: list[dict[str, Any]] = []
    current: list[str] = []
    current_lines: list[tuple[int, str]] = []
    cost, offset, start_line, end_line = 0, 0, pieces[0][0], pieces[0][0]
    for line_number, part, part_cost in (*pieces, (-1, "", max_bytes + 1)):
        if current and (line_number == -1 or cost + part_cost > max_bytes):
            joined = "".join(current)
            raw = joined.encode("utf-8")
            chunks.append({"start_line": start_line, "end_line": end_line, "start_byte": offset, "end_byte": offset + len(raw), "sha256": sha256_hex(raw), "text": joined, "lines": current_lines})
            offset, current, current_lines, cost, start_line = offset + len(raw), [], [], 0, line_number
        if line_number != -1:
            current.append(part)
            current_lines.append((line_number, part.rstrip("\r\n")))
            cost, end_line = cost + part_cost, line_number
    return [{"index": index, "total": len(chunks), **chunk} for index, chunk in enumerate(chunks, 1)]


def assign_pending_buckets(body_shards: Sequence[Mapping[str, Any]], pending: Sequence[tuple[str, str]], text: str = "") -> list[list[tuple[str, str]]]:
    buckets: list[list[tuple[str, str]]] = [[] for _ in body_shards]
    for pair in pending:
        index = next((position for position, shard in enumerate(body_shards) if pair[1] in shard["text"]), None)
        if index is None and text and (found := text.find(pair[1])) >= 0:
            byte_offset = len(text[:found].encode("utf-8"))
            index = next((position for position, shard in enumerate(body_shards) if shard["start_byte"] <= byte_offset < shard["end_byte"]), 0)
        buckets[0 if index is None else index].append(pair)
    return buckets


def shard_line_maps(raw: bytes, content_shards: Sequence[Mapping[str, Any]]) -> tuple[dict[int, dict[int, str]], dict[int, str]]:
    text = raw.decode("utf-8")
    if not text:
        return {shard["index"]: {1: ""} for shard in content_shards}, {shard["index"]: "" for shard in content_shards}
    spans: list[tuple[int, int, int]] = []
    offset = 0
    for line_number, line in enumerate(text.splitlines(keepends=True), 1):
        byte_length = len(line.encode("utf-8"))
        spans.append((line_number, offset, offset + byte_length))
        offset += byte_length
    maps: dict[int, dict[int, str]] = {}
    texts: dict[int, str] = {}
    for shard in content_shards:
        start, end, index = shard["start_byte"], shard["end_byte"], shard["index"]
        texts[index], line_map = raw[start:end].decode("utf-8"), {}
        for line_number, line_start, line_end in spans:
            if line_end <= start:
                continue
            if line_start >= end:
                break
            segment = raw[max(start, line_start) : min(end, line_end)].decode("utf-8").rstrip("\r\n")
            line_map[line_number] = line_map.get(line_number, "") + segment
        maps[index] = line_map or {1: ""}
    return maps, texts


#: 公开别名：操作会话与编排层通过它使用已注册前版 pin 形状判定。
valid_prd_pin = doc_facts._valid_prd_pin


def shard_char_windows(raw: bytes, c_shards: Sequence[Mapping[str, Any]], shard_texts: Mapping[int, str], *, shards_trusted: bool) -> dict[int, tuple[tuple[int, int], ...]]:
    """Map each content shard index to compatible raw-char ranges (unique when exec-trusted or single-shard)."""
    char_cur, bounds = 0, {}
    for cs in c_shards:
        clen = len(shard_texts[cs["index"]])
        bounds[cs["index"]] = (char_cur, char_cur + clen, cs["start_byte"], cs["end_byte"])
        char_cur += clen
    if shards_trusted or len(c_shards) <= 1:
        return {idx: ((sc, ec),) for idx, (sc, ec, _, _) in bounds.items()}
    crlf_ambig: dict[int, tuple[int, int]] = {}
    boff = coff = 0
    for line in raw.decode("utf-8").splitlines(keepends=True):
        blen, clen = len(line.encode("utf-8")), len(line)
        if line.endswith("\r\n") and clen > 2:
            crlf_ambig[boff + blen - 2] = crlf_ambig[boff + blen - 1] = (coff + clen - 2, coff + clen - 1)
        boff += blen
        coff += clen
    return {idx: tuple((a, b) for a in (crlf_ambig.get(sb, (sc,)) if sb > 0 else (sc,)) for b in (crlf_ambig.get(eb, (ec,)) if eb < len(raw) else (ec,)) if a <= b) for idx, (sc, ec, sb, eb) in bounds.items()}

def check_content_shards(shards: Any, size: Any, raw: bytes | None, digest: str | None = None) -> tuple[str, str] | None:
    base = "/input/doc_receipt/content_shards"
    if not isinstance(shards, list) or not is_int(size) or size < 0 or (size and not shards) or (raw is not None and len(raw) != size):
        return base, "缺少正文分片清单或快照长度不匹配"
    cursor, last_line = 0, 1
    for index, shard in enumerate(shards, 1):
        if not isinstance(shard, Mapping):
            return base, f"正文分片 {index} 结构非法"
        start, end, sline, eline = shard.get("start_byte"), shard.get("end_byte"), shard.get("start_line"), shard.get("end_line")
        if (not all(is_int(shard.get(k)) for k in ("index", "total", "start_byte", "end_byte"))
                or shard["index"] != index or shard["total"] != len(shards) or start != cursor or end < cursor or not is_hex64(shard.get("sha256"))):
            return base, f"正文分片 {index} 不连续、类型非法或 SHA-256 非法"
        if not is_int(sline) or not is_int(eline) or sline < last_line or eline < sline:
            return f"{base}/{index - 1}/start_line", f"正文分片 {index} 声明行区间非法"
        if len(shards) == 1 and start == 0 and end == size and digest is not None and shard["sha256"] != digest:
            return f"{base}/0/sha256", "单片整件正文分片 SHA-256 与制品不一致"
        if raw is not None and sha256_hex(raw[start:end]) != shard["sha256"]:
            return base, f"正文分片 {index} 字节与 SHA-256 不匹配"
        cursor, last_line = end, eline
    return None if cursor == size else (base, f"正文分片总字节 {cursor} != {size}")

def replay_shard_plan(raw: bytes, c_shards: Sequence[Mapping[str, Any]], scope_items: Sequence[tuple[str, str]], *, shards_trusted: bool) -> tuple[dict[int, dict[int, str]], dict[int, str], dict[int, tuple[int, int, int, int]], dict[int, tuple[tuple[int, int], ...]], list[dict[str, Any]], list[list[tuple[str, str]]], dict[tuple[str, str], int]]:
    """Rebuild shard line maps, compatible char windows, and deterministic item-to-shard buckets from verified shards."""
    lmaps, texts = shard_line_maps(raw, c_shards)
    win_map = shard_char_windows(raw, c_shards, texts, shards_trusted=shards_trusted)
    char_cur, char_bounds = 0, {}
    for cs in c_shards:
        actual = sorted(lmaps[cs["index"]])
        if cs.get("start_line") != actual[0] or cs.get("end_line") != actual[-1]:
            raise ValueError(f"正文分片 {cs['index']} 声明行区间与原文实际行号不符")
        clen = len(texts[cs["index"]])
        char_bounds[cs["index"]] = (char_cur, char_cur + clen, cs["start_byte"], cs["end_byte"])
        char_cur += clen
    replay_sh = [{"index": cs["index"], "total": cs["total"], "start_line": cs.get("start_line", 1), "end_line": cs.get("end_line", 1), "start_byte": cs["start_byte"], "end_byte": cs["end_byte"], "text": texts[cs["index"]], "lines": sorted(lmaps[cs["index"]].items())} for cs in c_shards]
    all_bkts = assign_pending_buckets(replay_sh, scope_items, raw.decode("utf-8"))
    return lmaps, texts, char_bounds, win_map, replay_sh, all_bkts, {p: sh["index"] for sh, bkt in zip(replay_sh, all_bkts) for p in bkt}
