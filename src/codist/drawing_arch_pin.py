"""``codist/drawing@6`` 的 ARCH pin 门（REQ-82 / AC-101）。

新注册必须把 ``architecture.arch{arch_id,revision,hash}`` 钉到一份**已注册**的
ARCH 上，并且图纸的模块/层集合必须落在该 ARCH 内。判定只读：

1. ``arch.registered`` 事件里必须有 ``(arch_id, revision)``；没有即
   ``E_ARCH_PIN_UNKNOWN``（fail-closed，不拿未注册 ARCH 当证据）；
2. pin.hash 必须等于该事件的 ``arch_hash``；``arch/<id>.md`` 正文块按
   ``arch_register`` 同一口径重算（``content_hash`` 去掉 confirmation），
   当前正文必须与事件里的 hash 一致——三方任何一处不符即 ``E_ARCH_PIN_HASH``；
3. pin.revision 小于同一 ``arch_id`` 的最新已注册 revision → ``E_ARCH_STALE``；
   旧版本（``@1``–``@5``）没有 pin，整段不判，只读兼容；
4. 图纸 ``architecture.modules[].id`` 必须属于 ARCH 的模块集合；``layers[].id``
   与 ``modules[].layer`` 必须落在 ARCH 的六层闭集里（``E_ARCH_MODULE_UNKNOWN``
   / ``E_ARCH_LAYER_UNKNOWN``）。

正文重算只证明“当前 ``arch/<id>.md`` 与当前最新事件一致”；历史 revision 的
内容没有快照（A4 G-1），所以 stale 的 pin 只核事件侧 hash，不拿今天的正文去
否定它——stale 本身已经 block。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from .arch_model import LAYERS as ARCH_LAYERS
from .arch_schema import content_digest, parse as parse_arch
from .declarations import schema_version
from .drawing_schema import add, arch_of, is_arch_hash, is_dict, is_int, is_str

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


def _read_arch_body(root: str | Path, arch_id: str) -> dict[str, Any] | None:
    path = Path(root) / ARCH_DIR / f"{arch_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_arch(text)
    if block is None or findings:
        return None
    return block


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
    stale = pinned_revision < newest
    if stale:
        add(
            findings,
            "E_ARCH_STALE",
            "/architecture/arch/revision",
            f"{arch_id} 已注册到 rev{newest}；本图仍钉 rev{pinned_revision}，"
            f"需升 drawing revision 重钉 rev{newest}",
        )

    # 正文只核“当前最新版本”：历史 revision 没有内容快照（G-1）。stale 时正文
    # 不是 pin 那一版，不能拿来否定 pin；但当前正文被改仍要拒（事件 hash 不变）。
    expected_revision = newest
    expected_payloads = records.get((arch_id, expected_revision), [])
    expected_hashes = _event_hashes(expected_payloads)
    body = _read_arch_body(root, arch_id)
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

    _check_membership(block, body, findings)


def _check_membership(
    block: dict[str, Any], arch_block: dict[str, Any], findings: list[dict[str, str]]
) -> None:
    """图纸模块/层集合必须落在 ARCH 里；不要求逐模块 component/layer 相等。"""
    arch_modules = {
        item.get("id")
        for item in (arch_block.get("modules") or [])
        if is_dict(item) and is_str(item.get("id"))
    }
    arch_layers = {
        item.get("id")
        for item in (arch_block.get("layers") or [])
        if is_dict(item) and is_str(item.get("id"))
    } & set(ARCH_LAYERS)

    architecture = arch_of(block)
    for position, layer in enumerate(architecture.get("layers") or []):
        if not is_dict(layer):
            continue
        layer_id = layer.get("id")
        if is_str(layer_id) and layer_id not in ARCH_LAYERS:
            add(
                findings,
                "E_ARCH_LAYER_UNKNOWN",
                f"/architecture/layers/{position}/id",
                f"层 {layer_id} 不在 ARCH 六层闭集 {sorted(ARCH_LAYERS)} 里",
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
        if is_str(layer) and layer not in ARCH_LAYERS:
            add(
                findings,
                "E_ARCH_LAYER_UNKNOWN",
                f"/architecture/modules/{position}/layer",
                f"模块 {module_id} 的层 {layer} 不在 ARCH 六层闭集里",
            )
        elif is_str(layer) and arch_layers and layer not in arch_layers:
            add(
                findings,
                "E_ARCH_LAYER_UNKNOWN",
                f"/architecture/modules/{position}/layer",
                f"模块 {module_id} 的层 {layer} 不在 ARCH 的 layers 里",
            )


__all__ = ["ARCH_DIR", "arch_hash", "arch_pin_of", "check_arch_pin"]
