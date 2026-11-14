"""评审输入的只读制品存储：按 ``(kind, id, rev)`` 读**已注册字节**（REQ-129 / T09）。

评审报告绑定的是**字节哈希**，不是路径：同一路径下的工作稿随时可能改，只有
``prd/<id>.rev<n>.json``、``arch/<id>.rev<n>.md``、``drawings/<id>.rev<n>.json``
这些注册产物才是可复核的输入。本模块因此：

- 只读：不写、不修复、不生成任何制品；
- **不退回工作稿**：``prd/<id>.md`` / ``drawings/<id>.md`` 不在读取面里，读不到
  注册产物就抛 :class:`StoreError`（fail-closed），由调用方按已登记码拒；
- 返回 ``{label, sha256, bytes_len, path}``：``label`` 是仓库相对 POSIX 路径，
  ``path`` 是同一路径（两者分开是为了让报告里的 ``label`` 与磁盘定位解耦）。

``arch`` 的已注册字节是 :mod:`codist.arch_snapshot` 写的 ``.md`` 快照；任务书里
写的 ``arch/ARCH-0001.rev17.json`` 在当前仓库里不存在，本模块按**实际产物**读
``.md``（``.json`` 只是兼容位，存在同名字节时会读，但绝不拿 ``arch/<id>.md``
工作稿顶替历史版本）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .canonical import sha256_hex
from .review_schema import finding

#: 读取面：``kind`` → 目录。
KIND_DIRS = {"prd": "prd", "arch": "arch", "drawing": "drawings", "milestones": "docs"}
#: 每个 kind 的产物后缀（按优先级）。
KIND_SUFFIXES = {
    "prd": (".json",), "arch": (".md", ".json"), "drawing": (".json",), "milestones": (".json",),
}
#: 里程碑计划的唯一文件名：计划没有 ``.rev<n>`` 产物，按 ``docs/plan.milestones.json`` 读。
PLAN_LABEL = "docs/plan.milestones.json"
#: 里程碑计划的稳定 id（plan 是单文件，版本由 ``milestones.confirmed`` 计数表达）。
PLAN_ID = "PLAN"
#: 制品 id 的形状：本模块只认这几类已注册制品的 id。
_ID = {
    "prd": re.compile(r"PRD-[0-9]{4,}\Z"),
    "arch": re.compile(r"ARCH-[0-9]{4,}\Z"),
    "drawing": re.compile(r"DRW-[0-9]{4,}\Z"),
    "milestones": re.compile(r"PLAN\Z"),
}
#: 从仓库路径/标签里认出 ``(kind, id, rev)``。
_LABEL = re.compile(
    r"(?:(?P<dir>prd|arch|drawings)/)?"
    r"(?P<prefix>PRD|ARCH|DRW)-(?P<digits>[0-9]{4,})"
    r"(?:\.rev(?P<rev>[0-9]+))?\.(?:json|md)\Z"
)
#: 路径前缀 → kind（大小写敏感：仓库目录是稳定 ASCII）。
_PREFIX_KIND = {"PRD": "prd", "ARCH": "arch", "DRW": "drawing"}
#: 内容哈希的形状（prd_hash / arch_hash / drawing_hash）。
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _is_hex64(value: Any) -> bool:
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None

#: 本模块会返回的拒绝码（都在既有码表里登记）。
CODES = frozenset({
    "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_REVIEW_RECORD_STALE",
    "E_TYPE_MISMATCH",
})


class StoreError(Exception):
    """读不到已注册制品；``code`` 用已登记的拒绝码，由调用方原样转成 finding。"""

    def __init__(self, code: str, message: str, *, path: str = "/input/artifact") -> None:
        if code not in CODES:
            raise ValueError(f"review_store 不许返回未登记的码：{code}")
        self.code = code
        self.path = path
        self.detail = message
        super().__init__(message)

    def finding(self) -> dict[str, str]:
        return finding(self.code, self.path, self.detail)


def check_kind(kind: Any) -> list[dict[str, str]]:
    """``kind`` 闭集（``prd|arch|drawing``）：未知种类直接拒，不猜目录。"""
    if not isinstance(kind, str) or kind not in KIND_DIRS:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/kind",
            f"制品 kind 必须是 {'|'.join(KIND_DIRS)} 之一，实际 {kind!r}",
        )]
    return []


def identify(label: Any) -> tuple[str, str, int] | None:
    """从 ``prd/PRD-0001.rev31.json`` 这类路径认出 ``(kind, id, rev)``。

    工作稿（``drawings/DRW-0016.md``，无 ``.rev``）返回 ``None``：工作稿不是
    已注册字节，不能作为绑定对象。
    """
    if not isinstance(label, str) or not label.strip():
        return None
    name = label.replace("\\", "/").rsplit("/", 1)[-1]
    match = _LABEL.fullmatch(name)
    if match is None or match.group("rev") is None:
        return None
    kind = _PREFIX_KIND[match.group("prefix")]
    directory = match.group("dir")
    if directory is not None and directory != KIND_DIRS[kind]:
        return None
    if _ID[kind].fullmatch(name.split(".rev", 1)[0]) is None:
        return None
    return kind, name.split(".rev", 1)[0], int(match.group("rev"))


def check_identity(root: Any, kind: Any, artifact_id: Any, revision: Any) -> list[dict[str, str]]:
    """``(kind, id, rev)`` 的形状判定；读盘前先判，不拿非法 id 拼路径。"""
    problems = check_kind(kind)
    if problems:
        return problems
    if not isinstance(artifact_id, str) or _ID[kind].fullmatch(artifact_id) is None:
        shape = {
            "prd": "PRD-0001", "arch": "ARCH-0001", "drawing": "DRW-0001",
            "milestones": PLAN_ID,
        }[kind]
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/id",
            f"{kind} 的 id 必须形如 {shape}，实际 {artifact_id!r}",
        )]
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return [finding("E_FIELD_OUT_OF_RANGE", "/rev", "rev 必须是 ≥1 的整数")]
    return []


def relative_path(kind: str, artifact_id: str, revision: int, suffix: str = "") -> str:
    """已注册产物的仓库相对 POSIX 路径；不读盘，只拼规范路径。"""
    if kind == "milestones":
        return PLAN_LABEL
    suffixes = KIND_SUFFIXES.get(kind, ())
    if suffix:
        suffixes = (suffix,)
    if not suffixes:
        raise StoreError("E_FIELD_OUT_OF_RANGE", f"未知制品 kind {kind!r}")
    return f"{KIND_DIRS[kind]}/{artifact_id}.rev{revision}{suffixes[0]}"


def candidate_paths(root: str | Path, kind: str, artifact_id: str, revision: int) -> list[str]:
    """按后缀优先级列出候选（``arch`` 先 ``.md`` 再 ``.json``）。"""
    if kind == "milestones":
        return [PLAN_LABEL]
    return [
        f"{KIND_DIRS[kind]}/{artifact_id}.rev{revision}{suffix}"
        for suffix in KIND_SUFFIXES.get(kind, ())
    ]


def _strict_entries(
    entries: Any, *, kind: str, id_key: str, id_pattern: re.Pattern[str], hash_key: str,
) -> list[dict[str, Any]]:
    """注册条目的统一严格校验：id 形状、正整数 revision（非 bool）、64 位哈希。

    ``prd_registry.load_registry`` / ``drawing_registry.load_registry`` 只做最基本的
    类型检查（``isinstance(revision, int)`` 会放过 ``True``），这里按同一事实再收紧：
    坏条目不能静默进入版本集合，否则“没有上一版”会被算成有上一版（或反过来）。
    """
    if not isinstance(entries, list):
        raise StoreError(
            "E_FIELD_MISSING", f"{kind} 注册表 entries 必须是数组", path="/registry",
        )
    result: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise StoreError(
                "E_FIELD_MISSING", f"{kind} 注册表 entries[{index}] 不是对象",
                path="/registry",
            )
        identifier = entry.get(id_key)
        if not isinstance(identifier, str) or id_pattern.fullmatch(identifier) is None:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{kind} 注册表 entries[{index}].{id_key} 形状不合法：{identifier!r}",
                path="/registry",
            )
        revision = entry.get("revision")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{kind} 注册表 entries[{index}].revision 必须是 ≥1 的整数",
                path="/registry",
            )
        if not _is_hex64(entry.get(hash_key)):
            raise StoreError(
                "E_FIELD_MISSING",
                f"{kind} 注册表 entries[{index}].{hash_key} 必须是 64 位小写十六进制",
                path="/registry",
            )
        result.append(entry)
    return result


def _prd_revisions(root: str | Path, artifact_id: str) -> list[int]:
    from .prd_registry import load_registry

    entries = _strict_entries(
        load_registry(root), kind="prd", id_key="prd_id",
        id_pattern=_ID["prd"], hash_key="prd_hash",
    )
    return sorted(
        entry["revision"] for entry in entries if entry["prd_id"] == artifact_id
    )


def _drawing_revisions(root: str | Path, artifact_id: str) -> list[int]:
    from .drawing_registry import load_registry

    entries = _strict_entries(
        load_registry(root), kind="drawing", id_key="drawing_id",
        id_pattern=_ID["drawing"], hash_key="drawing_hash",
    )
    return sorted(
        entry["revision"] for entry in entries if entry["drawing_id"] == artifact_id
    )


def _arch_revisions(root: str | Path, artifact_id: str) -> list[int]:
    """ARCH 注册投影的**严格**读取。

    ``arch_snapshot.load_registry`` 是给展示用的宽容投影读法（读不到返回空），
    拿它判“有没有上一版”会把读取故障当成零版本。这里自己按同一个 schema 常量
    严格解析：文件在但坏了就抛，不静默返回空。
    """
    from .arch_snapshot import REGISTRY, REGISTRY_SCHEMA

    path = Path(root) / REGISTRY
    if not path.exists():
        return []
    if not path.is_file():
        raise StoreError(
            "E_FIELD_MISSING",
            f"{REGISTRY.as_posix()} 存在但不是普通文件（目录/链接？）：注册投影不可读",
            path="/registry",
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{REGISTRY.as_posix()} 读不了/不是合法 JSON（{type(exc).__name__}: {exc}）："
            "不能把读取失败当成“没有上一版”",
            path="/registry",
        ) from exc
    if not isinstance(data, dict) or data.get("schema") != REGISTRY_SCHEMA:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{REGISTRY.as_posix()} 的 schema 必须是 {REGISTRY_SCHEMA}",
            path="/registry",
        )
    rows = data.get("archs")
    if not isinstance(rows, list):
        raise StoreError(
            "E_FIELD_MISSING", f"{REGISTRY.as_posix()} 的 archs 必须是数组", path="/registry",
        )
    revisions: list[int] = []
    for index, row in enumerate(rows):
        # 逐条校验：坏条目不能被静默过滤成“没有上一版”。
        if not isinstance(row, dict):
            raise StoreError(
                "E_FIELD_MISSING", f"{REGISTRY.as_posix()} 的 archs[{index}] 不是对象",
                path="/registry",
            )
        if not isinstance(row.get("arch_id"), str) or _ID["arch"].fullmatch(
            row["arch_id"]
        ) is None:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{REGISTRY.as_posix()} 的 archs[{index}].arch_id 形状不合法",
                path="/registry",
            )
        revision = row.get("revision")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{REGISTRY.as_posix()} 的 archs[{index}].revision 必须是 ≥1 的整数",
                path="/registry",
            )
        if not _is_hex64(row.get("arch_hash")):
            raise StoreError(
                "E_FIELD_MISSING",
                f"{REGISTRY.as_posix()} 的 archs[{index}] 缺 64 位 arch_hash",
                path="/registry",
            )
        if row["arch_id"] == artifact_id:
            revisions.append(revision)
    return sorted(revisions)


def _milestone_revisions(root: str | Path) -> list[int]:
    """计划没有 ``.rev<n>`` 产物：版本 = ``milestones.confirmed`` 的 ``object.rev``。

    与生产者 ``milestones.next_rev`` 同一口径（最大 ``object.rev`` 是已确认版本），
    不是“事件条数”：重复确认同一 rev 不会凭空多出一版。``object.rev`` 非法时拒
    （不能把它解释成“没有上一版”）。
    """
    from .ledger_store import Ledger

    revisions: set[int] = set()
    for event in Ledger(root).verified_events():
        if event.get("type") != "milestones.confirmed":
            continue
        obj = event.get("object")
        if not isinstance(obj, dict) or obj.get("kind") != "milestone":
            raise StoreError(
                "E_FIELD_MISSING",
                "milestones.confirmed 缺 object{kind,id,rev}：注册版本无从确认",
                path="/registry",
            )
        rev = obj.get("rev")
        if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
            raise StoreError(
                "E_FIELD_MISSING",
                f"milestones.confirmed.object.rev 不合法：{rev!r}",
                path="/registry",
            )
        revisions.add(rev)
    return sorted(revisions)


def _registry_entry(root: str | Path, kind: str, artifact_id: str, revision: int) -> dict:
    """取注册表里该 ``(kind,id,rev)`` 的条目；没有就抛。"""
    if kind == "prd":
        from .prd_registry import find_entry, load_registry

        entry = find_entry(load_registry(root), artifact_id, revision)
    elif kind == "drawing":
        from .drawing_registry import find_entry, load_registry

        entry = find_entry(load_registry(root), artifact_id, revision)
    elif kind == "arch":
        from .arch_snapshot import REGISTRY

        try:
            data = json.loads((Path(root) / REGISTRY).read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise StoreError(
                "E_FIELD_MISSING", f"{REGISTRY.as_posix()} 读不了：{exc}", path="/registry",
            ) from exc
        rows = data.get("archs") if isinstance(data, dict) else None
        entry = next(
            (
                row for row in (rows or [])
                if isinstance(row, dict) and row.get("arch_id") == artifact_id
                and row.get("revision") == revision
            ),
            None,
        )
    else:
        return {}
    if entry is None:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{kind} {artifact_id} rev{revision} 没有注册记录",
            path="/input/pins",
        )
    return entry


def _registered_prd_hash(root: str | Path, entry: dict, artifact_id: str, revision: int) -> str:
    """PRD 的内容哈希：注册表值 + 快照封套 ``machine`` 重算，两处必须一致。"""
    from .canonical import prd_hash

    digest = entry.get("prd_hash")
    if not _is_hex64(digest):
        raise StoreError(
            "E_FIELD_MISSING", f"prd {artifact_id} rev{revision} 缺 prd_hash", path="/registry",
        )
    label = f"prd/{artifact_id}.rev{revision}.json"
    try:
        payload = json.loads((Path(root) / label).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 读不了/不是合法 JSON（{exc}）：内容哈希无从复核",
            path="/input/pins",
        ) from exc
    machine = payload.get("machine") if isinstance(payload, dict) else None
    if (
        not isinstance(machine, dict)
        or payload.get("prd_hash") != digest
        or prd_hash(machine) != digest
    ):
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的封套 prd_hash/machine 与注册表的 {digest} 不符："
            "上游 pin 不可核",
            path="/input/pins",
        )
    return digest


def _registered_arch_hash(root: str | Path, entry: dict, artifact_id: str, revision: int) -> str:
    """ARCH 的内容哈希：注册表值 + 快照机器块重算 ``content_digest``，两处必须一致。"""
    from . import arch_schema

    digest = entry.get("arch_hash")
    if not _is_hex64(digest):
        raise StoreError(
            "E_FIELD_MISSING", f"arch {artifact_id} rev{revision} 缺 arch_hash", path="/registry",
        )
    label = f"arch/{artifact_id}.rev{revision}.md"
    try:
        text = (Path(root) / label).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{label} 读不了：{exc}", path="/input/pins",
        ) from exc
    block, problems = arch_schema.parse(text)
    if block is None or problems:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 里没有可解析的 codist-arch 机器块：内容哈希无从复核",
            path="/input/pins",
        )
    if arch_schema.content_digest(block) != digest:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的机器块内容哈希与注册表的 {digest} 不符：上游 pin 不可核",
            path="/input/pins",
        )
    return digest


def _registered_drawing_hash(
    root: str | Path, entry: dict, artifact_id: str, revision: int
) -> str:
    """图纸内容哈希：注册表值 == 快照 ``drawing_hash`` == 账本 ``drawing.validated``。

    只看 json 里自带的 ``drawing_hash`` 不够：改了 tasks/architecture 而保留该字段，
    自证仍然通过。这里同时核**账本事件**的 ``json_hash``（快照字节 sha256）与
    ``drawing_hash``（内容哈希），三者缺一即拒。
    """
    from .ledger_store import Ledger

    digest = entry.get("drawing_hash")
    if not _is_hex64(digest):
        raise StoreError(
            "E_FIELD_MISSING",
            f"drawing {artifact_id} rev{revision} 缺 drawing_hash",
            path="/registry",
        )
    label = f"drawings/{artifact_id}.rev{revision}.json"
    try:
        raw = (Path(root) / label).read_bytes()
    except OSError as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{label} 读不了：{exc}", path="/input/pins",
        ) from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{label} 读不了/不是合法 JSON：{exc}", path="/input/pins",
        ) from exc
    if not isinstance(data, dict) or data.get("drawing_hash") != digest:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的 drawing_hash 与注册表的 {digest} 不符：上游 pin 不可核",
            path="/input/pins",
        )
    try:
        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本不可读（{type(exc).__name__}: {exc}）：图纸内容哈希无从复核",
            path="/input/pins",
        ) from exc
    payloads = [
        event["payload"] for event in events
        if event.get("type") == "drawing.validated"
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("drawing_id") == artifact_id
        and event["payload"].get("revision") == revision
    ]
    json_hash = sha256_hex(raw)
    if not payloads:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本没有 {artifact_id} rev{revision} 的 drawing.validated："
            "图纸内容哈希不能由文件自证",
            path="/input/pins",
        )
    if not any(
        payload.get("json_hash") == json_hash
        and payload.get("drawing_hash") == digest
        for payload in payloads
    ):
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的字节 sha256 或 drawing_hash 与账本事件不符：快照被改过",
            path="/input/pins",
        )
    return digest


_EVENT_TYPE = {
    "prd": "prd.registered", "arch": "arch.registered", "drawing": "drawing.validated",
}
_ID_KEY = {"prd": "prd_id", "arch": "arch_id", "drawing": "drawing_id"}
_HASH_KEY = {"prd": "prd_hash", "arch": "arch_hash", "drawing": "drawing_hash"}


def _ledger_registrations(
    root: str | Path, kind: str, artifact_id: str, revision: int | None = None,
) -> dict[int, str]:
    """从**已验证账本**取 ``(kind,id)`` 的注册事实：``revision → 内容哈希``。

    账本是真值、注册表是投影：本仓真实的 ``arch/REGISTRY.json`` 只有 rev3/rev4，
    但账本有到 rev17 的 ``arch.registered``。只用投影会把已注册版本误判成“没注册”。
    """
    from .ledger_store import Ledger

    event_type = _EVENT_TYPE.get(kind)
    if event_type is None:
        return {}
    try:
        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本不可读/不可验证（{type(exc).__name__}: {exc}）：注册事实无从确认",
            path="/registry",
        ) from exc
    facts: dict[int, str] = {}
    for event in events:
        if event.get("type") != event_type:
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get(_ID_KEY[kind]) != artifact_id:
            continue
        rev = payload.get("revision")
        if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
            raise StoreError(
                "E_FIELD_MISSING",
                f"账本 {event_type} 的 revision 不合法：{rev!r}",
                path="/registry",
            )
        digest = payload.get(_HASH_KEY[kind])
        if not _is_hex64(digest):
            raise StoreError(
                "E_FIELD_MISSING",
                f"账本 {event_type} 缺 64 位 {_HASH_KEY[kind]}",
                path="/registry",
            )
        facts[rev] = digest
    if revision is not None:
        return {revision: facts[revision]} if revision in facts else {}
    return facts


def registered_content_hash(
    root: str | Path, kind: str, artifact_id: str, revision: int
) -> str:
    """已注册制品的**内容哈希**（``prd_hash`` / ``arch_hash`` / ``drawing_hash``）。

    上游 pin 的 ``hash`` 是这个内容哈希，不是快照文件的字节 sha256：PRD 快照是带
    ``machine`` 的封套、ARCH 快照是 markdown，文件字节与机器块内容哈希天然不同。

    判据顺序：**账本事件**给出注册事实（真值）→ 用快照字节重算内容哈希 → 与注册
    投影（若存在该条）交叉核对。三者不一致即拒。
    """
    problems = check_identity(root, kind, artifact_id, revision)
    if problems:
        raise StoreError(problems[0]["code"], problems[0]["message"])
    registered = registered_revisions(root, kind, artifact_id)
    if revision not in registered:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{kind} {artifact_id} rev{revision} 没有注册记录（已注册 {registered}）",
            path="/input/pins",
        )
    ledger = _ledger_registrations(root, kind, artifact_id, revision)
    ledger_hash = ledger.get(revision)
    if kind == "milestones":
        # 计划没有 `.rev<n>` 产物、账本也不记 plan hash：用“文件内容 + 账本确认事件
        # 的 prd/arch pin”做可核凭据，而不是跳过内容复核。
        return _milestone_content_hash(root, revision)
    if ledger_hash is not None:
        try:
            entry = _registry_entry(root, kind, artifact_id, revision)
        except StoreError:
            entry = {}
        if entry and entry.get(_HASH_KEY[kind]) != ledger_hash:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{kind} {artifact_id} rev{revision} 的注册表 "
                f"{entry.get(_HASH_KEY[kind])} 与账本 {ledger_hash} 不符：注册事实矛盾",
                path="/input/pins",
            )
        return _verify_content(root, kind, artifact_id, revision, ledger_hash)
    entry = _registry_entry(root, kind, artifact_id, revision)
    if kind == "prd":
        return _registered_prd_hash(root, entry, artifact_id, revision)
    if kind == "arch":
        return _registered_arch_hash(root, entry, artifact_id, revision)
    if kind == "drawing":
        return _registered_drawing_hash(root, entry, artifact_id, revision)
    raise StoreError(
        "E_FIELD_OUT_OF_RANGE", f"{kind} 没有内容哈希口径", path="/input/pins",
    )


def _milestone_content_hash(root: str | Path, revision: int) -> str:
    """里程碑计划的内容哈希：计划正文 + 账本 ``milestones.confirmed`` 的 pin 对账。

    计划是单文件（``docs/plan.milestones.json``），没有 ``.rev<n>`` 快照、账本事件也
    不记 plan hash；但确认事件的 ``object.rev`` / ``prd_id`` / ``prd_rev`` / ``arch``
    是注册事实。这里要求：该 revision 有确认事件，且计划里的 ``prd`` / ``arch`` pin
    与事件逐项一致，再用 canonical JSON 算内容哈希。
    """
    from .canonical import canonical_bytes
    from .ledger_store import Ledger

    try:
        data = json.loads((Path(root) / PLAN_LABEL).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{PLAN_LABEL} 读不了/不是合法 JSON：{exc}",
            path="/input/artifacts",
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("milestones"), list):
        raise StoreError(
            "E_FIELD_MISSING", f"{PLAN_LABEL} 不是计划对象（缺 milestones 数组）",
            path="/input/artifact",
        )
    try:
        events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本不可读（{type(exc).__name__}: {exc}）：计划确认事实无从复核",
            path="/input/artifact",
        ) from exc
    payloads = [
        event["payload"] for event in events
        if event.get("type") == "milestones.confirmed"
        and isinstance(event.get("payload"), dict)
        and isinstance(event.get("object"), dict)
        and event["object"].get("rev") == revision
    ]
    if not payloads:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本没有 plan rev{revision} 的 milestones.confirmed："
            "计划内容不能由文件自证",
            path="/input/artifact",
        )
    payload = payloads[-1]
    # ``plan_digest``（T12 的 P1 修复）：confirm 路径追加的正文摘要。有摘要时按它
    # 判计划绑定——同计数但改 after/to_state 的篡改会被判 stale；没有摘要的是历史
    # 事件，不能让历史事件变成硬红，但**必须可见降级**（由 :func:`binding` 报
    # ``degraded=["milestones.plan_digest"]`` 并给一条 P2 债）。
    recorded_digest = payload.get("plan_digest")
    if recorded_digest is not None:
        from .canonical import canonical_bytes

        actual_digest = sha256_hex(canonical_bytes(data))
        if recorded_digest != actual_digest:
            raise StoreError(
                "E_REVIEW_RECORD_STALE",
                f"{PLAN_LABEL} 的正文摘要 {actual_digest} 与 milestones.confirmed 记的 "
                f"{recorded_digest} 不符：计划在确认后被改过（pin/计数相同也不成立）",
                path="/input/artifact",
            )

    problem = _plan_pin_count_problem(data, payload)
    if problem is not None:
        raise StoreError("E_FIELD_MISSING", problem, path="/input/artifact")
    return sha256_hex(canonical_bytes(data))


def _plan_pin_count_problem(data: dict[str, Any], payload: dict[str, Any]) -> str | None:
    """计划正文的 prd/arch pin 与两个计数必须与确认事件一致；不一致返回说明。

    有/没有 ``plan_digest`` 都要跑这一层：摘要是额外的事实，不是替代品。
    """
    plan_prd = _content_pin(data.get("prd"), "prd")
    if plan_prd is None or (
        payload.get("prd_id") != plan_prd["id"]
        or payload.get("prd_rev") != plan_prd["rev"]
    ):
        return (
            f"{PLAN_LABEL} 的 prd pin 与 milestones.confirmed 的 "
            f"(prd_id={payload.get('prd_id')}, prd_rev={payload.get('prd_rev')}) 不符"
        )
    plan_arch = _content_pin(data.get("arch"), "arch")
    if isinstance(payload.get("arch"), dict):
        # 事件声明了 ARCH：计划里删掉/写坏 ARCH pin 不能被“跳过比较”放行。
        if plan_arch is None:
            return (
                f"milestones.confirmed 带 ARCH pin，但 {PLAN_LABEL} 缺可解析的 "
                "arch{id,rev,hash}：上游 pin 不完整"
            )
        if (
            payload["arch"].get("id") != plan_arch["id"]
            or payload["arch"].get("rev") != plan_arch["rev"]
            or payload["arch"].get("hash") != plan_arch["hash"]
        ):
            return f"{PLAN_LABEL} 的 arch pin 与 milestones.confirmed 不符"
    milestones = data.get("milestones")
    if not isinstance(milestones, list):
        return f"{PLAN_LABEL} 缺 milestones 数组"
    if payload.get("milestone_count") != len(milestones):
        return (
            f"{PLAN_LABEL} 有 {len(milestones)} 个里程碑，"
            f"milestones.confirmed 记的是 {payload.get('milestone_count')}："
            "计划正文与确认事件不一致"
        )
    requirement_milestone = data.get("requirement_milestone")
    if isinstance(requirement_milestone, (dict, list)):
        actual_requirements = len(requirement_milestone)
    elif requirement_milestone is None:
        actual_requirements = 0
    else:
        return f"{PLAN_LABEL}.requirement_milestone 必须是对象/数组"
    if payload.get("requirement_count") != actual_requirements:
        return (
            f"{PLAN_LABEL} 的需求分配有 {actual_requirements} 条，"
            f"milestones.confirmed 记的是 {payload.get('requirement_count')}："
            "计划正文与确认事件不一致"
        )
    return None


def _verify_content(
    root: str | Path, kind: str, artifact_id: str, revision: int, digest: str
) -> str:
    """按快照字节重算内容哈希，必须等于账本/注册表给的 ``digest``。"""
    if kind == "prd":
        from .canonical import prd_hash

        label = f"prd/{artifact_id}.rev{revision}.json"
        try:
            payload = json.loads((Path(root) / label).read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise StoreError(
                "E_FIELD_MISSING", f"{label} 读不了/不是合法 JSON：{exc}",
                path="/input/pins",
            ) from exc
        machine = payload.get("machine") if isinstance(payload, dict) else None
        if (
            not isinstance(machine, dict)
            or payload.get("prd_hash") != digest
            or prd_hash(machine) != digest
        ):
            raise StoreError(
                "E_FIELD_MISSING",
                f"{label} 的封套 prd_hash/machine 重算值与 {digest} 不符：快照被改过",
                path="/input/pins",
            )
        return digest
    if kind == "arch":
        from . import arch_schema

        label = f"arch/{artifact_id}.rev{revision}.md"
        try:
            text = (Path(root) / label).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise StoreError(
                "E_FIELD_MISSING", f"{label} 读不了：{exc}", path="/input/pins",
            ) from exc
        block, problems = arch_schema.parse(text)
        if block is None or problems:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{label} 里没有可解析的 codist-arch 机器块：内容哈希无从复核",
                path="/input/pins",
            )
        if arch_schema.content_digest(block) != digest:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{label} 的机器块内容哈希与 {digest} 不符：快照被改过",
                path="/input/pins",
            )
        return digest
    # drawing：账本同时给 json_hash（字节）与 drawing_hash（内容），两者都要核。
    label = f"drawings/{artifact_id}.rev{revision}.json"
    try:
        raw = (Path(root) / label).read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{label} 读不了/不是合法 JSON：{exc}", path="/input/pins",
        ) from exc
    json_hash = sha256_hex(raw)
    if not isinstance(data, dict) or data.get("drawing_hash") != digest:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的 drawing_hash 与 {digest} 不符：快照被改过",
            path="/input/pins",
        )
    event_json_hashes = _ledger_json_hashes(root, artifact_id, revision)
    if not event_json_hashes:
        raise StoreError(
            "E_FIELD_MISSING",
            f"账本没有 {artifact_id} rev{revision} 的 drawing.validated.json_hash："
            "图纸内容哈希不能由文件自证",
            path="/input/pins",
        )
    if json_hash not in event_json_hashes:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的字节 sha256 与账本事件不符：快照被改过",
            path="/input/pins",
        )
    return digest


def _ledger_json_hashes(root: str | Path, artifact_id: str, revision: int) -> set[str]:
    """该图纸版本在账本里的 ``json_hash``（快照字节 sha256）集合。"""
    from .ledger_store import Ledger

    hashes = set()
    for event in Ledger(root).verified_events():
        if event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if (
            isinstance(payload, dict)
            and payload.get("drawing_id") == artifact_id
            and payload.get("revision") == revision
            and _is_hex64(payload.get("json_hash"))
        ):
            hashes.add(payload["json_hash"])
    return hashes


def registered_upstream_pins(
    root: str | Path, kind: str, artifact_id: str, revision: int
) -> list[dict[str, Any]]:
    """从**已注册制品内容**读出它声明的上游 pin（``prd`` / ``arch``）。

    这是报告 ``pins`` 的完整性基准：删掉报告里的 pin 不会让校验跳过上游。
    PRD 没有上游；图纸读 ``prd`` 与 ``architecture.arch``；ARCH 读 ``prd``；
    里程碑计划读 ``prd`` 与 ``arch``。
    """
    if kind == "prd":
        return []
    if kind == "milestones":
        from .milestones import PLAN_SCHEMA

        try:
            data = json.loads((Path(root) / PLAN_LABEL).read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise StoreError(
                "E_FIELD_MISSING", f"{PLAN_LABEL} 读不了/不是合法 JSON：{exc}",
                path="/input/pins",
            ) from exc
        if not isinstance(data, dict):
            raise StoreError(
                "E_FIELD_MISSING", f"{PLAN_LABEL} 不是 JSON 对象", path="/input/pins",
            )
        pins = [_pin_or_error(data.get("prd"), "prd", PLAN_LABEL)]
        if data.get("arch") is not None:
            pins.append(_pin_or_error(data.get("arch"), "arch", PLAN_LABEL))
        elif data.get("schema") == PLAN_SCHEMA:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{PLAN_LABEL} 是 {PLAN_SCHEMA} 却没有 arch pin：上游集合不完整",
                path="/input/pins",
            )
        return pins
    current = read_registered(root, kind, artifact_id, revision)
    try:
        text = (Path(root) / current["path"]).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING", f"{current['label']} 读不了：{exc}", path="/input/pins",
        ) from exc
    if kind == "drawing":
        try:
            document = json.loads(text)
        except ValueError as exc:
            raise StoreError(
                "E_FIELD_MISSING",
                f"{current['label']} 不是合法 JSON：{exc}",
                path="/input/pins",
            ) from exc
        if not isinstance(document, dict):
            raise StoreError(
                "E_FIELD_MISSING",
                f"{current['label']} 不是 JSON 对象：上游 pin 读不出来",
                path="/input/pins",
            )
        pins = [_pin_or_error(document.get("prd"), "prd", current["label"])]
        architecture = document.get("architecture")
        arch_value = (
            architecture.get("arch") if isinstance(architecture, dict) else None
        )
        if arch_value is not None:
            pins.append(_drawing_arch_pin(arch_value, current["label"]))
        return pins
    from . import arch_schema

    block, problems = arch_schema.parse(text)
    if block is None or problems:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{current['label']} 里没有可解析的 codist-arch 机器块：上游 pin 读不出来",
            path="/input/pins",
        )
    return [_pin_or_error(block.get("prd"), "prd", current["label"])]


def _content_pin(value: Any, kind: str) -> dict[str, Any] | None:
    """``{id,rev,hash}`` → 上游 pin；形状不符返回 ``None``。"""
    if (
        not isinstance(value, dict)
        or set(value) != {"id", "rev", "hash"}
        or not isinstance(value.get("id"), str)
        or not isinstance(value.get("rev"), int)
        or isinstance(value.get("rev"), bool)
        or not _is_hex64(value.get("hash"))
    ):
        return None
    return {"kind": kind, "id": value["id"], "rev": value["rev"], "hash": value["hash"]}


def _pin_or_error(value: Any, kind: str, label: str) -> dict[str, Any]:
    """必需的上游 pin：缺失/坏形状都拒（“读不出来”不等于“没有上游”）。"""
    if value is None:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 缺 {kind} 上游 pin：输入绑定不完整",
            path="/input/pins",
        )
    pin = _content_pin(value, kind)
    if pin is None:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的 {kind} pin 不是 {{id,rev,hash}}：上游集合不可核",
            path="/input/pins",
        )
    return pin


def _drawing_arch_pin(value: Any, label: str) -> dict[str, Any]:
    """图纸 ``architecture.arch`` 的 pin：真实产物的形状是 ``{arch_id,revision,hash}``。

    ``prd`` 用 ``{id,rev,hash}``，图纸的 architecture 用 ``{arch_id,revision,hash}``
    （见 ``drawing_registry.artifact_document``）；两种都接受，但形状坏掉时拒。
    """
    if isinstance(value, dict) and set(value) == {"arch_id", "revision", "hash"}:
        normalized = {"id": value["arch_id"], "rev": value["revision"],
                      "hash": value["hash"]}
        pin = _content_pin(normalized, "arch")
        if pin is not None:
            return pin
    pin = _content_pin(value, "arch")
    if pin is None:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{label} 的 arch pin 不是 {{arch_id,revision,hash}} / {{id,rev,hash}}："
            "上游集合不可核",
            path="/input/pins",
        )
    return pin


def registered_revisions(
    root: str | Path, kind: str, artifact_id: str
) -> list[int]:
    """该 ``(kind, id)`` 的**已注册** revision（升序）；注册表坏掉抛 ``StoreError``。

    这是“已注册”的唯一读取面：账本注册事实（真值）与注册投影（缓存）取并集。
    只读投影会把“账本有、投影缺”的版本误判成未注册（真实仓库的 ARCH 投影只到
    rev4，账本到 rev17）。注册表缺失 = 没有登记（``[]``），存在但读不了 = 抛。
    """
    problems = check_kind(kind)
    if problems:
        raise StoreError(problems[0]["code"], problems[0]["message"])
    if not isinstance(artifact_id, str) or _ID[kind].fullmatch(artifact_id) is None:
        return []
    try:
        if kind == "prd":
            registry = _prd_revisions(root, artifact_id)
        elif kind == "drawing":
            registry = _drawing_revisions(root, artifact_id)
        elif kind == "milestones":
            return _milestone_revisions(root)
        else:
            registry = _arch_revisions(root, artifact_id)
        ledger = sorted(_ledger_registrations(root, kind, artifact_id))
        return sorted(set(registry) | set(ledger))
    except StoreError:
        raise
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{kind} 注册表读不了（{type(exc).__name__}: {exc}）："
            "不能把读取失败当成“没有已注册版本”",
            path="/registry",
        ) from exc


def read_registered(
    root: str | Path, kind: str, artifact_id: str, revision: int
) -> dict[str, Any]:
    """读**已注册**制品字节并算哈希；读不到/未登记即抛 :class:`StoreError`。

    返回 ``{label, sha256, bytes_len, path}``。``label``/``path`` 都是仓库相对
    POSIX 路径；候选后缀按 :data:`KIND_SUFFIXES` 的顺序，**不读工作稿**；并且
    先核 ``(kind,id,rev)`` 有注册记录——孤立快照不算已注册。
    """
    problems = check_identity(root, kind, artifact_id, revision)
    if problems:
        raise StoreError(problems[0]["code"], problems[0]["message"])
    registered = registered_revisions(root, kind, artifact_id)
    if revision not in registered:
        raise StoreError(
            "E_FIELD_MISSING",
            f"{kind} {artifact_id} rev{revision} 没有注册记录"
            f"（已注册 {registered}）：文件名像快照不等于已注册，"
            "先注册该版本再评审",
            path="/input/artifact/rev",
        )
    tried: list[str] = []
    for relative in candidate_paths(root, kind, artifact_id, revision):
        target = Path(root) / relative
        tried.append(relative)
        if not target.is_file():
            continue
        try:
            data = target.read_bytes()
        except OSError as exc:
            raise StoreError(
                "E_FIELD_MISSING", f"{relative} 读不到：{exc}",
            ) from exc
        return {
            "label": relative,
            "sha256": sha256_hex(data),
            "bytes_len": len(data),
            "path": relative,
        }
    raise StoreError(
        "E_FIELD_MISSING",
        f"按 (kind={kind}, id={artifact_id}, rev={revision}) 读不到已注册制品 "
        f"（试过 {tried}）：不退回工作稿，先注册该版本再评审",
    )


def latest_revision(root: str | Path, kind: str, artifact_id: str) -> int | None:
    """该制品当前**最新已注册** revision；没有登记返回 ``None``。

    与 :func:`registered_revisions` 同一份事实（``milestones`` 也用确认条数，
    不再“文件存在就算 rev1”），注册表读不了返回 ``None`` 由调用方按不可证处理。
    """
    try:
        revisions = registered_revisions(root, kind, artifact_id)
    except StoreError:
        return None
    return max(revisions) if revisions else None


def plan_binding(
    root: str | Path, revision: int, *,
    owner: str = "supervisor", due: str = "2026-12-31",
) -> dict[str, Any]:
    """里程碑计划的绑定报告（REQ-138 的 P1 修复：``plan_digest`` 有/无两条路径）。

    - **有** ``plan_digest``：按正文摘要判绑定；摘要不符 → ``E_REVIEW_RECORD_STALE``；
    - **没有**（历史事件）：不静默放行，返回 ``degraded=["milestones.plan_digest"]``
      与一条带 owner/到期 的 **P2 债**（不是 P3、不是 warning）；调用方负责把这条债
      登记进共享表。

    返回 ``{ok, code, message, digest, degraded, debt}``；不抛异常给 CLI。
    """
    result: dict[str, Any] = {
        "ok": False, "code": "", "message": "", "digest": None,
        "degraded": [], "debt": [],
    }
    try:
        data = json.loads((Path(root) / PLAN_LABEL).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("milestones"), list):
            raise StoreError(
                "E_FIELD_MISSING", f"{PLAN_LABEL} 不是计划对象（缺 milestones 数组）",
                path="/input/artifact",
            )
        from .canonical import canonical_bytes
        from .ledger_store import Ledger

        events = Ledger(root).verified_events()
    except StoreError as exc:
        result.update(code=exc.code, message=exc.detail)
        return result
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        result.update(code="E_FIELD_MISSING",
                      message=f"计划绑定读不了（{type(exc).__name__}: {exc}）")
        return result
    digest = sha256_hex(canonical_bytes(data))
    payloads = [
        event["payload"] for event in events
        if event.get("type") == "milestones.confirmed"
        and isinstance(event.get("object"), dict)
        and event["object"].get("rev") == revision
        and isinstance(event.get("payload"), dict)
    ]
    if not payloads:
        result.update(
            code="E_FIELD_MISSING",
            message=f"账本没有 plan rev{revision} 的 milestones.confirmed",
        )
        return result
    payload = payloads[-1]
    # pin 与两个计数在**有/没有摘要时都要核**：摘要是额外事实，不是替代品。
    fact_problem = _plan_pin_count_problem(data, payload)
    if fact_problem is not None:
        result.update(code="E_FIELD_MISSING", message=fact_problem)
        return result
    recorded = payload.get("plan_digest")
    if recorded is not None:
        if recorded != digest:
            result.update(
                code="E_REVIEW_RECORD_STALE",
                message=(
                    f"{PLAN_LABEL} 的正文摘要 {digest} 与 milestones.confirmed 记的 "
                    f"{recorded} 不符：计划在确认后被改过（pin/计数相同也不成立）"
                ),
            )
            return result
    else:
        result["degraded"] = ["milestones.plan_digest"]
        result["debt"] = [{
            "id": "P2-PLAN-DIGEST",
            "severity": "p2",
            "status": "open",
            "owner": owner,
            "due": due,
            "artifact": PLAN_LABEL,
            "summary": (
                f"历史 milestones.confirmed（plan rev{revision}）缺计划正文摘要："
                "计划绑定降级为 pin + 两个计数，同计数改 after/to_state 无法发现"
            ),
        }]
    result.update(ok=not result["code"], digest=digest)
    return result


#: 历史评审记录 schema：只读可查，但不得作为注册/派工依据。
HISTORY_SCHEMAS = frozenset({"codist/review@1", "codist/prd-review@1"})
#: 拆分建议的裁决闭集（REQ-138）。
SPLIT_DECISIONS = frozenset({"accept", "reject", "defer"})
SPLIT_DECISIONS_SCHEMA = "codist/split-decisions@1"


def history(root: str | Path, *, kind: str | None = None) -> list[dict[str, Any]]:
    """列出 ``reviews/`` 下只读兼容的历史记录（``@1`` / ``prd-review@1``）。

    每条都带 ``readable=True`` 与 ``release_bearing=False``：能读、能查，**不冒充**
    注册/派工许可（AC-163/c4）。``kind`` 过滤 ``prd`` / ``arch`` / ``drawing`` /
    ``milestones``；未知 kind 返回 ``[]``（不让调用方拿名字猜）。
    """
    directory = Path(root) / "reviews"
    entries: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if not isinstance(data, dict) or data.get("schema") not in HISTORY_SCHEMAS:
            continue
        artifact = data.get("artifact") if isinstance(data.get("artifact"), dict) else {}
        artifact_kind = artifact.get("kind") if isinstance(artifact.get("kind"), str) else ""
        if kind is not None and artifact_kind != kind:
            continue
        nested = data.get("review") if isinstance(data.get("review"), dict) else {}
        conclusion = data.get("conclusion", nested.get("conclusion"))
        entries.append({
            "path": path.relative_to(Path(root)).as_posix(),
            "schema": data.get("schema"),
            "readable": True,
            "release_bearing": False,
            "artifact": {
                "kind": artifact_kind,
                "id": artifact.get("id") if isinstance(artifact.get("id"), str) else "",
                "rev": artifact.get("rev") if isinstance(artifact.get("rev"), int) else None,
            },
            "conclusion": conclusion if isinstance(conclusion, str) else None,
        })
    return entries


def _split_decisions(root: Path) -> dict[tuple[str, str], str]:
    """读 ``reviews/<PRD>.split-decisions.json``；键是 ``(prd_id, req_id)``。

    裁决按 PRD 隔离：PRD-A 对 ``REQ-01`` 的裁决不得解除 PRD-B 的同编号建议。
    """
    decisions: dict[tuple[str, str], str] = {}
    suffix = ".split-decisions.json"
    for path in sorted((root / "reviews").glob(f"*{suffix}")):
        prd_id = path.name[: -len(suffix)]
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if not isinstance(data, dict) or data.get("schema") != SPLIT_DECISIONS_SCHEMA:
            continue
        for item in data.get("items") or []:
            if not isinstance(item, dict):
                continue
            req_id, decision = item.get("req_id"), item.get("decision")
            if isinstance(req_id, str) and decision in SPLIT_DECISIONS:
                decisions[(prd_id, req_id)] = str(decision)
    return decisions


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    """债务/裁决类拒绝的构造器；码来自既有码表（``review_schema.finding`` 的闭集
    只覆盖报告形状，不含 ``E_DECISION_MISSING``）。"""
    return {"code": code, "severity": "block", "path": path, "message": message}


def split_decision_problems(root: str | Path) -> list[dict[str, str]]:
    """PRD 评审里的 ``split`` 建议必须先裁决（accept/reject/defer）才进 M6 收口。

    机器候选集来自 ``reviews/PRD-*.rev*.review.json`` 的 ``atomicity.candidates``；
    裁决来自 ``reviews/<PRD>.split-decisions.json``（``codist/split-decisions@1``）。
    未裁决的每一条都是 ``E_DECISION_MISSING``，挡收口（AC-163/c3），不是 warning。
    """
    path_root = Path(root)
    decisions = _split_decisions(path_root)
    # 累计**所有**历史评审记录的 split 候选（按 (prd_id, req_id) 去重）：新一版评审
    # 不能把上一版尚未裁决的建议悄悄丢掉（rev29 的 REQ-18、rev30 的 REQ-130 都曾
    # 在更新的记录里消失）。
    candidates: dict[tuple[str, str], Path] = {}
    for path in sorted((path_root / "reviews").glob("*.review.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        artifact = data.get("artifact") if isinstance(data.get("artifact"), dict) else {}
        prd_id = artifact.get("id") if isinstance(artifact.get("id"), str) else path.stem
        atomicity = data.get("atomicity")
        items = atomicity.get("candidates") if isinstance(atomicity, dict) else None
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict) or item.get("conclusion") != "split":
                continue
            req_id = item.get("req_id")
            if not isinstance(req_id, str) or not req_id.strip():
                continue
            candidates.setdefault((prd_id, req_id), path)
    problems: list[dict[str, str]] = []
    for (prd_id, req_id), _path in sorted(candidates.items()):
        if decisions.get((prd_id, req_id)) in SPLIT_DECISIONS:
            continue
        problems.append(_finding(
            "E_DECISION_MISSING",
            f"/atomicity/candidates/{prd_id}/{req_id}",
            f"拆分建议 {prd_id} {req_id} 未裁决（accept/reject/defer）："
            "未裁决不进 M6 收口（AC-163/c3）；补 "
            f"reviews/{prd_id}.split-decisions.json",
        ))
    return problems


def binding(
    root: str | Path, kind: str, artifact_id: str, revision: int, *,
    owner: str = "supervisor", due: str = "2026-12-31",
) -> dict[str, Any]:
    """:func:`read_registered` 的“可断言”包装：失败也返回结构，不抛给 CLI。

    返回 ``{ok, code, message, input, degraded, debt}``；``ok=True`` 时 ``input``
    就是 ``{label, sha256, bytes_len, path}``。``milestones`` 额外带计划绑定报告：
    历史事件缺 ``plan_digest`` 时 ``degraded=["milestones.plan_digest"]`` 且
    ``debt`` 非空（P2，带 owner/到期），不静默放行。
    """
    result: dict[str, Any] = {
        "ok": False, "code": "", "message": "", "input": None,
        "degraded": [], "debt": [],
    }
    if kind == "milestones":
        report = plan_binding(root, revision, owner=owner, due=due)
        result["degraded"] = list(report["degraded"])
        result["debt"] = [dict(item) for item in report["debt"]]
        if not report["ok"]:
            result.update(code=report["code"], message=report["message"])
            return result
    try:
        payload = read_registered(root, kind, artifact_id, revision)
    except StoreError as exc:
        result.update(code=exc.code, message=exc.detail)
        return result
    result.update(ok=True, input=payload)
    return result

