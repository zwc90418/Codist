"""门禁一致性策略权威（DRW-0058/T01 D-01）：受理钉 basis 与收口历史/当前两栏判定。

本模块是 domain 层纯函数：不读盘、不写事件、不取墙钟、不依赖 service/io/cli。
- **A1 受理钉规则版本**：``task.accepted.basis`` 固定六键形状构造与校验，畸形/未知策略报 ``E_LEDGER_SCHEMA``；
  历史回放允许 ``legacy@1`` 与 ``gate-consistency@2``，新受理只允许钉入 ``CURRENT_POLICY_ID`` 并绑定已验证图纸任务红探针。
- **A2 收口按 policy_id 两栏判定**：维护 ``legacy@1`` 与 ``gate-consistency@2`` 纯函数映射，
  未知 ``policy_id`` 按 fail-closed 抛 ``E_FIELD_OUT_OF_RANGE``，委托唯一 L1 权威并列输出「历史」与「当前」两栏。
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from types import MappingProxyType
from typing import Any

from . import gate_pairing_core
from .flow_model import FIELD_OUT_OF_RANGE

LEGACY_POLICY_ID, CURRENT_POLICY_ID = gate_pairing_core.LEGACY_POLICY_ID, gate_pairing_core.CURRENT_POLICY_ID
POLICY_IDS, BASIS_KEYS = gate_pairing_core.POLICY_IDS, gate_pairing_core.BASIS_KEYS
E_LEDGER_SCHEMA, E_FIELD_OUT_OF_RANGE, E_MILESTONE_NOT_READY = "E_LEDGER_SCHEMA", FIELD_OUT_OF_RANGE, "E_MILESTONE_NOT_READY"
TWO_COLUMNS_SCHEMA = "codist/policy-columns@1"

_UNSET: Any = object()
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_DRW_ID, _TASK_ID, _QUAL_TASK = re.compile(r"DRW-[0-9]+\Z"), re.compile(r"T[0-9]+\Z"), re.compile(r"(DRW-[0-9]+)/(T[0-9]+)\Z")


class PolicyError(ValueError):
    """领域策略拒绝：携带已登记闭集拒绝码，不靠文案猜状态（R6）。"""

    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(f"{code}: {detail}")


def _text(value: Any) -> str: return value.strip() if isinstance(value, str) else ""
def _is_int(value: Any) -> bool: return type(value) is int
def _is_hex64(value: Any) -> bool: return type(value) is str and _HEX64.fullmatch(value) is not None
def _gap(subject: str, detail: str) -> dict[str, Any]:
    return {"level": "L1", "gap": True, "code": E_MILESTONE_NOT_READY, "subject": subject, "detail": detail}
def _flipped(subject: str, expect: Any, actual: int, pair_id: str | None, policy_id: str,
             detail: str, **extra: Any) -> dict[str, Any]:
    return {"level": "L1", "gap": False, "red_control_flipped": True, "subject": subject,
            "expect": expect, "actual": actual, "pair_id": pair_id, "policy_id": policy_id, "detail": detail, **extra}


def acceptance_basis_violations(basis: Any) -> list[str]:
    """校验 ``task.accepted.basis`` 六键形状、类型、64 位摘要与策略闭集；空列表即合法。"""
    if type(basis) is not dict: return ["basis 必须是 JSON 对象"]
    problems: list[str] = []
    if missing := sorted(BASIS_KEYS - basis.keys()): problems.append(f"basis 缺必填键 {missing}")
    if unknown := sorted(basis.keys() - BASIS_KEYS, key=repr): problems.append(f"basis 出现未登记键 {unknown}")
    if "policy_id" in basis and (type(basis["policy_id"]) is not str or basis["policy_id"] not in POLICY_IDS):
        problems.append(f"basis.policy_id 必须是 {sorted(POLICY_IDS)} 之一，实际 {basis['policy_id']!r}")
    if "drawing_rev" in basis and (not _is_int(basis["drawing_rev"]) or basis["drawing_rev"] < 1):
        problems.append("basis.drawing_rev 必须是 ≥1 的整数")
    for field in ("drawing_hash", "receipt_sha256"):
        if field in basis and not _is_hex64(basis[field]): problems.append(f"basis.{field} 必须是 64 位小写十六进制字符串")
    if "dispatch_id" in basis and (type(basis["dispatch_id"]) is not str or not basis["dispatch_id"].strip()):
        problems.append("basis.dispatch_id 必须是非空字符串")
    if "red_refs" in basis:
        refs = basis["red_refs"]
        if type(refs) is not list: problems.append("basis.red_refs 必须是字符串数组")
        elif any(type(ref) is not str or not ref.strip() for ref in refs): problems.append("basis.red_refs 每项必须是非空字符串")
        elif len(set(refs)) != len(refs): problems.append("basis.red_refs 不允许重复项")
    return problems


def validate_acceptance_basis(basis: Any) -> dict[str, Any]:
    """校验 ``task.accepted.basis``（历史回放允许全部已知策略），畸形报 ``E_LEDGER_SCHEMA``。"""
    if problems := acceptance_basis_violations(basis):
        raise PolicyError(E_LEDGER_SCHEMA, f"task.accepted.basis 不合法：{'；'.join(problems)}")
    return {**basis, "red_refs": list(basis["red_refs"])}


def build_acceptance_basis(
    *, drawing_rev: int, drawing_hash: str, dispatch_id: str, receipt_sha256: str,
    red_refs: Sequence[str] = (), policy_id: str = CURRENT_POLICY_ID,
) -> dict[str, Any]:
    """构造并校验 ``task.accepted.basis``，默认钉入 ``CURRENT_POLICY_ID``。"""
    if isinstance(red_refs, (str, bytes)) or not isinstance(red_refs, Sequence):
        raise PolicyError(E_LEDGER_SCHEMA, "task.accepted.basis 不合法：basis.red_refs 必须是字符串数组")
    refs = list(red_refs)
    return validate_acceptance_basis({
        "policy_id": policy_id, "drawing_rev": drawing_rev, "drawing_hash": drawing_hash,
        "dispatch_id": dispatch_id, "receipt_sha256": receipt_sha256,
        "red_refs": sorted(refs) if all(type(ref) is str for ref in refs) else refs,
    })


def task_accepted_payload(
    task_id: str, *, drawing_id: str | None = None, review_id: str | None = None,
    capability_ref: str | None = None, reason: str | None = None, basis: Any = _UNSET,
) -> dict[str, Any]:
    """构造 ``task.accepted`` payload；未传 ``basis`` 保留历史形态，显式传空或畸形一律报 ``E_LEDGER_SCHEMA``。"""
    if type(task_id) is not str or not task_id.strip():
        raise PolicyError(E_LEDGER_SCHEMA, "task.accepted.task_id 必须是非空字符串")
    payload: dict[str, Any] = {"task_id": task_id}
    for key, value in (("drawing_id", drawing_id), ("review_id", review_id), ("capability_ref", capability_ref), ("reason", reason)):
        if value is not None:
            if type(value) is not str or not value.strip():
                raise PolicyError(E_LEDGER_SCHEMA, f"task.accepted.{key} 必须是非空字符串")
            payload[key] = value
    if basis is not _UNSET:
        payload["basis"] = validate_acceptance_basis(dict(basis) if isinstance(basis, Mapping) else basis)
    return payload


def extract_red_refs(task_block: Mapping[str, Any]) -> list[str]:
    """从图纸任务块提取红探针（非永久负例的修前红步骤）id 清单（升序去重）。"""
    refs: set[str] = set()
    for step in task_block.get("steps") or ():
        run = step.get("run") if isinstance(step, Mapping) else None
        if not isinstance(run, Mapping) or not (run_id := _text(run.get("id"))) or _text(run.get("expect_code")):
            continue
        if step.get("intent") == "red" or (_is_int(expect := run.get("expect_exit")) and expect != 0):
            refs.add(run_id)
    return sorted(refs)


def latest_validated_drawing(events: Iterable[Mapping[str, Any]], drawing_id: str) -> Mapping[str, Any] | None:
    """定位指定图纸的有效 ``drawing.validated``；若已激活版本缺验证事件则 fail-closed 返回 ``None``。"""
    if not drawing_id: return None
    activated_rev, by_rev = None, {}
    for event in events:
        if not isinstance(event, Mapping) or not isinstance(payload := event.get("payload"), Mapping): continue
        etype = event.get("type")
        if etype == "drawing.activated" and isinstance(d := payload.get("drawing"), Mapping):
            if d.get("id") == drawing_id and _is_int(d.get("rev")): activated_rev = d["rev"]
        elif etype == "drawing.validated" and payload.get("drawing_id") == drawing_id and _is_int(rev := payload.get("revision")):
            by_rev[rev] = event
    return by_rev.get(activated_rev) if activated_rev is not None else (by_rev[max(by_rev)] if by_rev else None)

def _verified_task_red_refs(
    drawing_block: Mapping[str, Any] | None, drawing_hash_fn: Callable[[Mapping[str, Any]], str] | None,
    *, drawing_id: str, revision: int, expected_hash: str, task_id: str,
) -> list[str]:
    if not isinstance(drawing_block, Mapping) or not callable(drawing_hash_fn):
        raise PolicyError(E_LEDGER_SCHEMA, f"缺少与已验证事件匹配的图纸正文：{drawing_id} rev{revision}")
    if drawing_block.get("drawing_id") != drawing_id or drawing_block.get("revision") != revision or drawing_hash_fn(drawing_block) != expected_hash:
        raise PolicyError(E_LEDGER_SCHEMA, f"图纸正文版本或哈希与已验证事件不匹配：{drawing_id} rev{revision}")
    task_block = next((t for t in (drawing_block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == task_id), None)
    if task_block is None: raise PolicyError(E_LEDGER_SCHEMA, f"图纸 {drawing_id} rev{revision} 中缺少任务 {task_id}")
    return extract_red_refs(task_block)

def _has_drawing_lifecycle(events: Iterable[Mapping[str, Any]], drawing_id: str) -> bool:
    return bool(drawing_id) and any(
        isinstance(e, Mapping) and isinstance(p := e.get("payload"), Mapping) and (
            (e.get("type") == "drawing.validated" and p.get("drawing_id") == drawing_id)
            or (e.get("type") == "drawing.activated" and isinstance(d := p.get("drawing"), Mapping) and d.get("id") == drawing_id)
        ) for e in events
    )


def resolve_acceptance_basis(
    submission: Mapping[str, Any], events: Iterable[Mapping[str, Any]], *,
    task: str, dispatch_id: str, receipt_sha256: str,
    drawing_block: Mapping[str, Any] | None = None,
    drawing_hash_fn: Callable[[Mapping[str, Any]], str] | None = None,
) -> dict[str, Any] | None:
    """为新代码受理构造或核验 ``basis``；新受理只允许 ``CURRENT_POLICY_ID`` 且必须对齐已验证图纸任务红探针。"""
    event_list = list(events)
    drawing_id, _, task_id = task.partition("/")
    validated = latest_validated_drawing(event_list, drawing_id)
    if validated is None:
        if any(key in submission for key in ("basis", "policy_id", "red_refs")) or _has_drawing_lifecycle(event_list, drawing_id):
            raise PolicyError(E_LEDGER_SCHEMA, f"缺少 {drawing_id or task} 当前激活版本的已验证 drawing.validated 事件")
        return None
    vpayload = validated["payload"]
    rev, expected_hash = vpayload["revision"], vpayload["drawing_hash"]
    if not task_id or task_id not in (vpayload.get("task_ids") or ()):
        raise PolicyError(E_LEDGER_SCHEMA, f"任务 {task_id!r} 不在已验证图纸 {drawing_id} rev{rev} 的 task_ids 中")
    expected_refs = _verified_task_red_refs(drawing_block, drawing_hash_fn, drawing_id=drawing_id, revision=rev, expected_hash=expected_hash, task_id=task_id)
    expected = build_acceptance_basis(drawing_rev=rev, drawing_hash=expected_hash, dispatch_id=dispatch_id, receipt_sha256=receipt_sha256, red_refs=expected_refs, policy_id=CURRENT_POLICY_ID)
    if (policy_id := submission.get("policy_id", CURRENT_POLICY_ID)) != CURRENT_POLICY_ID:
        raise PolicyError(E_LEDGER_SCHEMA, f"新受理必须钉入当前策略 {CURRENT_POLICY_ID}，禁止 {policy_id!r}")
    if "red_refs" in submission:
        built = build_acceptance_basis(drawing_rev=rev, drawing_hash=expected_hash, dispatch_id=dispatch_id, receipt_sha256=receipt_sha256, red_refs=submission["red_refs"], policy_id=CURRENT_POLICY_ID)
        if built["red_refs"] != expected_refs:
            raise PolicyError(E_LEDGER_SCHEMA, f"red_refs {built['red_refs']!r} 与任务 {task} 红探针 {expected_refs!r} 不一致")
    if "basis" in submission:
        basis = validate_acceptance_basis(submission["basis"])
        if basis["policy_id"] != CURRENT_POLICY_ID:
            raise PolicyError(E_LEDGER_SCHEMA, f"新受理必须钉入当前策略 {CURRENT_POLICY_ID}，禁止 {basis['policy_id']!r}")
        if {**basis, "red_refs": sorted(basis["red_refs"])} != expected:
            raise PolicyError(E_LEDGER_SCHEMA, "task.accepted.basis 与当前派发、收据或已验证图纸任务红探针不匹配")
    return expected


def _drawing_id(value: Any) -> str | None: return value if type(value) is str and _DRW_ID.fullmatch(value) is not None else None
def _split_task_coord(value: Any) -> tuple[str | None, str] | None:
    if type(value) is not str: return None
    return (m.group(1), m.group(2)) if (m := _QUAL_TASK.fullmatch(value)) is not None else ((None, value) if _TASK_ID.fullmatch(value) is not None else None)
def _accepted_task_key(event: Mapping[str, Any]) -> str | None:
    """规范化 ``task.accepted`` 坐标并核对 object 与 payload 归属；冲突、畸形或无归属一律返回 ``None``。"""
    payload = event.get("payload")
    if not isinstance(payload, Mapping) or (p_coord := _split_task_coord(payload.get("task_id"))) is None: return None
    owners, task_id = ([p_coord[0]] if p_coord[0] is not None else []), p_coord[1]
    if "drawing_id" in payload:
        if (drw := _drawing_id(payload.get("drawing_id"))) is None: return None
        owners.append(drw)
    if "object" in event:
        obj = event.get("object")
        if not isinstance(obj, Mapping): return None
        revs = [obj[k] for k in ("rev", "revision") if k in obj]
        if any(not _is_int(r) or r < 1 for r in revs) or len(set(revs)) > 1: return None
        if revs and isinstance(payload.get("basis"), Mapping) and _is_int(b_rev := payload["basis"].get("drawing_rev")) and revs[0] != b_rev: return None
        kind = obj.get("kind")
        if kind == "task":
            if (o_coord := _split_task_coord(obj.get("id"))) is None or o_coord[1] != task_id: return None
            if o_coord[0] is not None: owners.append(o_coord[0])
        elif kind == "drawing":
            if (o_drw := _drawing_id(obj.get("id"))) is None: return None
            owners.append(o_drw)
        else: return None
    return f"{owners[0]}/{task_id}" if len(set(owners)) == 1 else None
def extract_task_bases(events: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any] | None]:
    """从已验证事件流提取各已受理任务的最新 ``task.accepted.basis``（坐标规范化并核对归属，畸形 basis 或冲突不入表；历史无 basis 记 ``None``）。"""
    bases: dict[str, dict[str, Any] | None] = {}
    for event in events:
        if not isinstance(event, Mapping) or event.get("type") != "task.accepted" or (key := _accepted_task_key(event)) is None: continue
        payload = event["payload"]
        if "basis" in payload:
            raw_basis = payload["basis"]
            if not isinstance(raw_basis, Mapping) or acceptance_basis_violations(dict(raw_basis)): continue
            bases[key] = dict(raw_basis)
        else: bases[key] = None
    return bases


def _result_clean_zero(res: Any) -> bool:
    return (isinstance(res, Mapping) and _is_int(res.get("actual_exit")) and res.get("actual_exit") == 0
            and not res.get("assertions_compromised") and not res.get("isolation_violation") and not res.get("self_skipped"))


def _exact_green_pair(item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    cmd = _text(item.get("cmd"))
    return next((o for o in evidence if o is not item and _text(o.get("cmd")) == cmd and o.get("expect_exit") == 0), None)


def _historical_basis_evidence(
    item: Mapping[str, Any], *, subject: str, actual: int, basis: Mapping[str, Any] | None,
    task_results: Mapping[str, Any] | None, drawing_rev: Any, drawing_hash: Any,
) -> dict[str, Any] | None:
    """定位可核验的历史受理依据（仅限有效 ``legacy@1`` 六键 basis、同版同哈希、命中 ``red_refs`` 且具干净退出 0 记录，不授予红绿配对）。"""
    if not _is_int(actual) or actual != 0 or not isinstance(basis, Mapping) or acceptance_basis_violations(dict(basis)): return None
    if basis["policy_id"] != LEGACY_POLICY_ID or not _is_int(drawing_rev) or basis["drawing_rev"] != drawing_rev: return None
    if not _is_hex64(drawing_hash) or basis["drawing_hash"] != drawing_hash: return None
    if not (ev_id := _text(item.get("id"))) or ev_id not in basis["red_refs"]: return None
    if not isinstance(task_results, Mapping) or not _result_clean_zero(task_results.get(subject)): return None
    return {"policy_id": LEGACY_POLICY_ID, "drawing_rev": drawing_rev, "drawing_hash": drawing_hash,
            "dispatch_id": basis["dispatch_id"], "receipt_sha256": basis["receipt_sha256"], "red_ref": ev_id}


def _expect_code_gap(subject: str, actual: int, expected_code: str) -> dict[str, Any]:
    return _gap(subject, f"{subject} 声明了 expect_code={expected_code!r}，但实际退出 {actual}（无拒绝码）；声明码的负例不能用红转绿配对跳过码校验")


def _eval_legacy_red_flip(
    item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *,
    subject: str, actual: int, basis: Mapping[str, Any] | None = None,
    task_results: Mapping[str, Any] | None = None, drawing_rev: Any = None, drawing_hash: Any = None, **_extra: Any,
) -> dict[str, Any]:
    expect = item.get("expect_exit")
    if expected_code := _text(item.get("expect_code")):
        return _expect_code_gap(subject, actual, expected_code)
    if not _is_int(actual) or actual != 0 or not isinstance(task_results, Mapping) or not _result_clean_zero(task_results.get(subject)):
        return _gap(subject, f"{subject} 缺少干净的退出 0 执行记录（或结果受损），不能按红转绿放行")
    if (pair := _exact_green_pair(item, evidence)) is not None:
        pid = _text(pair.get("id"))
        pair_key = f"{subject.rsplit('/', 1)[0]}/{pid}" if "/" in subject else pid
        if not _result_clean_zero(task_results.get(pair_key)):
            return _gap(subject, f"{subject} 的配对绿灯 {pid} 缺少干净的退出 0 执行记录，不能按红转绿放行")
        return _flipped(subject, expect, actual, pid, LEGACY_POLICY_ID, f"红转绿控制：修前 expect={expect}、修后实际 {actual}；配对绿灯 {pid}")
    if (hist_basis := _historical_basis_evidence(
        item, subject=subject, actual=actual, basis=basis, task_results=task_results,
        drawing_rev=drawing_rev, drawing_hash=drawing_hash,
    )) is not None:
        return {
            "level": "L1", "gap": False, "red_control_flipped": False, "subject": subject,
            "expect": expect, "actual": actual, "pair_id": None, "policy_id": LEGACY_POLICY_ID,
            "historical_basis": hist_basis,
            "detail": (f"历史受理依据说明（{LEGACY_POLICY_ID}，未授予红绿配对）：修前 expect={expect}、修后实际 {actual}；"
                       f"依据 dispatch={hist_basis['dispatch_id']} receipt={hist_basis['receipt_sha256'][:12]} "
                       f"rev={drawing_rev} red_ref={hist_basis['red_ref']}"),
        }
    return _gap(subject, f"{subject} 实际退出 {actual}，期望 {expect}；且本任务没有同命令的绿灯配对")


def _eval_current_red_flip(
    item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *,
    subject: str, actual: int, basis: Mapping[str, Any] | None = None,
    task_results: Mapping[str, Any] | None = None, drawing_rev: Any = None, drawing_hash: Any = None,
    task: Mapping[str, Any] | None = None, red_evidence: Mapping[str, Any] | None = None,
    consumed_red: set[tuple[str, ...]] | None = None, consumed_green: set[tuple[str, ...]] | None = None,
    reserved_red_execs: Iterable[str] | None = None,
) -> dict[str, Any]:
    if task is None:
        parts = subject.split("/") if isinstance(subject, str) else []
        task = {"drawing": parts[0] if len(parts) >= 3 else "", "task": parts[1] if len(parts) >= 3 else "", "drawing_rev": drawing_rev, "drawing_hash": drawing_hash}
    return gate_pairing_core.pair_red_green(
        item, evidence, task=task, subject=subject, actual=actual, basis=basis, task_results=task_results,
        red_evidence=red_evidence, consumed_red=consumed_red, consumed_green=consumed_green,
        reserved_red_execs=tuple(reserved_red_execs) if reserved_red_execs is not None else None,
    )

RedFlipJudge = Callable[..., dict[str, Any]]
POLICY_JUDGES: Mapping[str, RedFlipJudge] = MappingProxyType({LEGACY_POLICY_ID: _eval_legacy_red_flip, CURRENT_POLICY_ID: _eval_current_red_flip})

def resolve_policy(policy_id: Any) -> RedFlipJudge:
    """按 ``policy_id`` 取纯判定函数；未知策略按 fail-closed 抛 ``E_FIELD_OUT_OF_RANGE``。"""
    if type(policy_id) is not str or policy_id not in POLICY_JUDGES:
        raise PolicyError(E_FIELD_OUT_OF_RANGE, f"未知收口策略 policy_id={policy_id!r}；仅支持 {sorted(POLICY_JUDGES)}")
    return POLICY_JUDGES[policy_id]

def evaluate_red_flip(
    policy_id: Any, item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *,
    subject: str, actual: int, basis: Mapping[str, Any] | None = None,
    task_results: Mapping[str, Any] | None = None, drawing_rev: Any = None, drawing_hash: Any = None, **extra: Any,
) -> dict[str, Any]:
    """按指定 ``policy_id`` 判定红探针修后转绿（当前策略与正式 L1 共用 ``gate_pairing_core`` 单一权威）。"""
    return resolve_policy(policy_id)(item, evidence, subject=subject, actual=actual, basis=basis, task_results=task_results, drawing_rev=drawing_rev, drawing_hash=drawing_hash, **extra)

def _task_gap_count(gaps: Sequence[Mapping[str, Any]], label: str) -> int:
    return sum(1 for item in gaps if (subj := _text(item.get("subject"))) == label or subj.startswith(f"{label}/"))


def evaluate_two_columns(
    inputs: Mapping[str, Any], results: Mapping[str, Any], *,
    evaluate_l1: Callable[..., list[dict[str, Any]]],
    task_bases: Mapping[str, Mapping[str, Any] | None] | None = None,
    extra_l1_findings: Sequence[Mapping[str, Any]] = (),
    normalize: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """委托唯一 L1 权威在同一份输入与执行结果上并列产出「历史」与「当前」两栏判定。"""
    if not callable(evaluate_l1): raise PolicyError(E_FIELD_OUT_OF_RANGE, "evaluate_two_columns 需要显式注入唯一 L1 判定函数")
    bases = dict(task_bases or {})
    task_rows = [t for t in (inputs.get("tasks") or ()) if isinstance(t, Mapping)]
    labels = sorted({f"{_text(t.get('drawing'))}/{_text(t.get('task'))}" for t in task_rows})
    historical_policies: dict[str, str] = {}
    for label, basis in sorted(bases.items()):
        if basis is None: historical_policies[label] = LEGACY_POLICY_ID
        else:
            if isinstance(basis, Mapping) and "policy_id" in basis: resolve_policy(basis["policy_id"])
            bases[label] = validate_acceptance_basis(dict(basis) if isinstance(basis, Mapping) else basis)
            historical_policies[label] = bases[label]["policy_id"]
    accepted_inputs = {**inputs, "tasks": [t for t in task_rows if f"{_text(t.get('drawing'))}/{_text(t.get('task'))}" in bases]}
    norm = (lambda row: dict(row)) if normalize is None else normalize
    extra = [norm(dict(r)) for r in extra_l1_findings]
    sort_key = lambda i: (str(i.get("level")), 0 if i.get("gap") else 1, str(i.get("subject")), str(i.get("detail")))
    hist_findings = sorted([*(norm(r) for r in evaluate_l1(accepted_inputs, results, policy_id=LEGACY_POLICY_ID, task_policies=historical_policies, task_bases=bases)), *extra], key=sort_key)
    curr_findings = sorted([*(norm(r) for r in evaluate_l1(inputs, results, policy_id=CURRENT_POLICY_ID, task_policies={k: CURRENT_POLICY_ID for k in labels}, task_bases=bases)), *extra], key=sort_key)
    hist_gaps, curr_gaps = [i for i in hist_findings if i.get("gap")], [i for i in curr_findings if i.get("gap")]
    unaccepted = [k for k in labels if k not in bases]
    hist_tasks = [
        {"task": k, "accepted": True, "policy_id": historical_policies[k], "basis_pinned": bases[k] is not None,
         "status": "pass" if (g := _task_gap_count(hist_gaps, k)) == 0 else "gap", "ok": g == 0, "gap_count": g}
        if k in bases else
        {"task": k, "accepted": False, "policy_id": None, "basis_pinned": False, "status": "unaccepted", "ok": None, "gap_count": 0}
        for k in labels
    ]
    curr_tasks = [{"task": k, "policy_id": CURRENT_POLICY_ID, "ok": (g := _task_gap_count(curr_gaps, k)) == 0, "gap_count": g} for k in labels]
    return {
        "schema": TWO_COLUMNS_SCHEMA, "legacy_policy_id": LEGACY_POLICY_ID, "current_policy_id": CURRENT_POLICY_ID,
        "historical": {"label": "历史", "ok": (not hist_gaps) and (not unaccepted), "gap_count": len(hist_gaps), "gaps": hist_gaps,
                       "findings": hist_findings, "red_control_flipped": [i for i in hist_findings if i.get("red_control_flipped")],
                       "historical_basis_matches": [i for i in hist_findings if i.get("historical_basis")],
                       "tasks": hist_tasks, "unaccepted_tasks": unaccepted},
        "current": {"label": "当前", "policy_id": CURRENT_POLICY_ID, "ok": not curr_gaps, "gap_count": len(curr_gaps), "gaps": curr_gaps,
                    "findings": curr_findings, "red_control_flipped": [i for i in curr_findings if i.get("red_control_flipped")], "tasks": curr_tasks},
        "divergent_tasks": [h["task"] for h, c in zip(hist_tasks, curr_tasks) if h["accepted"] and h["ok"] != c["ok"]],
    }


def format_two_columns(columns: Mapping[str, Any]) -> list[str]:
    """把历史/当前两栏格式化为可读文本行，供 ``closure`` CLI 文本报告输出。"""
    hist, curr = columns.get("historical") or {}, columns.get("current") or {}
    curr_policy, unacc = columns.get("current_policy_id") or CURRENT_POLICY_ID, hist.get("unaccepted_tasks") or []
    h_summary = "通过" if hist.get("ok") else (f"未受理({len(unacc)})" if unacc and not hist.get("gap_count") else "缺口")
    lines = [f"策略两栏：历史（按受理策略）{h_summary}（缺口 {hist.get('gap_count', 0)}） | 当前（{curr_policy}）{'通过' if curr.get('ok') else '缺口'}（缺口 {curr.get('gap_count', 0)}）"]
    curr_by_task = {row.get("task"): row for row in (curr.get("tasks") or ()) if isinstance(row, Mapping)}
    for row in hist.get("tasks") or ():
        if not isinstance(row, Mapping): continue
        task, crow = row.get("task"), curr_by_task.get(row.get("task"), {})
        c_state = "通过" if crow.get("ok") else f"缺口({crow.get('gap_count', 0)})"
        if not row.get("accepted", True):
            lines.append(f"- [两栏] {task}: 历史(未受理)=不适用 / 当前({crow.get('policy_id', curr_policy)})={c_state}")
        else:
            h_state = "通过" if row.get("ok") else f"缺口({row.get('gap_count', 0)})"
            diff = " [差异]" if row.get("ok") != crow.get("ok") else ""
            lines.append(f"- [两栏] {task}: 历史({row.get('policy_id')})={h_state} / 当前({crow.get('policy_id', curr_policy)})={c_state}{diff}")
    return lines
