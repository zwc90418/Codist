"""评审三轴：``type`` × ``mode`` × ``stage`` 由机器从注册事实与账本算出（REQ-128 / T08）。

**一处判定**（``review_model#axes`` / ``#check_axes``）：报告声明的 ``mode`` /
``stage`` 只被核对、不被采纳；机器值从注册表、计划与账本既有事实派生，不读墙钟、
不写盘、不新增事件类型。code 的 delta 由调用方显式绑定的前报确定。
"""

from __future__ import annotations

import json, os, posixpath, re
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from . import plan_inputs, review_inputs, review_schema, review_store
from .ledger_store import Ledger

#: ``mode`` / ``stage`` 闭集只在 :mod:`codist.review_schema` 定义一次。
MODES = review_schema.MODES
STAGES = review_schema.STAGES

#: 本模块会返回的拒绝码（都已在既有码表里登记）。
CODES = frozenset({
    "E_FIELD_MISSING",
    "E_FIELD_OUT_OF_RANGE",
    "E_REVIEW_RECORD_STALE",
    "E_SEGMENT_TAMPERED",
    "E_TYPE_MISMATCH",
})

#: 评审 type → 制品 kind（``milestones`` 的制品是单文件计划；``code`` 无注册表）。
_KIND_BY_TYPE = {
    "prd": "prd", "arch": "arch", "drawing": "drawing", "milestones": "milestones",
    "code": "code",
}
#: 已确认计划 id 与候选草案 id（候选与确认门同口径，旧计划回读仍用 PLAN）。
PLAN_ID = "PLAN"
MILESTONES_ID = "MILESTONES"
#: 从工作稿/快照路径里认出 ``(kind, id, rev?)``。
_ARTIFACT_NAME = re.compile(
    r"(?P<prefix>PRD|ARCH|DRW)-(?P<digits>[0-9]{4,})(?:\.rev(?P<rev>[0-9]+))?\.(?:md|json)\Z"
)
#: 每个前缀只对应一种 kind：``prd/`` 里的 ARCH 不会被当成 PRD。
_PREFIX_KIND = {"PRD": "prd", "ARCH": "arch", "DRW": "drawing"}
#: 表示“已开工”的既有任务事件（不新增事件类型）。
_TASK_EVENTS = (
    "task.activated",
    "task.completed",
    "task.accepted",
    "task.repairing",
    "task.blocked",
    "task.unblocked",
    "task.skipped",
    "task.resumed",
)


class AxisError(Exception):
    """三轴算不出来（注册表/账本读不了，或 artifact 认不出 id）。

    ``code`` 必须是已登记的拒绝码；调用方（:func:`check_axes`）原样转成 finding，
    不把异常抛给 CLI，也**不**退化成“默认 baseline”。
    """

    def __init__(self, code: str, message: str, *, path: str = "/axes") -> None:
        if code not in CODES:
            raise ValueError(f"review_model 不许返回未登记的码：{code}")
        self.code = code
        self.path = path
        self.detail = message
        super().__init__(message)


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return review_schema.finding(code, path, message)


def _is_confirmed_plan(artifact: Any, root: str | Path | None = None) -> bool:
    if not isinstance(artifact, str): return False
    norm = posixpath.normpath(artifact.replace("\\", "/")).lstrip("/")
    return os.path.normcase(norm) == os.path.normcase(review_store.PLAN_LABEL) or (root is not None and (Path(root) / norm).exists() and (Path(root) / review_store.PLAN_LABEL).exists() and os.path.samefile(Path(root) / norm, Path(root) / review_store.PLAN_LABEL))


def milestone_candidate_from_revisions(revisions: Iterable[int]) -> tuple[str, int]:
    """共享里程碑候选身份解析器：从已验证版本集推导（MILESTONES + 最大版 + 1）。"""
    vals = [r for r in revisions if isinstance(r, int) and not isinstance(r, bool) and r >= 1]
    return MILESTONES_ID, max(vals, default=0) + 1


def milestone_candidate(events: Iterable[Mapping[str, Any]]) -> tuple[str, int]:
    """从账本事件推导里程碑候选身份（与确认门同口径）。"""
    revisions: list[int] = []
    for event in events:
        if not isinstance(event, Mapping) or event.get("type") != "milestones.confirmed":
            continue
        obj = event.get("object")
        rev = obj.get("rev") if isinstance(obj, Mapping) else None
        if isinstance(rev, int) and not isinstance(rev, bool) and rev >= 1:
            revisions.append(rev)
    return milestone_candidate_from_revisions(revisions)


def _milestone_target(root: str | Path, artifact: Any, revisions: list[int] | None = None) -> tuple[str, list[int], int, str]:
    """已确认计划保持 PLAN/最大版（不改旧报告回读）；候选草案共用下一版解析器。"""
    revisions = _registered_revisions(root, "milestones", PLAN_ID) if revisions is None else list(revisions)
    if _is_confirmed_plan(artifact, root):
        return PLAN_ID, revisions, (max(revisions) if revisions else 1), "milestones"
    aid, nxt = milestone_candidate_from_revisions(revisions)
    return aid, revisions, nxt, "milestones-candidate"


def identify(artifact_type: Any, artifact: Any, *, root: str | Path | None = None) -> tuple[str, str, int | None] | None:
    """从 ``--artifact`` 路径认出 ``(kind, id, rev)``；认不出返回 ``None``。"""
    kind = _KIND_BY_TYPE.get(artifact_type)
    if kind is None or not isinstance(artifact, str) or not artifact.strip():
        return None
    if kind == "milestones":
        return kind, (PLAN_ID if _is_confirmed_plan(artifact, root) else MILESTONES_ID), None
    if kind == "code":
        # 代码评审对象没有注册版本轴：id 取文件 stem，rev 固定 1（baseline）。
        # 认不出 stem 时退回 ``unknown``，不把空 id 写进报告。
        name = artifact.replace("\\", "/").rsplit("/", 1)[-1]
        stem = name.rsplit(".", 1)[0] or name
        return kind, stem or "unknown", 1
    name = artifact.replace("\\", "/").rsplit("/", 1)[-1]
    match = _ARTIFACT_NAME.fullmatch(name)
    if match is None:
        return None
    if _PREFIX_KIND[match.group("prefix")] != kind:
        return None
    revision = int(match.group("rev")) if match.group("rev") is not None else None
    return kind, f"{match.group('prefix')}-{match.group('digits')}", revision


def _fallback_id(artifact: Any) -> str:
    """认不出 ``<ID>-<digits>`` 时的稳定标签：取文件名 stem，不用空串。

    它只是报告里的**标签**：``review_store`` 按真实 id 形状判，读不到已注册字节
    就拒——所以这个回落值不会把未注册工作稿洗成已注册制品。
    """
    if not isinstance(artifact, str) or not artifact.strip():
        return "unknown"
    name = artifact.replace("\\", "/").rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0]
    return stem or "unknown"


def _registered_revisions(root: str | Path, kind: str, artifact_id: str) -> list[int]:
    """该制品已注册的 revision 集合（稳定升序）；注册表读不了就拒。"""
    try:
        return review_store.registered_revisions(root, kind, artifact_id)
    except review_store.StoreError as exc:
        raise AxisError(
            exc.code,
            f"{kind} 注册表读不了（{exc.detail}）："
            "算不出有没有上一版，不能把 delta 当成默认值",
            path="/registry",
        ) from exc


#: 工作稿机器块里的 id 字段（三种制品各一个）；与注册表的 id 键同名。
_DECLARED_ID = {"prd": "prd_id", "arch": "arch_id", "drawing": "drawing_id"}


def _machine_block(kind: str, artifact: str, text: str) -> dict[str, Any] | None:
    """读工作稿里的机器块；读不到/解析不出返回 ``None``（调用方按“声明不可读”）。"""
    if Path(artifact).suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        for key in ("machine", "block"):
            nested = data.get(key)
            if isinstance(nested, dict):
                return nested
        return data
    if kind == "drawing":
        from .drawing_parse import parse_document
    elif kind == "prd":
        from .prd_parse import parse_document
    elif kind == "arch":
        from .arch_schema import parse as parse_document
    else:
        return None
    block, _findings = parse_document(text)
    return block if isinstance(block, dict) else None


def _draft_block(root: str | Path, kind: str, artifact: str) -> dict[str, Any] | None:
    try:
        text = review_inputs.read_draft_text(root, artifact)
    except (OSError, UnicodeError):
        return None
    return _machine_block(kind, artifact, text)


def _declared_revision(
    root: str | Path, kind: str, artifact_id: str, artifact: str,
    *, block: Mapping[str, Any] | None = None,
) -> int | None:
    """工作稿机器块声明的 ``revision``；读不到、id 不符或版本非法都返回 ``None``。"""
    blk = block if block is not None else _draft_block(root, kind, artifact)
    if blk is None or blk.get(_DECLARED_ID[kind]) != artifact_id:
        return None
    revision = blk.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return None
    return revision


def _draft_hash(
    root: str | Path, kind: str, artifact: str, *, block: Mapping[str, Any] | None = None,
) -> str | None:
    """工作稿内容哈希（与注册表同一口径）；算不出来返回 ``None``。"""
    blk = block if block is not None else _draft_block(root, kind, artifact)
    if blk is None:
        return None
    if kind == "drawing":
        if blk.get("schema") == "codist/drawing-json@1":
            return None
        from .declarations import drawing_hash

        return drawing_hash({key: value for key, value in blk.items() if key != "drawing_hash"})
    if kind == "prd":
        from .canonical import prd_hash

        return prd_hash(dict(blk))
    if kind == "arch":
        from .arch_schema import content_digest

        return content_digest(dict(blk))
    return None


def _registered_hash(
    root: str | Path, kind: str, artifact_id: str, revision: int
) -> str:
    """已注册版本的内容哈希；读不到就拒（不能把“核不了”当成“内容一致”）。"""
    try:
        return review_store.registered_content_hash(root, kind, artifact_id, revision)
    except review_store.StoreError as exc:
        raise AxisError(
            exc.code,
            f"{kind} {artifact_id} rev{revision} 已注册，但注册内容哈希读不到（{exc.detail}）",
            path="/input/artifact/rev",
        ) from exc


def _reject_rewritten(
    root: str | Path, kind: str, artifact_id: str, artifact: str, revision: int,
    *, block: Mapping[str, Any] | None = None, content_hash: str | None = None,
    registered_hash: Callable[[str, str, int], str] | None = None,
) -> None:
    """声明版本已注册且工作稿内容不同 → 拒；不许静默当成下一版。"""
    if registered_hash is not None:
        registered = registered_hash(kind, artifact_id, revision)
    elif content_hash is not None:
        registered = review_store.registered_content_hash_from_facts(root, kind, artifact_id, revision)
    else:
        registered = _registered_hash(root, kind, artifact_id, revision)
    draft = content_hash if content_hash is not None else _draft_hash(root, kind, artifact, block=block)
    if draft is None:
        raise AxisError(
            "E_FIELD_MISSING",
            f"{kind} {artifact_id} 声明 revision={revision} 且该版本已注册，但工作稿内容哈希算不出来",
            path="/input/artifact/rev",
        )
    if draft != registered:
        raise AxisError(
            "E_REVIEW_RECORD_STALE",
            f"目标版本冲突：{kind} {artifact_id} 声明 revision={revision}，该版本已注册"
            f"（注册哈希 {registered}），工作稿哈希 {draft}——评审对象是已注册版本的改动副本，必须先升 revision 再评审",
            path="/input/artifact/rev",
        )


def _resolve_target(
    root: str | Path, kind: str, artifact_id: str, revision: int | None,
    artifact: str, revisions: list[int], *, block: Mapping[str, Any] | None = None,
    content_hash: str | None = None, registered_hash: Callable[[str, str, int], str] | None = None,
) -> tuple[int, str, int | None]:
    """评审目标版本与定位来源；传入 ``block`` 时只用已读块并交叉核对路径/ID/声明版。"""
    if block is not None and kind in _DECLARED_ID:
        if block.get(_DECLARED_ID[kind]) != artifact_id:
            raise AxisError(
                "E_REVIEW_RECORD_STALE",
                f"{kind} 机器块 {_DECLARED_ID[kind]}={block.get(_DECLARED_ID[kind])!r} 与路径 {artifact_id!r} 不一致",
                path="/input/artifact/id",
            )
        blk_rev = block.get("revision")
        if not isinstance(blk_rev, int) or isinstance(blk_rev, bool) or blk_rev < 1:
            raise AxisError("E_FIELD_MISSING", f"{kind} {artifact_id} 机器块缺合法 revision", path="/input/artifact/rev")
        if revision is not None:
            if blk_rev != revision:
                raise AxisError(
                    "E_REVIEW_RECORD_STALE",
                    f"{kind} {artifact_id} 块内 revision={blk_rev} 与路径版本 rev{revision} 不一致",
                    path="/input/artifact/rev",
                )
            if revision in revisions:
                _reject_rewritten(root, kind, artifact_id, artifact, revision, block=block, content_hash=content_hash, registered_hash=registered_hash)
            return revision, "snapshot", blk_rev
        if blk_rev in revisions:
            _reject_rewritten(root, kind, artifact_id, artifact, blk_rev, block=block, content_hash=content_hash, registered_hash=registered_hash)
        return blk_rev, "declared", blk_rev
    if revision is not None:
        return revision, "snapshot", None
    declared = _declared_revision(root, kind, artifact_id, artifact)
    if declared is None:
        return (max(revisions) + 1 if revisions else 1), "fallback-next", None
    if declared in revisions:
        _reject_rewritten(root, kind, artifact_id, artifact, declared, content_hash=content_hash, registered_hash=registered_hash)
    return declared, "declared", declared


def _events(root: str | Path) -> list[dict[str, Any]]:
    """已校验的账本事件；没有账本返回空表，账本坏了按 ``E_SEGMENT_TAMPERED`` 拒。"""
    try:
        return Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise AxisError(
            "E_SEGMENT_TAMPERED",
            f"账本不可读/不可验证（{type(exc).__name__}: {exc}）：stage 是账本事实的函数",
            path="/ledger",
        ) from exc


def _plan_milestone_ids(root: str | Path) -> list[str]:
    """计划的里程碑顺序；文件缺失/坏掉返回空表（stage 回落到账本事实）。"""
    try:
        data = plan_inputs.read_milestone_json(root)
    except (OSError, ValueError, UnicodeError):
        return []
    rows = data.get("milestones") if isinstance(data, dict) else None
    return [
        row["id"] for row in (rows or [])
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    ]


def previous_revisions(root: str | Path, artifact_type: str, artifact: str) -> list[int]:
    """该制品在评审目标版本之前已注册的 revision（升序）；无上一版返回 ``[]``。"""
    if artifact_type not in review_schema.TYPES:
        raise AxisError("E_FIELD_OUT_OF_RANGE", f"未知 type {artifact_type!r}")
    if artifact_type == "code":
        return []
    if artifact_type == "milestones":
        _aid, revisions, target, _source = _milestone_target(root, artifact)
        return [item for item in revisions if item < target]
    ident = identify(artifact_type, artifact, root=root)
    if ident is None:
        return []
    kind, artifact_id, revision = ident
    revisions = _registered_revisions(root, kind, artifact_id)
    target, _source, _declared = _resolve_target(
        root, kind, artifact_id, revision, artifact, revisions
    )
    return [item for item in revisions if item < target]


def target_revision(root: str | Path, artifact_type: str, artifact: str) -> int:
    """评审目标版本：快照取路径 rev，工作稿取声明版本，里程碑候选取确认门下一版。"""
    if artifact_type == "code":
        return 1
    if artifact_type == "milestones":
        return _milestone_target(root, artifact)[2]
    ident = identify(artifact_type, artifact, root=root)
    if ident is None:
        return 1
    kind, artifact_id, revision = ident
    if revision is not None:
        return revision
    revisions = _registered_revisions(root, kind, artifact_id)
    target, _source, _declared = _resolve_target(
        root, kind, artifact_id, revision, artifact, revisions
    )
    return target


def _scoped_drawings(
    artifact_type: str, artifact: str, validated: list[dict[str, Any]]
) -> set[str]:
    """stage 的任务/收口只看与本次评审相关的图纸；非图纸评审看全部已出图。"""
    if artifact_type == "drawing":
        ident = identify(artifact_type, artifact)
        if ident is not None:
            return {ident[1]}
    return {
        payload["drawing_id"] for payload in validated
        if isinstance(payload.get("drawing_id"), str)
    }


def _payload(event: Mapping[str, Any]) -> dict[str, Any]:
    payload = event.get("payload")
    return payload if isinstance(payload, dict) else {}


def stage_from_events(events: list[dict[str, Any]], artifact_type: str, artifact: str) -> str:
    """下游推进到哪：闭集六档，全部从同一份已验事件视图读。"""
    if not any(event.get("type") == "arch.registered" for event in events):
        return "无架构"
    if not any(event.get("type") == "milestones.confirmed" for event in events):
        return "架构完成"
    validated = [
        _payload(event) for event in events if event.get("type") == "drawing.validated"
    ]
    if not validated:
        return "里程碑已确认"
    scoped = _scoped_drawings(artifact_type, artifact, validated)
    # 先认已有收口：账本里可能没有 task.* 事件（本仓真实账本就没有），但
    # milestone.closed / drawing.closed 本身就是“已开工并完工”的事实。
    strict_scope = artifact_type == "drawing"
    closed_seq, reopened_seq = _closure(events, scoped, validated, strict_scope)
    if closed_seq >= 0 and closed_seq > reopened_seq:
        return "已完工"
    # 图纸评审只认**能归属到本图纸**的进度：没有 drawing_id 的任务事件不解释成
    # “匹配全部”；其它 type 是全局阶段，无归属事件仍算推进。
    # 收口过就说明已经施工过：后来的重开撤销“完工”，但不抹掉“已开工”。
    started = closed_seq >= 0
    if not started:
        for event in events:
            if event.get("type") not in _TASK_EVENTS:
                continue
            drawing_id = _payload(event).get("drawing_id")
            if drawing_id is None:
                if strict_scope:
                    continue
                started = True
                break
            if drawing_id in scoped:
                started = True
                break
    if not started:
        return "已出图未开工"
    return "已开工"


def stage(root: str | Path, artifact_type: str, artifact: str) -> str:
    """适配入口：读一次账本，再走 :func:`stage_from_events`（同一份视图）。"""
    return stage_from_events(_events(root), artifact_type, artifact)


def _closure(
    events: list[dict[str, Any]],
    scoped: set[str],
    validated: list[dict[str, Any]],
    strict_scope: bool,
) -> tuple[int, int]:
    """按事件顺序折叠“收口 / 重开”，返回 ``(最后收口 seq, 最后重开 seq)``。

    图纸评审只接受**归属得上**的收口：``milestone.closed`` 的 id 必须出现在被评
    图纸的 ``drawing.validated.milestone`` 里；归属不上时按“未完工”处理（更严），
    不把别的里程碑收口算成本图纸的完工。``drawing.reopened`` 会撤销此前的收口，
    “收口 → 重开 → 再收口”以最后一次收口为准。
    """
    scoped_milestones = {
        payload["milestone"] for payload in validated
        if isinstance(payload.get("milestone"), str)
        and payload.get("drawing_id") in scoped
    }
    closed_seq = -1
    reopened_seq = -1
    for event in events:
        kind = event.get("type")
        payload = _payload(event)
        seq = event.get("seq") if isinstance(event.get("seq"), int) else -1
        if kind == "milestone.closed":
            attributable = (
                payload.get("milestone_id") in scoped_milestones
                if strict_scope
                else (not scoped_milestones or payload.get("milestone_id") in scoped_milestones)
            )
            if attributable:
                closed_seq = max(closed_seq, seq)
        elif kind == "drawing.closed" and payload.get("drawing_id") in scoped:
            closed_seq = max(closed_seq, seq)
        elif kind == "drawing.reopened" and payload.get("drawing_id") in scoped:
            reopened_seq = max(reopened_seq, seq)
    return closed_seq, reopened_seq


def _axes_core(
    root: str | Path, artifact_type: str, artifact: str,
    *, prior_report: Any = None, block: Mapping[str, Any] | None = None,
    content_hash: str | None = None, plan_milestones: Sequence[str] | None = None, registered_hash: Callable[[str, str, int], str] | None = None,
    events: list[dict[str, Any]] | None = None, registered_revisions: Sequence[int] | None = None,
) -> dict[str, Any]:
    if artifact_type not in review_schema.TYPES:
        raise AxisError(
            "E_FIELD_OUT_OF_RANGE", f"未知 type {artifact_type!r}：闭集是 {review_schema.TYPES}",
        )
    ident = identify(artifact_type, artifact, root=root)
    if artifact_type == "code":
        if prior_report is not None and not (isinstance(prior_report, Mapping)
                and isinstance(prior_report.get("report_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", prior_report["report_sha256"])
                and isinstance(prior_report.get("round"), int) and not isinstance(prior_report["round"], bool) and prior_report["round"] >= 2):
            raise AxisError("E_FIELD_OUT_OF_RANGE", "code delta 需要前报 sha256 和第二轮或之后的轮次", path="/prior-review")
        kind, artifact_id, revisions = "code", _fallback_id(artifact), []
        resolved, source, declared = 1, "code", None
    elif artifact_type == "milestones":
        kind, revision, declared = "milestones", None, None
        artifact_id, revisions, resolved, source = _milestone_target(root, artifact, list(registered_revisions) if registered_revisions is not None else None)
    else:
        if ident is None and block is not None:
            raise AxisError("E_REVIEW_RECORD_STALE", f"无法从路径 {artifact!r} 识别 {artifact_type} 身份", path="/input/artifact")
        kind, artifact_id, revision = (
            ident if ident is not None else (artifact_type, _fallback_id(artifact), None)
        )
        if ident is None:
            revisions, resolved, source, declared = [], 1, "fallback", None
        else:
            revisions = _registered_revisions(root, kind, artifact_id) if registered_revisions is None else list(registered_revisions)
            resolved, source, declared = _resolve_target(
                root, kind, artifact_id, revision, artifact, revisions, block=block,
                content_hash=content_hash, registered_hash=registered_hash,
            )
    previous = [item for item in revisions if item < resolved]
    events = _events(root) if events is None else events
    counts: dict[str, int] = {}
    for event in events:
        if isinstance(name := event.get("type"), str):
            counts[name] = counts.get(name, 0) + 1
    return {
        "type": artifact_type,
        "mode": "delta" if previous or (artifact_type == "code" and prior_report is not None) else "baseline",
        **({"prior_report_sha256": prior_report["report_sha256"], "round": prior_report["round"]} if artifact_type == "code" and prior_report is not None else {}),
        "stage": stage_from_events(events, artifact_type, artifact),
        "kind": kind, "artifact_id": artifact_id, "revision": resolved,
        "revision_source": source, "declared_revision": declared, "previous_revisions": previous,
        "evidence": {
            "registered_revisions": revisions, "revision_source": source, "declared_revision": declared,
            "ledger_event_types": sorted(counts), "ledger_event_counts": counts,
            "plan_milestones": list(plan_milestones) if plan_milestones is not None else _plan_milestone_ids(root),
        },
    }


def axes(root: str | Path, type: str, artifact: str, *, prior_report: Any = None) -> dict[str, Any]:
    """机器算出的三轴（``type`` / ``mode`` / ``stage``）与推导证据。"""
    return _axes_core(root, type, artifact, prior_report=prior_report)


def candidate_axes(
    root: str | Path, artifact_type: str, artifact: str,
    *, block: Mapping[str, Any] | None = None, prior_report: Any = None,
    content_hash: str | None = None, plan_milestones: Sequence[str] | None = None, registered_hash: Callable[[str, str, int], str] | None = None,
    events: list[dict[str, Any]] | None = None, registered_revisions: Sequence[int] | None = None,
) -> dict[str, Any]:
    """单次读取候选的机器三轴解析：复用已读机器块与已验哈希/计划/事件视图，绝不二次读盘。"""
    return _axes_core(root, artifact_type, artifact, prior_report=prior_report, block=block, content_hash=content_hash, plan_milestones=plan_milestones, events=events, registered_revisions=registered_revisions, registered_hash=registered_hash)


def check_axes(root: str | Path, type: str, artifact: str, declared: Any, *,
               prior_report: Any = None) -> list[dict[str, str]]:
    """核对报告声明的 ``type`` / ``mode`` / ``stage`` 与机器值；报告只被比较、不被采纳。"""
    artifact_type = type
    if not isinstance(declared, Mapping):
        return [_finding(
            "E_TYPE_MISMATCH", "/report",
            f"报告声明必须是对象（含 type/mode/stage），实际 {declared.__class__.__name__}",
        )]
    try:
        machine = axes(root, artifact_type, artifact, prior_report=prior_report)
    except AxisError as exc:
        return [_finding(exc.code, exc.path, exc.detail)]
    problems: list[dict[str, str]] = []
    if "type" in declared and declared["type"] != artifact_type:
        problems.append(_finding(
            "E_TYPE_MISMATCH", "/type",
            f"报告 type={declared['type']!r} 与被评 type={artifact_type!r} 不一致",
        ))
    mode = declared.get("mode")
    if mode is None or mode == "":
        problems.append(_finding(
            "E_FIELD_MISSING", "/mode",
            f"缺 mode：三轴由机器从注册事实算出（本次 {machine['mode']!r}），报告必须声明",
        ))
    elif mode not in MODES:
        problems.append(_finding(
            "E_FIELD_OUT_OF_RANGE", "/mode",
            f"mode 必须是 {'|'.join(MODES)} 之一，实际 {mode!r}",
        ))
    elif mode != machine["mode"]:
        if mode == "delta" and not machine["previous_revisions"]:
            problems.append(_finding(
                "E_FIELD_OUT_OF_RANGE", "/mode",
                "声明 mode=delta，但机器算出没有上一版：首版必须是 baseline，"
                "不许用「大重构」绕开 baseline 判定（AC-153/c1）",
            ))
        else:
            problems.append(_finding(
                "E_FIELD_OUT_OF_RANGE", "/mode",
                f"mode 声明 {mode!r} 与机器值 {machine['mode']!r} 不符："
                f"已注册上一版 {machine['previous_revisions']}，mode 由机器判定",
            ))
    stage = declared.get("stage")
    if stage is None or stage == "":
        problems.append(_finding(
            "E_FIELD_MISSING", "/stage",
            f"缺 stage：六档由账本算出（本次 {machine['stage']!r}），报告必须声明",
        ))
    elif stage not in STAGES:
        problems.append(_finding(
            "E_FIELD_OUT_OF_RANGE", "/stage",
            f"stage 必须是 {'|'.join(STAGES)} 之一，实际 {stage!r}",
        ))
    elif stage != machine["stage"]:
        problems.append(_finding(
            "E_FIELD_OUT_OF_RANGE", "/stage",
            f"stage 声明 {stage!r} 与账本事实 {machine['stage']!r} 不符："
            "档位由机器算，报告不能自证（AC-153/c2）",
        ))
    return problems
