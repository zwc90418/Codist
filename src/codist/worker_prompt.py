"""Authority context and prompt-evidence builders for codist.worker."""
import json

from . import arch_schema, arch_snapshot, prd_parse, sources_model
from .canonical import content_hash, prd_hash
from .drawing_arch_pin import arch_hash


class WorkerError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)


_CONTEXT = "BLOCK_WORKER_CONTEXT"
_MISMATCH = "BLOCK_ROUTE_MISMATCH"
_PLAN = "docs/plan.milestones.json"


def _read_block(path, parser):
    block, findings = parser(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise WorkerError(_CONTEXT, f"cannot read the machine block in {path.name}")
    return block


def _registered_prd(root, pin):
    path = root / "prd" / f"{pin['id']}.rev{pin['revision']}.json"
    block = json.loads(path.read_bytes())["machine"] if path.is_file() else _read_block(
        root / "prd" / f"{pin['id']}.md", prd_parse.parse_document)
    if (block.get("prd_id"), block.get("revision"), prd_hash(block)) != (pin["id"], pin["revision"], pin["hash"]):
        raise WorkerError(_CONTEXT, f"registered PRD pin does not match {path.name}")
    return block


def _registered_arch(root, pin):
    block, findings = arch_schema.parse(arch_snapshot.body_for(root, pin["id"], pin["revision"]) or "")
    if (block is None or findings or (block.get("arch_id"), block.get("revision"), arch_hash(block))
            != (pin["id"], pin["revision"], pin["hash"])):
        raise WorkerError(_CONTEXT, f"registered ARCH pin does not match {pin['id']}")
    return block


def _summary(block, keys, pin):
    return {"pin": pin, **{key: block[key] for key in keys if key in block}}


def _requirements(root, facts, prd):
    if not prd and (draft := facts.get("prd_document")):
        prd, _ = prd_parse.parse_document((root / draft).read_text(encoding="utf-8"))
        prd = prd or {}
    findings = sources_model.gate_findings(root, prd)
    outstanding = {item.get("anchor") for item in findings}
    anchors = []
    for directory in sources_model.project_dirs(root):
        coverage = sources_model.load_coverage(directory)
        ordered = sources_model.project_anchors(directory)
        for anchor, following in zip(ordered, [*ordered[1:], {}]):
            entry = coverage.get(anchor["id"])
            if anchor["id"] in outstanding or not isinstance(entry, dict) or entry.get("verdict") in (None, "pending", "to_prd"):
                text = (directory / anchor["file"]).read_text(encoding="utf-8").splitlines()
                end = following["line"] - 1 if following.get("file") == anchor["file"] else len(text)
                anchors.append(dict(anchor, body="\n".join(text[anchor["line"] - 1:end])))
    return {"anchors": anchors, "coverage_gaps": findings,
            "prd_summary": _summary(prd, ("title", "goal", "undecided"), facts["prd"])}


def _linked(prd, req_refs, ac_refs=()):
    requirements = [row for row in prd.get("requirements", ()) if row["req_id"] in req_refs]
    links = set(ac_refs) | {ref for row in requirements for ref in row.get("acceptance", ())}
    acceptance = [row for row in prd.get("acceptance", ()) if row["ac_id"] in links]
    if set(req_refs) != {row["req_id"] for row in requirements} or links != {row["ac_id"] for row in acceptance}:
        raise WorkerError(_CONTEXT, "linked REQ/AC not found in the registered PRD")
    return {"requirements": requirements, "acceptance": acceptance}


def _code_context(root, route, facts, l1):
    drawing = l1.get("active_drawing") or {}
    current = l1.get("current_task") or {}
    block, task = facts["active_contract"], facts["current_task"]
    if (current.get("state") != "current" or drawing != {"id": block["drawing_id"], "rev": block["revision"]}
            or current.get("id") != task["task_id"] or task["kind"] != route["task_kind"]):
        raise WorkerError(_MISMATCH, "next target is not the active current_task")
    pin, arch_pin = (l1["pins"][kind] for kind in ("prd", "arch"))
    prd = _registered_prd(root, {**pin, "revision": pin["rev"]})
    arch = _registered_arch(root, {"id": arch_pin["arch_id"], **arch_pin})
    traces = task["traces"]
    declarations = task["declarations"]
    paths = {row["path"] for key in ("modified", "created", "retires") for row in declarations.get(key, ())
             if "path" in row}
    paths.update(row["name"] for row in task.get("deliverables", ()) if row.get("kind") == "artifact")
    layout = block["architecture"]
    module_ids = {symbol.split("#", 1)[0] for symbol in declarations.get("authority_of", ())}
    local = [row for row in layout.get("modules", ()) if row["id"] in module_ids or any(
        name == row["path_prefix"] or name.startswith(row["path_prefix"].rstrip("/") + "/") for name in paths)]
    module_ids.update(row["id"] for row in local)
    modules = [row for row in arch["modules"] if row["id"] in module_ids]
    components = {row["component"] for row in modules}
    layers = {row["layer"] for row in modules + local}
    return {"current_task": task, **_linked(prd, traces.get("req_refs", ()), traces.get("ac_refs", ())),
            "module_constraints": {"drawing_modules": local, "arch_modules": modules,
                                   "components": [row for row in arch["components"] if row["id"] in components],
                                   "layers": [row for row in arch["layers"] if row["id"] in layers],
                                   "forbidden_edges": [row for row in layout.get("forbidden_edges", ())
                                                       if row.get("from") in layers | module_ids
                                                       or row.get("to") in layers | module_ids]}}


def _drawing_context(root, facts):
    plan = json.loads((root / _PLAN).read_bytes())
    confirmation = facts["milestones"]
    if content_hash(plan) != confirmation["plan_digest"]:
        raise WorkerError(_CONTEXT, "milestone plan no longer matches its confirmation")
    pins = {kind: {"id": plan[kind]["id"], "revision": plan[kind]["rev"], "hash": plan[kind]["hash"]}
            for kind in ("prd", "arch")}
    for kind, pin in pins.items():
        if pin != facts[kind]:
            raise WorkerError(_CONTEXT, f"stale {kind.upper()} pin in confirmed milestone plan; reconfirm the plan")
    if (confirmation["prd_id"], confirmation["prd_rev"], confirmation["arch"]) != (
            plan["prd"]["id"], plan["prd"]["rev"], plan["arch"]):
        raise WorkerError(_CONTEXT, "milestone plan pins do not match the confirmation event")
    prd = _registered_prd(root, pins["prd"])
    arch = _registered_arch(root, pins["arch"])
    milestone = facts["milestone"]
    req_refs = [key for key, value in plan["requirement_milestone"].items() if value == milestone]
    if not req_refs:
        raise WorkerError(_CONTEXT, f"confirmed plan has no PRD scope for {milestone}")
    pin = {"arch_id": arch["arch_id"], "revision": arch["revision"], "hash": pins["arch"]["hash"]}
    return {"milestone": milestone, **_linked(prd, req_refs), "module_table": arch["modules"],
            "skeleton": {"milestone": milestone, "prd": plan["prd"], "architecture": {"arch": pin},
                         "scope": {"req_refs": sorted(req_refs)}, "tasks": []}}


def _context(root, route, facts, l1):
    role = route["worker_type"]
    if role == "code":
        return _code_context(root, route, facts, l1)
    if route["artifact_kind"] == "drawing":
        return _drawing_context(root, facts)
    prd = _registered_prd(root, facts["prd"]) if facts["prd"] else {}
    if role == "requirements":
        return _requirements(root, facts, prd)
    arch = _registered_arch(root, facts["arch"]) if facts["arch"] else {}
    prd_summary = _summary(prd, ("title", "goal", "constraints", "out_of_scope"), facts["prd"])
    if role == "arch":
        working = arch or (_read_block(root / "arch" / f"{facts['arch_candidate']['id']}.md", arch_schema.parse)
                           if facts.get("arch_candidate") else None)
        return {"prd_summary": prd_summary, "current_arch": working,
                "directories": sorted(path.name for path in root.iterdir()
                                      if path.is_dir() and not path.name.startswith("."))}
    prd_summary["requirements"] = [{key: row[key] for key in ("req_id", "statement")} for row in prd["requirements"]]
    return {"prd_summary": prd_summary,
            "arch_summary": _summary(arch, ("title", "components", "target_state"), facts["arch"])}
