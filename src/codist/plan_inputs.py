"""从工程目录装载施工进度所需的事实与编辑判断。"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import arch_schema, arch_snapshot, ledger_store, run_debt
from .plan_model import fold

PRD_PATTERN = re.compile(r"```codist-prd\s*\n(.*?)\n```", re.S)
DRAWING_PATTERN = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)
ARCH_DEBT_TABLES = {"layers": ("arch/layers-allowlist.json", list), "clock": ("arch/clock-allowlist.json", list),
                    "ratchet": ("arch/ratchet.json", dict)}


def read_milestone_json(root: str | Path = ".") -> Any:
    return json.loads((Path(root) / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))


def first_claim_prd(root: str | Path = ".") -> dict[str, Any] | None:
    from .prd_parse import parse_document

    directory = Path(root) / "prd"
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        try:
            block, findings = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if block is not None and not findings:
            return block
    return None


def _machine_block(path: Path, pattern: re.Pattern[str]) -> dict[str, Any] | None:
    match = pattern.search(path.read_text(encoding="utf-8"))
    if match is None:
        return None
    block = json.loads(match.group(1))
    return block if isinstance(block, dict) else None


def load_prd(root: Path) -> dict[str, Any]:
    for path in sorted((root / "prd").glob("*.md")):
        block = _machine_block(path, PRD_PATTERN)
        if block is not None:
            return block
    raise ValueError("prd/ 下没有带 codist-prd 机器块的文件")


def load_drawings(root: Path) -> list[dict[str, Any]]:
    blocks = []
    for path in sorted((root / "drawings").glob("*.md")):
        block = _machine_block(path, DRAWING_PATTERN)
        if block is not None:
            blocks.append(block)
    return blocks


def load_events(root: Path) -> list[dict[str, Any]]:
    return ledger_store.events(root)


def load_editorial(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    docs = root / "docs"
    milestones = json.loads((docs / "plan.milestones.json").read_text(encoding="utf-8"))
    gaps_path = docs / "plan.gaps.json"
    gaps = json.loads(gaps_path.read_text(encoding="utf-8")) if gaps_path.exists() else {}
    return milestones, gaps


def derive(root: Path) -> dict[str, Any]:
    prd, drawings = load_prd(root), load_drawings(root)
    return fold(load_events(root), prd, drawings, load_editorial(root))


def _load_json_table(path: Path, expected_type: type) -> dict[str, Any]:
    empty: Any = [] if expected_type is list else {}
    if not path.is_file():
        return {"present": False, "rows": empty, "error": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {"present": True, "rows": empty, "error": f"无法读取 {path.name}：{exc}"}
    if not isinstance(data, expected_type):
        label = "数组" if expected_type is list else "对象"
        return {"present": True, "rows": empty, "error": f"{path.name} 必须是 JSON {label}"}
    return {"present": True, "rows": data, "error": None}


def load_debt_tables(root: str | Path = ".") -> dict[str, Any]:
    return {**{key: _load_json_table(Path(root) / path, shape) for key, (path, shape) in ARCH_DEBT_TABLES.items()},
            "run_debt": run_debt.load(root)}


def load_close_debt_snapshot(root: Path, supplements: Mapping[str, str]) -> dict[str, Any]:
    """读取收口债 JSON 表，保留既有三张 ARCH 例外表与 RUN-DEBT 的读盘口径。"""
    return {**load_debt_tables(root), **{key: _load_json_table(root / path, dict) for key, path in supplements.items()}}


def load_registered_arch(
    root: str | Path = ".",
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """从已验证账本的 ``arch.registered`` 取最新已注册 ARCH，并核对快照字节与内容哈希。

    绝不读取工作区未注册草稿 ``arch/ARCH-*.md``，也不接受调用方传入的“事件”绕过
    账本验证；账本不可验、无注册事件、快照缺失或字节/内容哈希不符时返回
    ``(None, findings)``（非空 block findings）。
    """
    base = Path(root)
    try:
        verified: Sequence[Mapping[str, Any]] = ledger_store.Ledger(base).verified_events()
    except (ledger_store.LedgerError, OSError, ValueError) as exc:
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_MISSING", "/arch", f"账本不可验证，无法确定已注册 ARCH：{exc}"
        )]

    latest: tuple[int, int, dict[str, Any]] | None = None
    for idx, event in enumerate(verified):
        if not isinstance(event, Mapping) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        rev = payload.get("revision")
        if type(rev) is not int or rev < 1:
            continue
        seq = event.get("seq")
        order = (rev, seq if type(seq) is int else idx)
        if latest is None or order >= (latest[0], latest[1]):
            latest = (order[0], order[1], dict(payload))

    if latest is None:
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_MISSING", "/arch",
            "账本没有已注册的 arch.registered 事件；存在 src/codist 时不得跳过 ARCH 完备性核验",
        )]

    payload = latest[2]
    arch_id, revision = payload.get("arch_id"), payload.get("revision")
    snapshot = payload.get("snapshot")
    if not isinstance(arch_id, str) or not isinstance(snapshot, dict):
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_MISSING", "/arch",
            f"最新已注册 ARCH（{arch_id} rev{revision}）缺少可核验快照字段",
        )]
    expected_rel = arch_snapshot.snapshot_rel(arch_id, revision)
    if snapshot.get("path") != expected_rel:
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_HASH", "/arch",
            f"最新已注册 ARCH 快照路径必须是 {expected_rel}，实际 {snapshot.get('path')!r}",
        )]
    block, findings = arch_snapshot._verified_block(base, payload)
    if block is None or findings:
        return None, findings or [arch_schema.finding(
            "E_ARCH_SNAPSHOT_HASH", "/arch",
            f"已注册 ARCH 快照不可核验（{arch_id} rev{revision}）",
        )]
    return block, []


def load_arch(root: str | Path = ".") -> dict[str, Any] | None:
    """读取账本最新已注册且快照校验通过的 ``codist/arch@4`` 机器块；不可核返回 ``None``。"""
    block, findings = load_registered_arch(root)
    if block is None or findings or block.get("schema") != arch_schema.SCHEMA:
        return None
    return block


# ---------------------------------------------------------------- 收口重放依据
#: 收口重放依据（``codist/replay-basis@1``）的 schema 与落盘目录（里程碑一文件）。
REPLAY_BASIS_SCHEMA = "codist/replay-basis@1"
REPLAY_BASIS_DIR = ("docs", "closure", "replay-basis")
#: 注入的配对项 id 后缀，投影里因此看得见"这条绿灯是依据补的"。
REPLAY_PAIR_SUFFIX = ".basis"


def read_replay_basis(root: str | Path, milestone: str) -> dict[str, list[Mapping[str, Any]]]:
    """读收口重放依据；任何不合规都返回空表（fail-closed），该报的缺口照旧。"""
    path = Path(root).joinpath(*REPLAY_BASIS_DIR, f"{milestone}.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, Mapping) or data.get("schema") != REPLAY_BASIS_SCHEMA or data.get("milestone") != milestone:
        return {}
    entries = [entry for entry in data.get("entries") or () if isinstance(entry, Mapping)]
    superseded = [entry for entry in entries if entry.get("kind") == "superseded" and _basis_str(entry.get("superseded_by"))]
    reverified = [entry for entry in entries if entry.get("kind") == "red_reverified"
                  and _basis_str(entry.get("gate")) and _basis_str(entry.get("cmd")) and entry.get("exit_code") == 0]
    return {"superseded": superseded, "red_reverified": reverified}


def _basis_str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def apply_replay_basis(tasks: list[dict[str, Any]], root: str | Path, milestone: str) -> list[dict[str, Any]]:
    """就地改写 L1 输入：被承接的任务出列，红门补一条同命令、``expect_exit=0`` 的绿灯。

    补出来的绿灯走 ``closure_model`` 的既有红转绿配对通道，投影可见 ``<门>.basis``。
    """
    basis = read_replay_basis(root, milestone)
    if not basis:
        return tasks
    superseded = {(_basis_str(entry.get("drawing")), _basis_str(entry.get("task"))): entry
                  for entry in basis["superseded"]}
    reverified = basis["red_reverified"]
    kept: list[dict[str, Any]] = []
    for task in tasks:
        key = (_basis_str(task.get("drawing")), _basis_str(task.get("task")))
        if key in superseded:
            continue
        for entry in reverified:
            if (_basis_str(entry.get("drawing")), _basis_str(entry.get("task"))) != key:
                continue
            cmd, gate = _basis_str(entry.get("cmd")), _basis_str(entry.get("gate"))
            for item in list(task.get("evidence") or ()):
                if not isinstance(item, dict) or item.get("id") != gate:
                    continue
                if item.get("cmd") != cmd or item.get("expect_exit") == 0:
                    continue
                task["evidence"].append({"id": f"{gate}{REPLAY_PAIR_SUFFIX}", "cmd": cmd,
                                         "expect_exit": 0, "expect_code": None})
        kept.append(task)
    tasks[:] = kept
    return tasks
