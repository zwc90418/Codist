"""文档评审的材料取数：原文索引器、已验证快照与跨图上游材料（DRW-0056/T02 R33/R34）。

取数权仍在 ``doc_snapshot`` 的操作会话；依赖方向固定为 ``doc_snapshot → doc_materials``。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from . import doc_delta, doc_facts, drawing_parse, drawing_registry, review_schema, review_store
from .canonical import sha256_hex

#: 各 kind 的机器块围栏（正文索引只认这些）。
_FENCE_OPEN = {"prd": "```codist-prd", "arch": "```codist-arch", "drawing": "```codist-drawing", "milestones": "```codist-milestones"}

@dataclass(frozen=True, slots=True)
class VerifiedSnapshot:
    kind: str
    artifact_id: str
    rev: int
    path: str
    source_kind: str
    raw: bytes
    raw_sha256: str
    content_hash: str
    text: str
    block: dict[str, Any] | None
    tinfo: tuple[Any, ...] | None
    raw_trusted: bool = True

def material_source_kind(kind: str, path: str) -> str:
    """图纸/里程碑与 ARCH 投影是投影材料，其余是正本。"""
    if kind in ("drawing", "milestones") or (kind == "arch" and not path.endswith(".md")):
        return "projection"
    return "source"

def _json_ws(s: str, p: int) -> int:
    while p < len(s) and s[p] in " \t\r\n":
        p += 1
    return p

def _json_obj_pairs(s: str, pos: int, dec: json.JSONDecoder) -> tuple[list[tuple[str, Any, int, int, int]], bool]:
    n, p = len(s), _json_ws(s, pos)
    if p >= n or s[p] != "{":
        return [], False
    pairs, seen, duplicate = [], set(), False
    p = _json_ws(s, p + 1)
    while p < n and s[p] != "}":
        key_start = p
        key, p = dec.raw_decode(s, p)
        p = _json_ws(s, p)
        if p >= n or s[p] != ":":
            break
        value_start = _json_ws(s, p + 1)
        value, value_end = dec.raw_decode(s, value_start)
        duplicate = duplicate or key in seen
        seen.add(key)
        pairs.append((key, value, key_start, value_start, value_end))
        p = _json_ws(s, value_end)
        if p < n and s[p] == ",":
            p = _json_ws(s, p + 1)
    return pairs, duplicate

def _json_arr_elems(s: str, pos: int, dec: json.JSONDecoder) -> list[tuple[Any, int, int]]:
    n, p = len(s), _json_ws(s, pos)
    if p >= n or s[p] != "[":
        return []
    out, p = [], _json_ws(s, p + 1)
    while p < n and s[p] != "]":
        element_start = p
        value, element_end = dec.raw_decode(s, p)
        out.append((value, element_start, element_end))
        p = _json_ws(s, element_end)
        if p < n and s[p] == ",":
            p = _json_ws(s, p + 1)
    return out

def _has_dup_json_keys(raw_json: str) -> bool:
    duplicate = [False]
    def _pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        mapping = dict(pairs)
        if len(pairs) != len(mapping):
            duplicate[0] = True
        return mapping
    try:
        json.loads(raw_json, object_pairs_hook=_pairs_hook)
    except ValueError:
        return True
    return duplicate[0]

def _slice_spans(
    kind: str, raw_json: str, *, is_json: bool = False, source_kind: str = "source"
) -> tuple[dict[tuple[str, str], tuple[tuple[Any, ...], ...]], tuple[dict[tuple[Any, ...], tuple[int, int]], dict[tuple[Any, ...], tuple[int, int]]], bool]:
    """把一份机器块 JSON 切成逐业务对象的原文区间与依赖表；形状坏一律返回 not ok。"""
    dec = json.JSONDecoder()
    deps, objs, excl, bad = {}, {}, {}, [False]
    def sl(document: Mapping[str, Any], key: str) -> list[str]:
        if key not in document:
            return []
        value = document[key]
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return value
        bad[0] = True
        return []
    def sid(document: Mapping[str, Any], key: str) -> str | None:
        if key not in document:
            return None
        value = document[key]
        if isinstance(value, str):
            return value
        bad[0] = True
        return None
    def _obj(position: int) -> dict[str, tuple[Any, int, int, int]]:
        return {key: (value, key_start, value_start, value_end) for key, value, key_start, value_start, value_end in _json_obj_pairs(raw_json, position, dec)[0]}
    def add_obj(object_id: tuple[Any, ...], span: tuple[int, int]) -> None:
        if object_id in objs:
            bad[0] = True
            return
        objs[object_id] = span
    if source_kind == "projection" or (kind == "drawing" and is_json) or _has_dup_json_keys(raw_json):
        return {}, ({}, {}), False
    top = _obj(0)
    if not top:
        return {}, ({}, {}), False
    if is_json:
        wrapper_key = next((key for key in ("machine", "block") if key in top and isinstance(top[key][0], Mapping)), None)
        if wrapper_key is not None:
            top = _obj(top[wrapper_key][2])
    def arr_of(key: str) -> list[tuple[Any, int, int]]:
        if key not in top:
            return []
        if not isinstance(top[key][0], list):
            bad[0] = True
            return []
        return _json_arr_elems(raw_json, top[key][2], dec)
    if kind == "prd":
        glossary_terms: list[str] = []
        for value, start, end in arr_of("acceptance"):
            if not (isinstance(value, Mapping) and isinstance(ac_id := value.get("ac_id"), str)):
                bad[0] = True
                continue
            add_obj(("ac", ac_id), (start, end))
            deps[("ac_refs", ac_id)] = (("ac", ac_id),)
        for value, start, end in arr_of("glossary"):
            if not (isinstance(value, Mapping) and isinstance(term := value.get("term"), str)):
                bad[0] = True
                continue
            add_obj(("glossary", term), (start, end))
            if term.strip():
                glossary_terms.append(term)
        for value, start, end in arr_of("requirements"):
            if not isinstance(value, Mapping):
                bad[0] = True
                continue
            req_id = value.get("req_id")
            if not isinstance(req_id, str) or ("req_refs", req_id) in deps:
                bad[0] = True
                continue
            acceptance, statement = sl(value, "acceptance"), sid(value, "statement")
            add_obj(("req", req_id), (start, end))
            deps[("req_refs", req_id)] = (
                ("req", req_id),
                *(("ac", item) for item in acceptance),
                *(("glossary", term) for term in sorted(glossary_terms) if isinstance(statement, str) and term in statement),
            )
    elif kind == "milestones":
        if "schema" in top and top["schema"][0] == doc_facts.PLAN_SCHEMA:
            return {}, ({}, {}), False
        req_map: dict[tuple[str, str], list[tuple[Any, ...]]] = {}
        for value, start, end in arr_of("milestones"):
            if not isinstance(value, Mapping) or not isinstance(milestone_id := value.get("id"), str):
                bad[0] = True
                continue
            add_obj(("ms", milestone_id), (start, end))
            sl(value, "after")
            for req in sl(value, "req_refs"):
                req_map.setdefault(("req_refs", req), []).append(("ms", milestone_id))
        deps.update({key: tuple(items) for key, items in req_map.items()})
    elif kind == "drawing":
        if "schema" in top and top["schema"][0] == drawing_registry.ARTIFACT_SCHEMA:
            return {}, ({}, {}), False
        top_prd = dict(top["prd"][0]) if "prd" in top and doc_facts._valid_prd_pin(top["prd"][0]) else None
        req_map = {}
        for value, start, end in arr_of("tasks"):
            if not isinstance(value, Mapping):
                bad[0] = True
                continue
            task_id = value.get("task_id")
            if not isinstance(task_id, str) or ("tasks", task_id) in deps or ("traces" in value and not isinstance(value["traces"], Mapping)):
                bad[0] = True
                continue
            object_id = ("task", task_id)
            add_obj(object_id, (start, end))
            deps[("tasks", task_id)] = (object_id,)
            task_obj = _obj(start)
            traces_obj = _obj(task_obj["traces"][2]) if "traces" in task_obj and isinstance(task_obj["traces"][0], Mapping) else {}
            if top_prd is not None and "prd" in traces_obj and doc_facts._valid_prd_pin(traces_obj["prd"][0]) and dict(traces_obj["prd"][0]) == top_prd:
                excl[object_id] = (traces_obj["prd"][1], traces_obj["prd"][3])
            traces = value.get("traces")
            if isinstance(traces, Mapping):
                for field in ("req_refs", "ac_refs"):
                    for item in sl(traces, field):
                        req_map.setdefault((field, item), []).append(object_id)
        deps.update({key: tuple(items) for key, items in req_map.items()})
        if "scope" in top and isinstance(top["scope"][0], Mapping):
            scope_obj = _obj(top["scope"][2])
            for field, object_kind in (("req_refs", "scope_req"), ("ac_refs", "scope_ac")):
                scope_items = _json_arr_elems(raw_json, scope_obj[field][2], dec) if field in scope_obj and isinstance(scope_obj[field][0], list) else ()
                for item, item_start, item_end in scope_items:
                    if isinstance(item, str):
                        add_obj((object_kind, item), (item_start, item_end))
                    else:
                        bad[0] = True
        if "architecture" in top and isinstance(top["architecture"][0], Mapping):
            arch_obj = _obj(top["architecture"][2])
            for field, object_kind in (("entrypoints", "ep"), ("modules", "dmod"), ("wiring", "wire")):
                arch_items = _json_arr_elems(raw_json, arch_obj[field][2], dec) if field in arch_obj and isinstance(arch_obj[field][0], list) else ()
                for item, item_start, item_end in arch_items:
                    if isinstance(item, Mapping) and isinstance(item_id := item.get("id"), str):
                        add_obj((object_kind, item_id), (item_start, item_end))
    elif kind == "arch":
        layers_all, components_all, modules_all, adrs_all = arr_of("layers"), arr_of("components"), arr_of("modules"), arr_of("adrs")
        if any(not isinstance(item, (str, Mapping)) for item, _, _ in layers_all) or any(not isinstance(item, Mapping) for item, _, _ in (*components_all, *modules_all, *adrs_all)):
            return {}, ({}, {}), False
        layer_ids: list[tuple[Any, ...]] = []
        for value, start, end in layers_all:
            layer_id = value if isinstance(value, str) else sid(value, "id")
            if layer_id is None:
                bad[0] = True
                continue
            add_obj(("layer", layer_id), (start, end))
            layer_ids.append(("layer", layer_id))
        for component, start, end in components_all:
            if (component_id := sid(component, "id")) is None:
                bad[0] = True
                continue
            add_obj(("comp", component_id), (start, end))
            sl(component, "req_refs")
        for module, start, end in modules_all:
            module_id, module_component = sid(module, "id"), sid(module, "component")
            if module_id is None or module_component is None:
                bad[0] = True
                continue
            add_obj(("mod", module_id), (start, end))
        for adr, start, end in adrs_all:
            if (adr_id := sid(adr, "id")) is None:
                bad[0] = True
                continue
            add_obj(("adr", adr_id), (start, end))
            sl(adr, "req_refs")
            sl(adr, "components")
            sl(adr, "modules")
        for field, id_key, object_kind in (("target_state", "id", "ts"), ("technology", "point", "tech"), ("build_buy", "need", "bb")):
            for value, start, end in arr_of(field):
                if isinstance(value, Mapping) and isinstance(value_id := value.get(id_key), str):
                    add_obj((object_kind, value_id), (start, end))
        for req in {req for component, _, _ in components_all for req in sl(component, "req_refs")}:
            component_ids_list = [component_id for component, _, _ in components_all if req in sl(component, "req_refs") and (component_id := sid(component, "id")) is not None]
            component_ids = set(component_ids_list)
            module_ids_list = [module_id for module, _, _ in modules_all if (module_component := sid(module, "component")) is not None and module_component in component_ids and (module_id := sid(module, "id")) is not None]
            module_ids = set(module_ids_list)
            adr_ids_list = [adr_id for adr, _, _ in adrs_all if (adr_id := sid(adr, "id")) is not None and (req in sl(adr, "req_refs") or bool(set(sl(adr, "components")) & component_ids) or bool(set(sl(adr, "modules")) & module_ids))]
            deps[("req_refs", req)] = (
                *(("comp", item) for item in component_ids_list),
                *(("mod", item) for item in module_ids_list),
                *layer_ids,
                *(("adr", item) for item in adr_ids_list),
            )
    if bad[0]:
        return {}, ({}, {}), False
    return deps, (objs, excl), True

def _text_info(kind: str, text: str | None, path: str = "", *, source_kind: str = "source") -> tuple[Any, ...] | None:
    if text is None:
        return None
    raw_lines = text.splitlines(keepends=True)
    lines = [line.rstrip("\r\n") for line in raw_lines]
    character_lengths = [len(pieces[0]) if (pieces := line.splitlines()) else 0 for line in raw_lines]
    is_json = bool(path.endswith(".json") or (not path and text.lstrip().startswith("{")))
    byte_offsets, current = [0], 0
    for line in raw_lines:
        current += len(line)
        byte_offsets.append(current)
    if is_json:
        machine_range, json_start, json_end = (1, len(lines) or 1), 1, len(lines)
    else:
        fence = _FENCE_OPEN.get(kind)
        starts = [index for index, line in enumerate(lines, 1) if fence and line.strip() == fence]
        end = next((index for index in range(starts[0] + 1, len(lines) + 1) if lines[index - 1].strip() == "```"), None) if len(starts) == 1 else None
        machine_range = (starts[0], end) if end is not None else None
        json_start, json_end = (machine_range[0] + 1, machine_range[1] - 1) if machine_range is not None else (1, 0)
    json_offset = byte_offsets[json_start - 1] if (machine_range is not None and json_end >= json_start and json_start - 1 < len(byte_offsets)) else 0
    json_text = text[json_offset : byte_offsets[json_end]] if (machine_range is not None and json_end >= json_start and json_end < len(byte_offsets)) else ""
    if machine_range is not None and json_text:
        deps, (objects, exclusions), ok = _slice_spans(kind, json_text, is_json=is_json, source_kind=source_kind)
    else:
        deps, (objects, exclusions), ok = {}, ({}, {}), False
    object_list = sorted((start, end, object_id) for object_id, (start, end) in objects.items())
    obj_ends = [end for _, end, _ in object_list]
    return (lines, machine_range, json_start, json_text, (byte_offsets, json_offset, json_end, text), deps, ok, (objects, exclusions), {"kind": kind, "clens": character_lengths, "obj_list": object_list, "obj_ends": obj_ends})

def _stale(message: str) -> tuple[None, list[dict[str, str]]]:
    return None, [review_schema.finding("E_REVIEW_RECORD_STALE", "/input/pins", message)]

def load_drawing(session: Any, artifact_id: str, revision: int, binding: Mapping[str, Any]) -> tuple[VerifiedSnapshot | None, list[dict[str, str]]]:
    """从已注册图纸的正本/归档候选装载快照；``session`` 只提供读点与注册哈希。"""
    registered_hash = session._registered_drawing_hash(artifact_id, revision)
    if registered_hash is None:
        return None, []
    projection = session.read_once(f"drawings/{artifact_id}.rev{revision}.json")
    if projection.status == "io_error":
        return _stale(f"图纸 {artifact_id} rev{revision} 注册投影读取失败（{projection.detail}）：I/O 故障不得降级为缺件")
    if projection.raw is not None:
        try:
            data = json.loads(projection.raw.decode("utf-8"))
        except (UnicodeError, ValueError):
            data = None
        if isinstance(data, dict) and (data.get("drawing_id") != artifact_id or data.get("revision") != revision or data.get("drawing_hash") != registered_hash):
            return _stale(f"图纸 {artifact_id} rev{revision} 注册投影与已登记哈希矛盾")
    def _candidate(rel_path: str) -> tuple[dict[str, Any] | None, str | None, Any, bool, str]:
        candidate = session.candidate
        if candidate is not None and candidate[:2] == ("drawing", artifact_id) and candidate[3] == rel_path and candidate[2] != revision:
            return None, None, None, False, ""
        result = session.read_once(rel_path)
        if result.status == "io_error":
            return None, None, None, False, result.detail
        if result.raw is None:
            return None, None, None, False, ""
        try:
            text = result.raw.decode("utf-8")
            block, errors = drawing_parse.parse_document(text)
            ok = block is not None and not errors and block.get("drawing_id") == artifact_id and block.get("revision") == revision and drawing_registry.drawing_hash(block) == registered_hash
        except (UnicodeError, TypeError, ValueError, KeyError):
            return None, None, result.raw, False, ""
        return (block, text, result.raw, True, "") if ok else (None, None, result.raw, False, "")
    current_rel, archive_rel = f"drawings/{artifact_id}.md", f"drawings/archive/{artifact_id}.rev{revision}.md"
    current_block, current_text, current_raw, current_ok, current_err = _candidate(current_rel)
    archive_block, archive_text, archive_raw, archive_ok, archive_err = _candidate(archive_rel)
    if current_err or archive_err:
        return _stale(f"图纸 {artifact_id} rev{revision} 读取失败（{current_err or archive_err}）：I/O 故障不得降级为缺件")
    if archive_raw is not None and (not archive_ok or (current_ok and current_raw != archive_raw)):
        return _stale(f"归档 {archive_rel} 与已注册 {artifact_id} rev{revision} 身份、哈希或正本字节矛盾")
    if not (current_ok or archive_ok):
        return None, []
    chosen_rel, chosen_block, chosen_text, chosen_raw = (current_rel, current_block, current_text, current_raw) if current_ok else (archive_rel, archive_block, archive_text, archive_raw)
    expected_sha = binding.get("raw_sha256")
    index = text_info("drawing", chosen_text, chosen_rel, source_kind="source") if expected_sha is not None else None
    return VerifiedSnapshot("drawing", artifact_id, revision, chosen_rel, "source", chosen_raw, sha256_hex(chosen_raw), registered_hash, chosen_text, chosen_block, index, raw_trusted=(expected_sha is not None)), []

def upstream_material_excerpts(session: Any, pins: Sequence[Mapping[str, Any]], scope: Mapping[str, Any], block: Mapping[str, Any], findings: list[dict[str, str]] | None = None, *, checked: Mapping[tuple[str, str, int], VerifiedSnapshot] | None = None) -> tuple[dict[str, str], dict[str, list[tuple[int, str]]], dict[str, VerifiedSnapshot]]:
    """逐 pin 装载已验证上游材料；摘录只取命中 token 的前 10 行，无命中取前 6 行。"""
    tokens = {key for _, key in doc_delta.scope_pairs(scope)}
    architecture = block.get("architecture")
    if isinstance(architecture, Mapping):
        tokens |= {module["id"] for module in architecture.get("modules") or () if isinstance(module, Mapping) and isinstance(module.get("id"), str)}
    materials: dict[str, str] = {}
    excerpts: dict[str, list[tuple[int, str]]] = {}
    snapshots: dict[str, VerifiedSnapshot] = {}
    ordered = sorted((item for item in pins if isinstance(item, Mapping) and doc_delta.explicit_pin_problem(item) is None), key=lambda item: (str(item["kind"]), str(item["id"]), int(item["rev"])))
    for pin in ordered:
        identity = pin["kind"], pin["id"], pin["rev"]
        snap, problems = (checked.get(identity), []) if checked is not None else session.verified_snapshot(identity, {"role": "registered", "pin_hash": pin["hash"]})
        if snap is None or problems:
            if findings is not None:
                findings.append(doc_facts.facts_problem(f"{pin['kind']}/{pin['id']}.rev{pin['rev']}", f"已验证上游材料不可读: {problems[0]['message'] if problems else 'unknown'}"))
            continue
        materials[snap.path], lines = snap.raw_sha256, snap.text.splitlines()
        snapshots[snap.path] = snap
        picked = [(index, line[:160]) for index, line in enumerate(lines, 1) if any(token in line for token in tokens)][:10]
        excerpts[snap.path] = picked or [(index, line[:160]) for index, line in enumerate(lines[:6], 1)]
    return materials, excerpts, snapshots

def resolve_cross_drawing_pins(session: Any, targets: Sequence[tuple[str, int | None]], declared_pins: Any, findings: list[dict[str, str]]) -> list[dict[str, Any]]:
    """跨图依赖的必需 pin：显式版本优先，否则取声明的已注册版本或最新版。"""
    declared = {pin["id"]: pin for pin in (declared_pins if isinstance(declared_pins, list) else ()) if isinstance(pin, Mapping) and pin.get("kind") == "drawing" and doc_delta.explicit_pin_problem(pin) is None}
    extra: list[dict[str, Any]] = []
    for drawing_id, explicit_rev in targets:
        revision = explicit_rev
        if revision is None:
            latest = session.latest_revision("drawing", drawing_id)
            if latest is None:
                findings.append(review_schema.finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {drawing_id} 没有已注册版本：目标版本不可核"))
                continue
            declared_pin = declared.get(drawing_id)
            if declared_pin is not None:
                try:
                    extra.append({"kind": "drawing", "id": drawing_id, "rev": declared_pin["rev"], "hash": session.registered_content_hash_for("drawing", drawing_id, declared_pin["rev"])})
                    continue
                except review_store.StoreError:
                    pass
            revision = latest
        try:
            extra.append({"kind": "drawing", "id": drawing_id, "rev": revision, "hash": session.registered_content_hash_for("drawing", drawing_id, revision)})
        except review_store.StoreError as exc:
            findings.append(review_schema.finding("E_FIELD_MISSING", "/input/pins", f"跨图依赖 {drawing_id} rev{revision} 不可核（{exc.detail}）：必需上游 pin 无法确定"))
    return extra

#: 公开别名：调用方按 ``text_info`` 使用纯索引器。
text_info = _text_info
