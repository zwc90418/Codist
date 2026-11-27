"""评审三轴：``type`` × ``mode`` × ``stage`` 由机器从注册事实与账本算出（REQ-128 / T08）。

**一处判定**（``review_model#axes`` / ``#check_axes``）：报告里声明的 ``mode`` /
``stage`` 永远只是**被核对的声明**，不是判据。机器值只从这些既有入口读：

- ``prd/REGISTRY.json``（``codist.prd_registry.load_registry``）；
- ``arch/REGISTRY.json``（``codist.arch_snapshot.load_registry``：ARCH 注册投影的
  既有读取面，仓库里没有单独的 ``arch_registry`` 模块）；
- ``drawings/REGISTRY.json``（``codist.drawing_registry.load_registry``）；
- ``docs/plan.milestones.json`` 的 ``milestones[].id`` 顺序（``milestones.PLAN_PATH``）；
- 账本事件（``codist.ledger_store.Ledger.verified_events``）。

**不新增事件类型**：``mode`` 只看「该制品有没有已注册的上一版」，``stage`` 只按
``arch.registered`` / ``milestones.confirmed`` / ``drawing.validated`` /
``task.*`` / ``milestone.closed`` / ``drawing.closed`` 的既有事实推进。

判据不读墙钟、不写盘；code 的 delta 由调用方显式绑定的前报确定。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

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
#: 里程碑计划的稳定 id 与 review_store 同一口径。
PLAN_ID = "PLAN"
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


def identify(artifact_type: Any, artifact: Any) -> tuple[str, str, int | None] | None:
    """从 ``--artifact`` 路径认出 ``(kind, id, rev)``；认不出返回 ``None``。

    ``rev`` 只在路径本身是 ``.rev<n>.json`` / ``.rev<n>.md`` 快照时给出；工作稿
    （``drawings/DRW-0016.md``）的 ``rev`` 是 ``None``，由注册表推目标版本。
    """
    kind = _KIND_BY_TYPE.get(artifact_type)
    if kind is None or not isinstance(artifact, str) or not artifact.strip():
        return None
    if kind == "milestones":
        return kind, PLAN_ID, None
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
    """该制品已注册的 revision 集合（稳定升序）；注册表读不了就拒。

    读取面是 :func:`codist.review_store.registered_revisions`（严格读，注册表存在
    但坏掉时抛，不把读取失败当成“没有上一版”）。
    """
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
    """读工作稿里的机器块；读不到/解析不出返回 ``None``（调用方按“声明不可读”）。

    只负责取块，不判字段：``drawing_parse`` / ``prd_parse`` / ``arch_schema`` 各自是
    “从 Markdown 切机器块”的唯一实现，这里不另写一套围栏解析。``.json`` 工作稿
    兼容 ``machine`` / ``block`` 封套（PRD/图纸快照的既有形状）。
    """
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
    root: str | Path, kind: str, artifact_id: str, artifact: str
) -> int | None:
    """工作稿机器块声明的 ``revision``；读不到、id 不符或版本非法都返回 ``None``。"""
    block = _draft_block(root, kind, artifact)
    if block is None or block.get(_DECLARED_ID[kind]) != artifact_id:
        return None
    revision = block.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return None
    return revision


def _draft_hash(root: str | Path, kind: str, artifact: str) -> str | None:
    """工作稿内容哈希（与注册表同一口径）；算不出来返回 ``None``。"""
    block = _draft_block(root, kind, artifact)
    if block is None:
        return None
    if kind == "drawing":
        from .declarations import drawing_hash

        # 注册快照是“机器块 + drawing_hash 封套”；工作稿没有这个封套字段，
        # 若误传快照形状，去掉它再算，不能把封套当内容。
        return drawing_hash({
            key: value for key, value in block.items() if key != "drawing_hash"
        })
    if kind == "prd":
        from .canonical import prd_hash

        return prd_hash(block)
    if kind == "arch":
        from .arch_schema import content_digest

        return content_digest(block)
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
            f"{kind} {artifact_id} rev{revision} 已注册，但注册内容哈希读不到"
            f"（{exc.detail}）：无法核对工作稿是不是该版本的改动副本",
            path="/input/artifact/rev",
        ) from exc


def _reject_rewritten(
    root: str | Path, kind: str, artifact_id: str, artifact: str, revision: int
) -> None:
    """声明版本已注册且工作稿内容不同 → 拒；不许静默当成下一版。

    这是“原地改已注册版本”的检测：同 revision 的字节被改过，评审对象就不是该注册
    版本，而是它的改动副本。修法是先升 revision、重新签署/注册，再评审新版本。
    """
    registered = _registered_hash(root, kind, artifact_id, revision)
    draft = _draft_hash(root, kind, artifact)
    if draft is None:
        raise AxisError(
            "E_FIELD_MISSING",
            f"{kind} {artifact_id} 声明 revision={revision} 且该版本已注册，"
            "但工作稿内容哈希算不出来：不能确认它是不是已注册版本的副本",
            path="/input/artifact/rev",
        )
    if draft != registered:
        raise AxisError(
            "E_REVIEW_RECORD_STALE",
            f"目标版本冲突：{kind} {artifact_id} 声明 revision={revision}，但该版本已注册"
            f"（注册哈希 {registered}），工作稿内容哈希是 {draft}——评审对象是已注册版本"
            "的改动副本，必须先升 revision（登记新版本）再评审；不许静默当成下一版",
            path="/input/artifact/rev",
        )


def _resolve_target(
    root: str | Path,
    kind: str,
    artifact_id: str,
    revision: int | None,
    artifact: str,
    revisions: list[int],
) -> tuple[int, str, int | None]:
    """评审目标版本与定位来源：``(target, source, declared)``。

    - 快照路径（``.rev<n>``）→ 路径里的 ``n``，来源 ``snapshot``；
    - 工作稿且声明可读 → **以声明版本为目标**，来源 ``declared``；
    - 声明不可读 → 最新已注册 + 1，来源 ``fallback-next``（报告里可复核）。
    """
    if revision is not None:
        return revision, "snapshot", None
    declared = _declared_revision(root, kind, artifact_id, artifact)
    if declared is None:
        return (max(revisions) + 1 if revisions else 1), "fallback-next", None
    if declared in revisions:
        _reject_rewritten(root, kind, artifact_id, artifact, declared)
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
    """该制品在**评审目标版本之前**已注册的 revision（升序）。

    - 快照路径（``....rev<n>.json``）：只看 ``< n`` 的已注册版本；
    - 工作稿（无 ``.rev``）：先读图内机器块声明的 ``revision``，以它为目标；
      读不到声明才退回「最新已注册 + 1」（与 :func:`target_revision` 同一判定）；
    - ``milestones``：计划没有文件名版本，用 ``milestones.confirmed`` 的版本表示
      已确认过几版（第 2 条起才有上一版）。

    没有上一版 → ``[]``，``mode`` 只能是 ``baseline``。
    """
    if artifact_type not in review_schema.TYPES:
        raise AxisError("E_FIELD_OUT_OF_RANGE", f"未知 type {artifact_type!r}")
    if artifact_type == "code":
        # 代码评审对象没有注册版本轴：永远没有“上一版”，mode 只能是 baseline。
        return []
    if artifact_type == "milestones":
        revisions = _registered_revisions(root, "milestones", PLAN_ID)
        target = max(revisions) if revisions else 1
        return [item for item in revisions if item < target]
    ident = identify(artifact_type, artifact)
    if ident is None:
        # 认不出 (kind,id,rev) 就**不允许** delta：没有可核对的上一版，baseline 是
        # 更严的那一侧；这里不猜目录/文件系统顺序，也不因此报错（stage 仍可算）。
        return []
    kind, artifact_id, revision = ident
    revisions = _registered_revisions(root, kind, artifact_id)
    target, _source, _declared = _resolve_target(
        root, kind, artifact_id, revision, artifact, revisions
    )
    return [item for item in revisions if item < target]


def target_revision(root: str | Path, artifact_type: str, artifact: str) -> int:
    """评审目标版本：快照用路径里的 rev，工作稿以**图内声明的 revision** 为准。

    工作稿读不到声明时才退回「最新已注册 + 1」（``axes`` 的 ``revision_source`` 会
    标出是 ``declared`` 还是 ``fallback-next``）。声明版本已注册但内容哈希不同 →
    ``E_REVIEW_RECORD_STALE``，不许静默当成下一版。
    """
    if artifact_type == "code":
        # 代码评审对象没有注册版本轴：目标版本固定 1（与 :func:`identify` 一致）。
        return 1
    if artifact_type == "milestones":
        revisions = _registered_revisions(root, "milestones", PLAN_ID)
        return max(revisions) if revisions else 1
    ident = identify(artifact_type, artifact)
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


def stage(root: str | Path, artifact_type: str, artifact: str) -> str:
    """下游推进到哪：闭集六档，全部从账本既有事件读。"""
    events = _events(root)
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


def axes(root: str | Path, type: str, artifact: str, *, prior_report: Any = None) -> dict[str, Any]:
    """机器算出的三轴（``type`` / ``mode`` / ``stage``）与推导证据。

    调用方可为 code 注入前报绑定，不能声明 mode/stage 来覆盖机器值。

    返回::

        {"type", "mode", "stage", "kind", "artifact_id", "revision",
         "revision_source", "declared_revision", "previous_revisions",
         "evidence": {...}}

    有注册的上一版（制品）或显式前报（code）才是 delta。
    """
    artifact_type = type
    if artifact_type not in review_schema.TYPES:
        raise AxisError(
            "E_FIELD_OUT_OF_RANGE", f"未知 type {artifact_type!r}：闭集是 {review_schema.TYPES}",
        )
    ident = identify(artifact_type, artifact)
    if artifact_type == "code":
        if prior_report is not None and not (isinstance(prior_report, Mapping)
                and isinstance(prior_report.get("report_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", prior_report["report_sha256"])
                and isinstance(prior_report.get("round"), int) and not isinstance(prior_report["round"], bool) and prior_report["round"] >= 2):
            raise AxisError("E_FIELD_OUT_OF_RANGE", "code delta 需要前报 sha256 和第二轮或之后的轮次", path="/prior-review")
        kind, artifact_id = "code", _fallback_id(artifact)
        revisions: list[int] = []
        resolved, source, declared = 1, "code", None
    elif artifact_type == "milestones":
        kind, artifact_id, revision = "milestones", PLAN_ID, None
        revisions = _registered_revisions(root, "milestones", PLAN_ID)
        resolved = max(revisions) if revisions else 1
        source, declared = "milestones", None
    else:
        kind, artifact_id, revision = (
            ident if ident is not None else (artifact_type, _fallback_id(artifact), None)
        )
        if ident is None:
            revisions = []
            resolved, source, declared = 1, "fallback", None
        else:
            revisions = _registered_revisions(root, kind, artifact_id)
            resolved, source, declared = _resolve_target(
                root, kind, artifact_id, revision, artifact, revisions
            )
    previous = [item for item in revisions if item < resolved]
    events = _events(root)
    counts: dict[str, int] = {}
    for event in events:
        name = event.get("type")
        if isinstance(name, str):
            counts[name] = counts.get(name, 0) + 1
    return {
        "type": artifact_type,
        "mode": "delta" if previous or (artifact_type == "code" and prior_report is not None) else "baseline",
        **({"prior_report_sha256": prior_report["report_sha256"], "round": prior_report["round"]} if artifact_type == "code" and prior_report is not None else {}),
        "stage": stage(root, artifact_type, artifact),
        "kind": kind,
        "artifact_id": artifact_id,
        "revision": resolved,
        "revision_source": source,
        "declared_revision": declared,
        "previous_revisions": previous,
        "evidence": {
            "registered_revisions": revisions,
            "revision_source": source,
            "declared_revision": declared,
            "ledger_event_types": sorted(counts),
            "ledger_event_counts": counts,
            "plan_milestones": _plan_milestone_ids(root),
        },
    }


def check_axes(root: str | Path, type: str, artifact: str, declared: Any, *,
               prior_report: Any = None) -> list[dict[str, str]]:
    """核对报告声明的 ``type`` / ``mode`` / ``stage`` 与机器值。

    - 缺 ``mode`` 或 ``stage`` → ``E_FIELD_MISSING``（AC-153/c4）；
    - 没有上一版却声明 ``delta`` → ``E_FIELD_OUT_OF_RANGE``（AC-153/c1）；
    - ``stage`` 与账本不符 → ``E_FIELD_OUT_OF_RANGE``（AC-153/c2）；
    - 三轴一致 → ``[]``（AC-153/c3）。

    报告**没有**任何入口能覆盖机器值：``declared`` 只被比较，从不被采纳。
    """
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
