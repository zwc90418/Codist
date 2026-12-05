"""修前红证账本绑定、正式信封校验、有限单柄读取与锁前/锁内时序复核（DRW-0058/T04 D-21，service 层 ≤240 行）。

承载：
- 正式 ``DoneEnvelope`` 与 ``reviews/*.json`` 报告核验（F01/F02/R2-03）；
- 单柄有上限读取与硬链接底层文件身份（F05/F10/R2-07）；
- 有限深度 JSON 解析与 ``codist/code-bundle@1`` 完整合同校验（F07/R2-14）；
- 锁前时序采集与确认锁内 mtime 廉价复核（R2-11）。
"""

from __future__ import annotations

import hashlib, json, os, stat
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import code_bundle, gate_pairing, gate_pairing_core, ratchet_inputs, review_schema, supervisor_reconcile, waiver_snapshot, worker_receipt
from .canonical import content_hash, sha256_hex

receipt_binding = gate_pairing.receipt_binding
_MAX_JSON_DEPTH, _ENVELOPE_LIMIT, _RECEIPT_LIMIT, _OUTPUT_LIMIT = 32, 65536, 1048576, 16 * 1024 * 1024

def json_within_depth(text: str, max_depth: int = _MAX_JSON_DEPTH) -> bool:
    """在 ``json.loads`` 前按词法扫描嵌套深度，避免深嵌套触发 ``RecursionError``（R2-14）。"""
    depth, in_str, escaped = 0, False, False
    for ch in text:
        if in_str:
            if escaped: escaped = False
            elif ch == "\\": escaped = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch in "{[":
            depth += 1
            if depth > max_depth: return False
        elif ch in "}]":
            depth -= 1
            if depth < 0: return False
    return not in_str and depth == 0
def loads_bounded_json(raw: bytes, *, max_depth: int = _MAX_JSON_DEPTH) -> Any:
    try: text = bytes(raw).decode("utf-8")
    except (UnicodeError, TypeError): return None
    if not json_within_depth(text, max_depth=max_depth): return None
    try: return json.loads(text)
    except (ValueError, RecursionError): return None
def _checked_regular_file(root: Path, rel: str) -> tuple[Path, str]:
    norm = waiver_snapshot.normalize_rel(rel)
    if norm is None: raise ValueError(f"non-canonical path: {rel!r}")
    base = root.resolve()
    path = ratchet_inputs.checked_path(base, norm)
    if path.is_symlink() or path.is_junction() or not path.is_file():
        raise ValueError(f"not a regular repo file: {rel!r}")
    resolved = path.resolve()
    if not resolved.is_relative_to(base): raise ValueError(f"path escapes root: {rel!r}")
    return resolved, resolved.relative_to(base).as_posix()
def _read_bounded_with_stat(root: Path, rel: str, limit: int = _ENVELOPE_LIMIT) -> tuple[bytes, str, os.stat_result]:
    """打开一次文件句柄并最多读取 ``limit + 1`` 字节，消除 stat/read 竞争并采集底层文件身份（F05/F10）。"""
    resolved, canon = _checked_regular_file(root, rel)
    with resolved.open("rb") as fh:
        st = os.fstat(fh.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > limit: raise ValueError(f"unsafe or oversized file: {canon}")
        data = fh.read(limit + 1)
    if len(data) > limit: raise ValueError(f"oversized file: {canon}")
    return data, canon, st
def read_bounded(root: Path, rel: str, limit: int = _ENVELOPE_LIMIT) -> tuple[bytes, str]:
    data, canon, _ = _read_bounded_with_stat(root, rel, limit)
    return data, canon
def parse_bound_envelope(
    raw: bytes, *, expected_sha: str, expected_run_id: str, expected_dispatch_id: str,
) -> tuple[str, str, str, str] | None:
    """复用正式 ``DoneEnvelope`` 校验信封摘要、``ready_to_accept`` 终态、收据与 ``reviews/*.json`` 报告路径（F01/F02）。"""
    if sha256_hex(raw) != expected_sha: return None
    try: env = supervisor_reconcile.parse_done_envelope(raw, expected_run_id=expected_run_id, expected_dispatch_id=expected_dispatch_id)
    except supervisor_reconcile.ReconcileError: return None
    if env.get("terminal_state") != "ready_to_accept": return None
    rpath = gate_pairing_core._text(env.get("receipt_path"))
    rep_path = waiver_snapshot.normalize_rel(env.get("report_path"))
    ev = env.get("evidence")
    if (rpath != f"run/workers/{expected_run_id}/receipt.json"
            or rep_path is None or not rep_path.startswith("reviews/") or not rep_path.endswith(".json") or "/" in rep_path[8:]
            or not isinstance(ev, Mapping) or not gate_pairing_core._is_hex64(ev.get("receipt")) or not gate_pairing_core._is_hex64(ev.get("report"))):
        return None
    return rpath, ev["receipt"], rep_path, ev["report"]


def _checked_bundle_file(root: Path, rel: str) -> tuple[Path, str]:
    """按 ``code_bundle`` 原始路径合同解析仓内普通文件，不剥离前导空格（F07）。"""
    raw = code_bundle._relative(rel)
    base = root.resolve()
    path = base / raw
    if path.is_symlink() or path.is_junction() or not path.is_file(): raise ValueError(f"not a regular repo file: {raw!r}")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(base) or os.path.normcase(str(resolved)) != os.path.normcase(str(path)):
        raise ValueError(f"path alias or escape: {raw!r}")
    return resolved, raw
def _stream_hash_len(path: Path) -> tuple[str, int]:
    h, total = hashlib.sha256(), 0
    with path.open("rb") as fh:
        while chunk := fh.read(65536): h.update(chunk); total += len(chunk)
    return h.hexdigest(), total
def _verify_code_report(root: Path, rep_path: str, rep_sha: str, *, target: str, dispatch_id: str) -> tuple[str, int, dict[str, Any]] | None:
    rep_raw, _, rep_st = _read_bounded_with_stat(root, rep_path, review_schema.MAX_REPORT_BYTES)
    if rep_st.st_nlink != 1 or sha256_hex(rep_raw) != rep_sha or not isinstance(doc := loads_bounded_json(rep_raw), Mapping): return None
    errs, _ = review_schema.validate_report(dict(doc))
    if errs or doc.get("type") != "code": return None
    art, lenses = doc["input"]["artifact"], doc["rubric"].get("lenses")
    if (art.get("kind") != "code" or art.get("id") != target or not gate_pairing_core._is_int(art.get("rev")) or art["rev"] != 1
            or art.get("path") != f"dispatch/{target}/code-bundle.json" or not isinstance(lenses, Mapping) or lenses.get("dispatch_id") != dispatch_id):
        return None
    return art["sha256"], art["bytes_len"], dict(doc["input"]["materials"])
def _load_bound_receipt(root: Path, binding: Mapping[str, Any], target: str) -> tuple[Mapping[str, Any], int | None, Mapping[str, Any] | None] | None:
    if (env := binding["envelope"]) is not None:
        raw_env, _ = read_bounded(root, env[0], _ENVELOPE_LIMIT)
        pe = parse_bound_envelope(raw_env, expected_sha=env[1], expected_run_id=env[2], expected_dispatch_id=binding["dispatch_id"])
        if pe is None or (rep_art := _verify_code_report(root, pe[2], pe[3], target=target, dispatch_id=binding["dispatch_id"])) is None: return None
        rraw, _ = read_bounded(root, pe[0], _RECEIPT_LIMIT)
        if sha256_hex(rraw) != pe[1] or not isinstance(parsed := loads_bounded_json(rraw), Mapping): return None
        try: worker_receipt.check_receipt(dict(parsed))
        except worker_receipt.ReceiptError: return None
        rev_meta, rec_art = parsed.get("review"), parsed.get("artifact")
        if not isinstance(rev_meta, Mapping) or rev_meta.get("report_sha256") != pe[3]: return None
        if not isinstance(rec_art, Mapping) or rec_art.get("hash") != rep_art[0]: return None
        return parsed, rep_art[1], rep_art[2]
    for rel in binding["paths"]:
        try: rraw, _ = read_bounded(root, rel, _RECEIPT_LIMIT)
        except (OSError, ValueError): continue
        parsed = loads_bounded_json(rraw)
        if isinstance(parsed, Mapping) and content_hash(parsed) == binding["receipt_sha256"]: return parsed, None, None
    return None
def _bundle_rel(raw: Any) -> str | None:
    if type(raw) is not str: return None
    try: return code_bundle._relative(raw)
    except code_bundle.BundleError: return None
def _norm_path_list(raw: Any) -> list[str] | None:
    if not isinstance(raw, list): return None
    rels = [_bundle_rel(item) for item in raw]
    return None if any(r is None for r in rels) or len(set(rels)) != len(rels) else [r for r in rels if r is not None]
def _bundle_impl_mtimes(root: Path, target: str, bundle_raw: bytes, bundle_canon: str, *, expected_materials: Mapping[str, Any] | None = None) -> tuple[list[tuple[str, int]], int] | None:
    """按 ``codist/code-bundle@1`` 完整合同核验 manifest 结构不变量、原始路径合同、材料映射、offset 时间与 diff/文件绑定（F07/R5-01）。"""
    bundle = loads_bounded_json(bundle_raw)
    if not isinstance(bundle, Mapping) or bundle.get("schema") != code_bundle.SCHEMA or f"{bundle.get('drawing_id')}/{bundle.get('task_id')}" != target: return None
    cf, diff_hash = bundle.get("code_facts"), bundle.get("diff_hash")
    if (not code_bundle.is_offset_time(bundle.get("at")) or not isinstance(cf, Mapping)
            or (diff_rel := _bundle_rel(cf.get("diff_path"))) is None
            or not gate_pairing_core._is_hex64(diff_hash) or not isinstance(raw_files := bundle.get("files"), list)):
        return None
    changed_norms, declared_norms = _norm_path_list(bundle.get("changed")), _norm_path_list(bundle.get("declared"))
    if changed_norms is None or declared_norms is None or cf.get("undeclared") != sorted(set(changed_norms) - set(declared_norms)): return None
    expected_mats, all_paths = {*changed_norms, diff_rel}, {*changed_norms, diff_rel, *declared_norms}
    if bundle_canon.casefold() in {p.casefold() for p in expected_mats} or len(all_paths) != len({p.casefold() for p in all_paths}): return None
    file_map: dict[str, tuple[str, int]] = {}
    for item in raw_files:
        if (not isinstance(item, Mapping) or (np := _bundle_rel(item.get("path"))) is None
                or not gate_pairing_core._is_hex64(sha := item.get("sha256")) or not gate_pairing_core._is_int(blen := item.get("bytes_len")) or blen < 0 or np in file_map):
            return None
        file_map[np] = (sha, blen)
    if set(file_map) != expected_mats or file_map[diff_rel][0] != diff_hash: return None
    if expected_materials is not None and expected_materials != {"diff": diff_hash, **{f"file:{p}": sha for p, (sha, _) in file_map.items()}}: return None
    try:
        diff_path, diff_raw = _checked_bundle_file(root, diff_rel)
        if _stream_hash_len(diff_path) != file_map[diff_rel]: return None
        changed_raw = [_checked_bundle_file(root, rel)[1] for rel in changed_norms]
    except (OSError, ValueError, code_bundle.BundleError): return None
    impl_rels = [rel for rel in changed_raw if not rel.startswith("tests/")] or changed_raw or [diff_raw, bundle_canon]
    mtimes = [(raw, resolved.stat().st_mtime_ns) for rel in sorted(set(impl_rels)) for resolved, raw in (_checked_bundle_file(root, rel),)]
    return mtimes, min(ns for _, ns in mtimes)


def _file_identity(st: os.stat_result) -> str | None:
    if st.st_ino == 0: return None if st.st_nlink > 1 else ""
    return f"{st.st_dev}:{st.st_ino}"


def collect_red_evidence(
    root: Path, inputs: Mapping[str, Any], events: Sequence[Mapping[str, Any]], bases: Mapping[str, Mapping[str, Any] | None],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """收集并核验本批任务的修前红证据与锁前时序快照；单任务畸形输入仅跳过该任务，不中断整轮。"""
    base = root.resolve()
    out, timing = {}, {}
    for task in inputs.get("tasks") or ():
        if not isinstance(task, Mapping) or not (reds := gate_pairing.red_items_of(task)): continue
        target = f"{task.get('drawing')}/{task.get('task')}"
        if target not in bases or (binding := receipt_binding(events, target, bases[target])) is None: continue
        try:
            loaded = _load_bound_receipt(base, binding, target)
            if loaded is None: continue
            receipt, rep_art_len, rep_mats = loaded
            rsha, brel = content_hash(receipt), f"dispatch/{target}/code-bundle.json"
            braw, bundle_canon = read_bounded(base, brel, _RECEIPT_LIMIT)
            if rep_art_len is not None and len(braw) != rep_art_len: continue
            bsha = sha256_hex(braw)
            impl_info = _bundle_impl_mtimes(base, target, braw, bundle_canon, expected_materials=rep_mats)
            if impl_info is None: continue
            impl_mtimes, min_impl_ns = impl_info
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError): continue
        reader = lambda rel, limit=_ENVELOPE_LIMIT, br=braw, bp=brel: br if rel == bp else read_bounded(base, rel, limit)[0]
        for item in reds:
            try:
                found = gate_pairing_core.bound_receipt_gate(receipt, binding=binding, target=target, item=item)
                if found is None or found[1] != bsha: continue
                expect = item.get("expect_exit")
                if not gate_pairing_core._is_int(expect) or expect == 0: continue
                recs, err = worker_receipt._parse_red_records(base, target, item, read=reader)
                if err or not recs or any(code != expect for _, _, code in recs): continue
                unique = {(out_rel, sha) for out_rel, sha, _ in recs}
                if len(unique) != 1: continue
                (out_rel, sha), = unique
                raw_out, canon_out, out_st = _read_bounded_with_stat(base, f"dispatch/{target}/{out_rel}", _OUTPUT_LIMIT)
                if sha256_hex(raw_out) != sha or found[0].get("output_sha256") != sha: continue
                actual = worker_receipt._out_actual_exit(raw_out)
                if actual is not worker_receipt._NO_EXIT and actual != expect: continue
                if not gate_pairing_core.runner_output_failed(item.get("cmd"), raw_out): continue
                fid = _file_identity(out_st)
                if fid is None or out_st.st_mtime_ns >= min_impl_ns: continue
                subject = f"{target}/{item['id']}"
                out[subject] = gate_pairing_core.red_evidence_record(
                    binding=binding, task_label=target, item=item, receipt_sha256=rsha,
                    actual_exit=found[0]["exit_code"], output_sha256=sha, evidence_path=canon_out,
                    before_impl=True, verified=True, runner_failed=True, file_id=fid or None,
                )
                timing[subject] = {"out_rel": canon_out, "out_mtime_ns": out_st.st_mtime_ns, "file_id": fid, "impl_mtimes": impl_mtimes}
            except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError): continue
    return out, timing
def verify_red_timing(root: Path, timing_records: Sequence[Mapping[str, Any]]) -> bool:
    """确认锁内廉价复核本次消费的红证/实现 mtime、物理文件身份与批内唯一性未变化（R2-11/F05）。"""
    base, seen_fids = root.resolve(), set()
    for row in timing_records:
        try:
            out_path, _ = _checked_regular_file(base, str(row["out_rel"]))
            with out_path.open("rb") as fh: out_st = os.fstat(fh.fileno())
            live_out_ns, live_fid = out_st.st_mtime_ns, _file_identity(out_st)
            if not stat.S_ISREG(out_st.st_mode) or live_fid is None or live_fid != row.get("file_id") or (live_fid and live_fid in seen_fids): return False
            if live_fid: seen_fids.add(live_fid)
            if live_out_ns != row["out_mtime_ns"] or not (impl_mtimes := row["impl_mtimes"]): return False
            for imp_rel, expected_ns in impl_mtimes:
                imp_path, _ = _checked_bundle_file(base, str(imp_rel))
                live_imp_ns = imp_path.stat().st_mtime_ns
                if live_imp_ns != expected_ns or live_out_ns >= live_imp_ns: return False
        except (OSError, ValueError, KeyError, TypeError, code_bundle.BundleError): return False
    return True
