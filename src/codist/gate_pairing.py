"""红绿配对门面与编写期负例阻断（DRW-0058/T04 D-25，domain 层 ≤400 行）。

保留公开门面，纯配对/runner 内核委托 ``gate_pairing_core``，与 ``closure_policy`` 保持单向无环。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from . import closure_policy, gate_pairing_core
from .declarations import schema_version
from .drawing_schema import add, arch_of, drawing_hash as compute_drawing_hash, is_dict, is_int, is_str, items, nonempty, tasks_of
from .gate_pairing_core import (
    E_MILESTONE_NOT_READY,
    E_STEP_INTENT,
    _gap,
    _is_hex64,
    _is_int,
    _norm_cmd,
    _safe_seg,
    _scan_command,
    _text,
    bound_receipt_gate,
    collect_red_exec_ids,
    is_test_runner_command,
    narrow_assertion_key,
    pair_red_green,
    pairing_key,
    red_evidence_record,
    runner_output_failed,
    runner_output_passed,
    verify_red_receipt,
)

__all__ = [
    "E_MILESTONE_NOT_READY", "E_STEP_INTENT",
    "is_test_runner_command", "narrow_assertion_key", "runner_output_passed", "runner_output_failed",
    "pairing_key", "bound_receipt_gate", "red_evidence_record", "verify_red_receipt",
    "collect_red_exec_ids", "pair_red_green", "project_l1_tasks", "needs_fresh_green_run", "red_items_of",
    "receipt_binding", "evaluate_red_flip", "l1_task_policies", "check_pinned_red_refs", "check_authoring_negatives",
]


def project_l1_tasks(blocks: Sequence[Mapping[str, Any]], milestone: str, drawing_hash_fn: Callable[[Mapping[str, Any]], str]) -> list[dict[str, Any]]:
    """纯投影：把里程碑图纸任务转成 L1 输入（显式带出 ``intent`` 与合同步骤位序 ``gate_index``）。"""
    tasks: list[dict[str, Any]] = []
    for block in blocks:
        if block.get("milestone") != milestone:
            continue
        bhash = drawing_hash_fn(block)
        for task in block.get("tasks") or ():
            if not isinstance(task, Mapping):
                continue
            steps, duplicates, gidx = {}, [], 0
            for step in task.get("steps") or ():
                run = step.get("run") if isinstance(step, Mapping) else None
                if not isinstance(run, Mapping):
                    continue
                if isinstance(rid := run.get("id"), str):
                    if rid in steps:
                        duplicates.append(rid)
                    steps[rid] = (run, step.get("intent"), gidx)
                gidx += 1
            done = task.get("done_when") if isinstance(task.get("done_when"), Mapping) else {}
            ev = [
                {"id": eid, "cmd": run.get("cmd") if run else None, "expect_exit": run.get("expect_exit") if run else None,
                 "expect_code": run.get("expect_code") if run else None, "intent": intent, "gate_index": pos}
                for eid in (done.get("evidence") or ()) if isinstance(eid, str)
                for run, intent, pos in (steps.get(eid, (None, None, None)),)
            ]
            tasks.append({
                "drawing": block.get("drawing_id"), "drawing_rev": block.get("revision"), "drawing_hash": bhash,
                "schema": block.get("schema"), "task": task.get("task_id"), "evidence": ev,
                "duplicate_step_ids": sorted(set(duplicates)),
            })
    tasks.sort(key=lambda item: (str(item["drawing"]), str(item["task"])))
    return tasks


def needs_fresh_green_run(task: Mapping[str, Any], item: Mapping[str, Any]) -> bool:
    """参与红绿配对的绿步骤绕过命令缓存以产出独立执行收据（F06）。"""
    if _text(item.get("expect_code")) or item.get("expect_exit") != 0:
        return False
    norm = _norm_cmd(item.get("cmd"))
    return bool(norm) and any(_norm_cmd(r.get("cmd")) == norm for r in red_items_of(task))


def red_items_of(task: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """提取任务证据中非永久负例的修前红探针项。"""
    return [
        i for i in (task.get("evidence") or ())
        if isinstance(i, Mapping) and not _text(i.get("expect_code"))
        and (i.get("intent") == "red" or (_is_int(i.get("expect_exit")) and i["expect_exit"] != 0))
    ]


def _latest_acceptance(events: Sequence[Mapping[str, Any]], target: str) -> tuple[int, Mapping[str, Any]] | None:
    for idx in range(len(events) - 1, -1, -1):
        ev = events[idx]
        if isinstance(ev, Mapping) and ev.get("type") == "task.accepted" and closure_policy._accepted_task_key(ev) == target:
            return idx, ev
    return None


def receipt_binding(events: Sequence[Mapping[str, Any]], target: str, basis: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """从已验证账本建立任务/版本/收据绑定；无 basis 严格按受理截点与 ``kind=worker`` 绑定（R2-03）。"""
    if "/" not in target or not all(_safe_seg(p) for p in target.split("/", 1)):
        return None
    drawing_id, task_id = target.split("/", 1)
    if basis is not None:
        if not isinstance(basis, Mapping) or closure_policy.acceptance_basis_violations(dict(basis)):
            return None
        did = basis["dispatch_id"]
        req = next(
            (p for e in reversed(events) if isinstance(e, Mapping) and e.get("type") == "dispatch.requested"
             and isinstance(p := e.get("payload"), Mapping) and p.get("kind") == "worker"
             and p.get("target") == target and p.get("dispatch_id") == did),
            None,
        )
        rels = ([f"run/workers/{rid}/receipt.json"]
                if isinstance(req, Mapping) and isinstance(rn := req.get("runner"), Mapping) and (rid := _safe_seg(rn.get("run_id")))
                else [])
        return {
            "drawing_id": drawing_id, "drawing_rev": basis["drawing_rev"], "drawing_hash": basis["drawing_hash"],
            "dispatch_id": did, "receipt_sha256": basis["receipt_sha256"], "envelope": None,
            "paths": [*rels, f"dispatch/{target}/receipt.json"],
        }
    accepted = _latest_acceptance(events, target)
    if accepted is None:
        return None
    accept_idx, accept_ev = accepted
    if "basis" in (accept_ev.get("payload") or {}):
        return None
    accept_obj = accept_ev.get("object") if isinstance(accept_ev.get("object"), Mapping) else {}
    accept_rev = accept_obj.get("rev", accept_obj.get("revision"))
    req_idx, req = next(
        ((i, e["payload"]) for i in range(accept_idx - 1, -1, -1)
         if isinstance(e := events[i], Mapping) and e.get("type") == "dispatch.requested"
         and isinstance(e.get("payload"), Mapping) and e["payload"].get("kind") == "worker"
         and e["payload"].get("target") == target),
        (None, None),
    )
    if req_idx is None or not isinstance(req, Mapping) or not (did := _text(req.get("dispatch_id"))):
        return None
    if not isinstance(rn := req.get("runner"), Mapping) or not (run_id := _safe_seg(rn.get("run_id"))):
        return None
    ended = next(
        (e["payload"] for e in events[req_idx + 1:accept_idx]
         if isinstance(e, Mapping) and e.get("type") == "dispatch.ended"
         and isinstance(e.get("payload"), Mapping) and e["payload"].get("dispatch_id") == did),
        None,
    )
    if not isinstance(ended, Mapping) or ended.get("outcome") != "returned" or ended.get("exit_code") not in (0, None):
        return None
    ex = ended.get("excerpt")
    if not isinstance(ex, Mapping) or _text(ex.get("envelope_path")) != f"run/inbox/{run_id}.done.json" or not _is_hex64(ex.get("envelope_sha256")):
        return None
    val = closure_policy.latest_validated_drawing(events[:req_idx], drawing_id)
    if not isinstance(val, Mapping) or not isinstance(vp := val.get("payload"), Mapping):
        return None
    if not _is_int(rev := vp.get("revision")) or not _is_hex64(dhash := vp.get("drawing_hash")) or task_id not in (vp.get("task_ids") or ()):
        return None
    if _is_int(accept_rev) and rev != accept_rev:
        return None
    return {
        "drawing_id": drawing_id, "drawing_rev": rev, "drawing_hash": dhash,
        "dispatch_id": did, "receipt_sha256": None,
        "envelope": (f"run/inbox/{run_id}.done.json", ex["envelope_sha256"], run_id),
        "paths": [f"run/workers/{run_id}/receipt.json"],
    }


def evaluate_red_flip(
    policy_id: str, item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *, task: Mapping[str, Any],
    subject: str, actual: int, basis: Mapping[str, Any] | None, task_results: Mapping[str, Any], ctx: tuple[Any, ...] | None,
) -> dict[str, Any]:
    """委托 ``closure_policy.evaluate_red_flip`` 与 ``gate_pairing_core`` 单一权威（R2-12）。"""
    re_map = ctx[0] if ctx and len(ctx) >= 1 else None
    c_red = ctx[1] if ctx and len(ctx) >= 2 else None
    c_green = ctx[2] if ctx and len(ctx) >= 3 else None
    reserved = ctx[3] if ctx and len(ctx) >= 4 else None
    return closure_policy.evaluate_red_flip(
        policy_id, item, evidence, subject=subject, actual=actual, basis=basis, task_results=task_results,
        drawing_rev=task.get("drawing_rev"), drawing_hash=task.get("drawing_hash"),
        task=task, red_evidence=re_map, consumed_red=c_red, consumed_green=c_green, reserved_red_execs=reserved,
    )


def l1_task_policies(inputs: Mapping[str, Any], task_bases: Mapping[str, Mapping[str, Any] | None]) -> dict[str, str]:
    """主收口 L1 任务策略：仅已受理（``key in task_bases``）的历史 ``@1–@6`` 无当前基线走 ``LEGACY_POLICY_ID``（R2-02）。"""
    out: dict[str, str] = {}
    for task in inputs.get("tasks") or ():
        if not isinstance(task, Mapping):
            continue
        key = f"{_text(task.get('drawing'))}/{_text(task.get('task'))}"
        ver = schema_version(task.get("schema"))
        accepted = key in task_bases
        basis = task_bases.get(key)
        use_legacy = (
            accepted and ver is not None and ver < 7
            and (basis is None or (isinstance(basis, Mapping) and basis.get("policy_id") == closure_policy.LEGACY_POLICY_ID))
        )
        out[key] = closure_policy.LEGACY_POLICY_ID if use_legacy else closure_policy.CURRENT_POLICY_ID
    return out


def check_pinned_red_refs(policy_id: str, task: Mapping[str, Any], basis: Mapping[str, Any] | None, evaluated_reds: set[str], findings: list[dict[str, Any]]) -> None:
    """当前策略下核对 ``task.accepted.basis.red_refs`` 是否全部进入红绿配对判定（F09）。"""
    if policy_id != closure_policy.CURRENT_POLICY_ID or not isinstance(basis, Mapping):
        return
    label = f"{_text(task.get('drawing'))}/{_text(task.get('task'))}"
    for ref in basis.get("red_refs") or ():
        if isinstance(ref, str) and ref.strip() and ref not in evaluated_reds:
            findings.append(_gap(f"{label}/{ref}", f"{label}/{ref} 已在 task.accepted.basis.red_refs 钉住，但未进入当前任务红绿配对核验"))


def _is_registered_revision(block: Mapping[str, Any], ledger_events: Iterable[Mapping[str, Any]] | None, registry_entries: Iterable[Mapping[str, Any]] | None) -> bool:
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not is_int(revision):
        return False
    try:
        digest = compute_drawing_hash(dict(block))
    except (TypeError, ValueError, KeyError):
        return False
    if ledger_events is not None:
        return any(is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
                   and (p.get("drawing_id"), p.get("revision"), p.get("drawing_hash")) == (drawing_id, revision, digest) for ev in ledger_events)
    return any(is_dict(e) and (e.get("drawing_id"), e.get("revision"), e.get("drawing_hash")) == (drawing_id, revision, digest) for e in (registry_entries or ()))


def check_authoring_negatives(
    block: dict[str, Any], findings: list[dict[str, str]], *, version: int | None = None,
    task_versions: Sequence[int | None] | None = None, ledger_events: Iterable[Mapping[str, Any]] | None = None,
    registry_entries: Iterable[Mapping[str, Any]] | None = None, fold_case: bool | None = None,
) -> None:
    """A4 编写期负例阻断：对 ``@7+`` 新候选阻断孤立/宽套件/漏入证据 ``intent=red`` 与 W-08 型号 ``wiring[].negative``（R2-08/R2-15/F06）。"""
    resolved = version if version is not None else schema_version(block.get("schema"))
    if resolved is None or resolved < 7 or _is_registered_revision(block, ledger_events, registry_entries):
        return
    red_probe_cmds, red_probe_keys = set(), set()
    for pos, task in enumerate(tasks_of(block)):
        task_ver = task_versions[pos] if task_versions is not None else resolved
        if task_ver is None or task_ver < 7:
            continue
        steps = items(task.get("steps"))
        raw_ev = (task.get("done_when") if is_dict(task.get("done_when")) else {}).get("evidence")
        done_ids, used_greens = ({ref for ref in raw_ev if is_str(ref)} if isinstance(raw_ev, list) else set()), set()
        for off, step in enumerate(steps):
            run = step.get("run") if is_dict(step) else None
            if not is_dict(run) or step.get("intent") != "red" or nonempty(run.get("expect_code")):
                continue
            cmd = run.get("cmd")
            if nonempty(cmd):
                red_probe_cmds.add(_norm_cmd(cmd))
            if (narrow := narrow_assertion_key(cmd, fold_case=fold_case)) is None:
                add(findings, E_STEP_INTENT, f"/tasks/{pos}/steps/{off}/run/cmd", "intent=red 修前红探针必须使用可识别的单一窄断言测试方法，不得用宽套件/普通模块/未知命令充当红探针")
                continue
            red_probe_keys.add(narrow)
            rid = run.get("id")
            if not nonempty(rid) or rid not in done_ids:
                add(findings, E_STEP_INTENT, f"/tasks/{pos}/steps/{off}/run", "intent=red（无 expect_code）必须以非空字符串 id 进入 done_when.evidence，避免收口投影遗漏修前红核验")
            norm_red, pair_off = _norm_cmd(cmd), None
            for g_off, g_step in enumerate(steps):
                if g_off == off or g_off in used_greens or not is_dict(g_step) or g_step.get("intent") != "green":
                    continue
                g_run = g_step.get("run")
                gid = g_run.get("id") if is_dict(g_run) else None
                if not is_dict(g_run) or g_run.get("expect_exit") != 0 or nonempty(g_run.get("expect_code")) or not nonempty(gid) or gid not in done_ids:
                    continue
                if narrow_assertion_key(g_run.get("cmd"), fold_case=fold_case) == narrow and _norm_cmd(g_run.get("cmd")) == norm_red:
                    pair_off = g_off; break
            if pair_off is None:
                add(findings, E_STEP_INTENT, f"/tasks/{pos}/steps/{off}/run", "intent=red（无 expect_code）缺少同任务、同窄断言且进入 done_when.evidence 的 intent=green 配对步骤")
            else:
                used_greens.add(pair_off)
    for idx, edge in enumerate(items(arch_of(block).get("wiring"))):
        negative = edge.get("negative")
        if not is_dict(negative) or not nonempty(neg_cmd := negative.get("cmd")):
            continue
        code, neg_exit = (scanned[0] if (scanned := _scan_command(neg_cmd)) is not None else neg_cmd.strip()), negative.get("expect_exit")
        neg_key = narrow_assertion_key(code, fold_case=fold_case)
        if _norm_cmd(code) in red_probe_cmds or (neg_key is not None and neg_key in red_probe_keys):
            add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative/cmd", "wiring[].negative 不得把本图修前红探针（intent=red 无 expect_code）当永久负例")
        elif is_test_runner_command(code):
            if is_int(neg_exit) and neg_exit != 0:
                add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative", "wiring[].negative 用测试命令作永久负例时 expect_exit 必须为 0（由用例断言内层拒绝码），不得把修前会红、修好即绿的红探针当永久负例")
            elif neg_key is None:
                add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative/cmd", "wiring[].negative 不得用宽套件/模块/类/discover/过滤器充当永久负例（W-08 型号）；必须指到单一精确测试方法或固定坏输入 CLI")
