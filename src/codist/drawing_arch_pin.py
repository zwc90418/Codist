"""``codist/drawing@6`` 的 ARCH pin 门（REQ-82 / AC-101）与三个下游门（M4.2）。

判定只读、按顺序：

1. ``arch.registered`` 事件里必须有 ``(arch_id, revision)``；没有即
   ``E_ARCH_PIN_UNKNOWN``（fail-closed，不拿未注册 ARCH 当证据）；
2. pin.hash 必须等于该事件的 ``arch_hash``；``arch/<id>.md`` 正文块按
   ``arch_register`` 同一口径重算（``content_hash`` 去掉 confirmation），
   当前正文必须与事件里的 hash 一致——三方任何一处不符即 ``E_ARCH_PIN_HASH``；
3. **stale 不是版本号驱动**（督导口径 §3）：只有「pin 的内容 hash ≠ 最新已注册内容 hash」
   **且**「影响面要求本图调整」且「本图在生效点之后注册/升版」三条同时成立才报
   ``E_ARCH_STALE``。回滚到同一内容时 hash 相等，旧 pin 不报 stale；
4. 图纸 ``architecture.modules[].id`` 必须属于 ARCH 的模块集合；``layers[].id`` 与
   ``modules[].layer`` 必须落在 **ARCH 自己声明的层集合**（``@3``）或历史六层闭集里
   （``@2`` 只读兼容）。

文档评审收据按文档生效点检查。影响面 hold（``E_IMPACT_HOLD``）和已完工图纸的
复验债务（``E_IMPACT_DEBT_MISSING``）仍按 ARCH 生效点和 ``@6`` pin 检查。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from . import arch_impact, arch_snapshot, drawing_readers, review_inputs, slice_digest
from .arch_model import LAYERS as LEGACY_LAYERS
from .arch_schema import content_digest, parse as parse_arch, progression_mode_findings
from .declarations import schema_version
from .drawing_schema import add, arch_of, is_arch_hash, is_dict, is_int, is_str, drawing_hash

ARCH_DIR = Path("arch")


def arch_hash(block: dict[str, Any]) -> str:
    """与 ``arch_register`` 同一口径的 ARCH 内容 hash（去 confirmation）。"""
    return content_digest(block)


def arch_pin_of(block: dict[str, Any]) -> dict[str, Any] | None:
    """``architecture.arch`` 对象；缺失或形状不对返回 ``None``（由结构层报）。"""
    pin = arch_of(block).get("arch")
    return pin if is_dict(pin) else None


def _arch_records(
    events: Iterable[dict[str, Any]] | None,
) -> dict[tuple[str, int], list[dict[str, Any]]]:
    """``(arch_id, revision)`` → 该版本的 ``arch.registered`` payload 列表。"""
    records: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for event in events or ():
        if not is_dict(event) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        arch_id, revision = payload.get("arch_id"), payload.get("revision")
        if not is_str(arch_id) or not is_int(revision):
            continue
        records.setdefault((arch_id, revision), []).append(payload)
    return records


def _latest_revisions(records: dict[tuple[str, int], list[dict[str, Any]]]) -> dict[str, int]:
    latest: dict[str, int] = {}
    for arch_id, revision in records:
        latest[arch_id] = max(latest.get(arch_id, revision), revision)
    return latest


def _event_hashes(payloads: list[dict[str, Any]]) -> list[str] | None:
    """所有匹配事件的 arch_hash；任一条缺失/不是 64 位小写 hex 即返回 ``None``。

    不能只收集“看起来合法”的那些：同一 ``(arch_id, revision)`` 若一条事件有
    hash、另一条缺 hash，只取前者会把不一致静默洗成一致（codex A5 P1）。
    """
    hashes: list[str] = []
    for payload in payloads:
        digest = payload.get("arch_hash")
        if not is_arch_hash(digest):
            return None
        if digest not in hashes:
            hashes.append(digest)
    return hashes


def _seq_of(events: Iterable[dict[str, Any]] | None, predicate) -> int | None:
    found: list[int] = []
    for event in events or ():
        if not is_dict(event) or not predicate(event):
            continue
        seq = event.get("seq")
        if isinstance(seq, int) and not isinstance(seq, bool):
            found.append(seq)
    return max(found) if found else None


def _registered_seq(
    block: dict[str, Any], events: Iterable[dict[str, Any]] | None
) -> int | None:
    """本块**精确**注册时那条 ``drawing.validated`` 的 seq；没注册过就是 ``None``。

    只看 ``(drawing_id, revision, drawing_hash)`` 三元精确命中：拿"同一张图的旧 revision"
    的 seq 兜底会把**升版**误判成"生效点之前的老图"，从而豁免 stale 与 hold。
    """
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    current = drawing_hash(block)
    return _seq_of(
        events,
        lambda event: event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == current,
    )


def _registered_before_latest_arch(
    block: dict[str, Any], events: Iterable[dict[str, Any]] | None, arch_id: str
) -> bool:
    """生效点：本图已注册的 ``drawing.validated`` seq 早于最新 ``arch.registered`` seq。"""
    my_seq = _registered_seq(block, events)
    arch_seq = _seq_of(
        events,
        lambda event: event.get("type") == "arch.registered"
        and is_dict(event.get("payload"))
        and event["payload"].get("arch_id") == arch_id,
    )
    if my_seq is None or arch_seq is None:
        return False
    return my_seq < arch_seq


def _drawing_modules(block: dict[str, Any]) -> list[str] | None:
    """本图声明的模块集合；**确认不了就返回 ``None``**（与派工侧同一口径）。

    ``architecture.modules`` 缺失、不是数组、或条目缺 id 都算"无法确认"；
    只有明确声明空数组才是"这张图没有模块"。
    """
    architecture = arch_of(block)
    modules = architecture.get("modules")
    if not isinstance(modules, list):
        return None
    ids: list[str] = []
    for item in modules:
        if not is_dict(item) or not is_str(item.get("id")):
            return None
        ids.append(item["id"])
    return sorted(set(ids))


def _drawing_prd_rev(block: dict[str, Any]) -> int | None:
    prd = block.get("prd")
    if is_dict(prd) and is_int(prd.get("rev")):
        return int(prd["rev"])
    return None


def _arch_block_for(
    root: str | Path, arch_id: str, revision: int, expected_hash: str | None = None
) -> dict[str, Any] | None:
    """读已注册 ARCH 快照并核对内容哈希；缺失、不可解析或哈希不符返回 ``None``。"""
    text = arch_snapshot.body_for(root, arch_id, revision)
    if text is None:
        return None
    parsed, problems = parse_arch(text)
    if parsed is None or problems:
        return None
    if expected_hash is not None and content_digest(parsed) != expected_hash:
        return None
    return parsed


def _content_verdict(
    block: dict[str, Any], root: str | Path, arch_id: str,
    pinned_revision: int, newest: int, pin_hash: str, latest_hash: str | None,
) -> slice_digest.PinVerdict:
    """消费切片等价判定（统一委托 ``slice_digest.verify_upstream_pin``）。"""
    if not latest_hash:
        return slice_digest.PinVerdict("arch", False, "incomplete_snapshot")
    left = _arch_block_for(root, arch_id, pinned_revision, pin_hash)
    right = _arch_block_for(root, arch_id, newest, latest_hash)
    return slice_digest.verify_upstream_pin("arch", left, right, slice_digest.drawing_arch_subscription(block))


def _stale_applies(
    block: dict[str, Any],
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    *,
    arch_id: str,
    pinned_revision: int,
    newest: int,
    pin_hash: str,
    latest_hash: str | None,
) -> bool:
    """内容切片等价 + 生效点 + 影响面三条件；同版也核订阅与快照，缺最新 hash 不得判 clean，旧图豁免保留。"""
    if latest_hash is None:
        return not (events is not None and _registered_before_latest_arch(block, events, arch_id))
    verdict = _content_verdict(block, root, arch_id, pinned_revision, newest, pin_hash, latest_hash)
    if verdict.equivalent:
        return False  # 同版或跨版均以消费切片等价为准，不按版本号短路
    if events is None:
        return True  # 没有事件面可判（表驱动测试/离线检查）：保守报，不静默放过
    if _registered_before_latest_arch(block, events, arch_id):
        return False  # 生效点之前的旧图豁免，直到它下一次升版
    if pinned_revision >= newest or verdict.reason != "slice_changed":
        return True  # 同版或订阅/快照不可核不得由影响面放行
    value = arch_impact.pair(
        "PRD-0001",
        _drawing_prd_rev(block) or 0,
        arch_id,
        newest,
    )
    state = arch_impact.level_state(root, events, value)
    level = state["level"]
    if level == "none":
        return False
    if level == "minor":
        record = state.get("record") if is_dict(state.get("record")) else {}
        affected = record.get("affected") if is_dict(record.get("affected")) else {}
        drawing_id = block.get("drawing_id")
        if is_str(drawing_id) and drawing_id in (affected.get("drawings") or []):
            return True
        return bool(set(_drawing_modules(block) or ()) & set(affected.get("modules") or []))
    closed = _drawing_closed(block, events)
    return not closed


def _drawing_closed(block: dict[str, Any], events: Iterable[dict[str, Any]] | None) -> bool:
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return False
    return drawing_id in arch_impact.closed_drawings(events)


def stale_between(
    block: dict[str, Any],
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    *,
    arch_id: str,
    pinned_revision: int,
    newest: int,
) -> bool:
    """公共判据：pin 的内容 hash ≠ 最新内容 hash **且** 影响面要求本图调整 **且** 在生效点之后。

    ``check_arch_pin`` 与只读扫描（``prd_revision``）共用这一处，避免两份 stale 口径。
    """
    records = _arch_records(events)
    pinned_hashes = _event_hashes(records.get((arch_id, pinned_revision), []))
    if not pinned_hashes or len(pinned_hashes) != 1:
        return True  # 拿不到 pin 的 hash：保守报（注册门另有 E_ARCH_PIN_HASH）
    newest_hashes = _event_hashes(records.get((arch_id, newest), []))
    latest_hash = newest_hashes[0] if newest_hashes and len(newest_hashes) == 1 else None
    return _stale_applies(
        block,
        root,
        events,
        arch_id=arch_id,
        pinned_revision=pinned_revision,
        newest=newest,
        pin_hash=pinned_hashes[0],
        latest_hash=latest_hash,
    )


def check_arch_pin(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    root: str | Path = ".",
    *,
    events: Iterable[dict[str, Any]] | None = None,
    as_if_version: int | None = None,
) -> None:
    """``@6`` 的 ARCH pin 门；``@1``–``@5`` 直接返回（只读兼容，不因缺 pin 报错）。"""
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is None or version < 6:
        return

    pin = arch_pin_of(block)
    if pin is None:
        add(
            findings,
            "E_ARCH_PIN_UNKNOWN",
            "/architecture/arch",
            "codist/drawing@6 必须带 architecture.arch{arch_id,revision,hash}；缺 pin 不注册",
        )
        return
    arch_id, pinned_revision, pin_hash = (
        pin.get("arch_id"),
        pin.get("revision"),
        pin.get("hash"),
    )
    if (
        not is_str(arch_id)
        or not is_int(pinned_revision)
        or pinned_revision < 1
        or not is_str(pin_hash)
    ):
        add(
            findings,
            "E_ARCH_PIN_UNKNOWN",
            "/architecture/arch",
            "ARCH pin 必须写全 arch_id(ARCH-xxxx) / revision(正整数) / hash(64 位小写十六进制)",
        )
        return

    records = _arch_records(events)
    payloads = records.get((arch_id, pinned_revision), [])
    if not payloads:
        add(
            findings,
            "E_ARCH_PIN_UNKNOWN",
            "/architecture/arch/revision",
            f"账本没有 {arch_id} rev{pinned_revision} 的 arch.registered 事件；"
            "先注册 ARCH，或把 pin 改成已注册版本",
        )
        return

    event_hashes = _event_hashes(payloads)
    if event_hashes is None or len(event_hashes) != 1:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"{arch_id} rev{pinned_revision} 的 arch.registered 事件 hash 缺失、非法或不唯一："
            f"{event_hashes if event_hashes is not None else '（缺/非法 arch_hash）'}",
        )
        return
    event_hash = event_hashes[0]
    if pin_hash != event_hash:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"pin.hash={pin_hash} 与 {arch_id} rev{pinned_revision} 的 "
            f"arch_hash={event_hash} 不符",
        )

    latest = _latest_revisions(records)
    newest = latest[arch_id]
    # 正文只核“当前最新版本”：历史 revision 没有快照。stale 时正文不是 pin 那一版，
    # 不能拿来否定 pin；但当前正文被改仍要拒（事件 hash 不变）。
    expected_revision = newest
    expected_payloads = records.get((arch_id, expected_revision), [])
    expected_hashes = _event_hashes(expected_payloads)
    body = arch_snapshot.read_working_block(root, arch_id)
    if body is None:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"读不到或无法解析 arch/{arch_id}.md；无法核对 ARCH 正文 hash",
        )
        return
    body_hash = arch_hash(body)
    if body.get("arch_id") != arch_id or body.get("revision") != expected_revision:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"arch/{arch_id}.md 正文是 {body.get('arch_id')} rev{body.get('revision')}，"
            f"与当前已注册的 {arch_id} rev{expected_revision} 不符",
        )
        return
    if expected_hashes is None or len(expected_hashes) != 1:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"{arch_id} rev{expected_revision} 的 arch.registered 事件 hash 缺失、非法或不唯一："
            f"{expected_hashes if expected_hashes is not None else '（缺/非法 arch_hash）'}",
        )
        return
    if body_hash != expected_hashes[0]:
        add(
            findings,
            "E_ARCH_PIN_HASH",
            "/architecture/arch/hash",
            f"arch/{arch_id}.md 重算 hash={body_hash} 与事件 arch_hash="
            f"{expected_hashes[0]} 不符；ARCH 正文被改过，必须重新 arch register",
        )
        return

    if pinned_revision == newest:
        findings.extend(progression_mode_findings(body))
    else:
        findings.extend(arch_snapshot.pinned_mode_findings(root, payloads[-1]))
    before_membership = len(findings)
    _check_membership(block, body, findings)
    unknown_module = any(item["code"] == "E_ARCH_MODULE_UNKNOWN" for item in findings[before_membership:])
    if (pinned_revision != newest or not unknown_module) and stale_between(
        block, root, events, arch_id=arch_id, pinned_revision=pinned_revision, newest=newest
    ):
        add(findings, "E_ARCH_STALE", "/architecture/arch/revision",
            f"{arch_id} rev{pinned_revision} 的消费切片无法与当前 rev{newest} 证明等价，"
            f"请核对订阅和快照，必要时升 drawing revision 重钉 rev{newest}")


def _check_membership(
    block: dict[str, Any], arch_block: dict[str, Any], findings: list[dict[str, str]]
) -> None:
    """图纸模块/层集合必须落在 ARCH 里；层集合读 ARCH 的声明（``@3``），不再读全局常量。"""
    arch_modules = {
        item.get("id")
        for item in (arch_block.get("modules") or [])
        if is_dict(item) and is_str(item.get("id"))
    }
    # ``@3`` 的层是对象数组（声明集合）；``@2`` 只有 id。两版都按"ARCH 自己声明的"判，
    # 历史块没有角色/定义，但 id 集合就是它声明的层集合。
    declared_layers = {
        item.get("id")
        for item in (arch_block.get("layers") or [])
        if is_dict(item) and is_str(item.get("id"))
    }
    arch_layers = declared_layers or set(LEGACY_LAYERS)

    architecture = arch_of(block)
    for position, layer in enumerate(architecture.get("layers") or []):
        if not is_dict(layer):
            continue
        layer_id = layer.get("id")
        if is_str(layer_id) and layer_id not in arch_layers:
            add(
                findings,
                "E_ARCH_LAYER_UNKNOWN",
                f"/architecture/layers/{position}/id",
                f"层 {layer_id} 不在 ARCH 声明的层集合 {sorted(arch_layers)} 里",
            )
    for position, module in enumerate(architecture.get("modules") or []):
        if not is_dict(module):
            continue
        module_id = module.get("id")
        if is_str(module_id) and module_id not in arch_modules:
            add(
                findings,
                "E_ARCH_MODULE_UNKNOWN",
                f"/architecture/modules/{position}/id",
                f"模块 {module_id} 不在 {arch_block.get('arch_id')} 的 modules 里",
            )
        layer = module.get("layer")
        if is_str(layer) and layer not in arch_layers:
            add(
                findings,
                "E_ARCH_LAYER_UNKNOWN",
                f"/architecture/modules/{position}/layer",
                f"模块 {module_id} 的层 {layer} 不在 ARCH 声明的层集合里",
            )


# --------------------------------------------------------------------------- #
# 三个下游门（影响面 hold / 评审占位 / 复验债务）
# --------------------------------------------------------------------------- #

def _registered_exactly(block: dict[str, Any], events: Iterable[dict[str, Any]] | None) -> bool:
    """本块是否就是账本里已注册的那一份（同 id / rev / hash）。

    已注册的图在 ``check`` 重跑时不再过「注册门」：占位门与 hold 门只在**新注册/升版**
    时判，否则给旧图补一条占位才能复跑，等于用追溯判红惩罚历史。
    """
    return matching_registration(events, block.get("drawing_id"), block.get("revision"), drawing_hash(block)) is not None


def matching_registration(
    events: Iterable[dict[str, Any]] | None, drawing_id: object, revision: object, digest: str,
) -> dict[str, Any] | None:
    """Return the original validated event for an exact content replay."""
    return next((
        event for event in events or ()
        if is_dict(event)
        and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == digest
    ), None)


def check_impact_gate(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    root: str | Path = ".",
    *,
    events: Iterable[dict[str, Any]] | None = None,
    as_if_version: int | None = None,
    now: str | None = None,
    require_review_record: bool = False,
    receipt=None,
) -> None:
    """按各自生效点检查新注册图纸的文档收据和 ARCH 影响面。"""
    if events is None:
        return
    events = tuple(events)
    if _registered_exactly(block, events):
        return  # 已注册内容的重放不是新注册，不过注册门
    effective = review_inputs.document_review_effective(events, kind="drawing", at=now)
    if receipt is None and (effective or require_review_record):
        _add_review_findings(block, findings, root, now=now)
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if receipt is not None:
        legacy_required = (version is not None and version >= 6 and arch_pin_of(block) is not None
                           and arch_impact.adoption_seq(events) is not None)
        findings.extend(receipt(block, require_review_record or legacy_required))
    if version is None or version < 6:
        return
    pin = arch_pin_of(block)
    if pin is None:
        return
    arch_id, arch_rev = pin.get("arch_id"), pin.get("revision")
    if not is_str(arch_id) or not is_int(arch_rev):
        return
    if arch_impact.adoption_seq(events) is None:
        return  # 生效点之前：legacy，不追溯判红
    # 阻塞点判的是**当前对**（最新 PRD × 最新 ARCH），不是本图 pin 的那一版：
    # 否则"升版时沿用旧 pin"会让 hold 去查一个早已被新记录取代的旧对。
    current_prd = arch_impact.latest_prd_rev(events)
    current_arch = arch_impact.latest_arch_rev(events, arch_id)
    prd_rev = current_prd if current_prd is not None else _drawing_prd_rev(block)
    hold_arch_rev = current_arch if current_arch is not None else arch_rev
    drawing_id = block.get("drawing_id")
    closed = _drawing_closed(block, events)
    for item in arch_impact.check_hold(
        root,
        "drawing_register",
        events=events,
        prd_rev=prd_rev,
        arch_id=arch_id,
        arch_rev=hold_arch_rev,
        modules=_drawing_modules(block),
        drawing_id=drawing_id if is_str(drawing_id) else None,
        drawing_closed=closed,
        now=now,
    ):
        # 主 hold 统一映射到图纸路径；授权不可用的诊断（过期/坏形状/缺时钟）
        # 保留原始 code 与 path，否则机器无法区分「授权过期」与「影响面本身」。
        if item.get("code") == "E_IMPACT_HOLD":
            add(findings, "E_IMPACT_HOLD", "/architecture/arch", item["message"])
        else:
            add(
                findings,
                item.get("code") or "E_IMPACT_HOLD",
                item.get("path") or "/architecture/arch",
                item["message"],
            )
    if receipt is None and not (effective or require_review_record):
        # 切点前仍执行已采用 ARCH 的项目原有的 REQ-100 占位检查。
        _add_review_findings(block, findings, root, now=now)
    _check_reverify_debt(block, findings, root, events, arch_id=arch_id,
                         arch_rev=hold_arch_rev)


def _add_review_findings(block, findings, root, *, now):
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if is_str(drawing_id) and is_int(revision):
        for item in _review_findings(block, root, drawing_id, revision, now=now):
            add(findings, item["code"], item["path"], item["message"])


def _review_findings(
    block: dict[str, Any],
    root: str | Path,
    drawing_id: str,
    revision: int,
    *,
    now: str | None = None,
) -> list[dict[str, str]]:
    """注册门：``@2`` 报告交给共享判定；legacy 占位/记录保持原样。

    ``pins`` 是本图机器块自己声明的 PRD pin 与 ``architecture.arch`` pin；
    ``scope`` 是任务 ``traces`` 的 REQ/AC 并集与任务 id 列表。两者都从**本次要注册
    的机器块**算，不读尚未写出的已注册快照（否则新图纸注册前就拿不到必需 pin）。

    只读机器块接口没有实际候选路径，本门按 ``drawings/<id>.md`` 取字节；
    ``snapshot`` 传零参函数，**只在 ``@2`` 路径**读该文件
    并要求它的机器块与本次提交的块内容相同（``drawing_hash``）。否则“评审 A、提交
    B”会绕过字节绑定；读不到/不一致一律 fail-closed，legacy 路径不读盘。
    """
    from . import review_record_gate

    path = Path(root) / "drawings" / f"{drawing_id}.md"
    return review_record_gate.gate(
        root,
        kind="drawing",
        artifact_id=drawing_id,
        revision=revision,
        digest=drawing_hash(block),
        path=path,
        snapshot=lambda: _reviewed_drawing_bytes(
            block, path, drawing_id, revision,
        ),
        pins=review_record_gate.drawing_review_pins(block),
        scope=_review_scope(block),
        now=now,
    )


def _reviewed_drawing_bytes(
    block: dict[str, Any], path: Path, drawing_id: str, revision: int,
) -> bytes:
    """读注册路径的字节并钉到本次提交的机器块；任何不一致都转成失败 findings。"""
    from . import review_record_gate
    from .drawing_parse import parse_document

    def refuse(code: str, message: str) -> review_record_gate.GateInputsUnreadable:
        return review_record_gate.GateInputsUnreadable([{
            "code": code,
            "severity": "block",
            "path": "/artifact/path",
            "message": message,
        }])

    try:
        raw = drawing_readers.read_review_bytes(path)
    except OSError as exc:
        raise refuse(
            "E_FIELD_MISSING",
            f"读不到被签图纸 {path}（{exc}）：没有独立字节就核对不了 @2 报告，"
            "判不了即拒",
        ) from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise refuse(
            "E_FIELD_MISSING",
            f"{path.name} 不是合法 UTF-8（{exc}）：判不了被签字节，即拒",
        ) from exc
    document, problems = parse_document(text)
    if document is None or problems:
        raise refuse(
            "E_FIELD_MISSING",
            f"{path.name} 里没有可解析的 codist-drawing 机器块："
            "判不了被签对象，即拒",
        )
    if (
        document.get("drawing_id") != drawing_id
        or document.get("revision") != revision
    ):
        raise refuse(
            "E_REVIEW_RECORD_STALE",
            f"{path.name} 是 {document.get('drawing_id')} rev"
            f"{document.get('revision')}，与本次提交的 {drawing_id} rev{revision} "
            "不符：评审对象与注册对象必须是同一份",
        )
    if drawing_hash(document) != drawing_hash(block):
        raise refuse(
            "E_REVIEW_RECORD_STALE",
            f"{path.name} 的机器块内容与本次提交的 {drawing_id} rev{revision} "
            "不一致：被评字节与要注册的内容不是同一份，结论作废",
        )
    return raw


def _review_scope(block: dict[str, Any]) -> dict[str, list[str]]:
    """本图的 scope：任务 ``traces`` 的 REQ/AC 并集 + 任务 id 列表。"""
    tasks = [item for item in block.get("tasks") or [] if is_dict(item)]
    req_refs: set[str] = set()
    ac_refs: set[str] = set()
    for task in tasks:
        traces = task.get("traces")
        if not is_dict(traces):
            continue
        req_refs.update(req for req in traces.get("req_refs") or [] if is_str(req))
        ac_refs.update(ac for ac in traces.get("ac_refs") or [] if is_str(ac))
    task_ids = {
        task.get("task_id") for task in tasks if is_str(task.get("task_id"))
    }
    return {
        "anchors": [],
        "req_refs": sorted(req_refs),
        "ac_refs": sorted(ac_refs),
        "tasks": sorted(task_ids),
    }


def _check_reverify_debt(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    *,
    arch_id: str,
    arch_rev: int,
) -> None:
    """``major`` 下被豁免的已完工图纸必须有复验债务（owner/到期）。"""
    value = arch_impact.pair("PRD-0001", _drawing_prd_rev(block) or 0, arch_id, arch_rev)
    state = arch_impact.level_state(root, events, value)
    if state["level"] != "major" or not state.get("record"):
        return
    drawings = arch_impact.drawings_index(root)
    closed = arch_impact.closed_drawings(events)
    exempted = arch_impact.exempted_drawings(state["record"], drawings, closed)
    if not exempted:
        return
    for item in arch_impact.debt_findings(
        root, exempted=exempted, drawings=drawings, record=state["record"]
    ):
        add(findings, item["code"], item["path"], item["message"])


__all__ = [
    "ARCH_DIR",
    "arch_hash",
    "arch_pin_of",
    "check_arch_pin",
    "check_impact_gate",
    "stale_between",
]
