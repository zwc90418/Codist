"""PRD 校验入口：把解析、结构、语义、一致性串起来。

契约见 ``docs/PRD.draft.md``。本模块只做**只读校验**；注册（写 json /
``prd/REGISTRY.json`` / ``prd.registered`` 事件）留给账本落地后的下一提交——
宁可暂时少一个副作用，也不写一半状态。

退出码：0 pass / 2 reject（有 finding）/ 3 内部或调用错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Sequence

from .codes import finding
from .prd_checks import check_consistency, check_registry, check_semantics
from .prd_parse import parse_document
from .prd_schema import check_ids, check_structure, is_int

REGISTRY_SCHEMA = "codist/prd-registry@1"
REGISTRY_PATH = Path("prd") / "REGISTRY.json"


def validate_machine(
    block: dict[str, Any],
    *,
    stage: str = "full",
    registry_entries: Iterable[dict[str, Any]] = (),
) -> list[dict[str, str]]:
    """校验机器块。``stage="list"`` 只做确认前的自检，不碰 registry。"""
    if stage not in {"list", "full"}:
        raise ValueError(f"未知阶段：{stage}")

    findings: list[dict[str, str]] = []
    check_structure(block, stage, findings)
    if findings:  # 结构错短路，避免后续检查产生噪音
        return findings

    check_ids(block, findings)
    if stage == "full":
        check_registry(block, registry_entries, findings)
    check_semantics(block, stage, findings)
    if stage == "full":
        check_consistency(block, findings)
    return findings


def load_registry(root: str | Path = ".") -> list[dict[str, Any]]:
    """读 ``prd/REGISTRY.json``；不存在视为空（第一份 PRD）。"""
    path = Path(root) / REGISTRY_PATH
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"registry 不是合法 JSON：{path}") from exc
    if not isinstance(data, dict) or data.get("schema") != REGISTRY_SCHEMA:
        raise RuntimeError(f"registry schema 必须是 {REGISTRY_SCHEMA}：{path}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError(f"registry entries 必须是数组：{path}")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("prd_id"), str):
            raise RuntimeError(f"registry 条目缺 prd_id：{path}")
        if not is_int(entry.get("revision")) or not isinstance(entry.get("prd_hash"), str):
            raise RuntimeError(f"registry 条目缺 revision / prd_hash：{path}")
    return entries


def check_file(
    path: str | Path,
    *,
    stage: str = "full",
    root: str | Path = ".",
) -> list[dict[str, str]]:
    """读一份 PRD 并校验；返回 findings（空列表即通过）。"""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [finding("E_BLOCK_NOT_JSON", "/", "文件不是合法 UTF-8，无法解析机器块")]

    block, parse_findings = parse_document(text)
    if block is None or parse_findings:
        return parse_findings
    entries = load_registry(root) if stage == "full" else ()
    return validate_machine(block, stage=stage, registry_entries=entries)


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示校验拒绝）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.prd")
    subcommands = parser.add_subparsers(dest="command", required=True)
    check = subcommands.add_parser("check", help="校验一份 PRD")
    check.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    check.add_argument(
        "--stage",
        choices=("list", "full"),
        default="full",
        help="list = 确认前自检；full = 正式校验（含 registry 与确认摘要）",
    )
    check.add_argument("--root", default=".", help="项目根目录（registry 相对它定位）")

    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.prd: {exc}", file=sys.stderr)
        return 3

    try:
        findings = check_file(args.file, stage=args.stage, root=args.root)
    except (OSError, RuntimeError) as exc:
        print(f"codist.prd: 内部错误：{exc}", file=sys.stderr)
        return 3

    print(json.dumps(findings, ensure_ascii=False, indent=2))
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
