"""Document review execution service: read-only transport, host-local coverage, sharded receipts (DRW-0056/T02)."""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from . import review_channel, review_rubric, review_schema
from .canonical import canonical_bytes, sha256_hex
from .doc_delta import ART_KEYS, INHERIT_SHAS, is_hex64, is_int, scope_pairs, stale, validated_inherited
from .doc_delta import assign_pending_buckets, shard_line_maps, shard_text
from .doc_receipt_binding import DELTA_POLICY, EXEC_SCHEMA, PROMPT_FORMAT, READONLY_PROOFS, REAL_READONLY_CHANNELS, RECEIPT_SCHEMA, SHARD_METHOD, evidence_root, json_key_matches, snapshot_key

def _art_ref(a: Mapping[str, Any]) -> dict[str, Any]:
    return {key: a[key] for key in ART_KEYS}

DOC_TYPES = frozenset({"prd", "arch", "drawing", "milestones"})
SHARD_SCHEMA, FAILURE_SCHEMA, FACTS_SCHEMA = "codist/doc-review-shard@1", "codist/doc-review-failure@1", "codist/doc-review-facts@1"
MAX_REPORT_BYTES = review_schema.MAX_REPORT_BYTES
DEFAULT_PROMPT_BYTES, DEFAULT_SHARD_BYTES = 48 * 1024, 16 * 1024
DEFAULT_ANSWER_BYTES, TRANSPORT_WRAPPER_RESERVE = review_channel.review_lenses.MAX_ANSWER_BYTES, 256
ITEM_VERDICTS, SIMULATED_CHANNELS = frozenset({"clear", "finding"}), frozenset({"fake"})
_FINDING_STR_KEYS = ("severity", "status", "code", "path", "message", "summary", "id", "owner", "due", "artifact", "fix")

@dataclass(frozen=True, slots=True)
class EffectivePolicy:
    effective_at: str; kinds: frozenset[str] = DOC_TYPES; trusted_source: str = ""
@dataclass(frozen=True, slots=True)
class DocReviewResult:
    ok: bool; verdict: str; code: str; report: dict[str, Any]; report_bytes: bytes; receipt: dict[str, Any]
    shards: tuple[dict[str, Any], ...]; files: dict[str, bytes]; failure_path: str; failure_report: dict[str, Any] | None; failure_bytes: bytes; findings: tuple[dict[str, str], ...]

def requires_doc_receipt(policy: EffectivePolicy | None, *, kind: str, object_at: str | None = None) -> bool:
    """Switchover seam for T03: accepts only host-trusted EffectivePolicy, never report flags."""
    if policy is None: return False
    if not isinstance(policy, EffectivePolicy): raise TypeError("policy must be an EffectivePolicy from trusted host state")
    if not review_schema.is_offset_time(policy.effective_at): raise ValueError("policy.effective_at must be an offset-aware ISO-8601 timestamp")
    if kind not in policy.kinds: return False
    if not object_at or not review_schema.is_offset_time(object_at): return True
    p_dt = datetime.fromisoformat(policy.effective_at.replace("Z", "+00:00"))
    return datetime.fromisoformat(object_at.replace("Z", "+00:00")) >= p_dt

def _json_bytes(obj: Any) -> bytes: return canonical_bytes(obj) + b"\n"
def _js(obj: Any, *, sort_keys: bool = True) -> str: return json.dumps(obj, ensure_ascii=False, sort_keys=sort_keys)
def _dedup_dicts(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    seen: set[bytes] = set()
    return [dict(r) for r in rows if (cb := canonical_bytes(r)) not in seen and not seen.add(cb)]
def _merge_nested(dst: dict[str, Any], src: Mapping[str, Any], conflicts: list[str], path: str) -> None:
    for key in sorted(src):
        val, sub = src[key], f"{path}/{key}"
        if key not in dst: dst[key] = json.loads(_js(val))
        elif isinstance(dst[key], dict) and isinstance(val, Mapping): _merge_nested(dst[key], val, conflicts, sub)
        elif isinstance(dst[key], list) and isinstance(val, list):
            seen = {canonical_bytes(x) for x in dst[key]}
            dst[key].extend(x for x in val if (cb := canonical_bytes(x)) not in seen and not seen.add(cb))
        elif canonical_bytes(dst[key]) != canonical_bytes(val): conflicts.append(sub)

def _rubric_brief(doc_type: str, mode: str, facts: Mapping[str, Any], *, sort_keys: bool = True) -> str:
    if doc_type == "prd" and mode == "baseline": return "PRD baseline 六问: " + "; ".join(f"{q.id}({q.code}:{q.title})" for q in review_rubric.PRD_BASELINE_QUESTIONS) + f" | omissions={_js(facts.get('omissions') or [], sort_keys=sort_keys)}"
    if doc_type == "prd": return f"PRD delta 五档={list(review_rubric.PRD_DELTA_LEVELS)} exits={list(review_rubric.PRD_DELTA_EXITS)} | level={facts.get('level')!r} impact={_js(facts.get('impact') or {}, sort_keys=sort_keys)}"
    if doc_type == "arch": return f"ARCH 双线({', '.join(f'{ln}:{list(review_rubric.ARCH_LINE_FOCUS[ln])}' for ln in review_rubric.ARCH_LINES)}) | candidates={_js(facts.get('candidates') or [], sort_keys=sort_keys)}"
    if doc_type == "milestones": return ("里程碑 baseline 四反模式: " + "; ".join(f"{p.id}({p.code}:{p.title})" for p in review_rubric.MILESTONE_PATTERNS)) if mode == "baseline" else f"里程碑 delta: to_state={_js(facts.get('to_state') or {}, sort_keys=sort_keys)} drawing_advice 必填"
    return "图纸四问(N4): " + "; ".join(f"{q.id}({q.code}:{q.title})" for q in review_rubric.DRAWING_QUESTIONS) + f" | ac_verdicts={list(review_rubric.AC_VERDICTS)} ac_refs={facts.get('ac_refs') or []}"

def build_doc_prompt(artifact: Mapping[str, Any], mode: str, stage: str, shard: Mapping[str, Any], assigned: Sequence[str], pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any], materials: Sequence[str], *, upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]] | None = None, header_only: bool = False, sort_keys: bool = True) -> str:
    up_block = "".join(f"UPSTREAM[{m}]:\n" + "\n".join(f"L{ln}: {t}" for ln, t in rows) + "\n" for m in sorted(upstream_excerpts or ()) if (rows := upstream_excerpts[m]))  # type: ignore[index]
    hdr = (
        f"[codist-doc-review] type={artifact['kind']} mode={mode} stage={stage} id={artifact['id']} rev={artifact['rev']} "
        f"path={artifact['path']} sha256={artifact['sha256']} shard={shard['index']}/{shard['total']} lines={shard['start_line']}-{shard['end_line']}\n"
        f"RUBRIC({review_rubric.RUBRIC}): {_rubric_brief(artifact['kind'], mode, facts, sort_keys=sort_keys)}\n"
        f"PINS: {_js(list(pins), sort_keys=sort_keys)}\nMATERIALS: {_js(list(materials), sort_keys=sort_keys)}\nASSIGNED_KEYS: {_js(list(assigned), sort_keys=sort_keys)}\n{up_block}"
        '返回 JSON: {"snapshot_sha256":"...","items":[{"key":"...","verdict":"clear|finding","reason":"...",'
        '"evidence":{"material":"...","line":1,"quote":"..."}}],"rubric":{...},"findings":[...]}\nCONTENT:\n'
    )
    if header_only: return hdr
    lines = shard.get("lines") or [(shard["start_line"] + i, ln) for i, ln in enumerate(shard["text"].splitlines())]
    return hdr + "\n".join(f"L{ln}: {txt}" for ln, txt in lines) + "\n"

def decode_doc_answer(raw: bytes) -> tuple[dict[str, Any] | None, str]:
    try: obj = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError) as exc: return None, f"答卷不是合法 UTF-8 JSON: {exc}"
    if not isinstance(obj, dict) or not isinstance(obj.get("items"), list) or not all(isinstance(it, dict) for it in obj["items"]):
        return None, "答卷必须是包含对象数组 items 的 JSON 对象"
    if "findings" in obj:
        if not isinstance(obj["findings"], list) or not all(isinstance(it, dict) for it in obj["findings"]): return None, "答卷 findings 必须是对象数组"
        for it in obj["findings"]:
            if any(k in it and not isinstance(it[k], str) for k in _FINDING_STR_KEYS): return None, "答卷 finding 字符串字段类型非法"
            if "evidence" in it and (not isinstance(it["evidence"], list) or not all(isinstance(e, (str, dict)) for e in it["evidence"])): return None, "答卷 finding.evidence 类型非法"
    if ("rubric" in obj and not isinstance(obj["rubric"], dict)) or ("coverage" in obj and not isinstance(obj["coverage"], dict)): return None, "答卷 rubric/coverage 必须是对象"
    return obj, ""

def verify_evidence(evidence: Any, upstream_lines: Mapping[str, Mapping[int, str]], *, art_path: str, shard_lines: Mapping[int, str]) -> tuple[bool, str]:
    """Single shared evidence verifier for producer and replay: only accepts lines actually shown in prompt."""
    if not isinstance(evidence, Mapping) or not isinstance(mat := evidence.get("material"), str):
        return False, f"unknown_material:{evidence.get('material') if isinstance(evidence, Mapping) else None!r}"
    if (line_map := shard_lines if mat == art_path else upstream_lines.get(mat)) is None: return False, f"unknown_material:{mat!r}"
    line, end_line, quote = evidence.get("line"), evidence.get("end_line", evidence.get("line")), evidence.get("quote")
    if not is_int(line) or not is_int(end_line) or line < 1 or end_line < line: return False, f"line_out_of_range:{line!r}-{end_line!r}"
    if any(ln not in line_map for ln in range(line, end_line + 1)): return False, f"line_outside_shard:{line}-{end_line}"
    span = "\n".join(line_map[ln] for ln in range(line, end_line + 1))
    if not isinstance(quote, str) or not quote.strip() or quote not in span: return False, f"quote_not_at_line:{mat}:{line}"
    return True, ""
def valid_item_key(value: Any) -> str: return value if isinstance(value, str) and value and value == value.strip() else ""
def _build_evidence_shards(artifact: Mapping[str, Any], records: Sequence[Mapping[str, Any]], root_dir: str, *, max_shard_bytes: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, bytes], list[dict[str, str]]]:
    if not is_int(max_shard_bytes) or max_shard_bytes < 512: raise ValueError("max_shard_bytes must be an integer >= 512")
    ordered, art_ref, probs, bounded = sorted(records, key=lambda r: (str(r.get("field", "")), str(r.get("key", "")))), _art_ref(artifact), [], []
    probe = lambda its: len(_json_bytes({"schema": SHARD_SCHEMA, "shard_id": "shard-999", "index": 999, "total": 999, "artifact": art_ref, "items": its}))
    for rec in ordered:
        row = dict(rec)
        if probe([row]) > max_shard_bytes:
            probs.append(review_schema.finding("E_FIELD_OUT_OF_RANGE", f"/evidence_shards/{row.get('key', '')}", f"单项证据 {row.get('key', '')} 超过分片上限 {max_shard_bytes}"))
            row = {"field": row.get("field", ""), "key": row.get("key", ""), "status": "missing", "source": "current", "reason": "evidence_exceeds_shard_limit"}
        bounded.append(row)
    groups, cur = [], []
    for rec in bounded:
        if cur and probe(cur + [rec]) > max_shard_bytes: groups.append(cur); cur = [rec]
        else: cur.append(rec)
    groups.append(cur); shards, manifest, files = [], [], {}
    for idx, items in enumerate(groups, 1):
        sid = f"shard-{idx:03d}"
        shard = {"schema": SHARD_SCHEMA, "shard_id": sid, "index": idx, "total": len(groups), "artifact": art_ref, "items": items}
        raw = _json_bytes(shard); sha = sha256_hex(raw); path = f"{root_dir}/shards/{sid}.{sha}.json"
        if len(raw) > max_shard_bytes:
            probs.append(review_schema.finding("E_FIELD_OUT_OF_RANGE", f"/evidence_shards/{sid}", f"证据分片 {sid} 长度 {len(raw)} 超过上限 {max_shard_bytes}")); continue
        files[path] = raw; shards.append(shard); cov = sum(1 for it in items if it.get("status") == "covered")
        manifest.append({"shard_id": sid, "index": idx, "total": len(groups), "path": path, "sha256": sha, "bytes_len": len(raw), "item_count": len(items), "covered_count": cov, "missing_count": len(items) - cov})
    return shards, manifest, files, probs
def _run_rubric(doc_type: str, mode: str, report: Mapping[str, Any], block: Any, facts: Mapping[str, Any]) -> dict[str, Any]:
    if doc_type == "prd":
        return review_rubric.prd_baseline(report, facts.get("omissions") or ()) if mode == "baseline" else review_rubric.prd_delta(report, level=str(facts.get("level") or ""), impact=facts.get("impact") or {})
    if doc_type == "arch": return review_rubric.arch_review(report, facts.get("candidates") or ())
    if doc_type == "milestones":
        ts = facts.get("to_state") if isinstance(facts.get("to_state"), Mapping) else {}
        return review_rubric.milestone_baseline(report) if mode == "baseline" else review_rubric.milestone_delta(report, provable=bool(ts.get("provable")), gaps=ts.get("gaps") or (), downstream_drawings=facts.get("downstream_drawings") or ())
    return review_rubric.drawing_four(report, block, ac_refs=facts.get("ac_refs") or (), sandbox=False, arch=facts.get("arch"))
def _score_shard_items(
    ans: Mapping[str, Any], bmap: Mapping[str, str], expected_keys: set[str], seen_keys: set[str],
    upstream_lines: Mapping[str, Mapping[int, str]], art_path: str, shard: Mapping[str, Any], ans_sha: str, st: dict[str, Any],
) -> None:
    shard_lines: dict[int, str] = {}
    for ln, txt in shard.get("lines") or (): shard_lines[ln] = shard_lines.get(ln, "") + txt
    for entry in ans["items"]:
        key = valid_item_key(entry.get("key"))
        if not key or key not in expected_keys or key not in bmap:
            st["unknown"].append(str(entry.get("key") or "<invalid>")); continue
        pair = (bmap[key], key)
        if key in seen_keys:
            st["duplicate"].append(key); st["verified"].pop(pair, None); st["failed_reason"][pair] = "duplicate_key"; continue
        seen_keys.add(key)
        v_val, r_val = entry.get("verdict"), entry.get("reason")
        if not isinstance(v_val, str) or v_val not in ITEM_VERDICTS or not isinstance(r_val, str) or not r_val.strip():
            st["failed_reason"][pair] = "invalid_item_verdict_or_reason"; continue
        ev_ok, ev_err = verify_evidence(entry.get("evidence"), upstream_lines, art_path=art_path, shard_lines=shard_lines)
        if not ev_ok:
            st["forged"].append({"key": key, "reason": ev_err}); st["failed_reason"][pair] = f"forged_evidence:{ev_err}"; continue
        st["verified"][pair] = {
            "field": pair[0], "key": key, "status": "covered", "source": "current", "verdict": v_val,
            "reason": r_val.strip(), "evidence": dict(entry["evidence"]), "shard_index": shard["index"], "answer_sha256": ans_sha,
        }
def plan_content_shards(artifact: Mapping[str, Any], mode: str, stage: str, pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any], upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]], upstream_lines: Mapping[str, Mapping[int, str]], text: str, scope_items: Sequence[tuple[str, str]], *, max_prompt_bytes: int = DEFAULT_PROMPT_BYTES) -> tuple[list[dict[str, Any]], dict[tuple[str, str], int], str]:
    """Deterministically freeze content shards and item-to-shard assignment for the full scope under max_prompt_bytes."""
    mat_labels, effective_limit = sorted({artifact["path"], *upstream_lines}), max_prompt_bytes - TRANSPORT_WRAPPER_RESERVE
    min_hdr = len(build_doc_prompt(artifact, mode, stage, {"index": 1, "total": 1, "start_line": 1, "end_line": 1}, (), pins, facts, mat_labels, upstream_excerpts=upstream_excerpts, header_only=True).encode("utf-8"))
    if effective_limit <= min_hdr:
        return shard_text(text, max_bytes=max(16, max_prompt_bytes), _count_prefix=True), {}, f"题面元信息 {min_hdr}+{TRANSPORT_WRAPPER_RESERVE} 字节超出 max_prompt_bytes={max_prompt_bytes}"
    body_budget = max(16, effective_limit - min_hdr)
    while True:
        body_shards = shard_text(text, max_bytes=body_budget, _count_prefix=True)
        buckets = assign_pending_buckets(body_shards, scope_items, text)
        over = max((len(build_doc_prompt(artifact, mode, stage, sh, [k for _, k in bkt], pins, facts, mat_labels, upstream_excerpts=upstream_excerpts).encode("utf-8")) - effective_limit for sh, bkt in zip(body_shards, buckets)), default=0)
        if over <= 0 or body_budget <= 16: break
        body_budget = max(16, body_budget - max(over, (body_budget + 3) // 4))
    return body_shards, {p: sh["index"] for sh, bkt in zip(body_shards, buckets) for p in bkt}, ""

def _execute_shards(
    artifact: Mapping[str, Any], mode: str, stage: str, pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any],
    upstream_excerpts: Mapping[str, Sequence[tuple[int, str]]], upstream_lines: Mapping[str, Mapping[int, str]],
    text: str, pending: Sequence[tuple[str, str]], expected_keys: set[str],
    groups: Sequence[Mapping[str, Any]], probe_result: Mapping[str, Any], execute: Any, request: Any, max_prompt_bytes: int, max_answer_bytes: int,
    *, planned_shards: Sequence[Mapping[str, Any]] | None = None, scope_pairs_all: Sequence[tuple[str, str]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    st: dict[str, Any] = {
        "exits": [], "answer_blobs": {}, "unknown": [], "duplicate": [], "forged": [], "conflicts": [],
        "host_findings": [], "model_findings": [], "rubric": {}, "arch_lines": None,
        "verified": {}, "failed_reason": {}, "shard_proofs": [], "transport_ok": True,
    }
    def _fail_shard(code: str, path: str, msg: str, reason: str, items: Sequence[tuple[str, str]], *, transport: bool = True) -> None:
        if transport: st["transport_ok"] = False
        st["host_findings"].append(review_schema.finding(code, path, msg)); st["failed_reason"].update({p: reason for p in items})
    mat_labels, effective_limit = sorted({artifact["path"], *upstream_lines}), max_prompt_bytes - TRANSPORT_WRAPPER_RESERVE
    if planned_shards is not None: body_shards = [dict(sh) for sh in planned_shards]
    else:
        body_shards, _, plan_err = plan_content_shards(artifact, mode, stage, pins, facts, upstream_excerpts, upstream_lines, text, scope_pairs_all if scope_pairs_all is not None else pending, max_prompt_bytes=max_prompt_bytes)
        if plan_err: _fail_shard("E_FIELD_OUT_OF_RANGE", "/prompt", plan_err, "prompt_header_too_large", pending); return body_shards, st
    buckets = assign_pending_buckets(body_shards, pending, text)
    seen_keys, seq = set(), 0
    for shard, bucket in zip(body_shards, buckets):
        bmap, sidx = {k: f for f, k in bucket}, shard["index"]
        prompt_text = build_doc_prompt(artifact, mode, stage, shard, [k for _, k in bucket], pins, facts, mat_labels, upstream_excerpts=upstream_excerpts)
        if len(prompt_bytes := prompt_text.encode("utf-8")) > effective_limit:
            _fail_shard("E_FIELD_OUT_OF_RANGE", f"/shards/{sidx}", f"分片 {sidx} 题面超长 {len(prompt_bytes)}+{TRANSPORT_WRAPPER_RESERVE}", f"prompt_too_large:shard-{sidx}", bucket); continue
        prompt_sha, attempt_slots, cur_slot = sha256_hex(prompt_bytes), [], [[]]
        def _per_attempt_prompt(ch_name: str, _ans_path: str) -> str:
            slot: list[str] = []
            if ch_name not in SIMULATED_CHANNELS: attempt_slots.append(slot)
            cur_slot[0] = slot; return prompt_text
        def _checked_decode(raw_ans: bytes) -> tuple[dict[str, Any] | None, str]:
            dec, err = decode_doc_answer(raw_ans)
            if dec is None and raw_ans: cur_slot[0].append(sha256_hex(raw_ans))
            return dec, err
        tr = review_channel.readonly_transport(groups, probe_result, _per_attempt_prompt, _checked_decode, execute, request, max_bytes=max_answer_bytes, log_tag="doc_review")
        for att_idx, att in enumerate(tr.attempts):
            seq += 1; rec_ex = {**att.to_dict(), "attempt": seq, "shard_index": sidx, "prompt_sha256": prompt_sha}
            shas = attempt_slots[att_idx] if att_idx < len(attempt_slots) else []
            if rec_ex.get("answer_sha256") is None and rec_ex.get("terminal") == "invalid_answer" and shas:
                rec_ex["answer_sha256"] = shas[-1]; rec_ex["source"] = rec_ex.get("source") or "rejected_candidate"
            st["exits"].append(rec_ex)
        if not tr.ok or tr.answer is None or tr.raw is None or tr.proof is None:
            _fail_shard("E_FIELD_MISSING", f"/shards/{sidx}", f"分片 {sidx} 未取得合格只读答卷: {tr.summary or 'transport_failed'}", f"transport_failed:shard-{sidx}", bucket); continue
        win_att = tr.attempts[-1] if tr.attempts else None
        st["shard_proofs"].append({**dict(tr.proof), "shard_index": sidx, "channel": win_att.channel if win_att else "", "request_hash": win_att.request_hash if win_att else "", "prompt_sha256": prompt_sha})
        ans_sha, ans = sha256_hex(tr.raw), tr.answer; st["answer_blobs"][sidx] = (ans_sha, tr.raw)
        if ans.get("snapshot_sha256") != artifact["sha256"]:
            _fail_shard("E_REVIEW_RECORD_STALE", "/input/artifact/sha256", f"分片 {sidx} 答卷 snapshot_sha256 不匹配", "snapshot_sha256_mismatch", bucket, transport=False); continue
        if isinstance(ans.get("rubric"), dict): _merge_nested(st["rubric"], ans["rubric"], st["conflicts"], "/rubric")
        if artifact["kind"] == "arch" and isinstance(ans.get("coverage"), Mapping) and isinstance(ans["coverage"].get("lines"), dict):
            st["arch_lines"] = {} if st["arch_lines"] is None else st["arch_lines"]
            _merge_nested(st["arch_lines"], ans["coverage"]["lines"], st["conflicts"], "/coverage/lines")
        st["model_findings"].extend(dict(it) for it in (ans.get("findings") or ()))
        _score_shard_items(ans, bmap, expected_keys, seen_keys, upstream_lines, artifact["path"], shard, ans_sha, st)
    return body_shards, st
def _assemble_bundle(ctx: Mapping[str, Any], *, ind_ok: bool, verdict: str, host_findings: Sequence[Mapping[str, str]]) -> tuple[Any, ...]:
    art, proofs, summary, ev_root = ctx["artifact"], ctx["shard_proofs"], ctx["summary"], ctx["ev_root"]
    last_proof = proofs[-1] if proofs else None
    snap_path = snapshot_key(art)
    facts_bytes = _json_bytes({"schema": FACTS_SCHEMA, "artifact": _art_ref(art), "facts": ctx["facts"]})
    facts_sha = sha256_hex(facts_bytes); facts_path = f"{ev_root}/facts/{facts_sha}.json"
    content_shards = [{k: v for k, v in s.items() if k not in ("text", "lines")} for s in ctx["body_shards"]]
    receipt = {
        "schema": RECEIPT_SCHEMA, "prompt_format": PROMPT_FORMAT, "type": ctx["doc_type"], "mode": ctx["mode"], "stage": ctx["stage"], "artifact": _art_ref(art),
        **({"prior_source": ctx["prior_source"]} if ctx.get("prior_source") is not None else {}),
        "snapshot": {"path": snap_path, "sha256": art["sha256"], "bytes_len": art["bytes_len"]},
        "facts_file": {"path": facts_path, "sha256": facts_sha, "bytes_len": len(facts_bytes)},
        "pins": ctx["pins"], "rubric": review_rubric.RUBRIC, "content_shards": content_shards,
        "exits": ctx["exits"], "answer_files": ctx["ans_manifest"], "evidence_shards": ctx["ev_manifest"],
        "upstream_lines": {k: sorted(v) for k, v in ctx["upstream_lines"].items()},
        "independence": {"declared": ind_ok, "note": ctx["ind_note"], "reviewer": last_proof, "reviewers": proofs}, "summary": summary, "verdict": verdict,
    }
    rec_bytes = _json_bytes(receipt); rec_sha = sha256_hex(rec_bytes); rec_path = f"{ev_root}/receipts/{rec_sha}.json"
    exec_bytes = _json_bytes({
        "schema": EXEC_SCHEMA, "artifact": _art_ref(art), "prompt_format": PROMPT_FORMAT, "facts_sha256": facts_sha,
        "shard_method": SHARD_METHOD, "content_shards": content_shards, "delta_policy": DELTA_POLICY,
        "upstream_materials": ctx.get("upstream_materials") or [],
        **({"prior_source": ctx["prior_source"]} if ctx.get("prior_source") is not None else {}),
        "exits": ctx["exits"], "reviewers": proofs,
    })
    exec_sha = sha256_hex(exec_bytes); exec_path = f"{ev_root}/exec/{exec_sha}.json"
    doc_ref = {"schema": RECEIPT_SCHEMA, "path": rec_path, "sha256": rec_sha, "bytes_len": len(rec_bytes), "exec_path": exec_path, "exec_sha256": exec_sha, "exec_bytes_len": len(exec_bytes), "shard_count": len(ctx["ev_manifest"]), "shards_sha256": sha256_hex(canonical_bytes([s["sha256"] for s in ctx["ev_manifest"]])), "covered_count": summary["covered_count"], "missing_count": summary["missing_count"], "attempt_count": len(ctx["exits"])}
    brief = f"doc_review type={ctx['doc_type']} mode={ctx['mode']} stage={ctx['stage']} {art['id']} rev{art['rev']} covered={summary['covered_count']}/{summary['total_items']} shards={len(ctx['ev_manifest'])} conclusion={verdict} {ctx['ind_note']}"
    report: dict[str, Any] = {
        "schema": review_schema.SCHEMA, "type": ctx["doc_type"], "mode": ctx["mode"], "stage": ctx["stage"],
        "input": {"artifact": art, "pins": ctx["pins"], "rubric": review_rubric.RUBRIC, "materials": ctx["materials"], "doc_receipt": doc_ref},
        "coverage": ctx["coverage"], "findings": ctx["base_findings"], "exits": [], "conclusion": verdict,
        "reviewer": {"by": "codist.doc_review", "role": "reviewer", "independence_declared": ind_ok, **({"channel": last_proof} if last_proof else {})},
        "at": ctx["at"], "brief": brief[:review_schema.MAX_BRIEF_CHARS], **({"rubric": ctx["rubric"]} if ctx["rubric"] else {}),
    }
    fail_rep = None if verdict in review_schema.PASSING_CONCLUSIONS else {"schema": FAILURE_SCHEMA, "type": ctx["doc_type"], "verdict": "fail", "artifact": art, "at": ctx["at"], "receipt": doc_ref, "exits": ctx["exits"], "findings": list(host_findings), "coverage": ctx["coverage"], "summary": summary}
    fail_bytes = _json_bytes(fail_rep) if fail_rep is not None else b""
    bundle_files = {snap_path: ctx["raw"], facts_path: facts_bytes, exec_path: exec_bytes, rec_path: rec_bytes}
    return receipt, report, bundle_files, f"reviews/attempts/{art['id']}.rev{art['rev']}.{sha256_hex(fail_bytes or rec_bytes)}.fail.json", fail_rep, fail_bytes

def _early_input_failure(host_findings: Sequence[Mapping[str, str]], at: str) -> DocReviewResult:
    cov = {f: [] for f in review_schema.COVERAGE_FIELDS}
    summary = {"total_items": 0, "covered_count": 0, "missing_count": 0, "inherited_count": 0, "unknown_keys": [], "duplicate_keys": [], "forged_evidence": []}
    fail_rep = {"schema": FAILURE_SCHEMA, "type": "", "verdict": "fail", "artifact": None, "at": at, "receipt": None, "exits": [], "findings": [dict(f) for f in host_findings], "coverage": cov, "summary": summary}
    fail_bytes = _json_bytes(fail_rep)
    return DocReviewResult(ok=False, verdict="fail", code=str(host_findings[0]["code"]), report={}, report_bytes=b"", receipt={}, shards=(), files={}, failure_path=f"reviews/attempts/invalid.{sha256_hex(fail_bytes)}.fail.json", failure_report=fail_rep, failure_bytes=fail_bytes, findings=tuple(dict(f) for f in host_findings))

def _plan_matches(plan: Any, artifact: Mapping[str, Any], mode: str, stage: str, pins: Sequence[Mapping[str, Any]], facts: Mapping[str, Any], up_excerpts: Mapping[str, Sequence[tuple[int, str]]], up_lines: Mapping[str, Mapping[int, str]], text: str, expected_pairs: Sequence[tuple[str, str]], max_prompt_bytes: int) -> bool:
    if not (isinstance(plan, Mapping) and isinstance(plan.get("body_shards"), list) and plan.get("max_prompt_bytes") == max_prompt_bytes and plan.get("shard_method") == SHARD_METHOD and plan.get("artifact_sha256") == artifact["sha256"]): return False
    exp_sh, exp_ps, exp_err = plan_content_shards(artifact, mode, stage, pins, facts, up_excerpts, up_lines, text, expected_pairs, max_prompt_bytes=max_prompt_bytes)
    return not exp_err and plan["body_shards"] == exp_sh and isinstance(plan.get("pair_shard"), Mapping) and plan["pair_shard"] == exp_ps

def run_document_review(
    receipt_inputs: Mapping[str, Any], raw: bytes, groups: Sequence[Mapping[str, Any]], probe_result: Mapping[str, Any], *,
    execute: Any = None, request: Any = None, author_channel: Any = None, at: str = review_schema.AT_UNSPECIFIED,
    max_prompt_bytes: int = DEFAULT_PROMPT_BYTES, max_shard_bytes: int = DEFAULT_SHARD_BYTES, max_answer_bytes: int = DEFAULT_ANSWER_BYTES,
) -> DocReviewResult:
    """Execute read-only document review, verify items locally, build sharded receipts without publishing."""
    inputs_bad = receipt_inputs.get("ok") is False
    host_findings = [dict(f) for f in (receipt_inputs.get("findings") or ())]
    if inputs_bad and not host_findings:
        fallback_code = str(receipt_inputs.get("code") or "")
        if fallback_code not in review_schema.CODES: fallback_code = "E_FIELD_MISSING"
        host_findings.append(review_schema.finding(fallback_code, "/input", "候选机器事实或前置输入不可核"))
    raw_art, raw_axes, raw_scope = receipt_inputs.get("artifact"), receipt_inputs.get("axes"), receipt_inputs.get("scope")
    if inputs_bad and not (isinstance(raw_art, Mapping) and all(k in raw_art for k in ART_KEYS) and isinstance(raw_axes, Mapping) and "mode" in raw_axes and "stage" in raw_axes and isinstance(raw_scope, Mapping)):
        return _early_input_failure(host_findings, at)
    artifact = dict(receipt_inputs["artifact"])
    doc_type, mode, stage = str(artifact["kind"]), str(receipt_inputs["axes"]["mode"]), str(receipt_inputs["axes"]["stage"])
    if doc_type not in DOC_TYPES or sha256_hex(raw) != artifact["sha256"] or len(raw) != artifact["bytes_len"]:
        raise ValueError("invalid document type or raw bytes mismatch injected snapshot identity")
    scope, pins = receipt_inputs["scope"], list(receipt_inputs.get("pins") or ())
    facts, block = dict(receipt_inputs.get("machine_facts") or {}), receipt_inputs.get("block")
    materials, text = dict(receipt_inputs.get("materials") or {artifact["path"]: artifact["sha256"]}), raw.decode("utf-8")
    up_excerpts, up_lines = {}, {}
    for k, rows in (receipt_inputs.get("upstream_excerpts") or {}).items():
        if isinstance(k, str) and k != artifact["path"] and k in materials and isinstance(rows, Sequence):
            if clean := [(int(ln), str(txt)) for ln, txt in rows if is_int(ln) and ln >= 1 and isinstance(txt, str)]:
                up_excerpts[k] = clean; up_lines[k] = dict(clean)
    expected_pairs = scope_pairs(scope)
    inherited, missing_prior, pending, inh_findings = validated_inherited(mode, artifact, expected_pairs, receipt_inputs)
    plan, planned_shards, plan_findings = receipt_inputs.get("shard_plan"), None, []
    if not inputs_bad and plan is not None:
        if _plan_matches(plan, artifact, mode, stage, pins, facts, up_excerpts, up_lines, text, expected_pairs, max_prompt_bytes): planned_shards = plan["body_shards"]
        else: plan_findings.append(review_schema.finding("E_REVIEW_RECORD_STALE", "/input/shard_plan", "冻结分片计划缺 body_shards/pair_shard 或与本轮重算的预算、快照不一致"))
    host_findings.extend(inh_findings); host_findings.extend(plan_findings)
    prior_failed = isinstance(pcheck := receipt_inputs.get("prior_check"), Mapping) and pcheck.get("supplied") is True and pcheck.get("ok") is not True
    skip_exec = inputs_bad or bool(inh_findings) or bool(plan_findings) or prior_failed
    if skip_exec:
        fail_rsn = "prior_evidence_stale" if prior_failed else ("shard_plan_budget_mismatch" if plan_findings else ("invalid_delta_split" if inh_findings else "invalid_inputs"))
        body_shards, st = shard_text(text, max_bytes=max(16, max_prompt_bytes), _count_prefix=True), {"exits": [], "answer_blobs": {}, "unknown": [], "duplicate": [], "forged": [], "conflicts": [], "host_findings": [], "model_findings": [], "rubric": {}, "arch_lines": None, "verified": {}, "failed_reason": {p: fail_rsn for p in pending}, "shard_proofs": [], "transport_ok": False}
    else: body_shards, st = _execute_shards(artifact, mode, stage, pins, facts, up_excerpts, up_lines, text, pending, {k for _, k in pending}, groups, probe_result, execute, request, max_prompt_bytes, max_answer_bytes, planned_shards=planned_shards, scope_pairs_all=expected_pairs)
    host_findings.extend(st["host_findings"])
    ev_root = evidence_root(artifact)
    item_records = [inherited[p] if p in inherited else {"field": p[0], "key": p[1], "status": "missing", "source": "inherited", "reason": missing_prior[p]} if p in missing_prior else st["verified"][p] if p in st["verified"] else {"field": p[0], "key": p[1], "status": "missing", "source": "current", "reason": st["failed_reason"].get(p, "omitted_from_answer")} for p in expected_pairs]
    shards, ev_manifest, shard_files, shard_probs = _build_evidence_shards(artifact, item_records, ev_root, max_shard_bytes=max_shard_bytes)
    host_findings.extend(shard_probs)
    final_items = [it for sh in shards for it in sh["items"]] if shard_probs else item_records
    missing = [r for r in final_items if r["status"] != "covered"]
    if not plan_findings: host_findings.extend(review_schema.finding("E_FIELD_MISSING", f"/coverage/{r['field']}", f"应审项 {r['key']} 未覆盖（{r['reason']}）") for r in missing if r.get("source") == "inherited")
    for label, vals, path in (("未知/越界键", st["unknown"], "/items"), ("重复键", st["duplicate"], "/items"), ("跨分片冲突键", st["conflicts"], "/rubric")):
        if vals: host_findings.append(review_schema.finding("E_FIELD_OUT_OF_RANGE", path, f"答卷含{label}: {sorted(set(vals))}"))
    if st["forged"]: host_findings.append(review_schema.finding("E_FIELD_OUT_OF_RANGE", "/items/evidence", f"答卷证据位置核对失败: {st['forged'][:4]}"))
    if not skip_exec: host_findings.extend(review_schema.finding("E_FIELD_MISSING", f"/coverage/{r['field']}", f"应审项 {r['key']} 未覆盖（{r['reason']}）") for r in missing if r.get("source") != "inherited")
    coverage: dict[str, Any] = {f: sorted(r["key"] for r in final_items if r["field"] == f and r["status"] == "covered") for f in review_schema.COVERAGE_FIELDS}
    if st["arch_lines"] is not None: coverage["lines"] = st["arch_lines"]
    ans_files, ans_manifest = {}, []
    for i, (sha, raw_a) in sorted(st["answer_blobs"].items()):
        ap = f"{ev_root}/answers/shard-{i:03d}.{sha}.json"; ans_files[ap] = raw_a; ans_manifest.append({"shard_index": i, "path": ap, "sha256": sha, "bytes_len": len(raw_a)})
    ind_checks = [review_schema.independence_from_proof(p, author_channel) for p in st["shard_proofs"]]
    all_ind = bool(body_shards) and len(ind_checks) == len(body_shards) and all(ok for ok, _ in ind_checks) and bool(st["exits"]) and not any(ex.get("channel") in SIMULATED_CHANNELS for ex in st["exits"])
    ind_note = ind_checks[0][1] if all_ind else next((n for ok, n in ind_checks if not ok), "未声明独立性（缺真实外部通道执行）")
    base_findings = _dedup_dicts(st["model_findings"])
    if any(r.get("verdict") == "finding" for r in final_items if r.get("status") == "covered") and not base_findings:
        host_findings.append(review_schema.finding("E_FIELD_MISSING", "/findings", "逐项答卷含 finding 判级但 findings 数组为空"))
    summary = {"total_items": len(final_items), "covered_count": len(final_items) - len(missing), "missing_count": len(missing), "inherited_count": len(inherited), "unknown_keys": sorted(set(st["unknown"])), "duplicate_keys": sorted(set(st["duplicate"])), "forged_evidence": st["forged"]}
    if st["transport_ok"] and not inh_findings and not st["conflicts"]:
        pre_c = "fail" if (host_findings or review_schema.conclusion_from_findings(base_findings) == "fail") else ("pass" if not base_findings else "pass-with-notes")
        probe_rep = {"type": doc_type, "mode": mode, "stage": stage, "input": {"artifact": artifact, "pins": pins}, "coverage": coverage, "findings": base_findings, "conclusion": pre_c, **({"rubric": st["rubric"]} if st["rubric"] else {})}
        host_findings.extend(dict(rf) for rf in _run_rubric(doc_type, mode, probe_rep, block, facts)["findings"] if rf.get("severity") == "block")
    final_ok = st["transport_ok"] and not host_findings and review_schema.conclusion_from_findings(base_findings) != "fail"
    final_conc = ("pass" if not base_findings else "pass-with-notes") if final_ok else "fail"
    prior_source = dict(ps) if isinstance(pcheck := receipt_inputs.get("prior_check"), Mapping) and pcheck.get("receipt_verified") is True and isinstance(ps := pcheck.get("prior_source"), Mapping) and is_int(ps.get("artifact_rev")) and is_hex64(ps.get("report_sha256")) and is_hex64(ps.get("receipt_sha256")) else None
    ctx = {"artifact": artifact, "raw": raw, "facts": facts, "doc_type": doc_type, "mode": mode, "stage": stage, "pins": pins, "materials": materials, "coverage": coverage, "base_findings": base_findings, "rubric": st["rubric"], "body_shards": body_shards, "exits": st["exits"], "ans_manifest": ans_manifest, "ev_manifest": ev_manifest, "shard_proofs": st["shard_proofs"], "ind_note": ind_note, "summary": summary, "at": at, "ev_root": ev_root, "upstream_lines": up_lines, "prior_source": prior_source, "upstream_materials": list(receipt_inputs.get("upstream_materials") or ())}
    receipt, report, bfiles, fail_path, fail_rep, fail_bytes = _assemble_bundle(ctx, ind_ok=all_ind if final_ok else False, verdict=final_conc, host_findings=host_findings)
    schema_probs, canonical = review_schema.validate_report(report)
    if schema_probs:
        host_findings.extend(schema_probs); final_ok, final_conc, canonical = False, "fail", b""
        receipt, report, bfiles, fail_path, fail_rep, fail_bytes = _assemble_bundle(ctx, ind_ok=False, verdict="fail", host_findings=host_findings)
    return DocReviewResult(
        ok=final_ok, verdict=final_conc, code=host_findings[0]["code"] if host_findings else ("" if final_ok else "E_MILESTONE_NOT_READY"),
        report=report, report_bytes=(canonical + b"\n") if canonical else b"", receipt=receipt, shards=tuple(shards),
        files={**ans_files, **shard_files, **bfiles}, failure_path=fail_path, failure_report=fail_rep, failure_bytes=fail_bytes, findings=tuple(host_findings),
    )


def read_checked_json(reader: Callable[[str], bytes], path: Any, sha: Any, size: Any, schema: str | None, role: str) -> tuple[dict[str, Any] | None, bytes | None, str]:
    if not json_key_matches(path, role, sha) or not is_int(size) or size < 0:
        return None, None, f"{role} 对象的逻辑路径、摘要或长度非法"
    try:
        data = reader(path)
        raw = data if type(data) is bytes else memoryview(data).tobytes()
        obj = json.loads(raw.decode("utf-8"))
    except (AttributeError, OSError, KeyError, TypeError, UnicodeError, ValueError) as exc:
        return None, None, f"读/解析 {path} 失败: {exc}"
    return (obj, raw, "") if (sha256_hex(raw) == sha and len(raw) == size and isinstance(obj, dict) and (not schema or obj.get("schema") == schema)) else (None, None, f"{path} 哈希、长度或 schema 不匹配")


def verify_shard_executions(report: Mapping[str, Any], manifest: tuple, expected_sha: Any, reader: Callable[[str], bytes], expected_buckets: Mapping[int, set[str]], expected_prompts: Mapping[int, set[str]], findings: list[dict[str, str]]) -> tuple[dict[int, str], dict[int, dict[str, dict[str, Any]]], list[dict[str, Any]], dict[str, Any], dict[str, Any] | None, list[str]]:
    ans_shas, ans_items, raw_findings, merged_rubric, arch_lines, conflicts = {}, {}, [], {}, None, []
    seen_ans_keys = set()
    for idx, path, sha, size, prompt_sha in manifest:
        if idx in expected_prompts and prompt_sha not in expected_prompts[idx]:
            stale(findings, f"/input/doc_receipt/answers/{idx}", f"分片 {idx} 执行题面摘要与重建题面不匹配")
            continue
        a_obj, a_raw, a_err = read_checked_json(reader, path, sha, size, None, "answers")
        dec, dec_err = decode_doc_answer(a_raw) if a_raw is not None else (None, a_err)
        if a_obj is None or dec is None or dec.get("snapshot_sha256") != expected_sha: stale(findings, f"/input/doc_receipt/answers/{idx}", dec_err or a_err or f"分片 {idx} 答卷 snapshot_sha256 不匹配"); continue
        if isinstance(dec.get("rubric"), dict): _merge_nested(merged_rubric, dec["rubric"], conflicts, "/rubric")
        if report.get("type") == "arch" and isinstance(dec.get("coverage"), Mapping) and isinstance(dec["coverage"].get("lines"), dict): arch_lines = {} if arch_lines is None else arch_lines; _merge_nested(arch_lines, dec["coverage"]["lines"], conflicts, "/coverage/lines")
        raw_findings.extend(dict(it) for it in (dec.get("findings") or ())); ans_shas[idx], per_shard, allowed_keys = sha, {}, expected_buckets.get(idx, set())
        for it in dec["items"]:
            k, v, r, ev = valid_item_key(it.get("key")), it.get("verdict"), it.get("reason"), it.get("evidence")
            if not k or k not in allowed_keys or k in seen_ans_keys or not isinstance(v, str) or v not in ITEM_VERDICTS or not isinstance(r, str) or not r.strip() or not isinstance(ev, Mapping): stale(findings, f"/input/doc_receipt/answers/{idx}", f"分片 {idx} 原始答卷含非法、越界、未分配或重复键: {it.get('key')!r}"); continue
            seen_ans_keys.add(k); per_shard[k] = {"verdict": v, "reason": r.strip(), "evidence": dict(ev)}
        ans_items[idx] = per_shard
    return ans_shas, ans_items, _dedup_dicts(raw_findings), merged_rubric, arch_lines, conflicts
