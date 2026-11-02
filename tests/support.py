"""测试共用夹具：从设计文档里取样例 PRD。"""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

from codist import prd
from codist.canonical import prd_digest, prd_hash
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]
PRD_DOC = ROOT / "docs" / "PRD.draft.md"


def sample_block() -> dict:
    """取 ``docs/PRD.draft.md`` §4.2 的机器块（深拷贝，可随意改）。"""
    text = PRD_DOC.read_text(encoding="utf-8")
    block, findings = prd.parse_document(text)
    assert findings == [], findings
    assert block is not None
    return copy.deepcopy(block)


def sample_markdown(block: dict | None = None) -> str:
    """把机器块包成一份最小可校验的 PRD 文件内容。"""
    block = sample_block() if block is None else block
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# 样例\n\n正文只解释，不是契约。\n\n```codist-prd\n{body}\n```\n"


def signed_sample(at: str = "2026-10-20T00:00:00.000Z") -> dict:
    """样例 + 操作员确认 + 投影快照，可用于全量校验与注册。"""
    block = sample_block()
    block["confirmation"] = {
        "by": "operator",
        "at": at,
        "digest": prd_digest(block["requirements"], block["acceptance"]),
        "projection": {
            "requirements": copy.deepcopy(block["requirements"]),
            "acceptance": copy.deepcopy(block["acceptance"]),
        },
    }
    return block


def codes_of(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def drop_closed_milestone(root: Path, milestone: str = "M1") -> None:
    """把复制账本的当前段截断到指定里程碑收口之前，并删掉 HEAD 让读取面重建。

    T04 的冻结门要求“已收口里程碑不再接受新 revision”；需要验证注册/改写
    旧行为的夹具，必须回到收口前的世界。这里只截断到收口事件之前，不碰
    收口前的任何事件。当前段不存在或找不到收口事件时保持原样。
    """
    ledger = Ledger(root)
    path = ledger.path
    if not path.is_file():
        return
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    events = [json.loads(line) for line in lines]
    close_seq = next(
        (
            event["seq"]
            for event in events
            if event.get("type") == "milestone.closed"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("milestone_id") == milestone
        ),
        None,
    )
    if close_seq is None:
        return
    kept = [line for line, event in zip(lines, events) if event["seq"] < close_seq]
    path.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8", newline="")
    ledger.head_path.unlink(missing_ok=True)
    # 截断到收口前会连带删掉收口之后注册的 PRD 版本；夹具里的 PRD 正文仍是当前版，
    # 不补事件会让“PRD 已注册”与正文版本对不上（E_PRD_HASH_MISMATCH）。
    ensure_current_prd_event(root)


def ensure_current_prd_event(root: Path) -> None:
    """确保 root 的 PRD 正文版本在（可能被截断的）账本里有 ``prd.registered``。"""
    path = root / "prd" / "PRD-0001.md"
    if not path.is_file():
        return
    block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
    if block is None or findings:
        return
    ledger = Ledger(root)
    revision = block["revision"]
    content_hash = prd_hash(block)
    if ledger.find_event(
        "prd.registered",
        prd_id=block["prd_id"],
        revision=revision,
        prd_hash=content_hash,
    ) is not None:
        return
    confirmation = block["confirmation"]
    ledger.append(
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": block["prd_id"], "rev": revision},
        {
            "prd_id": block["prd_id"],
            "revision": revision,
            "prd_hash": content_hash,
            "digest": prd_digest(block["requirements"], block["acceptance"]),
            "title": block["title"],
            "req_count": len(block["requirements"]),
            "ac_count": len(block["acceptance"]),
            "confirmed_by": confirmation["by"],
            "confirmed_at": confirmation["at"],
        },
    )


def copy_unclosed_root(directory: str | Path, *, milestone: str = "M1") -> Path:
    """复制一份最小仓库根（PRD/图纸/账本/docs/OWNERS），并回到该里程碑收口前。

    给需要走真实 CLI、但又要验证“收口前语义”的负例用：调用方把 ``--root``
    指到它，夹具图与首行码断言都不受真仓库当前收口状态影响。
    """
    root = Path(directory) / "repo"
    root.mkdir()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp")
    for name in ("prd", "drawings", "ledger", "docs"):
        shutil.copytree(ROOT / name, root / name, ignore=ignore)
    shutil.copy2(ROOT / "OWNERS.json", root / "OWNERS.json")
    drop_closed_milestone(root, milestone)
    return root
