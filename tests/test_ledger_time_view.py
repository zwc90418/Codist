"""Offline acceptance cases for REQ-210."""

import ast
import inspect
import io
import json
import os
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from codist import channel_adapter, closure, deferred_resume, dispatch, doctor, drawing, grant, ledger_store, ledger_time_view, ledger_view
from codist import evidence_waiver, next as next_tool, review, review_debt, submit
from scripts import ledger_task_event
from codist import supervisor, supervisor_authority, supervisor_budget, supervisor_handover, supervisor_judge, supervisor_loop
from codist import supervisor_preview, supervisor_queue, supervisor_reconcile, supervisor_recovery_projection as projection, supervisor_resume
from codist import supervisor_adhoc, supervisor_bundle_state, supervisor_lease, supervisor_wake, worker, worker_budget, worker_runtime
from codist.canonical import canonical_bytes
from codist.drawing_schema import drawing_hash
from codist.ledger_core import DISPATCH_RECONCILED, RATCHET_ALLOCATED, LedgerError, PayloadSchemaError
from codist.ledger_store import Ledger
from codist.supervisor_queue import DrawingPin
from tests import design_chain_support, test_impact_matrix, test_m10_waiver, test_milestone_close, test_supervisor_adhoc, test_supervisor_preview, test_supervisor_wake
from tests import test_supervisor_converge, test_worker_contract
from tests.registration_support import fixture_append
from tests.test_dispatch_events import spec_for
from tests.test_m6_review import _gate_debt, _write_p2
from tests.test_supervisor_authority import _bind_supervisor_lease
from tests.test_worker_contract import _SubmissionFixture

ACTOR = {"role": "supervisor", "id": "fixture"}
DRAWING = {"kind": "drawing", "id": "DRW-0064"}
ARCH = {"kind": "arch", "id": "ARCH-0001", "rev": 1}
SOURCE = "src/codist/example.py"
# Full fixture replay captured with the pre-T01 closure and canonical functions at 2246982d.
PRE_T01_CLOSURE = (
    b'{"closed_with_waiver":[],"counts":{"by_basis":{"accepted_task":1,"historical_pre_ledger":0,'
    b'"superseded_chain":0},"closed_with_waiver":0,"verified":1},"verified":[{"basis":{"kind":'
    b'"accepted_task"},"close_seq":8,"drawing_id":"DRW-0002","revision":1}]}'
)


def moment(minute):
    return datetime(2026, 12, 5, 10, minute, tzinfo=UTC)


def _comparison_nodes(node, names, bind_generator, definitions):
    """Visit comparisons with comprehension bindings scoped to their own expression."""
    yield node, names
    if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp, ast.DictComp)):
        names = names.copy()
        for generator in node.generators:
            yield from _comparison_nodes(generator.iter, names, bind_generator, definitions)
            bind_generator(generator, names)
            for condition in generator.ifs:
                yield from _comparison_nodes(condition, names, bind_generator, definitions)
        elements = (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,)
    else:
        elements = ast.iter_child_nodes(node)
    for child in elements:
        if not isinstance(child, definitions):
            yield from _comparison_nodes(child, names, bind_generator, definitions)


def _scope_nodes(node, definitions):
    yield node
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, definitions):
            yield from _scope_nodes(child, definitions)


def _call_name(node):
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else None


def _ledger_source_sites(names, *, time_parser=False):
    root = Path(__file__).resolve().parents[1]
    sites = Counter()
    for base in ("src/codist", "scripts"):
        for file in sorted((root / base).rglob("*.py")):
            if file.name == "ledger_time_view.py":
                continue
            path = file.relative_to(root).as_posix()
            tree = ast.parse(file.read_text(encoding="utf-8-sig"))
            definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            for scope in (tree, *(node for node in ast.walk(tree) if isinstance(node, definitions))):
                nodes = list(_scope_nodes(scope, definitions))
                called = {node.func for node in nodes if isinstance(node, ast.Call)}
                for node in nodes:
                    func = node.func if isinstance(node, ast.Call) else node
                    if _call_name(func) not in names or node in called:
                        continue
                    if not isinstance(node, (ast.Call, ast.Attribute)):
                        continue
                    if time_parser and isinstance(func, ast.Attribute) and ast.unparse(func.value) in {"date", "time"}:
                        continue
                    sites[(path, getattr(scope, "name", "<module>"), ast.unparse(node))] += 1
    return sites


_LEDGER_WRITER_NAMES = {"legacy_stamp", "append_planned", "write_time", "gate_time", "gate_view"}
# Conservatively register also the clock/input calls to shared parsers. A call cannot escape
# the catalog merely because its argument is an alias or because it moves into a wrapper.
_LEDGER_TIME_PARSERS = {"fromisoformat", "parse_at", "require_at", "parse_event_at", "parse_iso_aware", "_parse_iso_aware", "_iso_moment"}


def _registered_sites(table):
    return Counter(tuple(row.split("|", 2)) for row in table.strip().splitlines())


_LEDGER_WRITE_SITES = """
src/codist/activation.py|activate|store.legacy_stamp(_planned_at.isoformat())
src/codist/closure.py|settle|ledger.gate_view()
src/codist/closure.py|settle|ledger.legacy_stamp(committed_at)
src/codist/dispatch.py|_execute|store.legacy_stamp(finished_at)
src/codist/dispatch.py|_execute|store.legacy_stamp(requested_at)
src/codist/dispatch.py|_execute|store.legacy_stamp(started_at)
src/codist/dispatch.py|_probe_request|store.legacy_stamp(at)
src/codist/dispatch.py|_probe_request|store.legacy_stamp(at)
src/codist/dispatch.py|_write_gate|store.gate_view(lambda: worker_runtime.parse_event_at(legacy, 'clock'))
src/codist/drawing.py|close_drawing|ledger.gate_time(clock.utc_now)
src/codist/drawing.py|close_drawing|ledger.legacy_stamp(close_at)
src/codist/drawing.py|record_evidence_waiver|ledger.gate_time(clock.utc_now)
src/codist/drawing.py|record_evidence_waiver|ledger.legacy_stamp(at_val)
src/codist/drawing_rituals.py|amend_apply|ledger.legacy_stamp(at)
src/codist/drawing_rituals.py|amend_apply|ledger.legacy_stamp(at)
src/codist/grant.py|revoke|self.ledger.gate_view()
src/codist/grant.py|revoke|self.ledger.legacy_stamp(now.isoformat())
src/codist/ledger_store.py|gate_time|self.write_time()
src/codist/ledger_store.py|gate_view|self.gate_time(fallback)
src/codist/ledger_store.py|gate_view|self.write_time()
src/codist/prd.py|_ensure_resign_event|ledger.append_planned('prd.resigned', {'role': 'validator', 'id': prd_registration.VALIDATOR}, {'kind': 'prd', 'id': block['prd_id'], 'rev': block['revision']}, payload, planned_at=signed_at)
src/codist/registration_transaction.py|__init__|ledger.gate_view()
src/codist/registration_transaction.py|_commit|self._ledger.legacy_stamp(self.moment.isoformat())
src/codist/submit.py|accept_p2|store.gate_view()
src/codist/submit.py|accept_p2|store.legacy_stamp(at)
src/codist/supervisor.py|_converge_guard|runtime.store.gate_time
src/codist/supervisor.py|_converge_guard|runtime.store.legacy_stamp(ev.at)
src/codist/supervisor.py|_handover|store.append_planned('supervisor.handover', supervisor_lease.VALIDATOR_ACTOR, _HANDOVER_OBJ, plan.payload, planned_at=plan.at)
src/codist/supervisor.py|enforce_convergence_gate|store.gate_time
src/codist/supervisor.py|enforce_convergence_gate|store.legacy_stamp(ev.at)
src/codist/supervisor.py|record_adjudication|store.gate_time
src/codist/supervisor.py|record_adjudication|store.gate_time(read_time)
src/codist/supervisor.py|record_adjudication|store.gate_time(read_time)
src/codist/supervisor.py|record_adjudication|store.legacy_stamp(pl['at'])
src/codist/supervisor_adhoc.py|_claim_write_slot|self.ledger.gate_time(lambda: self._now(now))
src/codist/supervisor_adhoc.py|_finish|store.gate_view(lambda: end_dt_val if fin_doc is not None else end_dt_val if at is None else at)
src/codist/supervisor_adhoc.py|_finish|store.legacy_stamp(end_dt_iso)
src/codist/supervisor_adhoc.py|_finish|store.legacy_stamp(term_t['at'] if fin_doc is None and after_up is not None and ((term_t := (_find_ev(after_up, dispatch.ENDED, did) or _find_ev(after_up, 'dispatch.reconciled', did))) is not None) else end_dt_val.isoformat())
src/codist/supervisor_adhoc.py|_start_tx|self.ledger.gate_time(lambda: req_dt if now is not None else self._now())
src/codist/supervisor_adhoc.py|_start_tx|self.ledger.legacy_stamp((req_dt or start_dt).isoformat())
src/codist/supervisor_adhoc.py|_start_tx|self.ledger.legacy_stamp(start_dt.isoformat())
src/codist/supervisor_adhoc.py|_start_tx|self.ledger.legacy_stamp(start_dt.isoformat())
src/codist/supervisor_adhoc.py|dispatch|self.ledger.gate_time(lambda: start_dt if now is not None else ledger_time_view.completion_at(start_dt, self._now()).astimezone(start_dt.tzinfo))
src/codist/supervisor_adhoc.py|dispatch|self.ledger.legacy_stamp(self.ledger.gate_time(lambda: start_dt if now is not None else ledger_time_view.completion_at(start_dt, self._now()).astimezone(start_dt.tzinfo)).isoformat())
src/codist/supervisor_adhoc.py|resume_once|self.ledger.append_planned('drawing.activated', ADHOC_ACTOR, {'kind': 'drawing', 'id': open_drw[0]}, {'drawing': restored_drw}, planned_at=moment.isoformat())
src/codist/supervisor_lease.py|record_capability_denied|store.append_planned('capability.denied', VALIDATOR_ACTOR, audit_obj, denial.ledger_payload(), planned_at=at)
src/codist/supervisor_loop.py|_reconcile_startup|store.gate_view(lambda: ledger_time_view.completion_at(obs_at, now_fn()))
src/codist/supervisor_loop.py|_reconcile_startup|store.legacy_stamp(a.event_at)
src/codist/supervisor_preview.py|custom_dispatch|store.gate_time(lambda: at)
src/codist/supervisor_preview.py|custom_dispatch|store.legacy_stamp(at.isoformat())
src/codist/supervisor_wake.py|_advance|self.store.gate_view(lambda: at)
src/codist/supervisor_wake.py|_advance|self.store.gate_view(lambda: at)
src/codist/supervisor_wake.py|_advance|self.store.legacy_stamp(stamp.isoformat())
src/codist/supervisor_wake.py|_append_task_event|self.store.legacy_stamp(stamp.isoformat())
src/codist/supervisor_wake.py|_consume|self.store.gate_view(lambda: at)
src/codist/supervisor_wake.py|_consume|self.store.legacy_stamp(action.event_at)
src/codist/supervisor_wake.py|_poll|self.store.gate_view(lambda: at)
src/codist/supervisor_wake.py|_poll|self.store.legacy_stamp(gate_at.isoformat())
src/codist/supervisor_wake.py|_task_event|self.store.gate_view(lambda: at)
src/codist/supervisor_wake.py|start_dispatch|store.legacy_stamp(stamp)
src/codist/supervisor_wake.py|start_dispatch|store.legacy_stamp(stamp)
"""


_LEDGER_TIME_SITES = """
src/codist/arch_headroom.py|pick_allocation|datetime.fromisoformat(event['at'])
src/codist/arch_impact.py|_grant_miss_reason|datetime.fromisoformat(now)
src/codist/arch_impact.py|_grant_miss_reason|datetime.fromisoformat(str(grant.get('expires_at')))
src/codist/arch_impact.py|active_grants|datetime.fromisoformat(clock)
src/codist/arch_impact.py|active_grants|datetime.fromisoformat(str(grant['expires_at']))
src/codist/arch_impact.py|clock_arg|datetime.fromisoformat(value)
src/codist/arch_impact.py|is_iso_at|datetime.fromisoformat(text)
src/codist/arch_schema.py|is_iso_at|datetime.fromisoformat(text)
src/codist/closure.py|_collect_fixed|ledger_store.ledger_time_view.require_at(stamp)
src/codist/closure.py|rerun|evidence_waiver._iso_moment(check_ts)
src/codist/closure.py|run_waiver_rerun|evidence_waiver._iso_moment(check_at or ledger_store.utc_now_ms())
src/codist/closure.py|settle|time_view.require_at(collected_at)
src/codist/closure.py|settle|time_view.require_at(committed_at)
src/codist/closure_debt.py|check|datetime.fromisoformat(check_at)
src/codist/closure_debt.py|check|ledger_time_view.parse_at(event['at'])
src/codist/closure_debt.py|waive_decision|evidence_waiver._iso_moment(check_at)
src/codist/dispatch.py|_check_start_time|worker_runtime.parse_event_at(requested_at, 'requested.at')
src/codist/dispatch.py|_check_start_time|worker_runtime.parse_event_at(started_at, 'started.at')
src/codist/dispatch.py|_execute|worker_runtime.parse_event_at(now(), 'clock')
src/codist/dispatch.py|_probe_request|worker_runtime.parse_event_at(at, 'deferred.at')
src/codist/dispatch.py|_probe_request|worker_runtime.parse_event_at(requested_at, 'requested.at')
src/codist/dispatch.py|_write_gate|worker_runtime.parse_event_at(legacy, 'clock')
src/codist/drawing.py|_historical_close_basis|datetime.fromisoformat(at)
src/codist/drawing.py|_prepare_waiver|evidence_waiver._iso_moment(cutoff)
src/codist/drawing.py|_verify_drawing_waiver|evidence_waiver._iso_moment(final_at)
src/codist/drawing.py|_verify_waiver_manual|evidence_waiver._iso_moment(at)
src/codist/drawing.py|close_drawing|evidence_waiver._iso_moment(gate_at)
src/codist/drawing_relations.py|_moment|parse_event_at(value, 'at')
src/codist/drawing_rituals.py|_preflight|supervisor_authority._parse_iso_aware(activation['at'])
src/codist/dry_run.py|_require_timestamp|parse_event_at(at, 'at')
src/codist/evidence_waiver.py|_iso_moment|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/evidence_waiver.py|apply_milestone_waivers|_iso_moment(check_at)
src/codist/evidence_waiver.py|decide|_iso_moment((g.get('payload') or {}).get('expires_at'))
src/codist/evidence_waiver.py|decide|_iso_moment(at)
src/codist/evidence_waiver.py|decide|_iso_moment(check_at)
src/codist/evidence_waiver.py|decide|_iso_moment(g.get('at'))
src/codist/gate_adjudication.py|<module>|evidence_waiver._iso_moment
src/codist/gate_adjudication.py|_single_valid_grant|_iso_moment((grant.get('payload') or {}).get('expires_at'))
src/codist/gate_adjudication.py|_single_valid_grant|_iso_moment(ev.get('at'))
src/codist/gate_adjudication.py|_single_valid_grant|_iso_moment(gp.get('expires_at'))
src/codist/gate_adjudication.py|_single_valid_grant|_iso_moment(grant.get('at'))
src/codist/gate_adjudication.py|_valid_v2_records|_iso_moment(at)
src/codist/gate_adjudication.py|_valid_v2_records|_iso_moment(ev.get('at'))
src/codist/gate_adjudication.py|decide|_iso_moment(check_at)
src/codist/gate_adjudication.py|decide|_iso_moment(event.get('at'))
src/codist/gate_adjudication.py|gate_wrong_todos|_iso_moment(ev['at'])
src/codist/grant.py|_recorded_at|datetime.fromisoformat(event['at'])
src/codist/impact_points.py|validate_v2_record_common|datetime.fromisoformat(at[:-1] + '+00:00' if at.endswith('Z') else at)
src/codist/ledger_codes.py|validate_append_at|ledger_time_view.require_at(at)
src/codist/ledger_core.py|_is_offset_time|_iso_moment(value)
src/codist/ledger_core.py|_iso_moment|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/ledger_query.py|moment|ledger_time_view.parse_at(value)
src/codist/ledger_store.py|_approve_waiver|evidence_waiver._iso_moment(final_at)
src/codist/note.py|_parse_at|datetime.fromisoformat(text)
src/codist/prd_consistency.py|parse_iso_time|datetime.fromisoformat(text)
src/codist/review.py|_offset_time|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/review.py|argue_overdue|ledger_time_view.parse_at(now)
src/codist/review_channel.py|_parse_offset|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/review_debt.py|_waiver_problem|ledger_time_view.parse_at(value.get('expires_at'))
src/codist/review_inputs.py|resolve_document_policy|datetime.fromisoformat
src/codist/review_inputs.py|resolve_document_policy|datetime.fromisoformat(object_at)
src/codist/review_placeholder.py|_timezone_stamp|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/review_schema.py|is_offset_time|datetime.fromisoformat(value.replace('Z', '+00:00'))
src/codist/supervisor_adhoc.py|_finalize_write_dispatch|datetime.fromisoformat(end_dt_iso)
src/codist/supervisor_adhoc.py|_write_state_atomic|datetime.fromisoformat(state.updated_at)
src/codist/supervisor_authority.py|verify_journal_entry|_parse_iso_aware(dec.get('at'))
src/codist/supervisor_authority.py|verify_journal_entry|_parse_iso_aware(ent.get('at'))
src/codist/supervisor_authority.py|verify_journal_entry|_parse_iso_aware(ev.get('at'))
src/codist/supervisor_authority.py|verify_journal_entry|_parse_iso_aware(rec.get('at'))
src/codist/supervisor_brief.py|_parse_iso|datetime.fromisoformat(raw[:-1] + '+00:00' if raw.endswith('Z') else raw)
src/codist/supervisor_budget.py|_check_iso|datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
src/codist/supervisor_budget.py|_check_timedelta_safe|datetime.fromisoformat(started_at[:-1] + '+00:00' if started_at.endswith('Z') else started_at)
src/codist/supervisor_bundle.py|_norm_at|datetime.fromisoformat(at.replace('Z', '+00:00'))
src/codist/supervisor_converge.py|_collect_dispatch_index|_parse_iso_aware(ev.get('at'))
src/codist/supervisor_converge.py|_collect_dispatch_index|_parse_iso_aware(ev.get('at'))
src/codist/supervisor_converge.py|_parse_iso_aware|datetime.fromisoformat(raw[:-1] + '+00:00' if raw.endswith('Z') else raw)
src/codist/supervisor_handover.py|_parse_iso|datetime.fromisoformat(raw[:-1] + '+00:00' if raw.endswith('Z') else raw)
src/codist/supervisor_judge.py|_matching_drawing_grant|_parse_iso_aware(ev.get('at'))
src/codist/supervisor_judge.py|_matching_drawing_grant|_parse_iso_aware(p.get('expires_at'))
src/codist/supervisor_judge.py|_parse_iso_aware|ledger_time_view.parse_at(raw)
src/codist/supervisor_judge.py|fold_retry_states|_parse_iso_aware(ev.get('at'))
src/codist/supervisor_lease.py|_check_iso|datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
src/codist/supervisor_loop.py|_match_record|parse_iso_aware(rec.get('at'), '/at')
src/codist/supervisor_loop.py|parse_iso_aware|datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
src/codist/supervisor_loop.py|validate_log_filters|parse_iso_aware(since, '/since')
src/codist/supervisor_queue.py|_timestamp|datetime.fromisoformat(value)
src/codist/supervisor_reconcile.py|_parse_iso_aware|datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
src/codist/supervisor_reconcile.py|plan|_parse_iso_aware(orphan.started_at, f'/dispatch/{orphan.dispatch_id}/started_at')
src/codist/supervisor_reconcile.py|plan|_parse_iso_aware(reconcile_at, '/reconcile_at')
src/codist/supervisor_resume.py|terminal_decision_payload|supervisor_judge._parse_iso_aware(row.get('at'))
src/codist/teaching.py|_check_run_record|datetime.fromisoformat(at)
src/codist/teaching.py|_check_run_record|datetime.fromisoformat(now)
src/codist/worker.py|_round_report|datetime.fromisoformat(at.replace('Z', '+00:00'))
src/codist/worker.py|execute_prepared|ledger_time_view.require_at(started['at'])
src/codist/worker_budget.py|_exceeded|ledger_time_view.parse_at(timestamp)
src/codist/worker_receipt.py|parse|datetime.fromisoformat(text)
src/codist/worker_runtime.py|dispatch_duration|parse_event_at(ended.get('at'), 'ended.at')
src/codist/worker_runtime.py|dispatch_duration|parse_event_at(first.get('at'), anchor_at)
src/codist/worker_runtime.py|parse_event_at|datetime.fromisoformat(value)
src/codist/worker_status.py|__post_init__|datetime.fromisoformat(getattr(self, name))
"""


def _bindings(target, value):
    if isinstance(target, ast.Name):
        yield target.id, value
    elif isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List)):
        for item, expression in zip(target.elts, value.elts):
            yield from _bindings(item, expression)


def time_comparisons(source, *, non_ledger=()):
    """Find ordering and equality comparisons of ledger times and clock readings."""
    time_keys = {"at", "event_at", "expires_at", "effective_at", "confirmed_at", "registered_at"}
    time_calls = {"fromisoformat", "parse_at", "require_at", "parse_event_at", "parse_iso_aware",
                  "_parse_iso_aware", "_parse_iso", "_iso_moment", "utc_now", "read_utc", "_now", "gate_time", "write_time"}
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)

    def time_value(node, names):
        match node:
            case ast.Name(id=name):
                return name in names
            case ast.Subscript(slice=ast.Constant(value=str(key))):
                return key in time_keys
            case ast.Subscript(value=container, slice=ast.Constant(value=int(index))):
                return indexed_time(container, index, names, set())
            case ast.Subscript(value=container, slice=ast.UnaryOp(op=ast.USub(), operand=ast.Constant(value=int(index)))):
                return indexed_time(container, -index, names, set())
            case ast.Call(func=ast.Attribute(attr="get"), args=[ast.Constant(value=str(key)), *_]):
                return key in time_keys
            case ast.Call(func=ast.Attribute(value=ast.Name(id="date" | "time"), attr="fromisoformat")):
                return False
            case ast.Call(func=ast.Attribute(value=value, attr="total_seconds" | "timestamp" | "astimezone" |
                                            "timetuple" | "utctimetuple"), args=args):
                return time_value(value, names) or any(time_value(arg, names) for arg in args)
            case ast.Call(func=ast.Attribute(attr="mktime" | "timegm" | "fromtimestamp" | "utcfromtimestamp"), args=args):
                return any(time_value(arg, names) for arg in args)
            case ast.Call(func=func, args=args):
                name = _call_name(func)
                if isinstance(func, ast.Name) and name == "next" and args:
                    return time_value(args[0], names)
                return name in time_calls or (name in {"min", "max"} and any(time_value(arg, names) for arg in args))
            case ast.Attribute(value=value, attr="days" | "seconds" | "microseconds"):
                return time_value(value, names)
            case ast.GeneratorExp(elt=item, generators=generators) | ast.ListComp(elt=item, generators=generators) | ast.SetComp(elt=item, generators=generators):
                local = names.copy()
                for generator in generators:
                    bind_generator(generator, local)
                return time_value(item, local)
            case ast.Tuple(elts=items) | ast.List(elts=items):
                return any(time_value(item, names) for item in items)
            case ast.NamedExpr(value=value):
                return time_value(value, names)
            case ast.IfExp(body=body, orelse=other):
                return time_value(body, names) or time_value(other, names)
            case ast.BinOp(left=left, op=ast.Add() | ast.Sub(), right=right):
                return time_value(left, names) or time_value(right, names)
        return False

    def indexed_time(container, index, names, seen):
        if is_prefix_row(container):
            return index in (1, -1)
        match container:
            case ast.List(elts=items) | ast.Tuple(elts=items):
                return -len(items) <= index < len(items) and time_value(items[index], names)
            case ast.ListComp():
                return time_value(container, names)
            case ast.Call(func=ast.Name(id="list" | "tuple"), args=[item]):
                if isinstance(item, ast.GeneratorExp):
                    return time_value(item, names)
                return indexed_time(item, index, names, seen)
            case ast.Name(id=name) if name not in seen:
                return any(indexed_time(item, index, names, seen | {name}) for item in assigned.get(name, ()))
        return False

    def is_prefix_iterator(node, iterators):
        if isinstance(node, ast.Name):
            return node.id in iterators
        if not isinstance(node, ast.Call):
            return False
        name = _call_name(node.func)
        if name in {"list", "tuple", "iter", "reversed"} and len(node.args) == 1:
            return is_prefix_iterator(node.args[0], iterators)
        return name in {"prefix_effective_times", "visible_prefix_times"}

    def is_prefix_row(node):
        if isinstance(node, ast.Name):
            return node.id in prefix_rows
        return isinstance(node, ast.Subscript) and is_prefix_iterator(node.value, iterators)

    def prefix_time_target(target, iterator, iterators):
        if (is_prefix_iterator(iterator, iterators)
                and isinstance(target, (ast.Tuple, ast.List)) and len(target.elts) == 2
                and isinstance(target.elts[1], ast.Name)):
            return target.elts[1].id
        return None

    def bind_generator(generator, names):
        if effective := prefix_time_target(generator.target, generator.iter, iterators):
            names.add(effective)
        if isinstance(generator.target, ast.Name):
            name = generator.target.id
            if not is_prefix_iterator(generator.iter, iterators) and time_value(generator.iter, names):
                names.add(name)
            else:
                names.discard(name)

    tree = ast.parse(source)
    crossings = set()
    for scope in (tree, *(node for node in ast.walk(tree) if isinstance(node, definitions))):
        nodes = list(_scope_nodes(scope, definitions))
        values, loops = [], []
        names, iterators, prefix_rows = set(), set(), set()
        for node in nodes:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    values.extend(_bindings(target, node.value))
            elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
                values.extend(_bindings(node.target, node.value))
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
                loops.append(node)
        assigned = {}
        for name, value in values:
            assigned.setdefault(name, []).append(value)
        while True:
            found = {name for name, value in values if is_prefix_iterator(value, iterators)} - iterators
            if not found:
                break
            iterators.update(found)
        for loop in loops:
            if effective := prefix_time_target(loop.target, loop.iter, iterators):
                names.add(effective)
            elif isinstance(loop.target, ast.Name) and is_prefix_iterator(loop.iter, iterators):
                prefix_rows.add(loop.target.id)
        while aliases := {name for name, value in values if is_prefix_row(value)} - prefix_rows:
            prefix_rows.update(aliases)
        values.extend((loop.target.id, loop.iter) for loop in loops
                      if isinstance(loop, (ast.For, ast.AsyncFor)) and isinstance(loop.target, ast.Name)
                      and not is_prefix_iterator(loop.iter, iterators))
        while True:
            found = {name for name, value in values if time_value(value, names)} - names
            if not found:
                break
            names.update(found)
        for node, local in _comparison_nodes(scope, names, bind_generator, definitions):
            operands = ()
            if isinstance(node, ast.Compare) and any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq)) for op in node.ops):
                operands = (node.left, *node.comparators)
            elif isinstance(node, ast.Call) and _call_name(node.func) in {"min", "max", "lt", "le", "gt", "ge", "eq", "ne"}:
                operands = node.args
            if any(time_value(operand, local) for operand in operands):
                expression = ast.unparse(node)
                if (getattr(scope, "name", None), expression) not in non_ledger:
                    crossings.add((node.lineno, expression))
    return sorted(crossings)


def production_time_comparisons(root):
    owner = "src/codist/ledger_time_view.py"
    # These expressions compare external clocks, raw record identities, or a schema sentinel.
    non_ledger = {
        "src/codist/arch_impact.py": {("active_grants", "expires <= current"), ("_grant_miss_reason", "expires <= current")},
        "src/codist/review_schema.py": {("validate_report", "value != AT_UNSPECIFIED")},
        "src/codist/supervisor.py": {("record_adjudication", "oe.get('at') != supervisor_loop._format_iso(rec_at)")},
        "src/codist/supervisor_loop.py": {("_match_record", "parse_iso_aware(rec.get('at'), '/at') < since_dt")},
        "src/codist/supervisor_resume.py": {("legacy_journal_error", "event.get('at') != plan['at']")},
        "src/codist/teaching.py": {("_check_run_record", "moment > limit")},
    }
    violations = []
    for directory in (root / "src" / "codist", root / "scripts"):
        for path in sorted(directory.rglob("*.py")):
            relative = path.relative_to(root).as_posix()
            if relative != owner:
                violations.extend(f"{relative}:{line}: {expression}" for line, expression in time_comparisons(
                    path.read_text(encoding="utf-8"), non_ledger=non_ledger.get(relative, ())))
    return violations


class CountingClock:
    def __init__(self):
        self.calls = 0
        self.locked = False

    def read_utc(self):
        if not self.locked:
            raise AssertionError("read clock outside the ledger lock")
        self.calls += 1
        return moment(0)


class LedgerTimeView(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.ledger = Ledger(self.root)
        bundle = supervisor_wake.supervisor_bundle
        capture = bundle.capture_baseline

        def capture_fixture(*args, **kwargs):
            baseline = capture(*args, **kwargs)
            self.addCleanup(baseline.snap_tmp.cleanup)
            return baseline

        self.enterContext(patch.object(bundle, "capture_baseline", new=capture_fixture))

    def activate(self, at=None):
        return self.ledger.append(
            "drawing.activated", ACTOR, DRAWING, {"drawing": {"id": "DRW-0064", "rev": 1}},
            at=at or moment(2).isoformat(),
        )

    def grant(self, expires):
        return self.ledger.record_grant({
            "object": {"kind": "arch", "id": ARCH["id"], "revision": ARCH["rev"]},
            "authorization": "operator@fixture:headroom", "reason": "fixture allocation",
            "expires_at": expires.isoformat(),
            "scope": {"kind": "ratchet_headroom@1", "milestone": "M10C"},
        }, actor=ACTOR, at=moment(0).isoformat())[0]

    def test_dispatch_gates_use_locked_effective_time(self):
        self.activate()
        before = self.ledger.path.read_bytes()
        (self.root / "prompt.md").write_text("fixture prompt", encoding="utf-8")
        _write_p2(self.root, [_gate_debt("P1-0001", "p1", "waived", waiver={
            "authorization": "operator@2026-12-05:fixture", "expires_at": moment(1).isoformat(),
        })])
        dispatch.review_gate(self.root, now=moment(0).isoformat())
        runner = Mock()
        with self.assertRaisesRegex(dispatch.DispatchError, "派工门拒绝"):
            dispatch.once(self.root, spec=spec_for(self.root), runner=runner, now=lambda: moment(0).isoformat())
        runner.assert_not_called()

        def read():
            self.assertTrue(store._owns_lock())
            return moment(0)

        store = Ledger(self.root, clock_source=read)
        run = SimpleNamespace(group={"timeout_s": 30, "channel": "local", "provider": "fixture",
                                     "model": "fixture", "effort": "high"}, run_dir=self.root / "run" / "test-dispatch",
                              run_id="offline", dispatch_id="D-r8-resident", prompt="fixture prompt",
                              route={"worker_type": "code", "artifact_kind": "code", "target": "DRW-0064/T01"},
                              head_hash=self.ledger.last()["hash"], config_digest="b" * 64)
        pool = Mock()
        # Bundle setup is independent of the gate. The resident entry point owns the actual lock and append.
        with patch.object(supervisor_wake.supervisor_bundle, "wrap_execute", return_value=runner):
            with self.assertRaisesRegex(dispatch.DispatchError, "派工门拒绝"):
                supervisor_wake.start_dispatch(self.root, store, run, moment(0), pool, lambda: moment(0), runner)
        pool.submit.assert_not_called()
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_adhoc_readonly_and_write_end_obey_active_stamp_policy(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        store = Ledger(self.root, clock_source=lambda: moment(0))
        dispatcher = supervisor_adhoc.AdhocDispatcher(
            self.root, ledger=store, now_fn=lambda: moment(3),
            probe_transport=lambda _: {"ok": True, "reason": "fixture", "latency_ms": 0},
            worker_runner=lambda *_: dispatch.RawResult(0, "fixture complete"),
        )
        for activated, observed, expected in ((False, moment(0), moment(0)), (True, moment(3), moment(2))):
            if activated:
                self.activate()
            with patch.object(ledger_store.clock, "utc_now", return_value=observed):
                dispatcher.pause_drain(caller, now=observed)
                for readonly in (True, False):
                    with self.subTest(activated=activated, readonly=readonly):
                        result = dispatcher.dispatch(
                            caller, target="adhoc/fixture", prompt_path=prompt, worker_type="requirements",
                            artifact_kind="prd", readonly=readonly, now=observed,
                        )
                        rows = [row for row in store.verified_events()
                                if row["object"].get("id") == result.dispatch_id]
                        self.assertEqual([row["type"] for row in rows], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
                        self.assertEqual(rows[-1]["seq"], result.ended_seq)
                        self.assertEqual([datetime.fromisoformat(row["at"]) for row in rows], [expected] * 3)
                        self.assertEqual((result.outcome, result.exit_code), ("returned", 0))
                        if not readonly:
                            self.assertEqual(dispatcher.read_state().status, "awaiting_confirm")
                            dispatcher.confirm(caller, token=result.confirm_token, now=observed)

    def test_legacy_adhoc_start_excludes_probe_and_rejects_probe_rollback(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        observed = moment(1)
        probe_end = moment(0)
        ran = Mock()

        def probe(_):
            nonlocal observed
            observed = probe_end
            return {"ok": True, "reason": "fixture", "latency_ms": 0}

        def execute(*args):
            nonlocal observed
            ran(*args)
            observed = moment(3)
            return dispatch.RawResult(0, "fixture complete")

        dispatcher = supervisor_adhoc.AdhocDispatcher(
            self.root, ledger=self.ledger, now_fn=lambda: observed,
            probe_transport=probe, worker_runner=execute,
        )

        def launch():
            return dispatcher.dispatch(caller, target="adhoc/fixture", prompt_path=prompt,
                                       worker_type="requirements", readonly=True)

        with self.assertRaisesRegex(supervisor_adhoc.AdhocError, "started timestamp precedes requested timestamp") as refusal:
            launch()
        self.assertEqual(refusal.exception.path, "/clock")
        ran.assert_not_called()
        self.assertFalse(self.ledger.path.exists())

        observed, probe_end = moment(1), moment(2)
        launch()
        requested, started, ended = self.ledger.verified_events()
        self.assertEqual([datetime.fromisoformat(row["at"]) for row in (requested, started, ended)],
                         [moment(1), moment(2), moment(3)])
        self.assertEqual(datetime.fromisoformat(ended["at"]).utcoffset(), datetime.fromisoformat(started["at"]).utcoffset())
        self.assertEqual(worker_runtime.round_budget(started, ended, worker_type="requirements").duration_s, 60)
        ran.assert_called_once()

    def test_adhoc_probe_clock_regression_keeps_request_and_start_together(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        self.activate()
        observed = moment(2)
        clock_reads = []
        stores = []

        def read_write_time():
            self.assertTrue(store._owns_lock())
            clock_reads.append(observed)
            return observed

        def probe(_):
            nonlocal observed
            observed = moment(0)
            return {"ok": True, "reason": "fixture", "latency_ms": 0}

        def execute(*_):
            stores.append([event for event in store.verified_events() if event["type"] in (dispatch.REQUESTED, dispatch.STARTED)])
            return dispatch.RawResult(0, "fixture complete")

        store = Ledger(self.root, clock_source=read_write_time)
        dispatcher = supervisor_adhoc.AdhocDispatcher(
            self.root, ledger=store, now_fn=lambda: observed, probe_transport=probe, worker_runner=execute,
        )
        result = dispatcher.dispatch(caller, target="adhoc/fixture", prompt_path=prompt,
                                     worker_type="requirements", readonly=True)
        requested, started = stores[0]
        self.assertEqual([row["type"] for row in stores[0]], [dispatch.REQUESTED, dispatch.STARTED])
        self.assertEqual((requested["seq"], started["seq"]), (result.requested_seq, result.started_seq))
        self.assertEqual([datetime.fromisoformat(row["at"]) for row in stores[0]], [moment(2)] * 2)
        self.assertEqual((result.outcome, result.exit_code), ("returned", 0))
        self.assertEqual(clock_reads, [moment(0), moment(0)])

    def _resident_fixture(self, *, activated, clock_read):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root = fixture.root
        store = Ledger(root, clock_source=clock_read)
        if activated:
            store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                         at=moment(2).isoformat())
            # The resident round belongs to the registered fixture task following the foundation boundary.
            drw = {"id": test_supervisor_wake.TARGET.split("/")[0], "rev": 1}
            store.append("drawing.activated", ACTOR, {"kind": "drawing", **drw}, {"drawing": drw})
        run = worker.PreparedRun(
            root=root, run_dir=root / "run" / "workers" / "r10-resident", run_id="r10-resident",
            route={"target": test_supervisor_wake.TARGET, "worker_type": "code", "artifact_kind": "code"},
            prompt="fixture prompt", group={"channel": "fake", "provider": "offline", "model": "fixture",
                                            "effort": "high", "timeout_s": 30},
            config_digest="b" * 64, l1_bytes=0, gates=(), dispatch_id="D-r10-resident",
            head_hash=store.last()["hash"],
        )
        return root, store, run

    def test_resident_worker_publishes_nonnegative_duration_after_clock_regression(self):
        for activated, observed, expected in ((False, moment(3), 60.0), (True, moment(1), 0.0)):
            with self.subTest(activated=activated):
                root, store, run = self._resident_fixture(activated=activated, clock_read=lambda: moment(0))
                pool = Mock()
                pool.submit.side_effect = lambda fn, *args, **kwargs: fn(*args, **kwargs)
                with (patch.object(worker, "_execute", return_value=channel_adapter.ExecResult(True, "succeeded")),
                      patch.object(worker, "_release_evidence", wraps=worker._release_evidence) as release):
                    active = supervisor_wake.start_dispatch(
                        root, store, run, moment(2), pool, lambda: observed, worker.execute_prepared,
                    )
                self.assertEqual(datetime.fromisoformat(active.started["at"]), moment(2))
                envelope = json.loads((root / "run" / "inbox" / f"{run.run_id}.done.json").read_bytes())
                self.assertEqual((envelope["terminal_state"], envelope["duration_s"]), ("ready_to_accept", expected))
                self.assertEqual(datetime.fromisoformat(release.call_args.args[3]), observed if not activated else moment(2))

    def test_resident_acceptance_rechecks_waivers_at_locked_stamp(self):
        for severity, expiry, handoff, refusal, tick in (
            ("P1", "before", [], None, moment(0)),
            ("P1", "during", [], None, moment(0)),
            ("P2", "before", [], "receipt.review.handoff missing open P2", moment(0)),
            ("P2", "before", ["F-01"], None, moment(0)),
            ("P1", "never", [], None, moment(0)),
            ("P1", "never", [], None, moment(2)),
            ("P2", "never", [], None, moment(2)),
        ):
            with self.subTest(severity=severity, expiry=expiry, handoff=handoff, tick=tick):
                fixture = test_supervisor_wake.Fixture()
                self.addCleanup(fixture.doCleanups)
                fixture.setUp()
                store, target = fixture.store, test_supervisor_wake.TARGET
                drawing_id, task_id = target.split("/")
                did, review_id = "D-r13-resident", "code:D-r13-resident"
                fixture.now = moment(0)
                runner = dict(channel="fake", provider="offline", model="fixture", effort="high", run_id="r13")
                requested = store.append("dispatch.requested", ACTOR, {"kind": "dispatch", "id": did}, {
                    "dispatch_id": did, "kind": "worker", "target": target, "runner": runner, "timeout_s": 120,
                    "worker_type": "code", "artifact_kind": "code", "stage": "build", "fingerprint": "0" * 64,
                    "prompt": {"path": "run/p.txt", "sha256": "0" * 64},
                }, at=moment(0).isoformat())
                digest = ledger_store.sha256_hex(b"{}")
                store.append(dispatch.STARTED, ACTOR, requested["object"],
                             {"dispatch_id": did, "prompt_sha256": "0" * 64, "runner": runner}, at=moment(0).isoformat())
                ended = store.append(dispatch.ENDED, ACTOR, requested["object"], {
                    "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
                    "excerpt": {"terminal_state": "ready_to_accept", "envelope_sha256": digest},
                    "tier": None, "blocked_code": None,
                }, at=moment(0).isoformat())
                store.append("task.completed", ACTOR, {"kind": "task", "id": target, "rev": 1},
                             {"drawing_id": drawing_id, "task_id": task_id}, at=moment(0).isoformat())
                artifact_path, artifact_hash = supervisor_wake.code_bundle.task_path(target), "b" * 64
                store.append("review.requested", ACTOR, {"kind": "review", "id": review_id}, {
                    "review_id": review_id, "dispatch_id": did, "channels": [],
                    "package": {"artifact": {"path": artifact_path, "sha256": artifact_hash}},
                    "rubric": "fixture", "checklist": {},
                }, at=moment(0).isoformat())
                # The foundation remains activated without changing the selected fixture drawing.
                store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                             at=moment(0).isoformat())
                locked_reads = []
                stamp = first_stamp = moment(2) if expiry == "before" else moment(0)

                def clock_read():
                    self.assertTrue(store._owns_lock())
                    locked_reads.append(stamp)
                    return stamp

                def execute_gate(*_args):
                    nonlocal stamp
                    self.assertFalse(store._owns_lock())
                    if expiry == "during":
                        stamp = moment(2)
                    return 0, "fixture"

                store._read_clock = clock_read
                wake = fixture.service()
                for relative in ("run/e.json", "run/receipt.json", "reviews/r.json"):
                    fixture.fixture.put(relative, "{}")
                receipt = {"propose": [], "gates": [], "artifact": {"hash": "b" * 64}, "review": {"handoff": handoff}}
                finding = {"id": "F-01", "path": "example.py", "line": 1, "severity": severity,
                           "code": "BREAK_API_CHANGED", "status": "waived", "message": "fixture waiver",
                           "waiver": {"authorization": "operator@2026-12-05:fixture", "expires_at": moment(1).isoformat()}}
                before = store.path.read_bytes()
                with (
                    patch.object(supervisor_wake.worker_receipt, "terminal_evidence",
                                 return_value=("run/e.json", "run", "reviews/r.json", receipt, digest)),
                    patch.object(submit, "_artifact", return_value=(artifact_path, artifact_hash, 2)),
                    patch.object(submit, "_report", return_value=({"findings": [finding], "conclusion": "pass"}, digest, None)),
                    patch.object(submit, "_check_receipt_report"),
                    patch.object(submit, "_release_basis"),
                    patch.object(submit, "accept_code", return_value={"report_sha256": digest}),
                    patch.object(supervisor_wake.process_tree, "run_registered_gate", side_effect=execute_gate) as run_gate,
                ):
                    if severity == "P1" and expiry != "never":
                        result = wake.tick(tick, store.verified_events(), drawing_active=supervisor_queue.drawing_facts(store.verified_events()).active)
                        self.assertEqual(result["trigger"], "repair", result)
                        packet = fixture.pull()
                        self.assertEqual((packet["target"], packet["evidence"]), (target, ["reviews/r.json"]))
                        self.assertIn("F-01", packet["reason"])
                        self.assertEqual(datetime.fromisoformat(packet["at"]), stamp)
                        self.assertEqual(store.path.read_bytes(), before)
                        self.assertEqual(review_debt.p2_rows(store.dir.parent), [])
                        if expiry == "before":
                            run_gate.assert_not_called()
                        else:
                            run_gate.assert_called_once()
                    elif refusal:
                        with self.assertRaisesRegex(ValueError, refusal):
                            wake._advance(tick, store.verified_events(), requested, ended)
                        self.assertEqual(store.path.read_bytes(), before)
                        self.assertEqual(review_debt.p2_rows(store.dir.parent), [])
                    else:
                        result = wake._advance(tick, store.verified_events(), requested, ended)
                        self.assertEqual(result["action"], "accept", result)
                        accepted, = fixture.events("task.accepted")
                        self.assertEqual(datetime.fromisoformat(accepted["at"]), stamp)
                        self.assertEqual([row["id"] for row in review_debt.p2_rows(fixture.root)],
                                         [f"{did}:F-01"] if handoff else [])
                expected_reads = [first_stamp] if severity == "P1" and expiry == "before" else [first_stamp, stamp]
                self.assertEqual(locked_reads, expected_reads)

    def test_wake_gate_refusal_leaves_no_preparation_and_same_run_can_retry(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        state = supervisor_bundle_state.HostBundleState(root)
        binding = (run.route["target"], run.dispatch_id, run.run_id)
        _write_p2(root, [_gate_debt("P1-0001", "p1", "waived", waiver={
            "authorization": "operator@2026-12-05:fixture", "expires_at": moment(1).isoformat(),
        })])
        pool, runner = Mock(), Mock()
        before = store.path.read_bytes()
        with self.assertRaisesRegex(dispatch.DispatchError, "派工门拒绝"):
            supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), runner)
        self.assertEqual(store.path.read_bytes(), before)
        self.assertFalse(run.run_dir.exists())
        self.assertIsNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
        self.assertEqual(state.classify_managed_dispatch(*binding, allow_uncommitted=True),
                         supervisor_bundle_state.ManagedState.UNMANAGED)
        pool.submit.assert_not_called()

        _write_p2(root, [])
        active = supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), runner)
        self.assertEqual(datetime.fromisoformat(active.started["at"]), moment(2))
        self.assertEqual((run.run_dir / "prompt.txt").read_text(encoding="utf-8"), run.prompt)
        self.assertEqual(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id).run_id, run.run_id)
        self.assertIsNotNone(state.load_persisted_baseline(*binding))
        self.assertEqual(state.classify_managed_dispatch(*binding), supervisor_bundle_state.ManagedState.MANAGED)
        pool.submit.assert_called_once()

    def test_wake_first_request_append_failure_rolls_back_preparation(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        state = supervisor_bundle_state.HostBundleState(root)
        bind = (run.route["target"], run.dispatch_id, run.run_id)
        pool, runner = Mock(), Mock()
        before = store.path.read_bytes()

        def launch():
            return supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), runner)

        with patch.object(store, "append", side_effect=OSError("fixture before requested")):
            with self.assertRaisesRegex(OSError, "fixture before requested"):
                launch()
        self.assertEqual(store.path.read_bytes(), before)
        self.assertFalse(run.run_dir.exists())
        self.assertIsNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
        self.assertEqual(state.classify_managed_dispatch(*bind, allow_uncommitted=True),
                         supervisor_bundle_state.ManagedState.UNMANAGED)
        pool.submit.assert_not_called()

        active = launch()
        self.assertEqual(active.started["payload"]["dispatch_id"], run.dispatch_id)
        self.assertEqual([row["type"] for row in store.verified_events() if row["object"]["id"] == run.dispatch_id],
                         [dispatch.REQUESTED, dispatch.STARTED])
        self.assertIsNotNone(state.load_persisted_baseline(*bind))
        pool.submit.assert_called_once()

    def test_wake_requested_survives_segment_fsync_failure(self):
        for unreadable in (False, True):
            with self.subTest(unreadable=unreadable):
                root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
                state = supervisor_bundle_state.HostBundleState(root)
                pool = Mock()
                before = store.path.read_bytes()
                read_tail = store._read_tail

                def fail_after_flush(_fd):
                    self.assertTrue(store._owns_lock())
                    self.assertGreater(len(store.path.read_bytes()), len(before))
                    self.assertEqual(json.loads(store.path.read_bytes().splitlines()[-1])["type"], dispatch.REQUESTED)
                    if unreadable:
                        tail.side_effect = OSError("fixture unreadable segment")
                    raise OSError("fixture segment fsync")

                with patch.object(store, "_read_tail", wraps=read_tail) as tail:
                    with patch.object(ledger_store, "os", wraps=os) as ledger_os:
                        ledger_os.name = os.name
                        ledger_os.fsync.side_effect = fail_after_flush
                        with self.assertRaisesRegex(OSError, "fixture segment fsync"):
                            supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), Mock())

                self.assertEqual(store.last()["type"], dispatch.REQUESTED)
                self.assertEqual((run.run_dir / "prompt.txt").read_text(encoding="utf-8"), run.prompt)
                self.assertIsNotNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
                self.assertIsNotNone(state.load_persisted_baseline(run.route["target"], run.dispatch_id, run.run_id))
                pool.submit.assert_not_called()

    def test_wake_requested_survives_head_failure_with_preparation(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        state = supervisor_bundle_state.HostBundleState(root)
        pool = Mock()
        with patch.object(store, "_write_head", side_effect=OSError("fixture HEAD failure")):
            with self.assertRaisesRegex(OSError, "fixture HEAD failure"):
                supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), Mock())
        self.assertEqual(store.last()["type"], dispatch.REQUESTED)
        self.assertEqual((run.run_dir / "prompt.txt").read_text(encoding="utf-8"), run.prompt)
        self.assertIsNotNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
        self.assertIsNotNone(state.load_persisted_baseline(run.route["target"], run.dispatch_id, run.run_id))
        pool.submit.assert_not_called()

    def test_resident_bundle_prepares_outside_lock_and_rechecks_head(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        bundle = supervisor_wake.supervisor_bundle
        binding = (run.route["target"], run.dispatch_id, run.run_id)
        state = supervisor_bundle_state.HostBundleState(root)
        pool = Mock()
        competing = Ledger(root, clock_source=lambda: moment(1))
        capture = bundle.capture_baseline
        register = supervisor_bundle_state.HostBundleState.register_managed_dispatch
        caught = []

        def advance():
            return competing.append("loop.started", ACTOR, {"kind": "system", "id": "supervisor"},
                                    {"degraded": False})

        def capture_while_writing(*args, **kwargs):
            self.assertFalse(store._owns_lock())
            caught.append(writers.submit(advance).result(timeout=5))
            return capture(*args, **kwargs)

        def register_outside_lock(*args, **kwargs):
            self.assertFalse(store._owns_lock())
            return register(*args, **kwargs)

        with (ThreadPoolExecutor(max_workers=1) as writers,
              patch.object(bundle, "capture_baseline", side_effect=capture_while_writing) as capture_once,
              patch.object(supervisor_bundle_state.HostBundleState, "register_managed_dispatch",
                           autospec=True, side_effect=register_outside_lock) as register_once):
            with self.assertRaisesRegex(ValueError, "ledger advanced while preparing"):
                supervisor_wake.start_dispatch(root, store, run, moment(2), pool, lambda: moment(2), Mock())
        capture_once.assert_called_once()
        register_once.assert_called_once()
        self.assertEqual(store.verified_events()[-1], caught[0])
        self.assertFalse(any(row["object"].get("id") == run.dispatch_id for row in store.verified_events()))
        self.assertIsNone(state.load_persisted_baseline(*binding))
        self.assertEqual(state.classify_managed_dispatch(*binding, allow_uncommitted=True),
                         supervisor_bundle_state.ManagedState.UNMANAGED)
        self.assertFalse(run.run_dir.exists())
        self.assertIsNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
        pool.submit.assert_not_called()

    def test_dispatch_ended_budget_and_append_share_effective_time(self):
        self.activate()
        (self.root / "prompt.md").write_text("fixture prompt", encoding="utf-8")
        spec = spec_for(self.root)
        readings = iter((moment(0), moment(0) + timedelta(seconds=1)))

        def read():
            self.assertTrue(store._owns_lock())
            return next(readings)

        store = Ledger(self.root, clock_source=read)
        attempts = []

        def run(*_):
            self.assertFalse(store._owns_lock())
            attempts.append(True)
            return dispatch.RawResult(0, "fixture output")

        with patch.object(dispatch.worker_runtime, "round_budget", wraps=dispatch.worker_runtime.round_budget) as budget:
            first = dispatch.once(self.root, spec=spec, runner=run, ledger=store)
            budget.assert_called_once()
            self.assertEqual(datetime.fromisoformat(budget.call_args.args[1]["at"]), moment(2))
        requested, started, ended = self.ledger.verified_events()[-3:]
        self.assertEqual([e["type"] for e in (requested, started, ended)], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual([datetime.fromisoformat(e["at"]) for e in (requested, started, ended)], [moment(2)] * 3)
        self.assertEqual((first.status, first.outcome, first.duration_s), ("recorded", "returned", 0.0))
        before = self.ledger.path.read_bytes()
        replay = dispatch.once(self.root, spec=spec, runner=run, ledger=store)
        self.assertEqual((replay.status, replay.duration_s, len(attempts)), ("duplicate", 0.0, 1))
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_dispatch_impact_gate_refuses_an_effectively_expired_grant(self):
        fixture = test_impact_matrix.WiringTest()
        self.addCleanup(fixture.doCleanups)
        root = fixture.root_with_major()
        spec = fixture.spec(root)
        design_chain_support.write_grant(root, task=spec.target, drawings=["DRW-0009"], expires_at=moment(1).isoformat())
        dispatch.impact_gate(root, spec, now=moment(0).isoformat())

        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": "DRW-0064", "rev": 1}}, at=moment(2).isoformat())
        before = store.path.read_bytes()
        runner = Mock()
        with self.assertRaisesRegex(dispatch.DispatchError, "E_IMPACT_GRANT_EXPIRED"):
            dispatch.once(root, expected_stage="build", spec=spec, runner=runner, now=lambda: moment(0).isoformat())
        runner.assert_not_called()
        self.assertEqual(store.path.read_bytes(), before)

    def test_activate_cli_obeys_the_real_foundation_boundary(self):
        target = {"kind": "drawing", "id": "DRW-0065", "rev": 1}
        fixture_append(self.ledger, "drawing.validated", {**ACTOR, "role": "validator"}, target, {
            "drawing_id": target["id"], "revision": 1, "milestone": "M10C",
            "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
            "drawing_hash": "b" * 64, "json_hash": "c" * 64, "task_ids": ["T01"],
        }, at=moment(0).isoformat())
        argv = ["activate", "--drawing-id", target["id"], "--revision", "1", "--root", str(self.root)]
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(dispatch.main(argv), 2)
        self.assertIn("E_FIELD_MISSING", err.getvalue())
        self.activate()
        before = self.ledger.path.read_bytes()
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(dispatch.main([*argv, "--at", moment(0).isoformat()]), 2)
        self.assertIn("E_FIELD_OUT_OF_RANGE", err.getvalue())
        self.assertEqual(self.ledger.path.read_bytes(), before)
        with patch.object(ledger_store.clock, "utc_now", return_value=moment(0)) as read:
            self.assertEqual(dispatch.main(argv), 0)
            read.assert_called_once()
        event = self.ledger.verified_events()[-1]
        self.assertEqual((event["type"], event["payload"]["drawing"], datetime.fromisoformat(event["at"])),
                         ("drawing.activated", {"id": target["id"], "rev": 1}, moment(2)))

    def test_closure_confirm_uses_effective_utc_date_after_midnight_rollback(self):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        ledger = Ledger(root)
        head_time = moment(2).replace(day=6, hour=0)
        observed = head_time - timedelta(minutes=3)
        boundary = ledger.append("drawing.activated", ACTOR, DRAWING,
                                 {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=head_time.isoformat())
        with (patch.object(ledger_store.clock, "utc_now", return_value=observed),
              patch.object(closure, "_collect", wraps=closure._collect) as collect):
            code, output, errors = test_milestone_close.run(root, "confirm", "--milestone", "M1")
        self.assertEqual(code, 0, output + errors)
        collect.assert_called_once()
        self.assertEqual(collect.call_args.kwargs["today"], closure.arch_impact.verdict_day(head_time.isoformat(), None))
        self.assertEqual(datetime.fromisoformat(collect.call_args.kwargs["check_at"]), head_time)
        closed = ledger.verified_events()[-1]
        self.assertEqual((closed["seq"], closed["type"], datetime.fromisoformat(closed["at"])),
                         (boundary["seq"] + 1, "milestone.closed", head_time))

    def test_closure_confirm_reports_naive_legacy_time_as_input_error(self):
        with patch.object(ledger_store, "validate_append_at"):
            self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                               {"kind": "note", "id": "legacy"},
                               {"note_id": "legacy", "kind": "risk", "affects_current": False, "text": "fixture"},
                               at="2026-12-05T10:00:00")
        self.activate()
        before = self.ledger.path.read_bytes()
        with redirect_stderr(err := io.StringIO()), redirect_stdout(out := io.StringIO()):
            code = closure.main(["confirm", "--milestone", "M10C", "--root", str(self.root)])
        self.assertEqual(code, 3)
        self.assertIn("E_FIELD_OUT_OF_RANGE: /ledger/at: ledger event timestamp must include timezone", err.getvalue())
        self.assertIn("fix:", err.getvalue())
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_lifecycle_script_reports_naive_legacy_time_as_input_error(self):
        with patch.object(ledger_store, "validate_append_at"):
            self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                               {"kind": "note", "id": "legacy"},
                               {"note_id": "legacy", "kind": "risk", "affects_current": False, "text": "fixture"},
                               at="2026-12-05T10:00:00")
        self.activate()
        before = (self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes())
        with redirect_stderr(err := io.StringIO()), redirect_stdout(out := io.StringIO()):
            code = ledger_task_event.main(["--root", str(self.root), "--type", "task.activated",
                                           "--drawing-id", "DRW-0064", "--task-id", "T01", "--write"])
        self.assertEqual(code, 2)
        self.assertIn("E_FIELD_OUT_OF_RANGE: /ledger/at: ledger event timestamp must include timezone", err.getvalue())
        self.assertIn("fix:", err.getvalue())
        self.assertEqual(out.getvalue(), "")
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_nature_review_grant_expires_at_review_prefix_time(self):
        waiver = test_m10_waiver.Waiver()
        self.addCleanup(waiver.doCleanups)
        waiver.setUp()
        _, prd_hash = waiver._write_prd()
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
        artifact = waiver._register_drawing(block)
        finding = waiver._seed_run_debt(block)
        expires = waiver.moment + timedelta(minutes=3)
        grant_row = waiver._record_stage_grant(artifact, finding, stage="nature_review", expires_at=expires.isoformat())
        note = waiver.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                                    {"kind": "note", "id": "future"},
                                    {"note_id": "future", "kind": "risk", "affects_current": False, "text": "fixture"},
                                    at=expires.isoformat())
        received, _, digest, path = waiver._record_nature_review(
            artifact, finding, block=block, assertions_sha256="b" * 64)
        self.assertLess(datetime.fromisoformat(received["at"]), expires)
        rerun_digest = "a" * 64
        waiver.moment = expires
        authorized = waiver._record_stage_grant(
            artifact, finding, stage="waiver", review_id=received["payload"]["review_id"],
            review_digest=digest, rerun_digest=rerun_digest)
        payload = {
            "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": artifact, "finding_hash": finding,
            "conclusion": "discipline_only", "review_id": received["payload"]["review_id"],
            "decision_by": test_m10_waiver.CAP_WAIVE, "review_grant_seq": grant_row["seq"],
            "authorization_seq": authorized["seq"], "review_digest": digest, "rerun_digest": rerun_digest,
        }
        events = waiver.ledger.verified_events()
        before = waiver.ledger.path.read_bytes()
        options = dict(at=waiver._tick(), check_at=waiver.moment.isoformat(),
                       actor_id=test_m10_waiver.SUPERVISOR["id"], review_raw=path.read_bytes(), require_rerun=False)
        self.assertIsNone(evidence_waiver.decide([row for row in events if row != note], payload, **options))
        self.assertEqual(evidence_waiver.decide(events, payload, **options),
                         ("E_LEDGER_SCHEMA", "授权在生效或提交核验时刻未生效或已过期"))
        self.assertEqual(waiver.ledger.path.read_bytes(), before)

    def test_close_waiver_checks_the_single_locked_gate_time(self):
        waiver = test_m10_waiver.Waiver()
        self.addCleanup(waiver.doCleanups)
        waiver.setUp()
        _, prd_hash = waiver._write_prd()
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
        artifact = waiver._register_drawing(block)
        finding = waiver._seed_run_debt(block)
        expires = test_m10_waiver.T0 + timedelta(minutes=30)
        chain = waiver._build_waiver_chain(block, artifact, finding, waive_expires_at=expires.isoformat())
        waived = drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR,
                                                block=block, at=waiver._tick())
        waiver.moment = expires - timedelta(seconds=1)
        verify = drawing._verify_drawing_waiver

        def verify_at_expiry(*args, **kwargs):
            waiver.moment = expires
            return verify(*args, **kwargs)

        before = waiver.ledger.path.read_bytes()
        with patch.object(drawing, "_verify_drawing_waiver", verify_at_expiry), self.assertRaises(LedgerError) as err:
            drawing.close_drawing(block, waiver.root, reason="legacy expiry", capability_ref=test_m10_waiver.CAP_WAIVE,
                                  waiver_seq=waived["seq"], expected_finding_hash=finding, at=waiver.moment.isoformat())
        self.assertEqual(err.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual(waiver.ledger.path.read_bytes(), before)
        waiver.moment = datetime.fromisoformat(waived["at"])
        boundary = waiver.ledger.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": "DRW-0064", "rev": 1}},
                                        at=waiver._tick())
        # The wall clock is now earlier than the registered waiver.
        waiver.moment = test_m10_waiver.T0
        reads = []

        def read():
            self.assertTrue(store._owns_lock())
            reads.append(waiver.moment)
            return waiver.moment

        store = Ledger(waiver.root, clock_source=read)
        with patch.object(drawing, "Ledger", return_value=store):
            closed = drawing.close_drawing(block, waiver.root, reason="fixture", capability_ref=test_m10_waiver.CAP_WAIVE,
                                           waiver_seq=waived["seq"], expected_finding_hash=finding)
        self.assertEqual((closed["type"], closed["seq"]), ("drawing.closed", boundary["seq"] + 1))
        self.assertEqual(datetime.fromisoformat(closed["at"]), datetime.fromisoformat(boundary["at"]))
        self.assertEqual(len(reads), 1)

    def test_waiver_host_run_uses_effective_utc_day_when_wall_clock_regresses(self):
        waiver = test_m10_waiver.Waiver()
        self.addCleanup(waiver.doCleanups)
        waiver.setUp()
        _, prd_hash = waiver._write_prd()
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
        artifact = waiver._register_drawing(block)
        finding = waiver._seed_run_debt(block)
        chain = waiver._build_waiver_chain(block, artifact, finding)
        request = {"actor": test_m10_waiver.SUPERVISOR, "block": block}
        observed = waiver.moment
        waiver.moment = (observed.astimezone(UTC) + timedelta(days=1)).replace(hour=0, minute=2)
        boundary = waiver.ledger.append(
            "drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
            at=waiver.moment.isoformat(),
        )
        waiver.moment = observed
        before = waiver._snapshot_ledger()
        with self.assertRaisesRegex(LedgerError, "explicit event at") as err:
            drawing.record_evidence_waiver(waiver.root, chain["payload"], **request, at=observed.isoformat())
        self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
        waiver._assert_zero_side_effects(before)

        original_rerun = drawing._waiver_run
        evaluated = []

        def record_day(*args, **kwargs):
            result = original_rerun(*args, **kwargs)
            evaluated.append(result[2].eval_day)
            return result

        with patch.object(drawing, "_waiver_run", side_effect=record_day):
            event = drawing.record_evidence_waiver(waiver.root, chain["payload"], **request)
        effective = datetime.fromisoformat(boundary["at"])
        self.assertNotEqual(effective.date(), observed.astimezone(UTC).date())
        self.assertEqual(evaluated, [effective.date().isoformat()])
        self.assertEqual((event["type"], event["seq"], datetime.fromisoformat(event["at"])),
                         ("evidence.waived", boundary["seq"] + 1, effective))

    def test_argue_overdue_uses_visible_effective_time(self):
        _write_p2(self.root, [_gate_debt("F-01", "p2")])
        self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                           {"kind": "note", "id": "barrier"},
                           {"note_id": "barrier", "kind": "risk", "affects_current": False, "text": "fixture"},
                           at=moment(2).isoformat())
        disputed = review.argue(self.root, fid="F-01", review_id="r13", reason="fixture", evidence=("docs/proof.md",),
                                at=(moment(2) - timedelta(days=2)).isoformat())
        self.assertEqual(disputed["status"], "argued")
        table = self.root / review_debt.P2_PATH
        before = table.read_bytes()
        for check_at in (moment(1), moment(2), moment(2) + timedelta(days=2, seconds=-1)):
            self.assertEqual(review.argue_overdue(self.root, now=check_at.isoformat(), deadline_days=2), [])
            self.assertEqual(table.read_bytes(), before)
        due = (moment(2) + timedelta(days=2)).isoformat()
        self.assertEqual([row["status"] for row in review.argue_overdue(self.root, now=due, deadline_days=2)], ["open"])
        self.assertEqual(review.argue_overdue(self.root, now=due, deadline_days=2), [])

    def test_ast_owns_derived_event_time_comparisons(self):
        derived = """\
def check(events, now):
    moments = [parsed for parsed in (parse_at(event.get("at")) for event in events) if parsed is not None]
    return (now - max(moments)).days >= 2
"""
        self.assertEqual(time_comparisons(derived), [
            (3, "(now - max(moments)).days >= 2"), (3, "max(moments)"),
        ])
        self.assertEqual(time_comparisons("return (today - date.fromisoformat(due)).days >= 2"), [])

    def test_review_argue_preserves_explicit_empty_at_in_cli_and_api(self):
        _write_p2(self.root, [_gate_debt(fid, "p2") for fid in ("F-01", "F-02", "F-03", "F-04")])
        self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "DRW-0001/T01"},
                           {"drawing_id": "DRW-0001", "task_id": "T01"}, at=moment(0).isoformat())

        def cli(fid, *options):
            with redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()):
                code = review.main(["argue", "--root", str(self.root), "--fid", fid, "--review-id", "r10",
                                    "--reason", "see docs/proof.md", *options])
            return code, err.getvalue()

        def argue(fid, **options):
            return review.argue(self.root, fid=fid, review_id="r10", reason="fixture",
                                evidence=("docs/proof.md",), **options)

        self.assertEqual(cli("F-01", "--at", moment(0).isoformat()), (0, ""))
        legacy = argue("F-02", at=moment(1).isoformat())
        self.assertEqual(self.ledger.verified_events()[-1]["at"], moment(1).isoformat())
        self.assertEqual(legacy["status"], "argued")
        self.activate()
        before = {path.relative_to(self.root): path.read_bytes()
                  for path in self.root.rglob("*") if path.is_file()}
        with patch.object(ledger_store.clock, "utc_now", return_value=moment(0)):
            code, detail = cli("F-03", "--at", "")
            self.assertEqual(code, 2, detail)
            self.assertIn("explicit event at", detail)
            with self.assertRaisesRegex(LedgerError, "explicit event at") as err:
                argue("F-04", at="")
            self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual({path.relative_to(self.root): path.read_bytes()
                              for path in self.root.rglob("*") if path.is_file()}, before)
            self.assertEqual(cli("F-03"), (0, ""))
            self.assertEqual(argue("F-04")["status"], "argued")
        self.assertEqual([(row["payload"]["fid"], datetime.fromisoformat(row["at"]))
                          for row in self.ledger.verified_events()[-2:]], [("F-03", moment(2)), ("F-04", moment(2))])

    def test_code_review_replay_rejects_explicit_at(self):
        class SubmissionFixture(_SubmissionFixture, TestCase):
            pass

        fixture = SubmissionFixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        draft = fixture._submission(stage="build")
        draft.update(submit.accept_code(fixture.root, draft, actor=fixture.worker))
        fixture.store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": "DRW-0064", "rev": 1}},
                             at=moment(2).isoformat())
        opened = submit.begin_code_review(fixture.root, draft, actor=fixture.supervisor)
        before = fixture.store.path.read_bytes()
        self.assertEqual(submit.begin_code_review(fixture.root, draft, actor=fixture.supervisor), opened)
        with self.assertRaises(LedgerError) as err:
            submit.begin_code_review(fixture.root, draft, actor=fixture.supervisor, at=moment(2).isoformat())
        self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(fixture.store.path.read_bytes(), before)

    def test_writer_stamps_monotonic_time(self):
        path = self.root / SOURCE
        path.parent.mkdir(parents=True)
        path.write_text("pass\n" * 400, encoding="utf-8")
        grant = self.grant(moment(1))
        boundary = self.activate()
        reader = CountingClock()
        self.ledger = Ledger(self.root, clock_source=reader)
        lock = self.ledger.locked
        approve_ratchet = ledger_store._approve_ratchet
        append_head = self.ledger._write_head

        @contextmanager
        def observed_lock():
            with lock():
                reader.locked = True
                try:
                    yield
                finally:
                    reader.locked = False

        def locked_approval(*args, **kwargs):
            self.assertTrue(reader.locked)
            self.assertEqual(reader.calls, 1)
            approve_ratchet(*args, **kwargs)

        def locked_head(head):
            self.assertTrue(reader.locked)
            self.assertEqual(reader.calls, 2)
            append_head(head)

        before = self.ledger.path.read_bytes()
        head_before = self.ledger.head_path.read_bytes()
        allocation = {"file": SOURCE, "from": 400, "to": 401, "limit": 400,
                      "grant_seq": grant["seq"], "milestone": "M10C"}
        with patch.object(self.ledger, "locked", observed_lock):
            with self.assertRaises(LedgerError) as stale:
                self.ledger.append(RATCHET_ALLOCATED, ACTOR, ARCH, allocation, expected_head=grant["hash"])
            self.assertEqual(stale.exception.code, "E_HEAD_MISMATCH")
            self.assertEqual(reader.calls, 0)
            with patch.object(ledger_store, "_approve_ratchet", locked_approval):
                with self.assertRaisesRegex(PayloadSchemaError, "expir"):
                    self.ledger.append(RATCHET_ALLOCATED, ACTOR, ARCH, allocation, expected_head=boundary["hash"])
            self.assertEqual(reader.calls, 1)
            self.assertEqual(self.ledger.path.read_bytes(), before)
            self.assertEqual(self.ledger.head_path.read_bytes(), head_before)
            with patch.object(self.ledger, "_write_head", locked_head), self.ledger.locked():
                first = self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "T01"},
                                           {"task_id": "T01"}, locked=True, expected_head=boundary["hash"])
                second = self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "T02"},
                                            {"task_id": "T02"}, locked=True, expected_head=first["hash"])
        self.assertEqual(reader.calls, 2)
        self.assertEqual(first["at"], "2026-12-05T10:02:00.000Z")
        self.assertEqual(second["at"], first["at"])
        self.assertEqual(self.ledger.verify(), boundary["seq"] + 2)

    def test_explicit_at_rejected_after_activation(self):
        self.activate()
        before = self.ledger.path.read_bytes()
        with self.assertRaises(LedgerError) as caught:
            self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "T01"},
                               {"task_id": "T01"}, at=moment(2).isoformat())
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.ledger.path.read_bytes(), before)
        with self.assertRaises(LedgerError) as caught:
            self.ledger.append("task.activated", {"role": "worker", "id": "fixture"},
                               {"kind": "task", "id": "T01"}, {"task_id": "T01"}, at=moment(2).isoformat())
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_clock_regression_uses_previous_max(self):
        self.activate()
        self.ledger = Ledger(self.root, clock_source=lambda: moment(0))
        event = self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "T01"},
                                   {"task_id": "T01"})
        self.assertEqual(datetime.fromisoformat(event["at"]), moment(2))

    def test_foundation_adjudication_gates_stamps_and_recovers_at_one_instant(self):
        authority = supervisor_authority
        auth = "operator@2026-12-05T10:00+00:00:prd-sign"
        identity = {"kind": "prd", "id": "PRD-0001"}
        self.ledger.record_grant({"object": identity | {"revision": 1}, "authorization": auth,
                                  "reason": "fixture", "expires_at": moment(3).isoformat()},
                                 actor=ACTOR, at=moment(0).isoformat())
        boundary = self.activate()
        evidence_path = "proof.txt"
        (self.root / evidence_path).write_text("prd sign evidence\n", encoding="utf-8")
        request = authority.AuthorityRequest(authority.ACTION_PRD_SIGN, "supervisor", "fixture",
                                             identity["id"], "confirm", authorization=auth, prd_revision=1)
        codist_home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": codist_home}))
        env = _bind_supervisor_lease(self.root, codist_home)
        locked = []
        original_lock = Ledger.locked

        @contextmanager
        def track_lock(store):
            with original_lock(store):
                locked.append(store)
                try:
                    yield
                finally:
                    locked.pop()

        read_in_lock = []
        def read():
            self.assertEqual(len(locked), 1, "injected writer clock must be read only under the ledger lock")
            self.assertTrue(locked[0]._owns_lock())
            read_in_lock.append(locked[0])
            return moment(0)

        cli = supervisor.SupervisorDryRunCli(now_fn=read)
        writer = supervisor._write_journal
        def interrupt(root, key, entry):
            if entry["state"] == "committed":
                raise OSError("fixture interruption after event append")
            return writer(root, key, entry)

        def adjudicate():
            return cli.record_adjudication(self.root, request, evidence_paths=(evidence_path,),
                                           idempotency_key="foundation", env=env)

        with (patch.object(Ledger, "locked", track_lock),
              patch.object(supervisor.clock, "utc_now", side_effect=AssertionError("unexpected default clock read"))):
            with patch.object(supervisor, "_write_journal", interrupt):
                with self.assertRaisesRegex(OSError, "fixture interruption"):
                    adjudicate()
            pending = supervisor._read_journal(self.root, "foundation")
            committed = self.ledger.verified_events()[-1]
            self.assertEqual(committed["type"], "proposal.decided")
            self.assertEqual(committed["seq"], boundary["seq"] + 1)
            self.assertEqual(datetime.fromisoformat(committed["at"]), moment(2))
            self.assertEqual(datetime.fromisoformat(pending["at"]), moment(2))
            self.assertEqual(datetime.fromisoformat(pending["planned"][0]["at"]), moment(2))
            before = self.ledger.path.read_bytes()
            for _ in range(2):
                replayed = adjudicate()
                self.assertTrue(replayed["replayed"])
                self.assertEqual(replayed["committed_events"], [committed])
            self.assertEqual(len(read_in_lock), 1)
            self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_default_adjudication_clock_reads_once_under_lock(self):
        self.activate()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        env = _bind_supervisor_lease(self.root, home)
        req = supervisor_authority.AuthorityRequest(
            supervisor_authority.ACTION_PRD_SIGN, "supervisor", "fixture",
            "PRD-0001", "missing grant", prd_revision=1,
        )
        lock_stack = []
        original = Ledger.locked

        @contextmanager
        def track(store):
            with original(store):
                lock_stack.append(store)
                try:
                    yield
                finally:
                    lock_stack.pop()

        def read():
            self.assertEqual(len(lock_stack), 1, "the default clock must be read under the ledger lock")
            self.assertTrue(lock_stack[0]._owns_lock())
            return moment(0)

        cli = supervisor.SupervisorDryRunCli()
        with patch.object(Ledger, "locked", track), patch.object(supervisor.clock, "utc_now", side_effect=read) as reader:
            refused = cli.record_adjudication(self.root, req, env=env, idempotency_key="default-clock")
            self.assertFalse(refused["allowed"])
            self.assertTrue(refused["committed_events"])
            self.assertEqual({datetime.fromisoformat(row["at"]) for row in refused["committed_events"]}, {moment(2)})
            replay = cli.record_adjudication(self.root, req, env=env, idempotency_key="default-clock")
            self.assertTrue(replay["replayed"])
            self.assertEqual(replay["committed_events"], refused["committed_events"])
            reader.assert_called_once()

    def test_expired_prd_grant_cannot_authorize_at_effective_time(self):
        authority = supervisor_authority
        auth = "operator@2026-12-05T10:00+00:00:prd-sign"
        identity = {"kind": "prd", "id": "PRD-0001"}
        self.ledger.record_grant({"object": identity | {"revision": 1}, "authorization": auth,
                                  "reason": "fixture", "expires_at": moment(1).isoformat()},
                                 actor=ACTOR, at=moment(0).isoformat())
        for prd_id, revision in (("PRD-0002", 1), ("PRD-0001", 2)):
            _, inserted = self.ledger.record_grant(
                {"object": {"kind": "prd", "id": prd_id, "revision": revision}, "authorization": auth,
                 "reason": "same authorization on another object or revision", "expires_at": moment(5).isoformat()},
                actor=ACTOR, at=moment(0).isoformat(),
            )
            self.assertTrue(inserted)
        request = authority.AuthorityRequest(authority.ACTION_PRD_SIGN, "supervisor", "fixture",
                                             identity["id"], "confirm", authorization=auth, prd_revision=1)
        self.assertTrue(authority.AuthorityPolicy().evaluate(request, events=self.ledger.verified_events(), now=moment(0)).allowed)
        boundary = self.activate()
        (self.root / "proof.txt").write_text("fixture proof", encoding="utf-8")
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        env = _bind_supervisor_lease(self.root, home)
        cli = supervisor.SupervisorDryRunCli(now_fn=lambda: moment(0))
        result = cli.record_adjudication(self.root, request, env=env, evidence_paths=("proof.txt",))
        self.assertFalse(result["allowed"])
        self.assertIn("expired", result["decision"]["reason"])
        denial, = result["committed_events"]
        self.assertEqual((denial["type"], denial["seq"], datetime.fromisoformat(denial["at"])),
                         ("capability.denied", boundary["seq"] + 1, moment(2)))
        self.assertEqual(self.ledger.verified_events()[-1], denial)
        for prd_id, revision in (("PRD-0002", 1), ("PRD-0001", 2), ("PRD-0001", 3), ("PRD-0001", None)):
            other = authority.AuthorityRequest(authority.ACTION_PRD_SIGN, "supervisor", "fixture",
                                               prd_id, "confirm", authorization=auth, prd_revision=revision)
            decision = authority.AuthorityPolicy().evaluate(other, events=self.ledger.verified_events(), now=moment(2))
            self.assertEqual(decision.allowed, revision in (1, 2))

    def test_prd_authority_rejects_decimal_grant_revocation_with_distinct_credential(self):
        authority = supervisor_authority
        auth = "operator@2026-12-05T10:00+00:00:prd-sign"
        revoke_auth = "operator@2026-12-05T10:00+00:00:revoke"
        identity = {"kind": "prd", "id": "PRD-0001"}
        issued, _ = self.ledger.record_grant(
            {"object": identity | {"revision": 1}, "authorization": auth,
             "reason": "fixture", "expires_at": moment(5).isoformat()},
            actor=ACTOR, at=moment(0).isoformat(),
        )
        self.activate()
        request = authority.AuthorityRequest(authority.ACTION_PRD_SIGN, "supervisor", "fixture",
                                             identity["id"], "confirm", authorization=auth, prd_revision=1)
        policy = authority.AuthorityPolicy()
        self.assertTrue(policy.evaluate(request, events=self.ledger.verified_events(), now=moment(2)).allowed)
        revoked = grant.GrantCli(self.root, now=lambda: moment(3)).revoke(
            actor=ACTOR, grant_id=str(issued["seq"]), capability_ref=revoke_auth, reason="fixture revocation",
        )
        self.assertEqual((revoked["payload"]["grant_id"], revoked["payload"]["capability_ref"]),
                         (str(issued["seq"]), revoke_auth))
        decision = policy.evaluate(request, events=self.ledger.verified_events(), now=moment(3))
        self.assertFalse(decision.allowed)
        self.assertIn("revoked", decision.reason)

    def test_decimal_revocation_isolates_repair_grants_with_shared_authorization(self):
        authorization = "operator@2026-12-05T10:00+00:00:shared-repair"
        grants = [
            self.ledger.record_grant(
                {"object": {"kind": "drawing", "id": drawing_id, "revision": 1},
                 "authorization": authorization, "reason": "repair_amend: fixture",
                 "expires_at": moment(5).isoformat()}, actor=ACTOR, at=moment(0).isoformat(),
            )[0]
            for drawing_id in ("DRW-0001", "DRW-0002")
        ]
        self.activate()

        def matches(drawing_id):
            return supervisor_authority._repair_grant_matches(
                self.ledger.verified_events(), authorization,
                drawing_id=drawing_id, base_rev=1, cand_rev=2, moment=moment(3),
            )

        self.assertTrue(matches("DRW-0001"))
        self.assertTrue(matches("DRW-0002"))
        grant.GrantCli(self.root, now=lambda: moment(3)).revoke(
            actor=ACTOR, grant_id=str(grants[0]["seq"]),
            capability_ref="operator@2026-12-05T10:00+00:00:revoke", reason="fixture single grant revocation",
        )
        self.assertFalse(matches("DRW-0001"))
        self.assertTrue(matches("DRW-0002"))

    def test_pending_denial_recovers_before_any_append(self):
        self._assert_pending_denial_recovers(interrupt_event="capability.denied")

    def test_pending_denial_recovers_partial_append_and_replays(self):
        self._assert_pending_denial_recovers(interrupt_event="task.blocked")

    def test_pending_denial_defers_when_recovery_time_precedes_original_plan(self):
        authority = supervisor_authority
        boundary = self.activate()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        env = _bind_supervisor_lease(self.root, home)
        request = authority.AuthorityRequest(authority.ACTION_WAIVE_P2, "supervisor", "fixture",
                                             "DRW-0064/T01", "request an operator-only action")
        read_clock = Mock(return_value=moment(4))
        cli = supervisor.SupervisorDryRunCli(now_fn=read_clock)
        key = "denial-clock-regression"
        journal_path = self.root / "run" / "supervisor" / supervisor._adj_name(key)

        def adjudicate():
            return cli.record_adjudication(self.root, request, env=env, idempotency_key=key)

        with patch.object(Ledger, "append", side_effect=OSError("interrupted before first append")):
            with self.assertRaisesRegex(OSError, "interrupted before first append"):
                adjudicate()
        pending = supervisor._read_journal(self.root, key)
        self.assertEqual(pending["state"], "pending")
        self.assertNotIn("append_times", pending)
        self.assertEqual([datetime.fromisoformat(plan["at"]) for plan in pending["planned"]], [moment(4)] * 2)
        self.assertEqual(datetime.fromisoformat(boundary["at"]), moment(2))
        self.assertEqual(self.ledger.verified_events(), [boundary])
        pending_bytes, ledger_bytes = journal_path.read_bytes(), self.ledger.path.read_bytes()

        read_clock.return_value = moment(3)
        with self.assertRaisesRegex(authority.AuthorityError, "precedes original plan") as rejected:
            adjudicate()
        self.assertEqual((rejected.exception.code, rejected.exception.path, rejected.exception.kind),
                         (authority.FIELD_RANGE, "/journal", "conflict"))
        self.assertEqual(journal_path.read_bytes(), pending_bytes)
        self.assertEqual(self.ledger.path.read_bytes(), ledger_bytes)
        self.assertEqual(supervisor_loop.read_ops_logs(self.root), [])

        read_clock.return_value = moment(4)
        result = adjudicate()
        self.assertTrue(result["replayed"])
        self.assertFalse(result["allowed"])
        self.assertEqual(result["decision"], pending["result_base"]["decision"])
        committed = result["committed_events"]
        self.assertEqual([event["type"] for event in committed], ["capability.denied", "task.blocked"])
        self.assertEqual([datetime.fromisoformat(event["at"]) for event in committed], [moment(4)] * 2)
        self.assertEqual(self.ledger.verified_events(), [boundary, *committed])
        journal = supervisor._read_journal(self.root, key)
        self.assertEqual(journal["state"], "committed")
        self.assertEqual(journal["planned"], pending["planned"])
        self.assertEqual(journal["append_times"], [event["at"] for event in committed])
        committed_bytes, ledger_bytes = journal_path.read_bytes(), self.ledger.path.read_bytes()
        ops = supervisor_loop.read_ops_logs(self.root)
        self.assertEqual(len(ops), 1)
        self.assertEqual(adjudicate(), result)
        self.assertEqual(journal_path.read_bytes(), committed_bytes)
        self.assertEqual(self.ledger.path.read_bytes(), ledger_bytes)
        self.assertEqual(supervisor_loop.read_ops_logs(self.root), ops)

    def _assert_pending_denial_recovers(self, *, interrupt_event):
        authority = supervisor_authority
        boundary = self.activate()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        env = _bind_supervisor_lease(self.root, home)
        request = authority.AuthorityRequest(authority.ACTION_WAIVE_P2, "supervisor", "fixture",
                                             "DRW-0064/T01", "request an operator-only action")
        cli = supervisor.SupervisorDryRunCli()
        key = "denial-recovery"

        def adjudicate(minute):
            return cli.record_adjudication(self.root, request, env=env, now=moment(minute), idempotency_key=key)

        append = Ledger.append

        def interrupt(store, event_type, *args, **kwargs):
            if event_type == interrupt_event:
                raise OSError("fixture interruption before append")
            return append(store, event_type, *args, **kwargs)

        with patch.object(Ledger, "append", interrupt):
            with self.assertRaisesRegex(OSError, "fixture interruption"):
                adjudicate(2)
        pending = supervisor._read_journal(self.root, key)
        self.assertEqual(pending["state"], "pending")
        self.assertFalse(pending["result_base"]["allowed"])
        original = self.ledger.verified_events()[boundary["seq"]:]
        expected_prefix = [] if interrupt_event == "capability.denied" else ["capability.denied"]
        self.assertEqual([event["type"] for event in original], expected_prefix)
        self.assertEqual(supervisor_loop.read_ops_logs(self.root), [])

        def verify_pending_before_write(store, event_type, *args, **kwargs):
            pending_retry = supervisor._read_journal(self.root, key)
            self.assertEqual(pending_retry["state"], "pending")
            index = next(i for i, event in enumerate(pending_retry["planned"]) if event["event_type"] == event_type)
            self.assertEqual(datetime.fromisoformat(pending_retry["append_times"][index]), moment(3))
            self.assertTrue(store._owns_lock())
            return append(store, event_type, *args, **kwargs)

        write_journal = supervisor._write_journal

        def interrupt_commit(root, key, entry):
            if entry["state"] == "committed":
                raise OSError("fixture interruption after all appends")
            return write_journal(root, key, entry)

        with patch.object(Ledger, "append", verify_pending_before_write), patch.object(supervisor, "_write_journal", interrupt_commit):
            with self.assertRaisesRegex(OSError, "fixture interruption after all appends"):
                adjudicate(3)
        all_written = self.ledger.path.read_bytes()
        result = adjudicate(4)
        self.assertEqual(self.ledger.path.read_bytes(), all_written)
        self.assertTrue(result["replayed"])
        self.assertFalse(result["allowed"])
        self.assertEqual(result["decision"], pending["result_base"]["decision"])
        committed = result["committed_events"]
        self.assertEqual(committed[:len(original)], original)
        self.assertEqual([e["type"] for e in committed], ["capability.denied", "task.blocked"])
        self.assertEqual([datetime.fromisoformat(e["at"]) for e in committed],
                         [moment(2)] * len(original) + [moment(3)] * (2 - len(original)))
        journal = supervisor._read_journal(self.root, key)
        self.assertEqual(journal["state"], "committed")
        self.assertEqual(journal["planned"], pending["planned"])
        self.assertEqual(journal["append_times"], [e["at"] for e in committed])
        self.assertEqual(journal["committed_seqs"], [e["seq"] for e in committed])
        before = self.ledger.path.read_bytes()
        logs = supervisor_loop.read_ops_logs(self.root)
        self.assertEqual(len(logs), 1)
        self.assertEqual(adjudicate(5), result)
        self.assertEqual(self.ledger.path.read_bytes(), before)
        self.assertEqual(supervisor_loop.read_ops_logs(self.root), logs)

    def test_historical_inversions_use_prefix_max(self):
        rows = self._inverted_history()
        snapshot = self.ledger.path.read_bytes()
        self.assertEqual(list(ledger_time_view.prefix_effective_times(rows)),
                         list(zip(rows, [moment(0), moment(2), moment(2)])))
        self.assertEqual(ledger_time_view.visible_prefix(rows, moment(1)), rows[:1])
        self.assertEqual(ledger_time_view.visible_prefix(rows, moment(2)), rows)
        self.assertEqual(ledger_time_view.visible_prefix(reversed(rows), moment(2)), rows)
        self.assertEqual(self.ledger.path.read_bytes(), snapshot)
        self.assertEqual(self.ledger.verify(), 3)

    def test_wake_cannot_use_a_close_hidden_behind_an_unrelated_future_row(self):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        wake = fixture.service()
        store = fixture.store
        snapshot = store.verified_events()
        cutoff = datetime.fromisoformat(snapshot[-1]["at"]) + timedelta(seconds=1)
        later = cutoff + timedelta(seconds=3)
        actor = {"role": "worker", "id": "fixture"}
        risk_obj = {"kind": "note", "id": "visible-risk"}
        risk = store.append("note.recorded", actor, risk_obj,
                            {"note_id": risk_obj["id"], "kind": "risk", "text": "risk", "affects_current": True},
                            at=cutoff.isoformat())
        barrier = {"kind": "note", "id": "future-unrelated"}
        store.append("note.recorded", actor, barrier,
                     {"note_id": barrier["id"], "kind": "risk", "text": "future", "affects_current": False},
                     at=later.isoformat())
        store.append("note.closed", ACTOR, risk_obj,
                     {"note_seq": risk["seq"], "reason": "resolved", "disposition": "resolved"},
                     at=cutoff.isoformat())
        before = store.path.read_bytes()
        target = test_supervisor_wake.TARGET
        with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "relevant ledger drift.*note.recorded"):
            wake._task_event("task.completed", target, cutoff, snapshot)
        self.assertEqual(store.path.read_bytes(), before)
        wake._task_event("task.completed", target, later, snapshot)
        self.assertEqual(len(fixture.events("task.completed")), 1)

    def _inverted_history(self):
        times = [moment(0), moment(2), moment(0) - timedelta(minutes=1)]
        for index, stamp in enumerate(times, 1):
            self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": f"T0{index}"},
                               {"task_id": f"T0{index}"}, at=stamp.isoformat())
        return self.ledger.verified_events()

    def test_single_time_comparison_owner(self):
        rows = self._inverted_history()
        cutoff = moment(1)

        def worker_preflight():
            args = SimpleNamespace(root=self.root, stage=None, dispatch_target=None)
            checks = {"ok": False, "checks": [{"ok": False, "id": "fixture", "detail": "stop before dispatch"}]}
            with patch.object(doctor, "preflight", return_value=checks):
                with self.assertRaisesRegex(worker.WorkerError, "stop before dispatch"):
                    worker._prepare(args, lambda: cutoff)

        consumers = {
            "supervisor": lambda: supervisor._QueueRuntime(self.root).facts(cutoff),
            "doctor": lambda: doctor.preflight(self.root, "supervisor", now=cutoff),
            "worker": worker_preflight,
            "next": lambda: next_tool.collect_facts(self.root, events=rows, now=cutoff),
            "judge": lambda: supervisor_judge.plan_dry_run_ticks(rows, ticks=1, now=cutoff),
            "handover": lambda: supervisor_handover.HandoverPolicy.scan_dangling(rows, now=cutoff),
            "authority": lambda: supervisor_authority.AdjudicationRecorder().snapshot_from_events(rows, now=cutoff),
            "resume": lambda: supervisor_resume.aware_events_up_to(rows, cutoff),
            "recovery projection": lambda: projection.aware_events_up_to(rows, cutoff),
        }
        visible_prefix = ledger_time_view.visible_prefix
        for name, read in consumers.items():
            with self.subTest(consumer=name), patch.object(ledger_time_view, "visible_prefix", wraps=visible_prefix) as read_prefix:
                read()
                read_prefix.assert_called()
                args, kwargs = read_prefix.call_args_list[0]
                self.assertEqual(args[0], rows)
                self.assertEqual(args[1], cutoff)
                self.assertEqual(visible_prefix(*args, **kwargs), rows[:1])

        with self.subTest(check="doctor anomalies"):
            self.assertIn("historical inversions: 1", doctor._future_check(rows, moment(2)))
            with self.assertRaisesRegex(ValueError, r"beyond threshold: seq=2 at=.*10:02:00"):
                doctor._future_check(rows, cutoff)

        with self.subTest(check="worker budget"):
            started_at = rows[0]["at"]
            with patch.object(ledger_time_view, "elapsed_at_least", wraps=ledger_time_view.elapsed_at_least) as elapsed:
                self.assertFalse(worker_budget.budget_exceeded(started_at, 60, now=cutoff - timedelta(seconds=1)))
                self.assertTrue(worker_budget.budget_exceeded(started_at, 60, now=cutoff))
                elapsed.assert_called_with(started_at, at=cutoff, duration=timedelta(seconds=60))
                self.assertEqual(elapsed.call_count, 2)
            with self.assertRaisesRegex(ValueError, "timezone"):
                worker_budget.budget_exceeded("2026-12-05T10:00:00", 60, now=cutoff)

        with self.subTest(check="AST single owner"):
            bad = '''\
def check(event, now):
    stamp = event.get("at")
    parsed = datetime.fromisoformat(stamp)
    alias = parsed
    return alias <= now < event["expires_at"]
'''
            good = '''\
def check(event, now, today, due, deadline):
    elapsed = time.monotonic()
    expires_on = date.fromisoformat(due)
    return (elapsed >= deadline or today > expires_on or
            ledger_time_view.is_unexpired(event["expires_at"], at=now))
'''
            self.assertEqual(time_comparisons(bad), [(5, "alias <= now < event['expires_at']")])
            self.assertEqual(time_comparisons('expires = lease["expires_at"]\nexpired = clock.utc_now() >= expires'),
                             [(2, "clock.utc_now() >= expires")])
            self.assertEqual(time_comparisons(
                "max(now, datetime.fromisoformat(report['event_at']))\nmin((now, event['at']))"
            ), [(1, "max(now, datetime.fromisoformat(report['event_at']))"), (2, "min((now, event['at']))")])
            self.assertEqual(time_comparisons(
                "for event, effective in ledger_time_view.prefix_effective_times(events):\n"
                "    if effective > now: break\n"
            ), [(2, "effective > now")])
            self.assertEqual(time_comparisons(good), [])
            script = self.root / "scripts" / "ledger_task_event.py"
            script.parent.mkdir()
            script.write_text(bad, encoding="utf-8")
            self.assertEqual(production_time_comparisons(self.root), [
                "scripts/ledger_task_event.py:5: alias <= now < event['expires_at']",
            ])
            script.write_text(good, encoding="utf-8")
            self.assertEqual(production_time_comparisons(self.root), [])
            workspace = Path(ledger_time_view.__file__).resolve().parents[2]
            self.assertTrue((workspace / "scripts" / "ledger_task_event.py").is_file())
            violations = production_time_comparisons(workspace)
            self.assertEqual(violations, [], "\n".join(violations))

    def test_ast_owns_direct_recovery_time_equality_and_inequality(self):
        self.assertTrue(ledger_time_view.same_instant(moment(2), "2026-12-05T18:02:00+08:00"))
        self.assertFalse(ledger_time_view.same_instant(moment(2), "2026-12-05T10:02:00"))
        source = (
            "checked_at = store.gate_time(read_time)\n"
            "rec_at = journal['at']\n"
            "if checked_at != rec_at: replan()\n"
            "if checked_at == rec_at: replay()\n"
            "if checked_at is None: fallback()\n"
            "if operator.ne(checked_at, recorded): replan()\n"
        )
        self.assertEqual(time_comparisons(source), [
            (3, "checked_at != rec_at"), (4, "checked_at == rec_at"),
            (6, "operator.ne(checked_at, recorded)"),
        ])
        workspace = Path(ledger_time_view.__file__).resolve().parents[2]
        violations = production_time_comparisons(workspace)
        self.assertEqual(violations, [], "\n".join(violations))

    def test_cold_recovery_defers_envelope_until_locked_time_reaches_duration(self):
        self.activate(at=moment(0).isoformat())
        store = Ledger(self.root, clock_source=lambda: moment(0))
        did, rid = "D-cold-clock", "cold-clock"
        runner = {"channel": "fake", "vendor": "offline", "model": "fixture", "run_id": rid}
        obj = {"kind": "dispatch", "id": did}
        store.append(dispatch.REQUESTED, ACTOR, obj, {
            "dispatch_id": did, "kind": "worker", "target": "DRW-0064/T01", "runner": runner,
            "timeout_s": 120, "worker_type": "code", "artifact_kind": "code", "stage": "build",
            "prompt": {"path": "prompt.md", "sha256": "a" * 64}, "fingerprint": "b" * 64,
        })
        started = store.append(dispatch.STARTED, ACTOR, obj, {
            "dispatch_id": did, "runner": runner, "prompt_sha256": "a" * 64,
        })
        meta = supervisor_loop.write_inflight_meta(self.root, did, run_id=rid)
        envelope = self.root / "run" / "inbox" / f"{rid}.done.json"
        envelope.parent.mkdir(parents=True)
        envelope.write_bytes(canonical_bytes({
            "dispatch_id": did, "run_id": rid, "terminal_state": "propose_pending", "duration_s": 120,
            "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        source = Ledger.locked
        locked, reads = [], []
        write_at = moment(0)

        @contextmanager
        def track(writer):
            with source(writer):
                locked.append(writer)
                try:
                    yield
                finally:
                    locked.pop()

        def read():
            if not locked:
                return moment(2)
            self.assertTrue(locked[-1]._owns_lock())
            reads.append(write_at)
            return write_at

        def recover():
            with supervisor_loop._pin_dir(self.root, create=True) as pin:
                return supervisor_loop._reconcile_startup(
                    self.root, read, pin, supervisor_loop.OpsLog(self.root), Mock(), Mock(),
                )

        before, meta_bytes = store.path.read_bytes(), meta.read_bytes()
        with patch.object(Ledger, "locked", track), patch.object(supervisor_loop.clock, "utc_now", side_effect=read):
            self.assertEqual(recover().ended_recorded, 0)
            self.assertEqual(reads, [moment(0)])
            self.assertEqual(store.path.read_bytes(), before)
            self.assertEqual(meta.read_bytes(), meta_bytes)
            write_at = moment(2)
            self.assertEqual(recover().ended_recorded, 1)
            self.assertEqual(reads, [moment(0), moment(2)])
            ended = store.last()
            self.assertEqual(datetime.fromisoformat(ended["at"]), moment(2))
            self.assertEqual(worker_runtime.round_budget(started, ended, worker_type="code").duration_s, 120)
            self.assertEqual(recover().ended_recorded, 0)
            self.assertEqual(reads, [moment(0), moment(2)])

    def test_resident_envelope_defers_until_locked_duration(self):
        write_at = moment(0)
        reads = []

        def read():
            self.assertTrue(store._owns_lock())
            reads.append(write_at)
            return write_at

        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        active = supervisor_wake.start_dispatch(root, store, run, moment(2), Mock(), lambda: moment(2), Mock())
        store = Ledger(root, clock_source=read)
        envelope = root / "run" / "inbox" / f"{run.run_id}.done.json"
        envelope.parent.mkdir(parents=True, exist_ok=True)
        envelope.write_bytes(canonical_bytes({
            "dispatch_id": run.dispatch_id, "run_id": run.run_id, "terminal_state": "propose_pending",
            "duration_s": 120, "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        events = store.verified_events()
        wake = supervisor_wake.WakeService.__new__(supervisor_wake.WakeService)
        wake.store, wake.root = store, root
        before = store.path.read_bytes(), store.head_path.read_bytes()
        self.assertIsNone(supervisor_wake.WakeService._consume(wake, moment(4), events, run.dispatch_id, run.run_id))
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        self.assertEqual(reads, [moment(0)])
        write_at = moment(4)
        ended = supervisor_wake.WakeService._consume(wake, moment(3), events, run.dispatch_id, run.run_id)
        self.assertEqual(reads, [moment(0), moment(4)])
        self.assertEqual(ended["type"], dispatch.ENDED)
        self.assertEqual(datetime.fromisoformat(ended["at"]), moment(4))
        self.assertEqual(worker_runtime.round_budget(active.started, ended, worker_type="code").duration_s, 120)

    def test_convergence_uses_locked_stamp_and_does_not_repeat_block(self):
        fixture = test_supervisor_converge
        target = "DRW-0029/T05"
        fixture._write_and_register_drawing(self.root, self.ledger, at=moment(0) - timedelta(minutes=3),
                                            activate=True, active_task="T05")
        for index in range(2):
            if index:
                self.ledger.append("task.repairing", ACTOR, {"kind": "task", "id": target},
                                   {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "fixture"},
                                   at=(moment(0) - timedelta(seconds=45)).isoformat())
            did = f"D-convergence-{index}"
            start = moment(0) - timedelta(seconds=90 - index * 55)
            fixture._append_dispatch_pair(self.ledger, dispatch_id=did, run_id=f"convergence-{index}", target=target, at=start)
            fixture._append_review_received(self.ledger, dispatch_id=did, review_id=f"code:{did}", verdict="fail",
                                            counts={"P0": 0, "P1": 1}, findings=[{"id": "F-01", "severity": "P1"}],
                                            at=(start + timedelta(seconds=2)))
        self.activate(at=moment(0).isoformat())
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        env = fixture._bind_lease_env(self.root, at=moment(2))
        write_at = moment(2)
        held = []
        reads = []
        locked = Ledger.locked

        @contextmanager
        def track(writer):
            with locked(writer):
                held.append(writer)
                try:
                    yield
                finally:
                    held.pop()

        def read():
            reads.append((write_at, bool(held and held[-1]._owns_lock())))
            return write_at

        cli = supervisor.SupervisorDryRunCli(now_fn=read)
        gate = supervisor.supervisor_converge.ConvergenceAuthorityGate()
        self.assertTrue(gate.evaluate_task(self.ledger.verified_events(), target=target, now=moment(0), k=1).auto_blocked)
        with patch.object(Ledger, "locked", track), patch.object(ledger_store.clock, "utc_now", side_effect=read):
            first = cli.enforce_convergence_gate(self.root, target=target, env=env, k=1)
            blocked, = first["committed_events"]
            self.assertEqual((blocked["type"], datetime.fromisoformat(blocked["at"])), ("task.blocked", moment(2)))
            self.assertEqual(first["ops_entry"]["at"], supervisor_loop._format_iso(moment(2)))
            (self.root / supervisor_wake.WAKE_PATH).unlink()
            write_at = moment(0)
            self.assertTrue(gate.evaluate_task(self.ledger.verified_events(), target=target, now=moment(0), k=1).auto_blocked)
            before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
            replay = cli.enforce_convergence_gate(self.root, target=target, env=env, k=1)
        self.assertEqual(replay["committed_events"], [])
        self.assertTrue(replay["stop_required"])
        self.assertFalse(replay["auto_blocked"])
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        self.assertEqual(reads, [(moment(2), True), (moment(0), True)])

    def test_milestone_waiver_requires_candidate_in_visible_prefix(self):
        waiver = test_m10_waiver.Waiver()
        self.addCleanup(waiver.doCleanups)
        waiver.setUp()
        block, artifact = waiver._setup_milestone_fixture(ratchet_due=None)
        fhash = waiver._seed_run_debt(block)
        chain = waiver._build_waiver_chain(block, artifact, fhash)
        planned = waiver.moment + timedelta(minutes=1)
        hidden_until = planned + timedelta(minutes=2)
        note = waiver.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                                    {"kind": "note", "id": "future"},
                                    {"note_id": "future", "kind": "risk", "affects_current": False, "text": "fixture"},
                                    at=hidden_until.isoformat())
        recorded = drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR,
                                                    block=block, at=waiver._tick())
        rows = waiver.ledger.verified_events()
        item = {"gap": True, "code": "E_RUN_DEBT_EXPIRED", "subject": f"{block['drawing_id']}/T01/C-01"}
        rerun = Mock(return_value=(chain["review_path"].read_bytes(), chain["rerun"]))

        def apply(at):
            return evidence_waiver.apply_milestone_waivers(
                rows, [item], l1_green=True, blocks=[block], check_at=at.isoformat(),
                finding_hash_fn=lambda _: fhash, drawing_hash_fn=drawing_hash, run_rerun_fn=rerun,
            )

        cutoff = planned + timedelta(minutes=1)
        self.assertEqual(ledger_time_view.visible_prefix(rows, cutoff)[-1]["seq"], note["seq"] - 1)
        self.assertEqual(recorded["seq"], note["seq"] + 1)
        self.assertEqual(apply(cutoff), ([item], []))
        rerun.assert_not_called()
        updated, waived = apply(hidden_until)
        self.assertEqual(updated, [item | {"gap": False, "waived_by_seq": recorded["seq"]}])
        self.assertEqual([w["waiver_seq"] for w in waived], [recorded["seq"]])
        rerun.assert_called_once()
        before = waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()
        for at, expected in ((cutoff, 2), (hidden_until, 0)):
            with self.subTest(at=at), redirect_stdout(out := io.StringIO()):
                self.assertEqual(closure.check("M1", waiver.root, as_json=True, now=at.isoformat()), expected, out.getvalue())
            report = json.loads(out.getvalue())
            self.assertEqual(report["columns"]["counts"]["waived"], int(expected == 0))
        self.assertEqual((waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()), before)

    def test_adhoc_default_ledger_uses_injected_clock_for_both_constructors(self):
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        for factory in (supervisor_adhoc.AdhocDispatcher, supervisor_adhoc.AdhocDrainCoordinator):
            with self.subTest(factory=factory.__name__):
                root = Path(self.enterContext(TemporaryDirectory()))
                test_supervisor_adhoc._seed_agents(root)
                prompt, _ = test_supervisor_adhoc._seed_prompt(root)
                caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(root, home, session_id=factory.__name__))
                Ledger(root).append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": "DRW-0064", "rev": 1}},
                                    at=moment(2).isoformat())
                reads = []

                def read():
                    if dispatcher.ledger._owns_lock():
                        reads.append(moment(0))
                    return moment(0)

                service = factory(root, now_fn=read)
                dispatcher = service if isinstance(service, supervisor_adhoc.AdhocDispatcher) else service.dispatcher
                with (patch.object(dispatcher, "_probe_transport", return_value={"ok": True, "reason": "fixture", "latency_ms": 0}),
                      patch.object(dispatcher, "_worker_runner", return_value=dispatch.RawResult(0, "fixture")),
                      patch.object(ledger_store.clock, "utc_now", return_value=moment(10))):
                    dispatcher.pause_drain(caller, now=moment(3))
                    result = dispatcher.dispatch(caller, target="adhoc/fixture", prompt_path=prompt, worker_type="requirements",
                                                 artifact_kind="prd", readonly=True, now=moment(3))
                rows = [row for row in dispatcher.ledger.verified_events() if row["object"]["id"] == result.dispatch_id]
                self.assertEqual([row["type"] for row in rows], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
                self.assertEqual([datetime.fromisoformat(row["at"]) for row in rows], [moment(2)] * 3)
                self.assertEqual(reads, [moment(0), moment(0)])

    def test_activate_cli_reports_naive_ledger_time(self):
        target = {"kind": "drawing", "id": "DRW-0065", "rev": 1}
        fixture_append(self.ledger, "drawing.validated", {**ACTOR, "role": "validator"}, target, {
            "drawing_id": target["id"], "revision": 1, "milestone": "M10C",
            "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
            "drawing_hash": "b" * 64, "json_hash": "c" * 64, "task_ids": ["T01"],
        }, at=moment(0).isoformat())
        with patch.object(ledger_store, "validate_append_at"):
            self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"},
                               {"kind": "note", "id": "legacy"},
                               {"note_id": "legacy", "kind": "risk", "affects_current": False, "text": "fixture"},
                               at="2026-12-05T10:00:00")
        self.activate()
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with redirect_stderr(err := io.StringIO()), redirect_stdout(out := io.StringIO()):
            status = dispatch.main(["activate", "--drawing-id", target["id"], "--revision", "1", "--root", str(self.root)])
        self.assertEqual(status, 2)
        self.assertIn("E_FIELD_OUT_OF_RANGE: /ledger/at: ledger event timestamp must include timezone", err.getvalue())
        self.assertEqual(out.getvalue(), "")
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_ast_owns_unix_timestamp_comparisons(self):
        bad = (
            "stamp = datetime.fromisoformat(event['at'])\n"
            "seconds = stamp.astimezone(UTC).timestamp()\n"
            "if seconds <= time.time(): land()\n"
            "if operator.ge(datetime.timestamp(stamp), cutoff): land()\n"
            "if time.mktime(stamp.timetuple()) > cutoff: land()\n"
        )
        good = (
            "if time.monotonic() > deadline: stop()\n"
            "if now.date() > date.fromisoformat(due): stop()\n"
            "if ledger_time_view.is_at_or_before(event['at'], now): land()\n"
        )
        script = self.root / "scripts" / "ledger_task_event.py"
        script.parent.mkdir()
        script.write_text(bad, encoding="utf-8")
        self.assertEqual(production_time_comparisons(self.root), [
            "scripts/ledger_task_event.py:3: seconds <= time.time()",
            "scripts/ledger_task_event.py:4: operator.ge(datetime.timestamp(stamp), cutoff)",
            "scripts/ledger_task_event.py:5: time.mktime(stamp.timetuple()) > cutoff",
        ])
        script.write_text(good, encoding="utf-8")
        self.assertEqual(production_time_comparisons(self.root), [])

    def test_wake_failed_preparation_preserves_existing_inflight(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        state = supervisor_bundle_state.HostBundleState(root)
        meta = supervisor_loop.write_inflight_meta(root, run.dispatch_id, run_id=run.run_id, inbox_dir="run/recovery")
        before = store.path.read_bytes(), store.head_path.read_bytes(), meta.read_bytes()
        pool, runner = Mock(), Mock()
        _write_p2(root, [_gate_debt("P1-0001", "p1", "waived", waiver={
            "authorization": "operator@2026-12-05:fixture", "expires_at": moment(1).isoformat(),
        })])
        with self.assertRaisesRegex(dispatch.DispatchError, "派工门拒绝"):
            supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), runner)
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes(), meta.read_bytes()), before)
        _write_p2(root, [])
        with self.assertRaises(FileExistsError):
            supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), runner)
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes(), meta.read_bytes()), before)
        self.assertEqual(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id).inbox_dir, "run/recovery")
        self.assertFalse(run.run_dir.exists())
        self.assertEqual(state.classify_managed_dispatch(run.route["target"], run.dispatch_id, run.run_id, allow_uncommitted=True),
                         supervisor_bundle_state.ManagedState.UNMANAGED)
        pool.submit.assert_not_called()

    def test_r15_receipt_uses_actual_ended_for_resident_and_cold_consumption(self):
        for cold, delay, mismatch in ((False, 9, False), (True, 0, False), (False, 9, True)):
            with self.subTest(cold=cold, delay=delay, mismatch=mismatch):
                fixture = test_supervisor_wake.DirectDispatch()
                self.addCleanup(fixture.doCleanups)
                fixture.setUp()
                store, root = fixture.store, fixture.root
                store._read_clock = lambda: fixture.now
                store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                             at=fixture.now.isoformat())
                drawing_id = test_supervisor_wake.TARGET.split("/")[0]
                store.append("drawing.activated", ACTOR, {"kind": "drawing", "id": drawing_id},
                             {"drawing": {"id": drawing_id, "rev": 1}})
                wake = fixture.service()
                task = test_supervisor_wake.TARGET
                code_bundle = test_supervisor_wake.code_bundle
                bundle_path = root / code_bundle.task_path(task)
                diff_path = f"dispatch/{task}/task.diff"
                fixture.fixture.put("example.py", "value = 1\n")
                fixture.fixture.put(diff_path, "fixture diff\n")
                bundle = code_bundle.build_bundle(
                    root, *task.split("/"), ["example.py"], ["example.py"],
                    {"diff_path": diff_path, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
                    fixture.now.isoformat(),
                )
                bundle_path.write_bytes(bundle.to_bytes())
                report_source = SimpleNamespace(_code_artifact=lambda: bundle_path, root=root,
                                                at=fixture.now.isoformat(), assertEqual=self.assertEqual)
                report = _SubmissionFixture._report(report_source, "code")
                report_path, report_sha = _SubmissionFixture._write_report(report_source, "r15", report)
                report_result = report, report_sha, report_path
                produced_report = report_path, (root / report_path).read_bytes(), report
                with (
                    patch.object(worker, "_execute", return_value=channel_adapter.ExecResult(True, "succeeded")),
                    patch.object(worker, "_round_report", return_value=produced_report),
                ):
                    self.assertEqual(fixture.tick()["action"], "dispatch")
                    wake.active.future.result(timeout=5)
                started, = fixture.events(dispatch.STARTED)
                run = wake.active.run
                envelope_path = root / "run" / "inbox" / f"{run.run_id}.done.json"
                receipt_path = run.run_dir / "receipt.json"
                original = envelope_path.read_bytes(), receipt_path.read_bytes()
                receipt = json.loads(original[1])
                self.assertTrue(receipt["at"].endswith("+00:00"))
                self.assertEqual(receipt["budget"]["duration_s"], 0)
                if mismatch:
                    shifted = (fixture.now + timedelta(seconds=1)).isoformat()
                    receipt["at"] = shifted
                    receipt["budget"].update(ended_at=shifted, duration_s=1)
                    forged = canonical_bytes(receipt)
                    envelope = json.loads(original[0])
                    envelope["evidence"]["receipt"] = ledger_store.sha256_hex(forged)
                    receipt_path.write_bytes(forged)
                    envelope_path.write_bytes(canonical_bytes(envelope))
                consumed_at = fixture.now + timedelta(seconds=delay)
                fixture.now = consumed_at

                if cold:
                    wake.active = None
                    with supervisor_loop._pin_dir(root, create=True) as pin:
                        summary = supervisor_loop._reconcile_startup(
                            root, lambda: fixture.now, pin, supervisor_loop.OpsLog(root), Mock(), Mock(),
                        )
                    self.assertEqual(summary.ended_recorded, 1)
                with (
                    patch.object(submit, "_report", return_value=report_result),
                    patch.object(submit, "accept_code", wraps=submit.accept_code) as accept,
                ):
                    result = fixture.tick(seconds=0)
                    if mismatch:
                        self.assertEqual(result["trigger"], supervisor_wake.WAKE_INVALID, result)
                        self.assertIn("E_RECEIPT_TIME_MISMATCH", fixture.pull()["reason"])
                        self.assertFalse(fixture.events("task.completed", "task.accepted"))
                        accept.assert_not_called()
                        continue
                    self.assertEqual(result["action"], "complete", result)
                    self.assertEqual(fixture.tick()["action"], "reviewing")
                    self.assertEqual(fixture.tick()["action"], "accept")
                ended, = fixture.events(dispatch.ENDED)
                self.assertTrue(ended["at"].endswith("Z"))
                self.assertEqual(datetime.fromisoformat(ended["at"]), consumed_at)
                self.assertEqual(accept.call_args_list[0].args[1]["receipt"]["at"], ended["at"])
                self.assertEqual(accept.call_args_list[0].args[1]["receipt"]["budget"], {
                    "started_at": started["at"], "ended_at": ended["at"], "duration_s": delay,
                })
                self.assertEqual((envelope_path.read_bytes(), receipt_path.read_bytes()), original)
                self.assertEqual(len(fixture.events(dispatch.ENDED)), 1)

    def test_r15_custom_dispatch_rechecks_closed_drawing_at_write_time(self):
        fixture = test_supervisor_preview.Preview()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root, store = fixture.root, fixture.store
        drawing_id, target = test_supervisor_preview.DRAWING_ID, test_supervisor_preview.TARGET
        foundation = {"id": DRAWING["id"], "rev": 1}
        store.append("drawing.activated", ACTOR, DRAWING, {"drawing": foundation}, at=moment(0).isoformat())
        readings, stamp = [], moment(2)

        def read():
            self.assertTrue(store._owns_lock())
            readings.append(stamp)
            return stamp

        store._read_clock = read
        validator = supervisor_preview.CustomDispatchValidator(root)
        deny = validator.required_denylist(drawing_id, now=moment(1))

        def request(did):
            return validator.custom_dispatch(
                dispatch_id=did, target=target, mode="retry", attempt=2, drawing_id=drawing_id,
                worker_type="code", artifact_kind="code", stage="build", expected_stage="build",
                prompt="fixture retry prompt\n", denylist=deny, runner=dispatch.Runner("local", "fake", "fixture"),
                now=moment(1), ledger=store,
            )

        with self.subTest(closed=False):
            receipt = request("D-r15-preview-open")
            appended = store.last()
            self.assertEqual(receipt.at, appended["at"])
            self.assertEqual(datetime.fromisoformat(appended["at"]), moment(2))
        store.append("drawing.closed", {"role": "validator", "id": "offline"}, {"kind": "drawing", "id": drawing_id}, {
            "drawing_id": drawing_id, "revision": 1, "drawing_hash": drawing_hash(fixture.drawing),
            "reason": "fixture close", "capability_ref": "operator@test#close", "scope": ["REQ-01"], "handover": [],
        })
        stamp = moment(1)
        readings.clear()
        before = store.path.read_bytes(), store.head_path.read_bytes()
        with self.assertRaises(supervisor_preview.CustomDispatchError) as refusal:
            request("D-r15-preview-closed")
        self.assertEqual(refusal.exception.path, "/drawing")
        self.assertIn("E_SCOPE_FROZEN", str(refusal.exception))
        self.assertEqual(readings, [moment(1)])
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        self.assertFalse((root / "dispatch" / "custom" / "D-r15-preview-closed").exists())

    def test_r15_resident_tick_binds_completed_run_after_clock_rollback(self):
        reads, stamp = [], moment(0)

        def read():
            self.assertTrue(store._owns_lock())
            reads.append(stamp)
            return stamp

        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(2))
        future = Future()
        future.set_result(None)
        pool = Mock()
        pool.submit.return_value = future
        active = supervisor_wake.start_dispatch(root, store, run, moment(2), pool, lambda: moment(2), Mock())
        store._read_clock = read
        envelope = root / "run" / "inbox" / f"{run.run_id}.done.json"
        envelope.parent.mkdir(parents=True, exist_ok=True)
        envelope.write_bytes(canonical_bytes({
            "dispatch_id": run.dispatch_id, "run_id": run.run_id, "terminal_state": "failed", "duration_s": 0,
            "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        loop = Mock()
        wake = supervisor_wake.WakeService.__new__(supervisor_wake.WakeService)
        wake.active, wake.budget, wake.loop, wake.store, wake.root = active, Mock(), loop, store, root
        wake.budget.read.return_value.active = None
        wake.push = None
        events = store.verified_events()
        self.assertNotIn(active.started, ledger_time_view.visible_prefix(events, moment(1)))
        pin = test_supervisor_wake.supervisor_queue.drawing_facts(events).active
        result = wake.tick(moment(1), events, drawing_active=pin)
        self.assertEqual(result["trigger"], "failed", result)
        self.assertIsNone(wake.active)
        ended = store.last()
        self.assertEqual(ended["type"], dispatch.ENDED)
        self.assertEqual(datetime.fromisoformat(ended["at"]), moment(2))
        self.assertEqual(reads, [moment(0)])
        self.assertEqual(ended["payload"]["excerpt"]["envelope_sha256"], ledger_store.sha256_hex(envelope.read_bytes()))

    def test_r15_adhoc_rechecks_main_lifecycle_and_budget_under_write_lock(self):
        for source in ("lifecycle", "budget"):
            with self.subTest(source=source):
                root = Path(self.enterContext(TemporaryDirectory()))
                test_supervisor_adhoc._seed_agents(root)
                prompt, prompt_sha = test_supervisor_adhoc._seed_prompt(root)
                home = self.enterContext(TemporaryDirectory())
                with patch.dict(os.environ, {"CODIST_HOME": home}):
                    caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(root, home))
                    store = Ledger(root)
                    store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                                 at=moment(0).isoformat())
                    observed, lock_reads = moment(1), []

                    def read():
                        if store._owns_lock():
                            lock_reads.append(observed)
                        return observed

                    store._read_clock = read
                    runner = Mock(return_value=dispatch.RawResult(0, "unexpected"))
                    armed = {}

                    def probe(_):
                        nonlocal observed
                        observed = moment(2)
                        spec = dispatch.DispatchSpec("D-r15-main", "worker", "DRW-0001/T01",
                                                     dispatch.Runner("local", "offline", "fixture", run_id="main"),
                                                     30, prompt, prompt_sha)
                        if source == "lifecycle":
                            requested = dispatch.request(store, spec, None, actor=ACTOR)
                            store.append(dispatch.STARTED, ACTOR, requested["object"], {
                                "dispatch_id": spec.dispatch_id, "runner": spec.runner.as_payload(),
                                "prompt_sha256": spec.prompt_sha256,
                            })
                        else:
                            budget = supervisor_budget.SupervisorBudget(
                                root, test_supervisor_wake.agents_config.resolve(root).supervisor, now_fn=read,
                            )
                            budget.start_run(dispatch_id=spec.dispatch_id, run_id="main", target=spec.target,
                                             worker_type="code", started_at=moment(2).isoformat(), timeout_s=30, now=observed)
                        armed["bytes"] = store.path.read_bytes(), store.head_path.read_bytes()
                        observed = moment(1)
                        return {"ok": True, "reason": "fixture", "latency_ms": 0}

                    dispatcher = supervisor_adhoc.AdhocDispatcher(
                        root, ledger=store, now_fn=read, probe_transport=probe, worker_runner=runner,
                    )
                    dispatcher.pause_drain(caller, now=moment(1))
                    with self.assertRaises(supervisor_adhoc.AdhocError) as refusal:
                        dispatcher.dispatch(caller, target="adhoc/r15", prompt_path=prompt, worker_type="requirements",
                                            artifact_kind="prd", dispatch_id="D-r15-adhoc", run_id="r15-adhoc")
                    self.assertEqual(refusal.exception.path, "/adhoc/drain")
                    self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), armed["bytes"])
                    self.assertEqual(lock_reads[-1:], [moment(1)])
                    self.assertEqual(dispatcher.read_state().status, "drained")
                    self.assertIsNone(supervisor_loop.read_inflight_meta(root, "D-r15-adhoc", "r15-adhoc"))
                    runner.assert_not_called()

    def test_r15_ast_owns_prefix_time_destructuring(self):
        script = self.root / "scripts" / "ledger_task_event.py"
        script.parent.mkdir()
        script.write_text(
            "for row, effective in ledger_time_view.prefix_effective_times(events):\n"
            "    if row['seq'] > last_seq: inspect(row)\n"
            "    if effective > cutoff: break\n"
            "    if ledger_time_view.is_before(effective, cutoff): inspect(row)\n",
            encoding="utf-8",
        )
        self.assertEqual(production_time_comparisons(self.root), [
            "scripts/ledger_task_event.py:3: effective > cutoff",
        ])

    def test_r15_first_request_failure_after_rotation_cleans_and_retries(self):
        root, store, run = self._resident_fixture(activated=True, clock_read=lambda: moment(0))
        state = supervisor_bundle_state.HostBundleState(root)
        binding = run.route["target"], run.dispatch_id, run.run_id
        pool = Mock()
        self.assertTrue(store.rotate())
        self.assertEqual(store.path.read_bytes(), b"")
        verified, head = store.verified_events(), store.head_path.read_bytes()
        self.assertEqual(verified[-1]["hash"], run.head_hash)

        def launch():
            return supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), Mock())

        with patch.object(store, "append", side_effect=OSError("fixture request was not written")):
            with self.assertRaisesRegex(OSError, "fixture request was not written"):
                launch()
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), (b"", head))
        self.assertEqual(store.verified_events(), verified)
        self.assertFalse(run.run_dir.exists())
        self.assertIsNone(supervisor_loop.read_inflight_meta(root, run.dispatch_id, run.run_id))
        self.assertEqual(state.classify_managed_dispatch(*binding, allow_uncommitted=True),
                         supervisor_bundle_state.ManagedState.UNMANAGED)
        pool.submit.assert_not_called()

        active = launch()
        self.assertEqual(active.started["prev_hash"], store.verified_events()[-2]["hash"])
        self.assertEqual([row["type"] for row in store.verified_events()[len(verified):]],
                         [dispatch.REQUESTED, dispatch.STARTED])
        self.assertEqual(store.verify(), len(verified) + 2)
        self.assertIsNotNone(state.load_persisted_baseline(*binding))
        pool.submit.assert_called_once()

    def test_r16_closure_decides_waiver_at_locked_time(self):
        fixture = test_m10_waiver.Waiver()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        block, artifact = fixture._setup_milestone_fixture()
        finding = fixture._seed_run_debt(block)
        expires = fixture.moment + timedelta(minutes=10)
        chain = fixture._build_waiver_chain(block, artifact, finding, waive_expires_at=expires.isoformat())
        drawing.record_evidence_waiver(fixture.root, chain["payload"], actor=ACTOR, block=block, at=fixture._tick())
        boundary = fixture.ledger.append("drawing.activated", ACTOR, DRAWING,
                                         {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=fixture._tick())

        live_locks, reads = set(), []
        locked = Ledger.locked

        @contextmanager
        def track(store):
            with locked(store):
                live_locks.add(store)
                try:
                    yield
                finally:
                    live_locks.remove(store)

        def outside_lock(verify):
            def run_evidence(*args, **kwargs):
                self.assertFalse(live_locks, "evidence commands must run before the write lock is acquired")
                return verify(*args, **kwargs)
            return run_evidence

        def run(prepared_at, committed_at):
            def read():
                held = bool(live_locks)
                reads.append(held)
                return committed_at if held else prepared_at

            reads.clear()
            with (patch.object(Ledger, "locked", track), patch.object(ledger_store.clock, "utc_now", read),
                  patch.object(closure, "_run_evidence", outside_lock(closure._run_evidence)),
                  patch.object(closure, "run_waiver_rerun", outside_lock(closure.run_waiver_rerun)),
                  redirect_stdout(output := io.StringIO()), redirect_stderr(errors := io.StringIO())):
                code = closure.confirm("M1", fixture.root, as_json=True)
            self.assertEqual(reads.count(True), 1, output.getvalue() + errors.getvalue())
            return code, json.loads(output.getvalue())

        before = fixture._snapshot_ledger()
        early = expires - timedelta(minutes=1)
        late = expires + timedelta(minutes=1)
        code, report = run(early, late)
        self.assertEqual(code, 2)
        self.assertIn("E_RUN_DEBT_EXPIRED", {gap["code"] for gap in report["gaps"]})
        fixture._assert_zero_side_effects(before)

        code, report = run(late, early)
        self.assertEqual(code, 0, report)
        closed = fixture.ledger.verified_events()[-1]
        self.assertEqual((closed["seq"], closed["type"], datetime.fromisoformat(closed["at"])),
                         (boundary["seq"] + 1, "milestone.closed", early))
        self.assertEqual(closed["payload"]["evidence_digest"], report["digest"])

    def test_r16_adhoc_refuses_stale_current_task_after_probe(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        observed = moment(1)
        self.ledger._read_clock = lambda: observed
        test_supervisor_adhoc._seed_drawing(self.root, self.ledger, DRAWING["id"], activate=True)
        target = f"{DRAWING['id']}/T01"
        self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": target},
                           {"drawing_id": DRAWING["id"], "task_id": "T01"})
        runner = Mock(return_value=dispatch.RawResult(0, "unexpected"))
        switched = []

        def probe(_):
            nonlocal observed
            observed = moment(2)
            selected = self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": f"{DRAWING['id']}/T02"},
                                          {"drawing_id": DRAWING["id"], "task_id": "T02"})
            switched.append(selected["seq"])
            observed = moment(1)
            return {"ok": True, "reason": "fixture", "latency_ms": 0}

        home = self.enterContext(TemporaryDirectory())
        with patch.dict(os.environ, {"CODIST_HOME": home}):
            caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
            adhoc = supervisor_adhoc.AdhocDispatcher(
                self.root, ledger=self.ledger, now_fn=lambda: observed, probe_transport=probe, worker_runner=runner,
            )
            adhoc.pause_drain(caller)
            with self.assertRaises(supervisor_adhoc.AdhocError) as refused:
                adhoc.dispatch(caller, target="adhoc/r16", prompt_path=prompt, artifact_kind="code",
                               authority_task=target, write_scope=["src/codist/t01.py"],
                               dispatch_id="D-r16-stale-task", run_id="r16-task")
            self.assertEqual((refused.exception.code, refused.exception.path),
                             ("E_SCOPE_DRIFT", "/adhoc/write_authority"))
            self.assertEqual(adhoc.read_state().status, "drained")
            self.assertIsNone(supervisor_loop.read_inflight_meta(self.root, "D-r16-stale-task", "r16-task"))
        self.assertEqual(len(switched), 1)
        history = self.ledger.verified_events()
        self.assertNotIn("D-r16-stale-task", [ev["payload"].get("dispatch_id") for ev in history])
        runner.assert_not_called()

    def test_r16_adhoc_preserves_started_after_head_write_failure(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        self.activate()
        self.ledger._read_clock = lambda: moment(2)
        runner = Mock(return_value=dispatch.RawResult(0, "unexpected"))
        original_head_writer = self.ledger._write_head
        did, rid = "D-r16-started", "r16-started"

        def fail_on_started(head):
            if self.ledger._read_tail(self.ledger.path.name)["type"] == dispatch.STARTED:
                raise OSError("fixture: started HEAD write failed")
            original_head_writer(head)

        home = self.enterContext(TemporaryDirectory())
        with patch.dict(os.environ, {"CODIST_HOME": home}):
            caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
            adhoc = supervisor_adhoc.AdhocDispatcher(
                self.root, ledger=self.ledger, now_fn=lambda: moment(2), worker_runner=runner,
                probe_transport=lambda _: {"ok": True, "reason": "fixture", "latency_ms": 0},
            )
            adhoc.pause_drain(caller)
            request = dict(target="adhoc/r16", prompt_path=prompt, worker_type="requirements",
                           artifact_kind="prd", dispatch_id=did, run_id=rid)
            with (patch.object(self.ledger, "_write_head", side_effect=fail_on_started),
                  self.assertRaisesRegex(OSError, "started HEAD write failed")):
                adhoc.dispatch(caller, **request)
            history = self.ledger.verified_events()
            self.assertEqual([ev["type"] for ev in history if ev["payload"].get("dispatch_id") == did],
                             [dispatch.REQUESTED, dispatch.STARTED])
            self.assertEqual(self.ledger._read_head()["last_seq"], history[-2]["seq"])
            state = adhoc.read_state()
            self.assertEqual((state.status, state.last_adhoc_dispatch_id), ("running", did))
            home_path, baseline = supervisor_adhoc._baseline_loc(self.root, did, adhoc.lease_store)
            self.assertEqual(json.loads((home_path / baseline).read_bytes())["dispatch_id"], did)
            self.assertIsNotNone(supervisor_loop.read_inflight_meta(self.root, did, rid))
            with self.assertRaises(supervisor_adhoc.AdhocError):
                adhoc.dispatch(caller, **request)
            self.assertEqual(self.ledger.verified_events(), history)
        runner.assert_not_called()

    def test_r16_authority_matches_grant_query_for_inverted_revocation(self):
        authorization = "operator@2026-12-05T10:00+00:00:prd-sign"
        identity = {"kind": "prd", "id": "PRD-0001"}
        recorded, _ = self.ledger.record_grant(
            {"object": identity | {"revision": 1}, "authorization": authorization,
             "reason": "fixture", "expires_at": moment(5).isoformat()},
            actor=ACTOR, at=moment(2).isoformat(),
        )
        revoked = {"grant_id": str(recorded["seq"]), "capability_ref": authorization, "reason": "fixture"}
        request = supervisor_authority.AuthorityRequest(
            supervisor_authority.ACTION_PRD_SIGN, "supervisor", "fixture", identity["id"], "confirm",
            authorization=authorization, prd_revision=1,
        )
        policy = supervisor_authority.AuthorityPolicy()
        self.assertTrue(policy.evaluate(request, events=self.ledger.verified_events(), now=moment(2)).allowed)
        for raw_at in (moment(1), moment(2)):
            self.ledger.append("grant.revoked", ACTOR, recorded["object"], revoked, at=raw_at.isoformat())
            events = self.ledger.verified_events()
            before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
            for cutoff, wanted in ((moment(1), False), (moment(2), True), (moment(3), True)):
                with self.subTest(raw_at=raw_at, cutoff=cutoff):
                    grants, revocations, ambiguous = grant.project_grants(events, cutoff)
                    self.assertEqual(str(recorded["seq"]) in grants, wanted)
                    self.assertEqual(str(recorded["seq"]) in revocations, wanted)
                    self.assertEqual(ambiguous, [])
                    self.assertFalse(policy.evaluate(request, events=events, now=cutoff).allowed)
            self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_r16_ast_owns_locally_bound_prefix_iterator_times(self):
        src = """\
def check(events, cutoff, last_seq):
    timed = ledger_time_view.visible_prefix_times(events, cutoff)
    alias = timed
    for row, effective in alias:
        if row['seq'] > last_seq: inspect(row)
        if effective > cutoff: break
        if ledger_time_view.is_before(effective, cutoff): inspect(row)
    return [row for row, effective in timed if effective == cutoff]

def independent(timed, cutoff):
    return [row for row, seq in timed if seq > cutoff]
"""
        self.assertEqual(time_comparisons(src), [(6, "effective > cutoff"), (8, "effective == cutoff")])

    def test_r17_closure_caps_m10c_teaching_at_locked_stamp(self):
        fixture = test_worker_contract.Teaching()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root, milestone = fixture.root, "M10C"
        fixture.material_path = fixture.material_path.with_name(f"{milestone}.json")
        fixture.materials["milestone"] = milestone
        rerun = fixture.materials["rerun"]
        rerun.update(baseline=False, previous_run="RUN09", previous_hits=4)
        record_path = root / rerun["record"]["path"]
        record = json.loads(record_path.read_bytes())
        record["at"] = moment(3).isoformat()
        record_path.write_bytes(canonical_bytes(record))
        rerun["record"]["sha256"] = ledger_store.sha256_hex(record_path.read_bytes())
        fixture._write(fixture.materials)
        plan_path = root / "docs/plan.milestones.json"
        plan = json.loads(plan_path.read_bytes())
        plan.update(milestone=milestone, milestones=[{"id": milestone}], requirement_milestone={"REQ-9901": milestone})
        plan_path.write_bytes(canonical_bytes(plan))
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                     at=moment(0).isoformat())
        before = store.path.read_bytes(), store.head_path.read_bytes()

        for stamp in (moment(2), moment(3)):
            reads = []

            def read():
                locked = bool(store._owns_lock())
                reads.append(locked)
                return stamp if locked else moment(4)

            with (patch.object(closure.ledger_store, "Ledger", return_value=store),
                  patch.object(store, "_read_clock", new=read),
                  patch.object(ledger_store.clock, "utc_now", return_value=moment(4)),
                  redirect_stdout(out := io.StringIO())):
                code = closure.confirm(milestone, root, as_json=True)
            report = json.loads(out.getvalue())
            teaching = [gap for gap in report["gaps"] if gap["subject"] == f"teaching:{milestone}"]
            self.assertEqual(reads, [True])
            if stamp == moment(2):
                self.assertEqual(code, 2, report)
                self.assertEqual(len(teaching), 1, report)
                self.assertIn("不晚于收口时间", teaching[0]["detail"])
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            else:
                self.assertEqual(teaching, [], report)
                self.assertEqual(code, 0, report)
                self.assertEqual(datetime.fromisoformat(store.last()["at"]), stamp)

    def test_r17_drawing_waiver_requires_candidate_in_visible_prefix(self):
        fixture = test_m10_waiver.Waiver()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        _, phash = fixture._write_prd()
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=phash))
        artifact = fixture._register_drawing(block)
        finding = fixture._seed_run_debt(block)
        chain = fixture._build_waiver_chain(block, artifact, finding)
        hidden_until = fixture.moment + timedelta(minutes=3)
        fixture.ledger.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "future"}, {
            "note_id": "future", "kind": "risk", "affects_current": False, "text": "future barrier",
        }, at=hidden_until.isoformat())
        recorded = drawing.record_evidence_waiver(fixture.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR,
                                                   block=block, at=fixture._tick())
        cutoff = hidden_until - timedelta(minutes=1)
        before = fixture._snapshot_ledger()
        fixture.moment = cutoff
        path = fixture.root / "drawings" / f"{block['drawing_id']}.md"
        with self.assertRaisesRegex(LedgerError, "找不到已核验的 evidence.waived") as err:
            drawing.check_file(path, root=fixture.root, register=True, waiver_seq=recorded["seq"],
                               expected_finding_hash=finding, now=cutoff.isoformat())
        self.assertEqual(err.exception.code, "E_LEDGER_SCHEMA")
        fixture._assert_zero_side_effects(before)
        fixture.moment = hidden_until
        close_options = dict(reason="fixture", capability_ref=test_m10_waiver.CAP_WAIVE,
                             waiver_seq=recorded["seq"], expected_finding_hash=finding)
        with self.assertRaisesRegex(LedgerError, "可见前缀") as err:
            drawing.close_drawing(block, fixture.root, at=cutoff.isoformat(), **close_options)
        self.assertEqual(err.exception.code, "E_LEDGER_SCHEMA")
        fixture._assert_zero_side_effects(before)
        closed = drawing.close_drawing(block, fixture.root, at=hidden_until.isoformat(), **close_options)
        self.assertEqual((closed["type"], closed["seq"]), ("drawing.closed", recorded["seq"] + 1))

    def test_r17_adhoc_resumes_requested_without_second_request(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        self.activate()
        write_at = moment(2)
        runner = Mock(return_value=dispatch.RawResult(0, "recovered"))
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        adhoc = supervisor_adhoc.AdhocDispatcher(self.root, now_fn=lambda: write_at, worker_runner=runner,
                                                probe_transport=lambda _: {"ok": True, "reason": "fixture", "latency_ms": 0})
        adhoc.pause_drain(caller)
        did, rid = "D-r17-requested", "r17-requested"
        request = dict(target="adhoc/r17", prompt_path=prompt, worker_type="requirements", artifact_kind="prd", dispatch_id=did)
        append = adhoc.ledger.append

        def fail_start(kind, *args, **kwargs):
            if kind == dispatch.STARTED:
                raise OSError("fixture: started segment not written")
            return append(kind, *args, **kwargs)

        old_pid = 12345 if os.getpid() != 12345 else 12346
        fake_os = SimpleNamespace(**vars(os))
        fake_os.getpid = lambda: old_pid
        with (patch.object(supervisor_adhoc, "os", fake_os), patch.object(adhoc.ledger, "append", side_effect=fail_start),
              self.assertRaisesRegex(OSError, "started segment not written")):
            adhoc.dispatch(caller, run_id=rid, **request)
        requested = adhoc.ledger.verified_events()[-1]
        self.assertEqual((requested["type"], requested["payload"]["dispatch_id"]), (dispatch.REQUESTED, did))
        self.assertEqual(adhoc.read_state().status, "running")
        base_dir, base_path = supervisor_adhoc._baseline_loc(self.root, did, adhoc.lease_store)
        baseline = base_dir / base_path
        previous = baseline.read_bytes()
        meta = supervisor_loop.read_inflight_meta(self.root, did, rid)
        self.assertEqual(meta.pid, old_pid)
        runner.assert_not_called()
        with patch.object(supervisor_loop, "_default_is_pid_alive", return_value="dead"):
            coordinator = supervisor_adhoc.AdhocDrainCoordinator(self.root, dispatcher=adhoc)
            self.assertEqual(coordinator.sync_drain(adhoc.ledger.verified_events(), now=write_at).status, "running")
            with self.assertRaisesRegex(supervisor_adhoc.AdhocError, "retry does not match"):
                adhoc.dispatch(caller, run_id="different-run", **request)
            self.assertEqual(adhoc.ledger.verified_events()[-1], requested)
            self.assertEqual(baseline.read_bytes(), previous)
            self.assertEqual(supervisor_loop.read_inflight_meta(self.root, did, rid), meta)
            write_at = moment(3)
            result = adhoc.dispatch(caller, **request)
        self.assertEqual((result.requested_seq, result.run_id, result.exit_code), (requested["seq"], rid, 0))
        done = [ev for ev in adhoc.ledger.verified_events() if ev["payload"].get("dispatch_id") == did]
        self.assertEqual([ev["type"] for ev in done], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual(datetime.fromisoformat(done[1]["at"]), write_at)
        self.assertEqual(supervisor_loop.read_inflight_meta(self.root, did, rid).pid, os.getpid())
        runner.assert_called_once()

    def test_r17_ast_owns_materialized_prefix_iterator_times(self):
        source = """\
def check(events, cutoff, seq):
    timed = list(ledger_time_view.prefix_effective_times(events))
    for row, effective in timed:
        if row['seq'] > seq: inspect(row)
        if effective > cutoff: break
    return [row for row, stamp in tuple(list(timed)) if stamp == cutoff]
"""
        self.assertEqual(time_comparisons(source), [(5, "effective > cutoff"), (6, "stamp == cutoff")])

    def test_r17_legacy_revocation_keeps_ambiguous_grants_active(self):
        authorization = "operator@2026-12-05T10:00+00:00:legacy-shared"
        self.activate()
        self.ledger._read_clock = lambda: moment(1)
        prds = ("PRD-0001", "PRD-0002")
        recorded = [self.ledger.record_grant(
            {"object": {"kind": "prd", "id": prd_id, "revision": 1}, "authorization": authorization,
             "reason": "fixture", "expires_at": moment(5).isoformat()}, actor=ACTOR)[0] for prd_id in prds]
        ambiguous = self.ledger.append("grant.revoked", ACTOR, {"kind": "grant", "id": "legacy"}, {
            "grant_id": authorization, "capability_ref": authorization, "reason": "ambiguous legacy target",
        })
        policy = supervisor_authority.AuthorityPolicy()

        def check(expected, revoked_seqs):
            rows = self.ledger.verified_events()
            _, revoked, history = grant.project_grants(rows, moment(3))
            self.assertEqual(set(revoked), revoked_seqs)
            self.assertEqual(history, [{"revocation_seq": ambiguous["seq"], "grant_ids": [str(ev["seq"]) for ev in recorded]}])
            for prd_id, allowed in zip(prds, expected):
                request = supervisor_authority.AuthorityRequest(
                    supervisor_authority.ACTION_PRD_SIGN, "supervisor", "fixture", prd_id, "confirm",
                    authorization=authorization, prd_revision=1,
                )
                self.assertEqual(policy.evaluate(request, events=rows, now=moment(3)).allowed, allowed)

        check([True, True], set())
        seq = str(recorded[0]["seq"])
        self.ledger.append("grant.revoked", ACTOR, {"kind": "grant", "id": seq}, {
            "grant_id": seq, "capability_ref": authorization, "reason": "explicit target",
        })
        check([False, True], {seq})

    def test_r18_grant_cli_preserves_ambiguous_inverted_history(self):
        authorization = "operator@2026-12-05T10:00+00:00:shared-history"
        first, second = [self.ledger.record_grant(
            {"object": {"kind": "prd", "id": prd_id, "revision": 1},
             "authorization": authorization, "reason": "fixture", "expires_at": moment(5).isoformat()},
            actor=ACTOR, at=moment(minute).isoformat(),
        )[0] for prd_id, minute in (("PRD-0001", 0), ("PRD-0002", 2))]
        first_seq, second_seq = str(first["seq"]), str(second["seq"])
        at = moment(1)
        cli = grant.GrantCli(self.root, now=lambda: at)
        revoke = dict(actor=ACTOR, capability_ref=authorization, grant_id=second_seq, reason="fixture")
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with self.assertRaisesRegex(grant.GrantError, "no visible grant"):
            cli.revoke(**revoke)
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        ambiguous = self.ledger.append("grant.revoked", ACTOR, {"kind": "grant", "id": "legacy"}, {
            "grant_id": authorization, "capability_ref": authorization, "reason": "historical revocation",
        }, at=at.isoformat())

        early = cli.list()
        self.assertEqual([(row["grant_id"], row["revoked"]) for row in early["grants"]], [(first_seq, False)])
        self.assertEqual(early["conflicts"], [])
        at = moment(2)
        late = cli.list()
        self.assertEqual([(row["grant_id"], row["revoked"]) for row in late["grants"]],
                         [(first_seq, False), (second_seq, False)])
        self.assertEqual(late["historical_ambiguities"],
                         [{"revocation_seq": ambiguous["seq"], "grant_ids": [first_seq, second_seq]}])
        directed = cli.revoke(**revoke)
        self.assertEqual([(row["grant_id"], row["revoked_by_seq"]) for row in cli.list()["grants"]],
                         [(first_seq, None), (second_seq, directed["seq"])])

    def test_r18_resident_defers_terminal_behind_historical_barrier(self):
        root, store, run = self._resident_fixture(activated=False, clock_read=lambda: moment(0))
        future = Future()
        future.set_result(None)
        pool = Mock()
        pool.submit.return_value = future
        active = supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), Mock())
        store.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "barrier"}, {
            "note_id": "barrier", "kind": "risk", "text": "unrelated future barrier", "affects_current": False,
        }, at=moment(2).isoformat())
        envelope = root / "run" / "inbox" / f"{run.run_id}.done.json"
        envelope.parent.mkdir(parents=True, exist_ok=True)
        envelope.write_bytes(canonical_bytes({
            "dispatch_id": run.dispatch_id, "run_id": run.run_id, "terminal_state": "failed", "duration_s": 0,
            "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        wake = supervisor_wake.WakeService.__new__(supervisor_wake.WakeService)
        wake.active, wake.budget, wake.loop, wake.store, wake.root = active, Mock(), Mock(), store, root
        wake.budget.read.return_value.active = None
        wake.push = None
        wake.grace_s = supervisor_budget.DEFAULT_GRACE_S
        events = store.verified_events()
        pin = test_supervisor_wake.supervisor_queue.drawing_facts(events).active
        self.assertEqual(wake.tick(moment(1), events, drawing_active=pin), {"action": "in_flight"})
        wake.loop.request_stop.assert_not_called()
        self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
        ended = store.last()
        self.assertEqual((ended["type"], datetime.fromisoformat(ended["at"])), (dispatch.ENDED, moment(0)))
        after = store.verified_events()
        self.assertNotIn(ended, ledger_time_view.visible_prefix(after, moment(1)))
        before_bytes = store.path.read_bytes(), store.head_path.read_bytes()
        self.assertEqual(wake.tick(moment(1), after, drawing_active=pin), {"action": "in_flight"})
        wake.loop.request_stop.assert_not_called()
        wake.budget.write_wake.assert_not_called()
        self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before_bytes)
        result = wake.tick(moment(2), after, drawing_active=pin)
        self.assertEqual(result["trigger"], "failed")
        self.assertEqual(store.verified_events(), after)

    def test_r18_adhoc_authorizes_current_task_at_locked_effective_time(self):
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        observed = moment(2)
        locked_reads = []

        def read():
            locked_reads.append(self.ledger._owns_lock())
            return observed

        self.ledger._read_clock = read
        test_supervisor_adhoc._seed_drawing(self.root, self.ledger, DRAWING["id"], activate=True)
        target = f"{DRAWING['id']}/T01"
        task = self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": target},
                                  {"drawing_id": DRAWING["id"], "task_id": "T01"})
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        runner = Mock(return_value=dispatch.RawResult(0, "authorized"))
        adhoc = supervisor_adhoc.AdhocDispatcher(
            self.root, ledger=self.ledger, now_fn=lambda: observed,
            probe_transport=lambda _: {"ok": True, "reason": "fixture", "latency_ms": 0}, worker_runner=runner,
        )
        adhoc.pause_drain(caller)
        observed = moment(1)
        locked_reads.clear()
        self.assertNotIn(task, ledger_time_view.visible_prefix(self.ledger.verified_events(), observed))
        result = adhoc.dispatch(caller, target="adhoc/r18-code", prompt_path=prompt, artifact_kind="code",
                                authority_task=target, write_scope=["src/codist/t01.py"],
                                dispatch_id="D-r18-code", run_id="r18-code")
        runner.assert_called_once()
        self.assertTrue(locked_reads and all(locked_reads))
        events = self.ledger.verified_events()[task["seq"]:]
        self.assertEqual([ev["type"] for ev in events], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual([datetime.fromisoformat(ev["at"]) for ev in events], [moment(2)] * 3)
        self.assertEqual(result.exit_code, 0)

    def test_r18_active_closure_hold_precedes_evidence(self):
        fixture = test_impact_matrix.WiringTest()
        self.addCleanup(fixture.doCleanups)
        root = fixture.root_with_major()
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                     at="2026-11-19T00:00:00+08:00")
        before = store.path.read_bytes(), store.head_path.read_bytes()
        with (patch.object(ledger_store.clock, "utc_now", return_value=datetime.fromisoformat("2026-11-19T00:01:00+08:00")),
              patch.object(closure, "_collect", side_effect=AssertionError("hold must block evidence")),
              redirect_stderr(errors := io.StringIO())):
            self.assertEqual(closure.confirm("M4", root), 2)
        self.assertIn("E_IMPACT_HOLD", errors.getvalue())
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)

    def test_r18_adhoc_failed_owner_transfer_preserves_requested_retry(self):
        from codist import activation

        self.assertFalse(hasattr(activation, "fingerprint_transition"))
        self.assertFalse(hasattr(activation, "confirm_fingerprint_transition"))
        test_supervisor_adhoc._seed_agents(self.root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(self.root)
        self.activate()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(self.root, home))
        runner = Mock(return_value=dispatch.RawResult(0, "recovered"))
        adhoc = supervisor_adhoc.AdhocDispatcher(
            self.root, now_fn=lambda: moment(2), worker_runner=runner,
            probe_transport=lambda _: {"ok": True, "reason": "fixture", "latency_ms": 0},
        )
        adhoc.pause_drain(caller)
        did, rid = "D-r18-handoff", "r18-handoff"
        request = dict(target="adhoc/r18", prompt_path=prompt, worker_type="requirements",
                       artifact_kind="prd", dispatch_id=did)
        append = adhoc.ledger.append

        def fail_start(kind, *args, **kwargs):
            if kind == dispatch.STARTED:
                raise OSError("fixture: initial start failed")
            return append(kind, *args, **kwargs)

        old_pid = os.getpid() + 1
        old_os = SimpleNamespace(**vars(os))
        old_os.getpid = lambda: old_pid
        with (patch.object(supervisor_adhoc, "os", old_os),
              patch.object(adhoc.ledger, "append", side_effect=fail_start),
              self.assertRaisesRegex(OSError, "initial start failed")):
            adhoc.dispatch(caller, run_id=rid, **request)
        requested = adhoc.ledger.last()
        self.assertEqual(requested["type"], dispatch.REQUESTED)
        ledger_bytes = adhoc.ledger.path.read_bytes(), adhoc.ledger.head_path.read_bytes()
        with patch.object(supervisor_loop, "_default_is_pid_alive", return_value="dead"):
            with (patch.object(supervisor_loop, "write_inflight_meta", side_effect=OSError("fixture: handoff failed")),
                  self.assertRaisesRegex(OSError, "handoff failed")):
                adhoc.dispatch(caller, **request)
            self.assertEqual((adhoc.ledger.path.read_bytes(), adhoc.ledger.head_path.read_bytes()), ledger_bytes)
            self.assertEqual(supervisor_loop.read_inflight_meta(self.root, did, rid).pid, old_pid)
            self.assertEqual(adhoc.read_state().owner_pid, old_pid)
            runner.assert_not_called()
            write_json = supervisor_adhoc._write_json_atomic

            def fail_projection(root, rel, *args, **kwargs):
                if root == self.root and rel == supervisor_adhoc.ADHOC_STATE_PATH:
                    raise OSError("fixture: owner projection failed")
                return write_json(root, rel, *args, **kwargs)

            with (patch.object(supervisor_adhoc, "_write_json_atomic", side_effect=fail_projection),
                  self.assertRaisesRegex(OSError, "Failed to update protected file")):
                adhoc.dispatch(caller, **request)
            self.assertEqual((adhoc.ledger.path.read_bytes(), adhoc.ledger.head_path.read_bytes()), ledger_bytes)
            self.assertEqual(supervisor_loop.read_inflight_meta(self.root, did, rid).pid, os.getpid())
            self.assertEqual(adhoc.read_state().owner_pid, os.getpid())
            base_dir, base_rel = supervisor_adhoc._baseline_loc(self.root, did, adhoc.lease_store)
            pending = json.loads((base_dir / base_rel).read_bytes())["owner_handoff"]
            inflight_rel = f"run/supervisor/inflight/{did}.json"
            state_rel = supervisor_adhoc.ADHOC_STATE_PATH.as_posix()
            self.assertEqual(set(pending), {inflight_rel, state_rel})
            self.assertEqual(pending[inflight_rel], "file:" + ledger_store.sha256_hex((self.root / inflight_rel).read_bytes()))
            self.assertNotEqual(pending[state_rel], "file:" + ledger_store.sha256_hex((self.root / state_rel).read_bytes()))
            runner.assert_not_called()
            result = adhoc.dispatch(caller, **request)
        self.assertEqual((result.requested_seq, result.run_id, result.exit_code), (requested["seq"], rid, 0))
        done = adhoc.ledger.verified_events()[requested["seq"] - 1:]
        self.assertEqual([ev["type"] for ev in done], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual(supervisor_loop.read_inflight_meta(self.root, did, rid).pid, os.getpid())
        runner.assert_called_once()

    def test_r18_ast_owns_indexed_prefix_times(self):
        source = """\
def check(events, cutoff, seq):
    timed = ledger_time_view.visible_prefix_times(events, cutoff)
    if timed[0][0]['seq'] > seq: return True
    if timed[0][1] > cutoff: return False
    row = list(timed)[0]
    stamp = row[1]
    for entry in timed:
        if entry[1] == cutoff: return True
    return stamp < cutoff

def independent(timed, cutoff):
    return timed[0][1] > cutoff
"""
        self.assertEqual(time_comparisons(source), [
            (4, "timed[0][1] > cutoff"), (8, "entry[1] == cutoff"), (9, "stamp < cutoff"),
        ])

    def _r19_manual_waiver_fixture(self):
        fixture = test_m10_waiver.Waiver()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        _, prd_hash = fixture._write_prd(verify={"kind": "manual", "steps": ["人工验收"]})
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
        artifact = fixture._register_drawing(block)
        finding = fixture._seed_run_debt(block)
        manual_at = test_m10_waiver.T0 + timedelta(minutes=12)
        prepare_at = manual_at + timedelta(minutes=1)
        manual = fixture.root / "dispatch/M1/manual.jsonl"
        manual.parent.mkdir(parents=True)
        manual.write_bytes(canonical_bytes(test_milestone_close.MANUAL[1] | {
            "ac_id": "AC-01", "at": manual_at.isoformat(),
        }) + b"\n")
        host_rerun = drawing.host_rerun_receipt

        def prepare_receipt(*args, **kwargs):
            return host_rerun(*args, **kwargs, check_at=prepare_at.isoformat())

        with patch.object(drawing, "host_rerun_receipt", prepare_receipt):
            chain = fixture._build_waiver_chain(block, artifact, finding)
        self.assertTrue(chain["rerun"]["green_gate_ok"])
        return fixture, block, chain["payload"], finding, manual_at, prepare_at

    def test_r19_drawing_waiver_rechecks_manual_timestamp_after_rollback(self):
        fixture, block, payload, finding, manual_at, prepare_at = self._r19_manual_waiver_fixture()
        with patch.object(drawing, "_waiver_check_at", return_value=prepare_at.isoformat()):
            waived = drawing.record_evidence_waiver(fixture.root, payload, actor=ACTOR, block=block, at=fixture._tick())
        fixture.ledger.append("drawing.activated", ACTOR, DRAWING,
                              {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=fixture._tick())
        before = fixture._snapshot_ledger()
        early = manual_at - timedelta(minutes=1)
        options = {"reason": "waiver with manual AC", "capability_ref": test_m10_waiver.CAP_WAIVE,
                   "waiver_seq": waived["seq"], "expected_finding_hash": finding}
        with patch.object(drawing, "_waiver_check_at", return_value=prepare_at.isoformat()):
            fixture.moment = early
            with self.assertRaisesRegex(LedgerError, "人工验收") as caught:
                drawing.close_drawing(block, fixture.root, **options)
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
            fixture._assert_zero_side_effects(before)
            fixture.moment = manual_at
            closed = drawing.close_drawing(block, fixture.root, **options)
        self.assertEqual((closed["type"], datetime.fromisoformat(closed["at"])), ("drawing.closed", manual_at))

    def test_r19_record_waiver_rechecks_manual_timestamp_after_rollback(self):
        fixture, block, payload, _, manual_at, prepare_at = self._r19_manual_waiver_fixture()
        fixture.ledger.append("drawing.activated", ACTOR, DRAWING,
                              {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=fixture._tick())
        before = fixture._snapshot_ledger()
        request = {"actor": ACTOR, "block": block}
        with patch.object(drawing, "_waiver_check_at", return_value=prepare_at.isoformat()):
            fixture.moment = manual_at - timedelta(minutes=1)
            with self.assertRaisesRegex(LedgerError, "人工验收") as caught:
                drawing.record_evidence_waiver(fixture.root, payload, **request)
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
            fixture._assert_zero_side_effects(before)
            fixture.moment = manual_at
            recorded = drawing.record_evidence_waiver(fixture.root, payload, **request)
        self.assertEqual((recorded["type"], datetime.fromisoformat(recorded["at"])), ("evidence.waived", manual_at))

    def test_r19_closure_rechecks_expired_preview_debt_at_locked_time(self):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        store = Ledger(root)
        boundary = store.append("drawing.activated", ACTOR, DRAWING,
                                {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=moment(0).isoformat())
        debt_path = root / "reviews/P2-DEBT.json"
        debt_path.parent.mkdir()
        debt_path.write_bytes(canonical_bytes({"schema": "codist/p2-debt@1", "items": [{
            "id": "debt", "severity": "p2", "status": "waived", "owner": "supervisor", "due": "2026-12-07",
            "artifact": "drawings/DRW-0001.md", "summary": "time-bound waiver",
            "waiver": {"authorization": "operator@fixture:waiver", "expires_at": moment(2).isoformat()},
        }]}))
        self.assertEqual([item["code"] for item in review_debt.closure_gate(root, now=moment(3).isoformat())],
                         ["E_MILESTONE_NOT_READY"])
        self.assertEqual(review_debt.closure_gate(root, now=moment(1).isoformat()), [])
        writes = []
        write_time = Ledger.write_time

        def locked_clock(ledger):
            self.assertTrue(ledger._owns_lock())
            writes.append(ledger)
            with patch.object(ledger, "_read_clock", return_value=moment(1)):
                return write_time(ledger)

        with (patch.object(ledger_store.clock, "utc_now", return_value=moment(3)),
              patch.object(Ledger, "write_time", locked_clock),
              redirect_stdout(out := io.StringIO()), redirect_stderr(errors := io.StringIO())):
            self.assertEqual(closure.confirm("M1", root, as_json=True), 0, out.getvalue() + errors.getvalue())
        self.assertEqual(len(writes), 2)
        closed = store.last()
        self.assertEqual((closed["seq"], closed["type"], datetime.fromisoformat(closed["at"])),
                         (boundary["seq"] + 1, "milestone.closed", moment(1)))

    def test_r19_cold_start_skips_physical_terminal_behind_barrier(self):
        for terminal_type in (dispatch.ENDED, DISPATCH_RECONCILED):
            with self.subTest(terminal=terminal_type):
                root, store, run = self._resident_fixture(activated=False, clock_read=lambda: moment(0))
                pool, log = Mock(), Mock()
                pool.submit.return_value = Future()
                supervisor_wake.start_dispatch(root, store, run, moment(0), pool, lambda: moment(0), log)
                store.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "barrier"},
                             {"note_id": "barrier", "kind": "risk", "text": "future", "affects_current": False},
                             at=moment(2).isoformat())
                envelope = root / "run" / "inbox" / f"{run.run_id}.done.json"
                envelope.parent.mkdir(parents=True, exist_ok=True)
                envelope.write_bytes(canonical_bytes({
                    "dispatch_id": run.dispatch_id, "run_id": run.run_id, "terminal_state": "ready_to_accept", "duration_s": 0,
                    "receipt_path": None, "report_path": None, "suggested_action": "fixture",
                }))
                pid, diff = Mock(return_value=False), Mock(return_value=b"")
                if terminal_type == DISPATCH_RECONCILED:
                    store.append(terminal_type, ACTOR, {"kind": "dispatch", "id": run.dispatch_id},
                                 supervisor_reconcile.reconciled_payload(run.dispatch_id), at=moment(0).isoformat())
                else:
                    first = supervisor_loop._reconcile_startup(root, lambda: moment(1), None, log, pid, diff)
                    self.assertEqual(first.ended_recorded, 1)
                    self.assertEqual(store.last()["payload"]["exit_code"], 0)
                terminal = store.last()
                self.assertEqual(terminal["type"], terminal_type)
                visible = ledger_time_view.visible_prefix(store.verified_events(), moment(1))
                self.assertEqual([item.dispatch_id for item in supervisor_reconcile.find_orphans(visible)],
                                 [run.dispatch_id])
                self.assertNotIn(terminal, visible)
                before = store.path.read_bytes(), store.head_path.read_bytes(), envelope.read_bytes()
                for cutoff, orphans in ((moment(1), 1), (moment(2), 0)):
                    restored = supervisor_loop._reconcile_startup(root, lambda: cutoff, None, log, pid, diff)
                    self.assertEqual((restored.orphans_found, restored.ended_recorded, restored.reconciled_recorded),
                                     (orphans, 0, 0))
                    self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes(), envelope.read_bytes()), before)

    def test_r19_lifecycle_completed_retains_preview_and_rejects_write(self):
        self.activate()
        self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "DRW-0064/T01", "rev": 1},
                           {"task_id": "T01", "drawing_id": "DRW-0064"})
        args = ["--root", str(self.root), "--type", "task.completed", "--drawing-id", "DRW-0064", "--task-id", "T01"]
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with redirect_stdout(preview := io.StringIO()):
            self.assertEqual(ledger_task_event.main(args), 0)
        self.assertIn('"type": "task.completed"', preview.getvalue())
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        with (redirect_stderr(errors := io.StringIO()), redirect_stdout(io.StringIO()),
              self.assertRaises(SystemExit) as rejected):
            ledger_task_event.main([*args, "--write"])
        self.assertEqual(rejected.exception.code, 2)
        self.assertIn("worker receipt", errors.getvalue())
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_r19_ast_detects_generator_next_timestamp(self):
        source = """\
def check(events, cutoff, seq):
    timed = visible_prefix_times(events, cutoff)
    first = next(stamp for _, stamp in timed)
    if first < cutoff: return False
    if next((row[1] for row in timed), None) == cutoff: return True
    first_seq = next(event['seq'] for event, _ in timed)
    return first_seq > seq
"""
        self.assertEqual(time_comparisons(source), [
            (4, "first < cutoff"), (5, "next((row[1] for row in timed), None) == cutoff"),
        ])

    def test_r19_closure_executes_align_fallback_before_lock_only(self):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        block = test_milestone_close.read_drawing(root)
        task = block["tasks"][1]
        task.update(kind="align", traces=task["traces"] | {"ac_refs": ["AC-09"]},
                    declarations={"retires": [{"kind": "absent_file", "path": "docs/retired.txt"}]})
        test_milestone_close.write_drawing(root, block)
        prd = test_milestone_close.read_prd(root)
        cmd = "{python} -c print('align-fallback-r19')"
        prd["acceptance"][-1]["verify"]["cmd"] = cmd
        test_milestone_close.write_prd(root, prd)
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING,
                     {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=moment(0).isoformat())
        held, runs = set(), []
        locked, run_command = Ledger.locked, closure._run_command

        @contextmanager
        def track(ledger):
            with locked(ledger):
                held.add(ledger)
                try:
                    yield
                finally:
                    held.remove(ledger)

        def observe(item, *args, **kwargs):
            if item["cmd"] == cmd:
                runs.append(bool(held))
            return run_command(item, *args, **kwargs)

        with (patch.object(ledger_store.clock, "utc_now", return_value=moment(1)), patch.object(Ledger, "locked", track),
              patch.object(closure, "_run_command", observe)):
            code, output, errors = test_milestone_close.run(root, "confirm", "--milestone", "M1")
        self.assertEqual(code, 0, output + errors)
        self.assertEqual(runs, [False])
        self.assertEqual(store.last()["type"], "milestone.closed")

    def test_r19_grant_list_reports_naive_history_with_remediation(self):
        with patch.object(ledger_store, "validate_append_at"):
            self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "legacy"},
                               {"note_id": "legacy", "kind": "risk", "text": "fixture", "affects_current": False},
                               at="2026-12-05T10:00:00")
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with redirect_stderr(errors := io.StringIO()), redirect_stdout(output := io.StringIO()):
            self.assertEqual(grant.main(["--root", str(self.root), "list"], now=lambda: moment(2)), 1)
        self.assertIn("E_FIELD_OUT_OF_RANGE: /ledger/at: ledger event timestamp must include timezone", errors.getvalue())
        self.assertIn("fix:", errors.getvalue())
        self.assertEqual(output.getvalue(), "")
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_r20_task_activation_uses_locked_risk_visibility(self):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        wake = fixture.service()
        store = fixture.store
        fixture.now = moment(0)
        store.append("drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}},
                     at=fixture.now.isoformat())
        store._read_clock = lambda: fixture.now
        snapshot = store.verified_events()
        risk_obj = {"kind": "note", "id": "activation-risk"}
        fixture.now = moment(1)
        risk = store.append("note.recorded", {"role": "worker", "id": "fixture"}, risk_obj,
                            {"note_id": risk_obj["id"], "kind": "risk", "text": "risk", "affects_current": True})
        target = "DRW-0001/T02"
        before = store.path.read_bytes(), store.head_path.read_bytes()
        with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "relevant ledger drift.*note.recorded"):
            wake._task_event("task.activated", target, moment(1), snapshot)
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        fixture.now = moment(2)
        closed = store.append("note.closed", ACTOR, risk_obj,
                              {"note_seq": risk["seq"], "reason": "resolved", "disposition": "resolved"})
        fixture.now = moment(1)

        def locked_clock():
            self.assertTrue(store._owns_lock())
            return fixture.now

        with patch.object(store, "_read_clock", side_effect=locked_clock) as reader:
            wake._task_event("task.activated", target, moment(1), snapshot)
        reader.assert_called_once_with()
        activated = store.last()
        self.assertEqual((activated["type"], activated["object"]["id"], activated["at"]),
                         ("task.activated", target, closed["at"]))

    def test_r20_closure_caps_ordinary_manual_record_at_commit(self):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING,
                     {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=moment(0).isoformat())
        manual = root / "dispatch/M1/manual.jsonl"
        manual.write_bytes(b"\n".join(canonical_bytes(item) for item in (
            test_milestone_close.MANUAL[0], test_milestone_close.MANUAL[1] | {"at": moment(3).isoformat()},
        )) + b"\n")
        before = store.path.read_bytes(), store.head_path.read_bytes()
        with (patch.object(ledger_store.clock, "utc_now", side_effect=[moment(3), moment(2)]),
              redirect_stdout(out := io.StringIO()), redirect_stderr(errors := io.StringIO())):
            self.assertEqual(closure.confirm("M1", root, as_json=True), 2, errors.getvalue())
        self.assertRegex(out.getvalue(), r'"subject"\s*:\s*"AC-04"')
        self.assertIn('"unverified"', out.getvalue())
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        with (patch.object(ledger_store.clock, "utc_now", return_value=moment(3)),
              redirect_stdout(out := io.StringIO()), redirect_stderr(errors := io.StringIO())):
            self.assertEqual(closure.confirm("M1", root, as_json=True), 0, out.getvalue() + errors.getvalue())
        self.assertEqual((store.last()["type"], datetime.fromisoformat(store.last()["at"])),
                         ("milestone.closed", moment(3)))

    def test_r20_ast_tracks_time_sequence_elements(self):
        source = """\
def check(events, cutoff, min_seq):
    stamps = [ev['at'] for ev in events]
    alias = stamps
    for stamp in alias:
        if stamp > cutoff:
            break
    for literal_stamp in [events[0]['at']]:
        assert literal_stamp <= cutoff
    [entry == cutoff for entry in stamps]
    seqs = [ev['seq'] for ev in events]
    for seq in seqs:
        assert seq >= min_seq
    return [entry >= min_seq for entry in seqs]
"""
        self.assertEqual(time_comparisons(source), [
            (5, "stamp > cutoff"), (8, "literal_stamp <= cutoff"), (9, "entry == cutoff"),
        ])

    def test_r21_ast_tracks_indexed_time_sequence_elements(self):
        source = """\
def check(events, cutoff, min_seq):
    stamps = [ev['at'] for ev in events]
    alias = stamps
    assert stamps[0] > cutoff
    assert alias[-1] == cutoff
    assert [events[0]['at']][0] <= cutoff
    mixed = (events[0]['seq'], events[0]['at'])
    assert mixed[1] != cutoff
    assert mixed[0] >= min_seq
    seqs = [ev['seq'] for ev in events]
    assert seqs[0] >= min_seq
"""
        self.assertEqual(time_comparisons(source), [
            (4, "stamps[0] > cutoff"), (5, "alias[-1] == cutoff"),
            (6, "[events[0]['at']][0] <= cutoff"), (8, "mixed[1] != cutoff"),
        ])

    def _ordinary_manual_closure(self, *extra_records):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING,
                     {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=moment(0).isoformat())
        manual = root / "dispatch/M1/manual.jsonl"
        opened, verified = test_milestone_close.MANUAL
        manual.write_bytes(b"\n".join(canonical_bytes(item) for item in (
            opened, verified | {"at": moment(3).isoformat()}, *extra_records,
        )) + b"\n")
        return root, store

    def test_r21_closure_rejects_duplicate_manual_records(self):
        duplicate = test_milestone_close.MANUAL[1] | {
            "at": moment(1).isoformat(), "status": "open", "evidence": "different proof",
        }
        root, store = self._ordinary_manual_closure(duplicate)
        before = store.path.read_bytes(), store.head_path.read_bytes()
        for stamp in (moment(2), moment(3)):
            with self.subTest(stamp=stamp), patch.object(ledger_store.clock, "utc_now", return_value=stamp):
                with redirect_stdout(out := io.StringIO()), redirect_stderr(err := io.StringIO()):
                    self.assertEqual(closure.confirm("M1", root, as_json=True), 2, out.getvalue() + err.getvalue())
                self.assertRegex(out.getvalue(), r'"subject"\s*:\s*"AC-04"')
                self.assertIn('"unverified"', out.getvalue())
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)

    def test_r21_closure_check_and_confirm_agree_on_manual_cutoff(self):
        root, store = self._ordinary_manual_closure()
        before = store.path.read_bytes(), store.head_path.read_bytes()
        for stamp, expected in ((moment(2), 2), (moment(3), 0)):
            with self.subTest(stamp=stamp):
                with redirect_stdout(checked := io.StringIO()), redirect_stderr(err := io.StringIO()):
                    self.assertEqual(closure.check("M1", root, as_json=True, now=stamp.isoformat()),
                                     expected, checked.getvalue() + err.getvalue())
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
                with (patch.object(ledger_store.clock, "utc_now", return_value=stamp),
                      redirect_stdout(confirmed := io.StringIO()), redirect_stderr(err := io.StringIO())):
                    self.assertEqual(closure.confirm("M1", root, as_json=True), expected,
                                     confirmed.getvalue() + err.getvalue())
                self.assertEqual(json.loads(checked.getvalue())["gaps"], json.loads(confirmed.getvalue())["gaps"])
                if expected:
                    self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        self.assertEqual((store.last()["type"], datetime.fromisoformat(store.last()["at"])),
                         ("milestone.closed", moment(3)))

    def test_r21_resident_defers_hidden_review_request_without_duplicate(self):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        store, target = fixture.store, test_supervisor_wake.TARGET
        drawing_id, task_id = target.split("/")
        did = "D-r21-review"
        obj = {"kind": "dispatch", "id": did}
        runner = dict(channel="fake", provider="offline", model="fixture", effort="high", run_id="r21")
        axes = dict(worker_type="code", artifact_kind="code", stage="build")
        stamp = moment(0).isoformat()
        store.append(dispatch.REQUESTED, ACTOR, obj, axes | {
            "dispatch_id": did, "kind": "worker", "target": target, "runner": runner, "timeout_s": 120,
            "fingerprint": "0" * 64, "prompt": {"path": "run/p.txt", "sha256": "0" * 64},
        }, at=stamp)
        store.append(dispatch.STARTED, ACTOR, obj, {
            "dispatch_id": did, "prompt_sha256": "0" * 64, "runner": runner,
        }, at=stamp)
        digest = ledger_store.sha256_hex(b"{}")
        store.append(dispatch.ENDED, ACTOR, obj, {
            "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
            "excerpt": {"terminal_state": "ready_to_accept", "envelope_sha256": digest},
            "tier": None, "blocked_code": None,
        }, at=stamp)
        store.append("task.completed", ACTOR, {"kind": "task", "id": target, "rev": 1},
                     {"drawing_id": drawing_id, "task_id": task_id}, at=stamp)
        store.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "review-barrier"}, {
            "note_id": "review-barrier", "kind": "risk", "text": "unrelated future barrier", "affects_current": False,
        }, at=moment(2).isoformat())
        review_id, artifact_path, artifact_hash = f"code:{did}", supervisor_wake.code_bundle.task_path(target), "b" * 64
        request = store.append("review.requested", ACTOR, {"kind": "review", "id": review_id}, {
            "review_id": review_id, "dispatch_id": did,
            "package": {"artifact": {"path": artifact_path, "sha256": artifact_hash}},
            "channels": [], "rubric": "fixture", "checklist": {},
        }, at=stamp)
        for relative in ("run/e.json", "run/receipt.json", "reviews/r.json"):
            fixture.fixture.put(relative, "{}")
        receipt = {"worker_type": "code", "stage": "build", "propose": [], "gates": [],
                   "artifact": {"kind": "code", "id": target, "hash": artifact_hash},
                   "review": {"handoff": [], "report_sha256": digest}}
        fixture.now = moment(1)
        wake = fixture.service()
        full = store.verified_events()
        pin = supervisor_queue.drawing_facts(full).active
        before = store.path.read_bytes(), store.head_path.read_bytes()
        self.assertNotIn(request, ledger_time_view.visible_prefix(full, moment(1)))
        with (patch.object(worker_runtime, "terminal_submission_evidence",
                           return_value=("run/e.json", "run", "reviews/r.json", receipt, digest, None)),
              patch.object(submit, "_artifact", return_value=(artifact_path, artifact_hash, 2)),
              patch.object(submit, "_bundle_task", return_value=target),
              patch.object(submit, "_report", return_value=({"findings": [], "conclusion": "pass"}, digest, None)),
              patch.object(submit, "_release_basis"),
              patch.object(submit.worker_receipt, "require_receipt_for_submit"),
              patch.object(supervisor_wake.process_tree, "run_registered_gate", return_value=(0, "fixture")),
              patch.object(submit, "accept_code", return_value={"report_sha256": digest}) as accept):
            for _ in range(2):
                self.assertEqual(wake.tick(moment(1), full, drawing_active=pin), {"action": "in_flight"})
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
                accept.assert_not_called()
            self.assertEqual(wake.tick(moment(2), full, drawing_active=pin)["action"], "accept")
            accept.assert_called_once()
        self.assertEqual(fixture.events("review.requested"), [request])
        self.assertEqual(store.last()["payload"]["review_id"], review_id)

    def test_r20_closure_blocks_open_debt_before_evidence(self):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        store = Ledger(root)
        store.append("drawing.activated", ACTOR, DRAWING,
                     {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=moment(0).isoformat())
        before = store.path.read_bytes(), store.head_path.read_bytes()
        for severity, status in (("p1", "open"), ("p2", "open"), ("p1", "waived")):
            with self.subTest(severity=severity, status=status):
                waiver = {"waiver": {"authorization": "operator@fixture:waiver", "expires_at": moment(2).isoformat()}} if status == "waived" else {}
                _write_p2(root, [_gate_debt(f"{severity.upper()}-0001", severity, status, **waiver)])
                readings = iter((moment(1) if waiver else moment(3), moment(3)))

                def read_clock():
                    return next(readings)

                with (patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                      patch.object(closure, "_run_evidence", side_effect=AssertionError("debt must block evidence")) as evidence,
                      redirect_stderr(errors := io.StringIO())):
                    self.assertEqual(closure.confirm("M1", root), 2)
                self.assertIn("E_MILESTONE_NOT_READY", errors.getvalue())
                evidence.assert_not_called()
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)

    def test_r20_lifecycle_script_refuses_unregistered_task_activation(self):
        args = ["--root", str(self.root), "--type", "task.activated", "--drawing-id", "DRW-0001", "--task-id", "T02"]
        for foundation in (False, True):
            with self.subTest(foundation=foundation):
                if foundation:
                    self.activate()
                before = tuple(path.read_bytes() if path.exists() else None for path in (self.ledger.path, self.ledger.head_path))
                with redirect_stdout(out := io.StringIO()):
                    self.assertEqual(ledger_task_event.main(args), 0)
                self.assertEqual(json.JSONDecoder().raw_decode(out.getvalue())[0]["object"]["id"], "DRW-0001/T02")
                for at in ([], ["--at", moment(0).isoformat()]):
                    with redirect_stdout(out := io.StringIO()), redirect_stderr(errors := io.StringIO()):
                        self.assertEqual(ledger_task_event.main([*args, *at, "--write"]), 2)
                    self.assertEqual(out.getvalue(), "")
                    self.assertIn("supervisor", errors.getvalue())
                    self.assertEqual(tuple(path.read_bytes() if path.exists() else None
                                           for path in (self.ledger.path, self.ledger.head_path)), before)

    def test_r20_activation_import_graph_is_acyclic(self):
        source = Path(__file__).resolve().parents[1] / "src" / "codist"
        graph = {}
        for path in source.glob("*.py"):
            relative = (node for node in ast.parse(path.read_bytes()).body
                        if isinstance(node, ast.ImportFrom) and node.level == 1)
            graph[path.stem] = {name for node in relative for name in (
                (node.module,) if node.module else tuple(alias.name for alias in node.names))}
        pending = [("activation",)]
        seen = {"activation"}
        while pending:
            chain = pending.pop()
            for dependency in sorted(graph.get(chain[-1], ())):
                self.assertNotEqual(dependency, "activation", " → ".join((*chain, dependency)))
                if dependency not in seen:
                    pending.append((*chain, dependency))
                    seen.add(dependency)

    def _reentry_fixture(self):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.now = moment(1)
        return fixture

    def _put_reentry_barrier(self, store):
        store.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "barrier"}, {
            "note_id": "barrier", "kind": "risk", "text": "unrelated future barrier", "affects_current": False,
        }, at=moment(2).isoformat())

    def _assert_hidden_reentry(self, fixture, wake, kind, gate):
        store = fixture.store
        physical = store.verified_events()
        hidden = physical[-1]
        self.assertEqual(hidden["type"], kind)
        self.assertNotIn(hidden, ledger_time_view.visible_prefix(physical, moment(1)))
        before = store.path.read_bytes(), store.head_path.read_bytes()
        pin = supervisor_queue.drawing_facts(physical).active
        gate.reset_mock()
        result = wake.tick(moment(1), physical, drawing_active=pin)
        self.assertEqual(result, {"action": "in_flight"})
        self.assertFalse((fixture.root / supervisor_wake.WAKE_PATH).exists())
        gate.assert_not_called()
        self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
        self.assertIn(hidden, ledger_time_view.visible_prefix(physical, moment(2)))

    def _check_hidden_review_lifecycle_reentry(self, kind):
        fixture = self._reentry_fixture()
        store, target = fixture.store, test_supervisor_wake.TARGET
        drawing_id, task_id = target.split("/")
        did = "D-structural-reentry"
        obj = {"kind": "dispatch", "id": did}
        runner = dict(channel="fake", provider="offline", model="fixture", effort="high", run_id="reentry")
        axes = dict(worker_type="code", artifact_kind="code", stage="build")
        stamp = moment(0).isoformat()
        store.append(dispatch.REQUESTED, ACTOR, obj, axes | {
            "dispatch_id": did, "kind": "worker", "target": target, "runner": runner, "timeout_s": 120,
            "fingerprint": "0" * 64, "prompt": {"path": "run/p.txt", "sha256": "0" * 64},
        }, at=stamp)
        store.append(dispatch.STARTED, ACTOR, obj, {
            "dispatch_id": did, "prompt_sha256": "0" * 64, "runner": runner,
        }, at=stamp)
        digest, artifact_hash = ledger_store.sha256_hex(b"{}"), "b" * 64
        store.append(dispatch.ENDED, ACTOR, obj, {
            "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
            "excerpt": {"terminal_state": "ready_to_accept", "envelope_sha256": digest},
            "tier": None, "blocked_code": None,
        }, at=stamp)
        artifact_path = supervisor_wake.code_bundle.task_path(target)
        if kind != "task.completed":
            store.append("task.completed", ACTOR, {"kind": "task", "id": target, "rev": 1},
                         {"drawing_id": drawing_id, "task_id": task_id}, at=stamp)
        if kind == "task.accepted":
            review_id = f"code:{did}"
            store.append("review.requested", ACTOR, {"kind": "review", "id": review_id}, {
                "review_id": review_id, "dispatch_id": did,
                "package": {"artifact": {"path": artifact_path, "sha256": artifact_hash}},
                "channels": [], "rubric": "fixture", "checklist": {},
            }, at=stamp)
        self._put_reentry_barrier(store)
        for relative in ("run/e.json", "run/receipt.json", "reviews/r.json"):
            fixture.fixture.put(relative, "{}")
        receipt = {"worker_type": "code", "stage": "build", "propose": [], "gates": [],
                   "artifact": {"kind": "code", "id": target, "hash": artifact_hash},
                   "review": {"handoff": [], "report_sha256": digest}}
        wake = fixture.service()
        full = store.verified_events()
        pin = supervisor_queue.drawing_facts(full).active
        first_action = {"task.completed": "complete", "review.requested": "reviewing", "task.accepted": "accept"}[kind]
        with (patch.object(worker_runtime, "terminal_submission_evidence",
                           return_value=("run/e.json", "run", "reviews/r.json", receipt, digest, None)),
              patch.object(submit, "_artifact", return_value=(artifact_path, artifact_hash, 2)),
              patch.object(submit, "_bundle_task", return_value=target),
              patch.object(submit, "_report", return_value=({"findings": [], "conclusion": "pass"}, digest, None)),
              patch.object(submit, "_release_basis"),
              patch.object(submit.worker_receipt, "require_receipt_for_submit"),
              patch.object(supervisor_wake.process_tree, "run_registered_gate", return_value=(0, "fixture")) as gate,
              patch.object(submit, "accept_code", return_value={"report_sha256": digest})):
            self.assertEqual(wake.tick(moment(1), full, drawing_active=pin).get("action"), first_action)
            gate.assert_called_once()
            self._assert_hidden_reentry(fixture, wake, kind, gate)

    def test_hidden_own_write_defers_on_reentry(self):
        for kind in ("task.completed", "review.requested", "task.accepted"):
            with self.subTest(kind=kind):
                self._check_hidden_review_lifecycle_reentry(kind)
        with self.subTest(kind="task.activated"):
            fixture = self._reentry_fixture()
            target = test_supervisor_wake.TARGET
            drawing_id, task_id = target.split("/")
            for kind in ("task.completed", "task.accepted"):
                fixture.store.append(kind, ACTOR, {"kind": "task", "id": target, "rev": 1},
                                     {"drawing_id": drawing_id, "task_id": task_id}, at=moment(0).isoformat())
            self._put_reentry_barrier(fixture.store)
            wake = fixture.service()
            full = fixture.store.verified_events()
            pin = supervisor_queue.drawing_facts(full).active
            self.assertEqual(wake.tick(moment(1), full, drawing_active=pin).get("action"), "activate_task")
            with patch.object(supervisor_wake.process_tree, "run_registered_gate") as gate:
                self._assert_hidden_reentry(fixture, wake, "task.activated", gate)
        with self.subTest(kind="dispatch.ended"):
            self.test_r18_resident_defers_terminal_behind_historical_barrier()
        with self.subTest(kind="task.blocked"):
            self.test_convergence_uses_locked_stamp_and_does_not_repeat_block()

    def _matrix_note(self, store, note_id, *, at=None):
        return store.append(
            "note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": note_id},
            {"note_id": note_id, "kind": "risk", "text": "matrix unrelated", "affects_current": False}, at=at,
        )

    def _matrix_activate_foundation(self, store, *, at, reactivate=None):
        boundary = store.append(
            "drawing.activated", ACTOR, DRAWING, {"drawing": {"id": DRAWING["id"], "rev": 1}}, at=at.isoformat(),
        )
        if reactivate is not None:
            drw = {"id": reactivate, "rev": 1}
            Ledger(store.dir.parent, clock_source=lambda: at).append(
                "drawing.activated", ACTOR, {"kind": "drawing", **drw}, {"drawing": drw},
            )
        return boundary

    def _matrix_setup_wake_attempt(self, fixture, *, scenario, kind):
        store, target = fixture.store, test_supervisor_wake.TARGET
        drawing_id, task_id = target.split("/")
        did, rid = f"D-mx-{kind}-{scenario}", f"mx-{kind}-{scenario}"
        obj = {"kind": "dispatch", "id": did}
        runner = dict(channel="fake", provider="offline", model="fixture", effort="high", run_id=rid)
        axes = dict(worker_type="code", artifact_kind="code", stage="build")
        stamp = moment(0).isoformat()
        store.append(dispatch.REQUESTED, ACTOR, obj, axes | {
            "dispatch_id": did, "kind": "worker", "target": target, "runner": runner, "timeout_s": 120,
            "fingerprint": "0" * 64, "prompt": {"path": "run/p.txt", "sha256": "0" * 64},
        }, at=stamp)
        store.append(dispatch.STARTED, ACTOR, obj, {
            "dispatch_id": did, "prompt_sha256": "0" * 64, "runner": runner,
        }, at=stamp)
        digest, artifact_hash = ledger_store.sha256_hex(b"{}"), "b" * 64
        if kind != "consume":
            store.append(dispatch.ENDED, ACTOR, obj, {
                "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
                "excerpt": {"terminal_state": "ready_to_accept", "envelope_sha256": digest},
                "tier": None, "blocked_code": None,
            }, at=stamp)
        artifact_path = supervisor_wake.code_bundle.task_path(target)
        if kind in ("review.requested", "task.accepted"):
            store.append("task.completed", ACTOR, {"kind": "task", "id": target, "rev": 1},
                         {"drawing_id": drawing_id, "task_id": task_id}, at=stamp)
        if kind == "task.accepted":
            review_id = f"code:{did}"
            store.append("review.requested", ACTOR, {"kind": "review", "id": review_id}, {
                "review_id": review_id, "dispatch_id": did,
                "package": {"artifact": {"path": artifact_path, "sha256": artifact_hash}},
                "channels": [], "rubric": "fixture", "checklist": {},
            }, at=stamp)
        return did, rid, target, digest, artifact_path, artifact_hash

    def _matrix_wake_consume(self, scenario):
        fixture = self._reentry_fixture()
        reads, clock_val = [], moment(1)
        def read_clock():
            reads.append(store._owns_lock())
            return clock_val
        store = fixture.store = Ledger(fixture.root, clock_source=read_clock)
        post = scenario in ("rollback", "concurrent_head_advance")
        did, rid, target, _, _, _ = self._matrix_setup_wake_attempt(fixture, scenario=scenario, kind="consume")
        if post:
            self._matrix_activate_foundation(store, at=moment(0), reactivate=target.split("/")[0])
        supervisor_loop.write_inflight_meta(fixture.root, did, run_id=rid)
        envelope = fixture.root / "run" / "inbox" / f"{rid}.done.json"
        envelope.parent.mkdir(parents=True, exist_ok=True)
        envelope.write_bytes(canonical_bytes({
            "dispatch_id": did, "run_id": rid, "terminal_state": "propose_pending", "duration_s": 60,
            "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        if post:
            self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(2)), "mx-head")
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        fixture.now = moment(1)
        wake = fixture.service()
        full = store.verified_events()
        pin = supervisor_queue.drawing_facts(full).active
        reads.clear()
        orig_find = supervisor_loop._find_envelope
        advanced = [False]
        def find_with_advance(*args, **kwargs):
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(4)), "mx-conc")
            return orig_find(*args, **kwargs)
        with patch.object(supervisor_loop, "_find_envelope", side_effect=find_with_advance):
            res = wake.tick(moment(1), full, drawing_active=pin)
        ended = store.last()
        self.assertEqual(ended["type"], dispatch.ENDED)
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual(datetime.fromisoformat(ended["at"]), expected_at)
        self.assertEqual(reads, [True] if post else [])
        if scenario == "same_cutoff_reentry":
            self.assertEqual(res, {"action": "in_flight"})
            before = store.path.read_bytes(), store.head_path.read_bytes()
            reads.clear()
            re = wake.tick(moment(1), store.verified_events(), drawing_active=pin)
            self.assertEqual(re, {"action": "in_flight"})
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((fixture.root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(reads, [])

    def _matrix_wake_reclaim(self, mode, scenario):
        fixture = test_supervisor_wake.Fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.now = moment(0)
        future, pool = Future(), Mock()
        pool.submit.return_value = future
        reads = []
        def read_clock():
            reads.append(store._owns_lock())
            return fixture.now
        store = fixture.store = Ledger(fixture.root, clock_source=read_clock)
        if scenario in ("rollback", "concurrent_head_advance"):
            self._matrix_activate_foundation(store, at=moment(0), reactivate=test_supervisor_wake.TARGET.split("/")[0])
        wake = fixture.service(start=lambda run, at, _: supervisor_wake.start_dispatch(
            fixture.root, store, run, at, pool, lambda: fixture.now, Mock(),
        ))
        self.assertEqual(fixture.tick()["action"], "dispatch")
        active = wake.active
        cutoff = fixture.now + timedelta(seconds=wake.loop.config.stall_timeout_s)
        if mode == "silent":
            fixture.now = cutoff
            self.assertEqual(fixture.tick(seconds=0), {"action": "reclaiming"})
            self.assertTrue(active.stalled)
        else:
            tracked = wake.budget.read().active
            cutoff = fixture.now + timedelta(seconds=tracked.effective_budget_s)
            fixture.now = cutoff
            (active.run.run_dir / "status.json").write_text(json.dumps({
                "run_id": active.run.run_id, "task_id": active.run.route["target"],
                "worker_type": "code", "channel": "fake", "model": "fixture",
                "phase": "execution", "self_review_round": 0, "stream_bytes": 0,
                "started_at": active.started["at"], "updated_at": cutoff.isoformat(),
                "last_activity": cutoff.isoformat(),
            }), encoding="utf-8")
            self.assertEqual(fixture.tick(seconds=0)["action"], "wake")
            wake_id = wake.budget.read().active.wake_id
            wake.budget.intervene(action="kill", dispatch_id=active.run.dispatch_id, wake_id=wake_id,
                                  idempotency_key="mx-kill", confirm_kill=False, now=cutoff)
            (fixture.root / supervisor_wake.WAKE_PATH).unlink(missing_ok=True)
            self.assertEqual(fixture.tick(seconds=0), {"action": "reclaiming", "reason": "killed"})
            self.assertEqual(active.reclaim_reason, "killed")
        reads.clear()
        other_t = cutoff + timedelta(seconds=2)
        if scenario == "rollback":
            self._matrix_note(Ledger(fixture.root, clock_source=lambda: other_t), "mx-future-head")
        elif scenario == "historical_barrier":
            self._matrix_note(Ledger(fixture.root), "mx-barrier", at=other_t.isoformat())
        elif scenario == "same_cutoff_reentry":
            concurrent = Ledger(fixture.root)
            self._matrix_note(concurrent, "mx-barrier", at=other_t.isoformat())
            concurrent.append(dispatch.ENDED, ACTOR, active.started["object"], {
                "dispatch_id": active.run.dispatch_id, "outcome": "timeout", "exit_code": None,
                "error_class": None, "excerpt": {"reason": supervisor_wake.STALE if mode == "silent" else "killed"},
                "tier": 1, "blocked_code": None,
            }, at=cutoff.isoformat())
        elif scenario == "concurrent_head_advance":
            self._matrix_note(Ledger(fixture.root, clock_source=lambda: other_t), "mx-conc")
        future.set_result(None)
        physical = store.verified_events()
        pin = supervisor_queue.drawing_facts(physical).active
        before = store.path.read_bytes(), store.head_path.read_bytes()
        gate_stamps = []
        orig_gv = Ledger.gate_view
        def spy_gv(inst, fallback=None):
            res = orig_gv(inst, fallback)
            if inst is store:
                gate_stamps.append(res[0])
            return res
        with patch.object(Ledger, "gate_view", spy_gv):
            result = wake.tick(cutoff, physical, drawing_active=pin)
        if scenario == "same_cutoff_reentry":
            self.assertEqual(result, {"action": "in_flight"})
            self.assertIs(wake.active, active)
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((fixture.root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(reads, [])
            return
        self.assertEqual(result["action"], "channel_cooled" if mode == "silent" else "killed")
        ended = store.last()
        self.assertEqual((ended["type"], ended["payload"]["dispatch_id"]), (dispatch.ENDED, active.run.dispatch_id))
        expected_at = other_t if scenario in ("rollback", "concurrent_head_advance") else cutoff
        self.assertEqual(datetime.fromisoformat(ended["at"]), expected_at)
        self.assertEqual(reads, [True] if scenario in ("rollback", "concurrent_head_advance") else [])
        if gate_stamps:
            self.assertEqual(datetime.fromisoformat(ended["at"]), gate_stamps[-1])

    def _matrix_wake_advance(self, kind, scenario):
        fixture = self._reentry_fixture()
        reads, clock_val = [], moment(1)
        def read_clock():
            reads.append(store._owns_lock())
            return clock_val
        store = fixture.store = Ledger(fixture.root, clock_source=read_clock)
        post = scenario in ("rollback", "concurrent_head_advance")
        did, _, target, digest, artifact_path, artifact_hash = self._matrix_setup_wake_attempt(
            fixture, scenario=scenario, kind=kind,
        )
        if post:
            self._matrix_activate_foundation(store, at=moment(0), reactivate=target.split("/")[0])
        if post:
            self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(2)), "mx-head")
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        for relative in ("run/e.json", "run/receipt.json", "reviews/r.json"):
            fixture.fixture.put(relative, "{}")
        receipt = {"worker_type": "code", "stage": "build", "propose": [], "gates": [],
                   "artifact": {"kind": "code", "id": target, "hash": artifact_hash},
                   "review": {"handoff": [], "report_sha256": digest}}
        wake = fixture.service()
        full = store.verified_events()
        pin = supervisor_queue.drawing_facts(full).active
        first_action = {"task.completed": "complete", "review.requested": "reviewing", "task.accepted": "accept"}[kind]
        advanced = [False]
        def run_gate(*_args, **_kwargs):
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(4)), "mx-conc")
            return (0, "fixture")
        reads.clear()
        with (patch.object(worker_runtime, "terminal_submission_evidence",
                           return_value=("run/e.json", "run", "reviews/r.json", receipt, digest, None)),
              patch.object(submit, "_artifact", return_value=(artifact_path, artifact_hash, 2)),
              patch.object(submit, "_bundle_task", return_value=target),
              patch.object(submit, "_report", return_value=({"findings": [], "conclusion": "pass"}, digest, None)),
              patch.object(submit, "_release_basis"),
              patch.object(submit.worker_receipt, "require_receipt_for_submit"),
              patch.object(supervisor_wake.process_tree, "run_registered_gate", side_effect=run_gate) as gate,
              patch.object(submit, "accept_code", return_value={"report_sha256": digest})):
            res = wake.tick(moment(1), full, drawing_active=pin)
            self.assertEqual(res.get("action"), first_action)
            gate.assert_called_once()
            appended = store.last()
            self.assertEqual(appended["type"], kind)
            expected_at = {
                "rollback": moment(2), "historical_barrier": moment(1),
                "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
            }[scenario]
            self.assertEqual(datetime.fromisoformat(appended["at"]), expected_at)
            self.assertEqual(reads, [True] if post else [])
            if scenario == "same_cutoff_reentry":
                self._assert_hidden_reentry(fixture, wake, kind, gate)

    def _matrix_wake_task_activate(self, scenario):
        fixture = self._reentry_fixture()
        reads, clock_val = [], moment(1)
        def read_clock():
            reads.append(store._owns_lock())
            return clock_val
        store = fixture.store = Ledger(fixture.root, clock_source=read_clock)
        target = test_supervisor_wake.TARGET
        drawing_id, task_id = target.split("/")
        post = scenario in ("rollback", "concurrent_head_advance")
        for kind in ("task.completed", "task.accepted"):
            store.append(kind, ACTOR, {"kind": "task", "id": target, "rev": 1},
                         {"drawing_id": drawing_id, "task_id": task_id}, at=moment(0).isoformat())
        if post:
            self._matrix_activate_foundation(store, at=moment(0), reactivate=drawing_id)
            self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(2)), "mx-head")
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        wake = fixture.service()
        full = store.verified_events()
        pin = supervisor_queue.drawing_facts(full).active
        orig_can = wake.budget.can_dispatch
        advanced = [False]
        def can_with_advance():
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(fixture.root, clock_source=lambda: moment(4)), "mx-conc")
            return orig_can()
        reads.clear()
        with patch.object(wake.budget, "can_dispatch", side_effect=can_with_advance):
            res = wake.tick(moment(1), full, drawing_active=pin)
        self.assertEqual(res.get("action"), "activate_task")
        appended = store.last()
        self.assertEqual(appended["type"], "task.activated")
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual(datetime.fromisoformat(appended["at"]), expected_at)
        self.assertEqual(reads, [True] if post else [])
        if scenario == "same_cutoff_reentry":
            with patch.object(supervisor_wake.process_tree, "run_registered_gate") as gate:
                self._assert_hidden_reentry(fixture, wake, "task.activated", gate)

    def _matrix_wake_start_dispatch(self, scenario):
        reads, clock_val, box = [], moment(1), [None]
        def read_clock():
            if box[0] is not None:
                reads.append(box[0]._owns_lock())
            return clock_val
        root, store, run = self._resident_fixture(activated=(scenario in ("rollback", "concurrent_head_advance")), clock_read=read_clock)
        box[0] = store
        if scenario in ("historical_barrier", "same_cutoff_reentry"):
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
            run = worker.PreparedRun(**(run.__dict__ | {"head_hash": store.last()["hash"]}))
        pool = Mock()
        runner = Mock()
        reads.clear()
        after_conc = [None]
        def wrap_exec(*_args, **_kwargs):
            if scenario == "concurrent_head_advance":
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
                after_conc[0] = (store.path.read_bytes(), store.head_path.read_bytes())
            return runner
        with patch.object(supervisor_wake.supervisor_bundle, "wrap_execute", side_effect=wrap_exec):
            if scenario == "concurrent_head_advance":
                with self.assertRaisesRegex(ValueError, "ledger advanced"):
                    supervisor_wake.start_dispatch(root, store, run, moment(1), pool, lambda: moment(1), runner)
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), after_conc[0])
                pool.submit.assert_not_called()
                self.assertEqual(reads, [])
                return
            active = supervisor_wake.start_dispatch(root, store, run, moment(1), pool, lambda: moment(1), runner)
        rows = [row for row in store.verified_events() if row["object"].get("id") == run.dispatch_id]
        self.assertEqual([row["type"] for row in rows], [dispatch.REQUESTED, dispatch.STARTED])
        expected_at = moment(2) if scenario == "rollback" else moment(1)
        self.assertEqual([datetime.fromisoformat(row["at"]) for row in rows], [expected_at, expected_at])
        self.assertEqual(reads, [True] if scenario == "rollback" else [])
        self.assertEqual(active.started["seq"], rows[1]["seq"])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            pool.reset_mock()
            re_run = worker.PreparedRun(**(run.__dict__ | {"run_dir": root / "run" / "workers" / "r10-reentry"}))
            with patch.object(supervisor_wake.supervisor_bundle, "wrap_execute", return_value=runner):
                with self.assertRaisesRegex(ValueError, "ledger advanced"):
                    supervisor_wake.start_dispatch(root, store, re_run, moment(1), pool, lambda: moment(1), runner)
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
            pool.submit.assert_not_called()

    def _matrix_loop_reconcile(self, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        held, reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        def clock_read():
            locked = bool(held and held[-1]._owns_lock())
            if locked:
                reads.append(locked)
            return moment(1)
        store = Ledger(root, clock_source=lambda: moment(0))
        did, rid = f"D-mx-rec-{scenario}", f"mx-rec-{scenario}"
        runner = {"channel": "fake", "vendor": "offline", "model": "fixture", "run_id": rid}
        obj = {"kind": "dispatch", "id": did}
        store.append(dispatch.REQUESTED, ACTOR, obj, {
            "dispatch_id": did, "kind": "worker", "target": "DRW-0064/T01", "runner": runner,
            "timeout_s": 120, "worker_type": "code", "artifact_kind": "code", "stage": "build",
            "prompt": {"path": "prompt.md", "sha256": "a" * 64}, "fingerprint": "b" * 64,
        }, at=moment(0).isoformat())
        store.append(dispatch.STARTED, ACTOR, obj, {
            "dispatch_id": did, "runner": runner, "prompt_sha256": "a" * 64,
        }, at=moment(0).isoformat())
        if scenario in ("rollback", "concurrent_head_advance"):
            self._matrix_activate_foundation(store, at=moment(2))
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        supervisor_loop.write_inflight_meta(root, did, run_id=rid)
        env_path = root / "run" / "inbox" / f"{rid}.done.json"
        env_path.parent.mkdir(parents=True, exist_ok=True)
        env_path.write_bytes(canonical_bytes({
            "dispatch_id": did, "run_id": rid, "terminal_state": "propose_pending", "duration_s": 60,
            "receipt_path": None, "report_path": None, "suggested_action": "fixture",
        }))
        orig_find = supervisor_loop._find_envelope
        advanced = [False]
        def find_adv(*args, **kwargs):
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return orig_find(*args, **kwargs)
        def run_once():
            with supervisor_loop._pin_dir(root, create=True) as pin:
                return supervisor_loop._reconcile_startup(root, clock_read, pin, supervisor_loop.OpsLog(root), Mock(), Mock())
        with patch.object(Ledger, "locked", track), patch.object(supervisor_loop, "_find_envelope", side_effect=find_adv):
            summary = run_once()
        self.assertEqual(summary.ended_recorded, 1)
        ended = store.last()
        self.assertEqual(ended["type"], dispatch.ENDED)
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual(datetime.fromisoformat(ended["at"]), expected_at)
        self.assertEqual(reads, [True])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            with patch.object(Ledger, "locked", track):
                re = run_once()
            self.assertEqual(re.ended_recorded, 0)
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())

    def _matrix_supervisor_adjudicate(self, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        store = Ledger(root)
        auth = "operator@2026-12-05T10:00+00:00:prd-sign"
        store.record_grant({"object": {"kind": "prd", "id": "PRD-0001", "revision": 1}, "authorization": auth,
                            "reason": "fixture", "expires_at": moment(5).isoformat()}, actor=ACTOR, at=moment(0).isoformat())
        if scenario in ("rollback", "concurrent_head_advance"):
            self._matrix_activate_foundation(store, at=moment(2))
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        (root / "proof.txt").write_text("evidence\n", encoding="utf-8")
        req = supervisor_authority.AuthorityRequest(
            supervisor_authority.ACTION_PRD_SIGN, "supervisor", "fixture", "PRD-0001", "confirm",
            authorization=auth, prd_revision=1,
        )
        env = _bind_supervisor_lease(root, home)
        held, reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        def read_clock():
            reads.append(bool(held and held[-1]._owns_lock()))
            return moment(1)
        cli = supervisor.SupervisorDryRunCli(now_fn=read_clock)
        orig_load = cli._load_verified_review
        advanced = [False]
        def load_adv(*args, **kwargs):
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return orig_load(*args, **kwargs)
        with (patch.object(Ledger, "locked", track),
              patch.object(cli, "_load_verified_review", side_effect=load_adv)):
            res = cli.record_adjudication(root, req, evidence_paths=("proof.txt",), idempotency_key="mx-adj", env=env)
        self.assertTrue(res["ok"])
        committed, = res["committed_events"]
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual(datetime.fromisoformat(committed["at"]), expected_at)
        self.assertEqual(reads, [True])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            reads.clear()
            with patch.object(Ledger, "locked", track):
                re = cli.record_adjudication(root, req, evidence_paths=("proof.txt",), idempotency_key="mx-adj", env=env)
            self.assertTrue(re["replayed"])
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(reads, [])

    def _matrix_seed_converge(self, root, *, scenario, second_k=False):
        store = Ledger(root)
        target = "DRW-0029/T05"
        base = moment(0) - timedelta(minutes=10)
        test_supervisor_converge._write_and_register_drawing(
            root, store, at=base, activate=True, active_task="T05",
        )
        waves = ((0, 1), (2, 3)) if second_k else ((0,), (1,))
        for wave_idx, rounds in enumerate(waves):
            if wave_idx:
                store.append("task.repairing", ACTOR, {"kind": "task", "id": target},
                             {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "fixture"},
                             at=(base + timedelta(minutes=4)).isoformat())
            for r in rounds:
                did = f"D-mx-conv-{r}"
                start = base + timedelta(minutes=1 + r + (4 if wave_idx else 0))
                test_supervisor_converge._append_dispatch_pair(
                    store, dispatch_id=did, run_id=f"mx-conv-{r}", target=target, at=start,
                )
                if second_k:
                    store.append(dispatch.ENDED, ACTOR, {"kind": "dispatch", "id": did}, {
                        "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
                        "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None,
                    }, at=(start + timedelta(seconds=10)).isoformat())
                test_supervisor_converge._append_review_received(
                    store, dispatch_id=did, review_id=f"code:{did}", verdict="fail",
                    counts={"P0": 0, "P1": 1}, findings=[{"id": "F-01", "severity": "P1"}],
                    at=(start + timedelta(seconds=15)),
                )
        if scenario in ("rollback", "concurrent_head_advance"):
            self._matrix_activate_foundation(store, at=moment(0), reactivate="DRW-0029")
            self._matrix_note(Ledger(root, clock_source=lambda: moment(2)), "mx-head")
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        return store, target

    def _matrix_supervisor_converge_guard(self, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        home = Path(self.enterContext(TemporaryDirectory())).resolve()
        grp = [{"channel": "fake", "provider": "p1", "model": "m1", "effort": "high",
                "project": "current", "timeout_s": 120, "priority": 1}]
        home.mkdir(parents=True, exist_ok=True)
        (home / "agents.json").write_text(json.dumps({"defaults": grp, "worker": {"code": grp}}), encoding="utf-8")
        store, _ = self._matrix_seed_converge(root, scenario=scenario, second_k=True)
        held, reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        def read_clock():
            if held and held[-1]._owns_lock():
                reads.append(True)
            return moment(1)
        orig_active = supervisor.supervisor_converge._active_selected_task
        advanced = [False]
        def active_adv(*args, **kwargs):
            res = orig_active(*args, **kwargs)
            if scenario == "concurrent_head_advance" and not advanced[0] and not held:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return res
        with patch.dict(os.environ, {"CODIST_HOME": str(home)}):
            env = test_supervisor_converge._bind_lease_env(root, at=moment(1), session_id="sup-mx-cg")
            with (patch.dict(os.environ, env), patch.object(Ledger, "locked", track),
                  patch.object(supervisor.clock, "utc_now", side_effect=read_clock),
                  patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                  patch.object(supervisor.supervisor_converge, "_active_selected_task", side_effect=active_adv),
                  redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
                rc = supervisor.main(["run", "--max-ticks", "1", "--root", str(root), "--json"])
            self.assertEqual(rc, 0)
            if scenario == "concurrent_head_advance":
                self.assertEqual([e for e in store.verified_events() if e["type"] == "task.blocked"], [])
                self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
                self.assertEqual(len(reads), 1)
                return
            blocked = [e for e in store.verified_events() if e["type"] == "task.blocked"]
            self.assertEqual(len(blocked), 1)
            expected_at = moment(2) if scenario == "rollback" else moment(1)
            self.assertEqual(datetime.fromisoformat(blocked[0]["at"]), expected_at)
            self.assertEqual(reads, [True] if scenario == "rollback" else [])
            if scenario == "same_cutoff_reentry":
                before2 = store.path.read_bytes(), store.head_path.read_bytes()
                reads.clear()
                with (patch.dict(os.environ, env), patch.object(Ledger, "locked", track),
                      patch.object(supervisor.clock, "utc_now", side_effect=read_clock),
                      patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                      redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
                    rc2 = supervisor.main(["run", "--max-ticks", "1", "--root", str(root), "--json"])
                self.assertEqual(rc2, 0)
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before2)
                self.assertEqual(reads, [])

    def _matrix_supervisor_enforce_converge(self, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        store, target = self._matrix_seed_converge(root, scenario=scenario)
        env = test_supervisor_converge._bind_lease_env(root, at=moment(1))
        held, reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        def read_clock():
            reads.append(bool(held and held[-1]._owns_lock()))
            return moment(1)
        cli = supervisor.SupervisorDryRunCli(now_fn=read_clock)
        orig_auth = supervisor.SupervisorLeaseGuard.authorize
        advanced = [False]
        def auth_adv(guard_inst, *args, **kwargs):
            res = orig_auth(guard_inst, *args, **kwargs)
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return res
        with (patch.object(Ledger, "locked", track),
              patch.object(supervisor.SupervisorLeaseGuard, "authorize", auth_adv),
              patch.object(ledger_store.clock, "utc_now", side_effect=read_clock)):
            first = cli.enforce_convergence_gate(root, target=target, env=env, k=1)
        blocked, = first["committed_events"]
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual((blocked["type"], datetime.fromisoformat(blocked["at"])), ("task.blocked", expected_at))
        self.assertEqual(reads, [True])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            wake_before = (root / supervisor_wake.WAKE_PATH).read_bytes()
            reads.clear()
            with patch.object(Ledger, "locked", track), patch.object(ledger_store.clock, "utc_now", side_effect=read_clock):
                replay = cli.enforce_convergence_gate(root, target=target, env=env, k=1)
            self.assertEqual(replay["committed_events"], [])
            self.assertTrue(replay["stop_required"])
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertEqual((root / supervisor_wake.WAKE_PATH).read_bytes(), wake_before)
            self.assertEqual(reads, [True])

    def _matrix_adhoc(self, mode, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        test_supervisor_adhoc._seed_agents(root)
        prompt, _ = test_supervisor_adhoc._seed_prompt(root)
        caller = supervisor_lease.caller_from_env(_bind_supervisor_lease(root, home))
        phase, business_reads, writer_reads, finish_cutoffs = "auth", [], [], []
        post = scenario in ("rollback", "concurrent_head_advance")
        def obs_clock():
            val = {"auth": moment(0), "probe": moment(1), "done": moment(1)}[phase]
            business_reads.append((phase, store._owns_lock(), val))
            return val
        def write_clock():
            writer_reads.append((phase, store._owns_lock()))
            return moment(0) if post else moment(1)
        store = Ledger(root, clock_source=write_clock)
        if post:
            self._matrix_activate_foundation(store, at=moment(2))
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        ran = Mock()
        def probe(_):
            nonlocal phase
            phase = "probe"
            if scenario == "concurrent_head_advance" and mode == "start" and ran.call_count == 0:
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc-start")
            return {"ok": True, "reason": "fixture", "latency_ms": 0}
        def execute(*args):
            nonlocal phase
            ran(*args)
            phase = "done"
            if scenario == "concurrent_head_advance" and mode in ("readonly_end", "write_finalize"):
                Ledger(root, clock_source=lambda: moment(4)).append(
                    "capability.denied", supervisor_lease.VALIDATOR_ACTOR, supervisor_adhoc.ADHOC_OBJ,
                    supervisor_lease.LeaseDenial(
                        supervisor_adhoc.SCOPE_DRIFT, "/adhoc/fixture", "supervisor.fixture",
                        "worker", "fixture", "concurrent unrelated denial",
                    ).ledger_payload(),
                )
            return dispatch.RawResult(0, "fixture complete")
        orig_vp = ledger_time_view.visible_prefix
        def spy_vp(rows, cutoff, **kwargs):
            frame = inspect.currentframe().f_back
            caller_name = frame.f_code.co_qualname if frame else ""
            outer_name = frame.f_back.f_code.co_qualname if (frame and frame.f_back) else ""
            if "_finalize_write_dispatch.<locals>._finish" in (caller_name, outer_name):
                self.assertTrue(store._owns_lock())
                finish_cutoffs.append(cutoff)
            return orig_vp(rows, cutoff, **kwargs)
        service = supervisor_adhoc.AdhocDispatcher(
            root, ledger=store, now_fn=obs_clock, probe_transport=probe, worker_runner=execute,
        )
        readonly = (mode == "readonly_end")
        if not readonly:
            service.pause_drain(caller, now=moment(2) if post else moment(0))
            business_reads.clear()
            writer_reads.clear()
        did = f"D-mx-adhoc-{mode}-{scenario}"
        with patch.object(ledger_time_view, "visible_prefix", spy_vp):
            result = service.dispatch(
                caller, target="adhoc/fixture", prompt_path=prompt, worker_type="requirements",
                artifact_kind=None if readonly else "prd", readonly=readonly, dispatch_id=did,
            )
        rows = [row for row in store.verified_events() if row["object"].get("id") == did]
        self.assertEqual([row["type"] for row in rows], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertTrue(all(locked for _, locked in writer_reads))
        if post:
            self.assertEqual([p for p, locked, _ in business_reads if not locked], [])
            exp_start = moment(4) if (scenario == "concurrent_head_advance" and mode == "start") else moment(2)
            exp_end = moment(4) if scenario == "concurrent_head_advance" else moment(2)
            self.assertEqual([datetime.fromisoformat(r["at"]) for r in rows[:2]], [exp_start, exp_start])
            self.assertEqual(datetime.fromisoformat(rows[2]["at"]), exp_end)
            if not readonly:
                self.assertEqual(finish_cutoffs, [exp_end])
        else:
            self.assertTrue(ledger_time_view.is_at_or_before(rows[0]["at"], rows[1]["at"]))
            self.assertTrue(ledger_time_view.is_at_or_before(rows[1]["at"], rows[2]["at"]))
            self.assertEqual(datetime.fromisoformat(rows[1]["at"]), moment(1))
            self.assertEqual(datetime.fromisoformat(rows[2]["at"]), moment(1))
            if not readonly:
                self.assertEqual(finish_cutoffs, [moment(1)])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            if mode == "write_finalize":
                base_doc = {
                    "schema": supervisor_adhoc.ADHOC_FINALIZE_SCHEMA, "dispatch_id": did, "target": "adhoc/fixture",
                    "worker_type": "requirements", "artifact_kind": "prd", "timeout_s": 120,
                    "prompt_path": prompt, "prompt_sha256": result.prompt_sha256,
                    "runner": {"channel": result.selected_group["channel"], "vendor": result.selected_group["provider"],
                               "model": result.selected_group["model"], "effort": result.selected_group["effort"],
                               "readonly": False, "run_id": result.run_id, "group_id": result.group_id},
                    "before_snap": [{}, {}, {}], "before_len": 1, "before_tail_hash": store.verified_events()[0]["hash"],
                    "start_dt": rows[1]["at"], "allowed_explicit": None, "mod_rules": {}, "before_lines": {},
                    "caller": ["supervisor", "fixture"], "drain": {},
                }
                res_fin = supervisor_adhoc._finalize_write_dispatch(root, store, base_doc, None, at=moment(1), lease_store=service.lease_store)
                self.assertIsNone(res_fin[1])
            else:
                if not readonly:
                    service.confirm(caller, token=result.confirm_token, now=moment(2))
                    service.pause_drain(caller, now=moment(0))
                with self.assertRaisesRegex(supervisor_adhoc.AdhocError, "dispatch_id already exists"):
                    service.dispatch(
                        caller, target="adhoc/fixture", prompt_path=prompt, worker_type="requirements",
                        artifact_kind=None if readonly else "prd", readonly=readonly, dispatch_id=did,
                    )
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
            ran.assert_called_once()

    def _matrix_preview_custom_dispatch(self, scenario):
        fixture = test_supervisor_preview.Preview()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root, store = fixture.root, fixture.store
        drawing_id, target = test_supervisor_preview.DRAWING_ID, test_supervisor_preview.TARGET
        reads = []
        def read_clock():
            reads.append(store._owns_lock())
            return moment(1)
        store._read_clock = read_clock
        if scenario in ("rollback", "concurrent_head_advance"):
            self._matrix_activate_foundation(store, at=moment(2), reactivate=drawing_id)
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        validator = supervisor_preview.CustomDispatchValidator(root)
        deny = validator.required_denylist(drawing_id, now=moment(1))
        orig_val = validator.validate
        advanced = [False]
        def val_adv(*args, **kwargs):
            res = orig_val(*args, **kwargs)
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return res
        did = f"D-mx-prev-{scenario}"
        reads.clear()
        with patch.object(validator, "validate", side_effect=val_adv):
            receipt = validator.custom_dispatch(
                dispatch_id=did, target=target, mode="retry", attempt=2, drawing_id=drawing_id,
                worker_type="code", artifact_kind="code", stage="build", expected_stage="build",
                prompt="fixture retry prompt\n", denylist=deny, runner=dispatch.Runner("local", "fake", "fixture"),
                now=moment(1), ledger=store,
            )
        appended = store.last()
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual((receipt.at, datetime.fromisoformat(appended["at"])), (appended["at"], expected_at))
        self.assertEqual(reads, [True] if scenario in ("rollback", "concurrent_head_advance") else [])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            reads.clear()
            with self.assertRaisesRegex(supervisor_preview.CustomDispatchError, "already exists"):
                validator.custom_dispatch(
                    dispatch_id=did, target=target, mode="retry", attempt=2, drawing_id=drawing_id,
                    worker_type="code", artifact_kind="code", stage="build", expected_stage="build",
                    prompt="fixture retry prompt\n", denylist=deny, runner=dispatch.Runner("local", "fake", "fixture"),
                    now=moment(1), ledger=store,
                )
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(reads, [])

    def _matrix_dispatch_once(self, mode, scenario):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        (root / "prompt.md").write_text("fixture prompt\n", encoding="utf-8")
        (root / "worker").mkdir()
        (root / "worker" / "requirements.json").write_text(json.dumps({"channels": [
            {"vendor": "offline", "model": "fake-worker", "effort": "high", "channel": "local"},
        ]}), encoding="utf-8")
        reads = []
        def read_clock():
            reads.append(store._owns_lock())
            return moment(1)
        store = Ledger(root, clock_source=read_clock)
        post = scenario in ("rollback", "concurrent_head_advance")
        if post:
            self._matrix_activate_foundation(store, at=moment(2))
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        spec = spec_for(root, dispatch_id=f"D-mx-disp-{mode}-{scenario}", target="PRD-0001",
                        worker_type="requirements", artifact_kind="prd", stage="prd")
        probe_calls = []
        def probe(group):
            probe_calls.append(group)
            if scenario == "concurrent_head_advance" and mode in ("request_start", "defer"):
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc-probe")
            return {"ok": mode != "defer", "reason": "fixture", "latency_ms": 0}
        ran = Mock()
        def run_worker(*args):
            ran(*args)
            if scenario == "concurrent_head_advance" and mode == "end":
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc-end")
            return dispatch.RawResult(0, "ok")
        reads.clear()
        res = dispatch.once(
            root, spec=spec, runner=run_worker, probe=probe,
            now=lambda: moment(1).isoformat(), ledger=store, expected_stage="prd",
        )
        rows = [row for row in store.verified_events() if row["object"].get("id") == spec.dispatch_id]
        self.assertTrue(all(reads))
        if mode == "defer":
            self.assertEqual((res.status, [r["type"] for r in rows]), ("deferred", [dispatch.REQUESTED, dispatch.DEFERRED]))
            exp_def = moment(4) if scenario == "concurrent_head_advance" else (moment(2) if post else moment(1))
            self.assertEqual(datetime.fromisoformat(rows[1]["at"]), exp_def)
            self.assertEqual(len(reads), 2 if post else 0)
            ran.assert_not_called()
        else:
            self.assertEqual((res.status, [r["type"] for r in rows]), ("recorded", [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED]))
            exp_start = moment(4) if (scenario == "concurrent_head_advance" and mode == "request_start") else (moment(2) if post else moment(1))
            exp_end = moment(4) if scenario == "concurrent_head_advance" else (moment(2) if post else moment(1))
            self.assertEqual(datetime.fromisoformat(rows[1]["at"]), exp_start)
            self.assertEqual(datetime.fromisoformat(rows[2]["at"]), exp_end)
            self.assertEqual(len(reads), 3 if post else 0)
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            before_probes = len(probe_calls)
            if mode == "defer":
                with self.assertRaisesRegex(dispatch.DispatchError, "尚未完成"):
                    dispatch.once(
                        root, spec=spec, runner=run_worker, probe=probe,
                        now=lambda: moment(1).isoformat(), ledger=store, expected_stage="prd",
                    )
            else:
                re = dispatch.once(
                    root, spec=spec, runner=run_worker, probe=probe,
                    now=lambda: moment(1).isoformat(), ledger=store, expected_stage="prd",
                )
                self.assertEqual(re.status, "duplicate")
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(len(probe_calls), before_probes)
            self.assertEqual(ran.call_count, 0 if mode == "defer" else 1)

    def _matrix_closure_confirm(self, scenario):
        root = test_milestone_close.build_root(self.enterContext(TemporaryDirectory()))
        store = Ledger(root)
        post = scenario in ("rollback", "concurrent_head_advance")
        if post:
            self._matrix_activate_foundation(store, at=moment(2))
        else:
            self._matrix_note(store, "mx-barrier", at=moment(2).isoformat())
        held, locked_reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        def read_clock():
            if held and held[-1]._owns_lock():
                locked_reads.append(True)
            return moment(1)
        orig_ev = closure._run_evidence
        advanced = [False]
        def ev_adv(*args, **kwargs):
            res = orig_ev(*args, **kwargs)
            if scenario == "concurrent_head_advance" and not advanced[0]:
                advanced[0] = True
                self._matrix_note(Ledger(root, clock_source=lambda: moment(4)), "mx-conc")
            return res
        with (patch.object(Ledger, "locked", track),
              patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
              patch.object(closure, "_run_evidence", side_effect=ev_adv),
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
            rc = closure.confirm("M1", root, now=None if post else moment(1).isoformat())
        self.assertEqual(rc, 0)
        closed = store.last()
        expected_at = {
            "rollback": moment(2), "historical_barrier": moment(1),
            "same_cutoff_reentry": moment(1), "concurrent_head_advance": moment(4),
        }[scenario]
        self.assertEqual((closed["type"], datetime.fromisoformat(closed["at"])), ("milestone.closed", expected_at))
        self.assertEqual(locked_reads, [True] if post else [])
        if scenario == "same_cutoff_reentry":
            before = store.path.read_bytes(), store.head_path.read_bytes()
            with (patch.object(Ledger, "locked", track),
                  patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                  redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
                rc2 = closure.confirm("M1", root, now=moment(1).isoformat())
            self.assertEqual(rc2, 0)
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            self.assertFalse((root / supervisor_wake.WAKE_PATH).exists())

    def _matrix_drawing(self, mode, scenario):
        waiver = test_m10_waiver.Waiver()
        self.addCleanup(waiver.doCleanups)
        waiver.setUp()
        _, prd_hash = waiver._write_prd()
        block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
        post = scenario in ("rollback", "concurrent_head_advance")
        t_head = test_m10_waiver.T0 + timedelta(minutes=20)
        t_obs = test_m10_waiver.T0 + timedelta(minutes=15)
        t_adv = test_m10_waiver.T0 + timedelta(minutes=25)
        held, locked_reads = [], []
        orig_lock = Ledger.locked
        @contextmanager
        def track(inst):
            with orig_lock(inst):
                held.append(inst)
                try:
                    yield
                finally:
                    held.pop()
        tick_bump = [0]
        def read_clock():
            val = t_obs + timedelta(seconds=tick_bump[0])
            if held and held[-1]._owns_lock():
                locked_reads.append(val)
                tick_bump[0] += 1
            return val
        if mode == "register":
            cs = test_m10_waiver.cs
            reg_root = Path(self.enterContext(TemporaryDirectory())).resolve()
            reg_prd = cs.seed_project(reg_root)
            reg_block = cs.resign(cs.base_block(reg_prd, drawing_id="DRW-0093", revision=1))
            drw_path = cs.write_candidate(reg_root, reg_block)
            reg_store = Ledger(reg_root)
            if post:
                self._matrix_activate_foundation(reg_store, at=t_head)
            else:
                self._matrix_note(reg_store, "mx-barrier", at=t_head.isoformat())
            orig_parse = drawing.parse_document_bytes
            advanced = [False]
            def parse_adv(*args, **kwargs):
                res = orig_parse(*args, **kwargs)
                if scenario == "concurrent_head_advance" and not advanced[0]:
                    advanced[0] = True
                    self._matrix_note(Ledger(reg_root, clock_source=lambda: t_adv), "mx-conc")
                return res
            with (patch.object(Ledger, "locked", track),
                  patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                  patch.object(drawing, "parse_document_bytes", side_effect=parse_adv)):
                findings = drawing.check_file(drw_path, root=reg_root, register=True)
            self.assertEqual([f for f in findings if f["code"].startswith("E_")], [])
            ev = reg_store.last()
            expected_at = t_adv if scenario == "concurrent_head_advance" else (t_head if post else t_obs)
            self.assertEqual((ev["type"], datetime.fromisoformat(ev["at"])), ("drawing.validated", expected_at))
            self.assertEqual(len(locked_reads), 1)
            if scenario == "same_cutoff_reentry":
                before = reg_store.path.read_bytes(), reg_store.head_path.read_bytes()
                with patch.object(Ledger, "locked", track), patch.object(ledger_store.clock, "utc_now", side_effect=read_clock):
                    drawing.check_file(drw_path, root=reg_root, register=True)
                self.assertEqual((reg_store.path.read_bytes(), reg_store.head_path.read_bytes()), before)
                self.assertFalse((reg_root / supervisor_wake.WAKE_PATH).exists())
            return
        artifact = waiver._register_drawing(block, accept_task=(mode == "close"))
        if mode == "close":
            if post:
                self._matrix_activate_foundation(waiver.ledger, at=t_head)
            else:
                self._matrix_note(waiver.ledger, "mx-barrier", at=t_head.isoformat())
            orig_ledger = drawing.Ledger
            advanced = [False]
            def ledger_adv(*args, **kwargs):
                inst = orig_ledger(*args, **kwargs)
                if scenario == "concurrent_head_advance" and not advanced[0]:
                    advanced[0] = True
                    self._matrix_note(Ledger(waiver.root, clock_source=lambda: t_adv), "mx-conc")
                return inst
            with (patch.object(Ledger, "locked", track),
                  patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                  patch.object(drawing.clock, "utc_now", side_effect=read_clock),
                  patch.object(drawing, "Ledger", side_effect=ledger_adv)):
                closed = drawing.close_drawing(block, waiver.root, reason="mx close", capability_ref="operator@mx:close")
            expected_at = t_adv if scenario == "concurrent_head_advance" else (t_head if post else t_obs)
            self.assertEqual((closed["type"], datetime.fromisoformat(closed["at"])), ("drawing.closed", expected_at))
            self.assertEqual(len(locked_reads), 1)
            if scenario == "same_cutoff_reentry":
                before = waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()
                with (patch.object(Ledger, "locked", track),
                      patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                      patch.object(drawing.clock, "utc_now", side_effect=read_clock)):
                    again = drawing.close_drawing(block, waiver.root, reason="mx close", capability_ref="operator@mx:close")
                self.assertEqual(again["seq"], closed["seq"])
                self.assertEqual((waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()), before)
                self.assertFalse((waiver.root / supervisor_wake.WAKE_PATH).exists())
            return
        finding = waiver._seed_run_debt(block)
        chain = waiver._build_waiver_chain(block, artifact, finding)
        if post:
            self._matrix_activate_foundation(waiver.ledger, at=t_head)
        else:
            self._matrix_note(waiver.ledger, "mx-barrier", at=t_head.isoformat())
        orig_run = drawing._waiver_run
        run_calls = [0]
        def run_adv(*args, **kwargs):
            run_calls[0] += 1
            res = orig_run(*args, **kwargs)
            if scenario == "concurrent_head_advance" and run_calls[0] == 1:
                self._matrix_note(Ledger(waiver.root, clock_source=lambda: t_adv), "mx-conc")
            return res
        before = waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()
        with (patch.object(Ledger, "locked", track),
              patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
              patch.object(drawing.clock, "utc_now", side_effect=read_clock),
              patch.object(drawing, "_waiver_run", side_effect=run_adv)):
            if scenario == "concurrent_head_advance":
                with self.assertRaises(PayloadSchemaError):
                    drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR, block=block)
                self.assertEqual(len(locked_reads), 1)
                self.assertEqual(waiver.ledger.verified_events()[-1]["type"], "note.recorded")
                return
            recorded = drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR, block=block)
        expected_at = t_head if post else t_obs
        self.assertEqual((recorded["type"], datetime.fromisoformat(recorded["at"])), ("evidence.waived", expected_at))
        self.assertEqual(len(locked_reads), 1)
        if scenario == "same_cutoff_reentry":
            before_re = waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()
            before_runs = run_calls[0]
            with (patch.object(Ledger, "locked", track),
                  patch.object(ledger_store.clock, "utc_now", side_effect=read_clock),
                  patch.object(drawing.clock, "utc_now", side_effect=read_clock),
                  patch.object(drawing, "_waiver_run", side_effect=run_adv)):
                again = drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR, block=block)
            self.assertEqual(again["seq"], recorded["seq"])
            self.assertEqual(run_calls[0], before_runs)
            self.assertEqual((waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()), before_re)
            self.assertFalse((waiver.root / supervisor_wake.WAKE_PATH).exists())

    def test_write_paths_share_gate_view_invariants(self):
        scenarios = ("rollback", "historical_barrier", "same_cutoff_reentry", "concurrent_head_advance")
        matrix = (
            ("supervisor_wake", "consume", self._matrix_wake_consume),
            ("supervisor_wake", "silent_reclaim", lambda s: self._matrix_wake_reclaim("silent", s)),
            ("supervisor_wake", "timeout_reclaim", lambda s: self._matrix_wake_reclaim("timeout", s)),
            ("supervisor_wake", "advance_complete", lambda s: self._matrix_wake_advance("task.completed", s)),
            ("supervisor_wake", "advance_review_request", lambda s: self._matrix_wake_advance("review.requested", s)),
            ("supervisor_wake", "advance_accept", lambda s: self._matrix_wake_advance("task.accepted", s)),
            ("supervisor_wake", "task_activate", self._matrix_wake_task_activate),
            ("supervisor_wake", "start_dispatch", self._matrix_wake_start_dispatch),
            ("supervisor_loop", "reconcile_startup", self._matrix_loop_reconcile),
            ("supervisor", "record_adjudication", self._matrix_supervisor_adjudicate),
            ("supervisor", "converge_guard", self._matrix_supervisor_converge_guard),
            ("supervisor", "enforce_convergence_gate", self._matrix_supervisor_enforce_converge),
            ("supervisor_adhoc", "start", lambda s: self._matrix_adhoc("start", s)),
            ("supervisor_adhoc", "readonly_end", lambda s: self._matrix_adhoc("readonly_end", s)),
            ("supervisor_adhoc", "write_finalize", lambda s: self._matrix_adhoc("write_finalize", s)),
            ("supervisor_preview", "custom_dispatch", self._matrix_preview_custom_dispatch),
            ("dispatch", "request_start", lambda s: self._matrix_dispatch_once("request_start", s)),
            ("dispatch", "end", lambda s: self._matrix_dispatch_once("end", s)),
            ("dispatch", "defer", lambda s: self._matrix_dispatch_once("defer", s)),
            ("closure", "confirm", self._matrix_closure_confirm),
            ("drawing", "register", lambda s: self._matrix_drawing("register", s)),
            ("drawing", "close", lambda s: self._matrix_drawing("close", s)),
            ("drawing", "record_waiver", lambda s: self._matrix_drawing("record_waiver", s)),
        )
        self.assertEqual((len({f for f, _, _ in matrix}), len(matrix), len(scenarios)), (8, 23, 4))
        for family, entry, runner in matrix:
            for scenario in scenarios:
                with self.subTest(family=family, entry=entry, scenario=scenario):
                    runner(scenario)

    def test_hidden_facts_never_unblock(self):
        with self.subTest(kind="evidence.waived"):
            waiver = test_m10_waiver.Waiver()
            self.addCleanup(waiver.doCleanups)
            waiver.setUp()
            _, prd_hash = waiver._write_prd()
            block = test_m10_waiver._finalize_block(test_m10_waiver._sample_drawing_block(prd_hash_hex=prd_hash))
            artifact = waiver._register_drawing(block)
            finding = waiver._seed_run_debt(block)
            chain = waiver._build_waiver_chain(block, artifact, finding)
            t_bar = test_m10_waiver.T0 + timedelta(minutes=20)
            t_early = test_m10_waiver.T0 + timedelta(minutes=15)
            waiver.moment = t_early
            self._matrix_note(waiver.ledger, "hf-barrier", at=t_bar.isoformat())
            waived = drawing.record_evidence_waiver(waiver.root, chain["payload"], actor=test_m10_waiver.SUPERVISOR,
                                                    block=block, at=t_early.isoformat())
            before = waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()
            with self.assertRaises(LedgerError) as refused:
                drawing.close_drawing(block, waiver.root, reason="hf", capability_ref=test_m10_waiver.CAP_WAIVE,
                                      waiver_seq=waived["seq"], expected_finding_hash=finding, at=t_early.isoformat())
            self.assertEqual(refused.exception.code, "E_LEDGER_SCHEMA")
            self.assertEqual((waiver.ledger.path.read_bytes(), waiver.ledger.head_path.read_bytes()), before)
            waiver.moment = t_bar
            closed = drawing.close_drawing(block, waiver.root, reason="hf", capability_ref=test_m10_waiver.CAP_WAIVE,
                                           waiver_seq=waived["seq"], expected_finding_hash=finding, at=t_bar.isoformat())
            self.assertEqual(closed["type"], "drawing.closed")

        with self.subTest(kind="drawing.reopened"):
            root = Path(self.enterContext(TemporaryDirectory())).resolve()
            (root / "prompt.md").write_text("fixture prompt\n", encoding="utf-8")
            (root / "worker").mkdir()
            (root / "worker" / "requirements.json").write_text(json.dumps({"channels": [
                {"vendor": "offline", "model": "fake-worker", "effort": "high", "channel": "local"},
            ]}), encoding="utf-8")
            store = Ledger(root)
            drw_obj = {"kind": "drawing", "id": "DRW-0099", "rev": 1}
            fixture_append(store, "drawing.validated", {"role": "validator", "id": "codist.drawing"}, drw_obj, {
                "drawing_id": "DRW-0099", "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
                "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64}, "task_ids": ["T01"], "milestone": "M1",
            }, at=moment(0).isoformat())
            store.append("drawing.activated", ACTOR, drw_obj, {"drawing": {"id": "DRW-0099", "rev": 1}}, at=moment(0).isoformat())
            store.append("drawing.closed", {"role": "validator", "id": "codist.drawing"}, drw_obj, {
                "drawing_id": "DRW-0099", "revision": 1, "drawing_hash": "a" * 64,
                "reason": "closed", "capability_ref": "operator@hf:close", "scope": [], "handover": [],
            }, at=moment(0).isoformat())
            self._matrix_note(store, "hf-barrier", at=moment(2).isoformat())
            store.append("drawing.reopened", ACTOR, drw_obj, {
                "drawing_id": "DRW-0099", "revision": 1,
                "reason": "reopen", "capability_ref": "operator@hf:reopen", "approved_by": "operator", "scope": [],
            }, at=moment(1).isoformat())
            spec = spec_for(root, dispatch_id="D-hf-reopen", target="DRW-0099",
                            drawing_id="DRW-0099", drawing_revision=1,
                            worker_type="requirements", artifact_kind="prd", stage="prd")
            runner = Mock(return_value=dispatch.RawResult(0, "ok"))
            before = store.path.read_bytes(), store.head_path.read_bytes()
            with self.assertRaisesRegex(dispatch.DispatchError, "E_SCOPE_FROZEN"):
                dispatch.once(root, spec=spec, runner=runner, probe=lambda _: {"ok": True},
                              now=lambda: moment(1).isoformat(), ledger=store, expected_stage="prd")
            runner.assert_not_called()
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            ok = dispatch.once(root, spec=spec, runner=runner, probe=lambda _: {"ok": True},
                               now=lambda: moment(2).isoformat(), ledger=store, expected_stage="prd")
            self.assertEqual(ok.status, "recorded")
            runner.assert_called_once()

        with self.subTest(kind="note.closed"):
            fixture = self._reentry_fixture()
            store = fixture.store
            snapshot = store.verified_events()
            risk_obj = {"kind": "note", "id": "hf-risk"}
            risk = store.append("note.recorded", {"role": "worker", "id": "fixture"}, risk_obj,
                                {"note_id": "hf-risk", "kind": "risk", "text": "risk", "affects_current": True},
                                at=moment(1).isoformat())
            self._matrix_note(store, "hf-barrier", at=moment(2).isoformat())
            store.append("note.closed", ACTOR, risk_obj,
                         {"note_seq": risk["seq"], "reason": "resolved", "disposition": "resolved"},
                         at=moment(1).isoformat())
            wake = fixture.service()
            before = store.path.read_bytes(), store.head_path.read_bytes()
            with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "relevant ledger drift"):
                wake._task_event("task.activated", "DRW-0001/T02", moment(1), snapshot)
            self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
            wake._task_event("task.activated", "DRW-0001/T02", moment(2), snapshot)
            self.assertEqual(store.last()["type"], "task.activated")

        with self.subTest(kind="grant.issued"):
            root = Path(self.enterContext(TemporaryDirectory())).resolve()
            home = self.enterContext(TemporaryDirectory())
            self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
            store = Ledger(root)
            auth = "operator@2026-12-05T10:00+00:00:hf-grant"
            self._matrix_note(store, "hf-barrier", at=moment(2).isoformat())
            store.record_grant({"object": {"kind": "prd", "id": "PRD-0001", "revision": 1}, "authorization": auth,
                                "reason": "fixture", "expires_at": moment(5).isoformat()},
                               actor=ACTOR, at=moment(1).isoformat())
            (root / "proof.txt").write_text("evidence\n", encoding="utf-8")
            req = supervisor_authority.AuthorityRequest(
                supervisor_authority.ACTION_PRD_SIGN, "supervisor", "fixture", "PRD-0001", "confirm",
                authorization=auth, prd_revision=1,
            )
            env = _bind_supervisor_lease(root, home)
            cli = supervisor.SupervisorDryRunCli()
            denied = cli.record_adjudication(root, req, now=moment(1), evidence_paths=("proof.txt",),
                                             idempotency_key="hf-early", env=env)
            self.assertFalse(denied["allowed"])
            approved = cli.record_adjudication(root, req, now=moment(2), evidence_paths=("proof.txt",),
                                               idempotency_key="hf-later", env=env)
            self.assertTrue(approved["allowed"])

    def test_every_ledger_write_site_is_registered(self):
        sites = _ledger_source_sites(_LEDGER_WRITER_NAMES)
        self.assertEqual((len(sites), sites.total()), (55, 61))
        self.assertEqual(sites, _registered_sites(_LEDGER_WRITE_SITES))

    def test_event_time_sources_are_registered(self):
        sites = _ledger_source_sites(_LEDGER_TIME_PARSERS, time_parser=True)
        self.assertEqual((len(sites), sites.total()), (99, 100))
        self.assertEqual(sites, _registered_sites(_LEDGER_TIME_SITES))

    def test_all_recovery_paths_share_visible_prefix(self):
        rows = self._inverted_history()
        original_bytes = self.ledger.path.read_bytes()
        resident = SimpleNamespace(root=self.root, active=None, budget=SimpleNamespace(
            read=lambda: SimpleNamespace(active=None)))
        runtime = supervisor._QueueRuntime(self.root)
        recorder = supervisor_authority.AdjudicationRecorder()
        request = supervisor_authority.AuthorityRequest(
            supervisor_authority.ACTION_EDIT_FILE, "supervisor", "fixture", SOURCE, "offline replay",
            edit_paths=(SOURCE,))

        for cutoff, expected in ((moment(1), [1]), (moment(2), [1, 2, 3])):
            with self.subTest(cutoff=cutoff):
                with patch.object(supervisor_reconcile, "find_orphans", wraps=supervisor_reconcile.find_orphans) as cold_fold:
                    summary = supervisor_loop._reconcile_startup(self.root, lambda: cutoff, None, None, None, None)
                self.assertEqual(summary, supervisor_reconcile.ReconcileSummary(0, 0, 0, 0, ()))
                cold_fold.assert_called_once()
                runtime.facts(cutoff)
                with patch.object(supervisor_reconcile, "fold_dispatch_states",
                                  wraps=supervisor_reconcile.fold_dispatch_states) as resident_fold:
                    self.assertIsNone(supervisor_wake.WakeService._tick(resident, cutoff, rows, None))
                resident_fold.assert_called_once()
                with patch.object(supervisor_authority, "_derive_snapshot",
                                  wraps=supervisor_authority._derive_snapshot) as ruling_fold:
                    ruling = recorder.plan(request, events=rows, now=cutoff)
                    self.assertEqual(recorder.snapshot_from_events(rows, now=cutoff), ruling.snapshot)
                self.assertEqual(ruling.snapshot.ledger_seq, expected[-1])
                self.assertEqual(ruling_fold.call_count, 2)
                for prefix in (cold_fold.call_args.args[0], runtime.events, resident_fold.call_args.args[0],
                               *(call.args[0] for call in ruling_fold.call_args_list)):
                    self.assertEqual([event["seq"] for event in prefix], expected)
                    self.assertEqual(canonical_bytes(prefix), canonical_bytes(rows[:len(expected)]))
        self.assertEqual(self.ledger.path.read_bytes(), original_bytes)
        self._assert_full_replay_bytes()
        self._assert_foreign_task_does_not_advance_commit()

    def _assert_full_replay_bytes(self):
        active = {"kind": "drawing", "id": "DRW-0001", "rev": 1}
        closed = {**active, "id": "DRW-0002"}
        validator = {**ACTOR, "role": "validator"}
        drawing = {
            "schema": "codist/drawing@7", "drawing_id": active["id"], "revision": 1, "milestone": "M10C",
            "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
            "tasks": [{"task_id": "T01", "title": "Accepted"}, {"task_id": "T02", "title": "Current"}],
        }
        path = self.root / "drawings" / "DRW-0001.md"
        path.parent.mkdir()
        path.write_text(f"```codist-drawing\n{json.dumps(drawing)}\n```\n", encoding="utf-8")
        fixture_append(self.ledger, "drawing.validated", validator, active, {
            "drawing_id": active["id"], "revision": 1, "prd": drawing["prd"], "milestone": "M10C",
            "drawing_hash": drawing_hash(drawing), "json_hash": "b" * 64, "task_ids": ["T01", "T02"],
        }, at=moment(2).isoformat())
        self.ledger.append("drawing.activated", ACTOR, active, {"drawing": {"id": active["id"], "rev": 1}},
                           at=moment(0).isoformat())
        self.ledger.append("task.accepted", ACTOR, {"kind": "task", "id": "DRW-0001/T01"},
                           {"task_id": "T01"}, at=moment(0).isoformat())
        self.ledger.append("task.activated", ACTOR, {"kind": "task", "id": "DRW-0001/T02"},
                           {"task_id": "T02"}, at=moment(0).isoformat())
        close = self.ledger.append("drawing.closed", validator, closed, {
            "drawing_id": closed["id"], "revision": 1, "drawing_hash": "c" * 64,
            "reason": "fixture close", "capability_ref": "fixture", "scope": [], "handover": [],
        }, at=moment(0).isoformat())
        history = self.ledger.verified_events()
        before = self.ledger.path.read_bytes()
        visible = ledger_time_view.visible_prefix(history, moment(2))
        original = json.loads(ledger_view._project_tier(self.root, 1, history, history, now=moment(2)))
        replayed = json.loads(ledger_view.build_tier(self.root, 1, now=moment(2)))
        self.assertEqual(replayed["active_drawing"], {"id": "DRW-0001", "rev": 1})
        self.assertEqual(replayed["current_task"], {"id": "T02", "state": "current", "goal": "Current", "attempt": 0})
        for key in ("active_drawing", "current_task"):
            self.assertEqual(canonical_bytes(replayed[key]), canonical_bytes(original[key]))
        accepted = next_tool._accepted_tasks(visible)
        self.assertEqual(accepted, ["DRW-0001/T01"])
        self.assertEqual(canonical_bytes(accepted), canonical_bytes(next_tool._accepted_tasks(history)))
        summary = closure._drawing_summary(visible)
        self.assertEqual(summary["verified"], [{"drawing_id": "DRW-0002", "revision": 1,
                                               "close_seq": close["seq"], "basis": {"kind": "accepted_task"}}])
        self.assertEqual(canonical_bytes(summary), PRE_T01_CLOSURE)
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def _assert_foreign_task_does_not_advance_commit(self):
        # DRW-0063 F-01: the future bare task belongs to the foreign drawing.
        at = moment(1)
        later = at + timedelta(seconds=30)
        target = "DRW-0001/T01"
        rows = []

        def add(kind, payload, *, obj=None, stamp=at, actor=ACTOR):
            row = {"seq": len(rows) + 1, "type": kind, "at": stamp.isoformat(),
                   "payload": payload, "actor": actor, "object": obj or {}}
            rows.append(row)
            return row

        drawing_ids = ("DRW-0001", "DRW-0002")
        for drawing_id in drawing_ids:
            add("drawing.validated", {"drawing_id": drawing_id, "revision": 1, "drawing_hash": "0" * 64},
                actor={**ACTOR, "role": "validator"})
        for drawing_id in drawing_ids:
            add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 1}})
        foreign = add("task.activated", {"task_id": "T01"}, obj={"kind": "task", "id": "T01"}, stamp=later)
        add("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}})
        runner = {"run_id": "offline", "channel": "fake"}
        dispatch = {"dispatch_id": "D-offline", "runner": runner}
        requested = add("dispatch.requested", {**dispatch, "kind": "worker", "target": target})
        add("dispatch.started", dispatch)
        ended = add("dispatch.ended", {"dispatch_id": "D-offline", "outcome": "returned", "exit_code": 0,
                                      "excerpt": {"terminal_state": "propose_pending",
                                                  "envelope_path": "run/inbox/offline.done.json",
                                                  "envelope_sha256": "0" * 64}})
        early = supervisor_resume.aware_events_up_to(rows, at)
        self.assertEqual(early, rows[:foreign["seq"] - 1])
        context = deferred_resume.DrawingContext()
        for event in early:
            context.record(event)
        registration = context.task_registration(foreign["object"], foreign["payload"])
        self.assertIsNotNone(registration)
        self.assertEqual(registration.registration["drawing_id"], "DRW-0002")
        self.assertEqual(supervisor_resume.terminal_commit_time(rows, at), at)
        self.assertEqual(supervisor_resume.terminal_commit_time(rows, at, target), at)
        self.assertEqual(supervisor_resume.terminal_commit_time(rows, later, target), later)
        self.assertIsNone(projection.terminal_attempt(early, target))
        self.assertEqual(supervisor_resume.aware_events_up_to(rows, later), rows)
        self.assertIsNone(projection.terminal_attempt(rows, target))
        pin = DrawingPin("DRW-0001", 1, "0" * 64)
        for prefix in (early, rows):
            disposition = supervisor_resume.fold_terminal_disposition(prefix, requested=requested, ended=ended, pin=pin)
            self.assertEqual(disposition.state, supervisor_resume.Disposition.PAUSED)
            self.assertIsNone(disposition.proposal_id)
