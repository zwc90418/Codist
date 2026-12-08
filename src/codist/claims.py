"""``codist.claims``：条款覆盖门 CLI（REQ-76）。"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import sys
from pathlib import Path

from . import claims_check, claims_store, prd_parse

CLAIM_SHAPE_CODE = "E_CLAIM_SHAPE"

#: ``--reset`` 的操作员确认：仓库既有的 ``operator@<时间或决定号>:<理由>`` 形式。
#: 时间/决定号部分不含冒号与空白；理由部分非空（允许其后出现冒号，例如时间戳里的冒号）。
OPERATOR_CONFIRM = re.compile(r"^operator@[^:\s]+:\S.*$")

CONFIRM_FORM = "operator@<时间或决定号>:<理由>"


def _operator_confirm(value: object) -> str:
    """校验并返回 ``--reset`` 的确认值；空白、缺失或格式不符都抛 ``PermissionError``。

    直接校验**原始字符串**：先 ``strip()`` 会把前导空白/尾随换行“洗掉”，让不匹配
    正则的值也通过。回显的也是原值。
    """
    text = value if isinstance(value, str) else ""
    if not text:
        raise PermissionError(f"--reset 需要操作员确认：--reset {CONFIRM_FORM}")
    if OPERATOR_CONFIRM.fullmatch(text) is None:
        raise PermissionError(
            f"--reset 的操作员确认必须是 {CONFIRM_FORM} 形式；实际是 {text!r}"
        )
    return text


def _requirements(path: str) -> dict[str, list[str]]:
    block, findings = prd_parse.parse_document(Path(path).read_text(encoding="utf-8"))
    if block is None or findings:
        raise ValueError("PRD 机器块不可用；先跑 codist.prd check --stage list")
    return {
        item["req_id"]: [ref for ref in item.get("source_refs") or [] if isinstance(ref, str)]
        for item in block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    }


def _fix_arg(value: str | Path) -> str:
    """为 PowerShell 或 POSIX shell 引用修复命令里的路径。"""
    text = str(value)
    if sys.platform == "win32":
        return "'" + text.replace("'", "''") + "'"
    return shlex.quote(text)


def init_merge(
    directory: str | Path,
    target: str | Path,
    *,
    write: bool,
    reset: bool = False,
    operator_confirm: str = "",
) -> dict[str, object]:
    """``init`` 的增量合并：既有 verdict/摘要原样保留，只为新条款生成骨架。

    ``reset=True`` 必须同时给符合 :data:`OPERATOR_CONFIRM` 的 ``operator_confirm``
    （操作员能力引用）；重建会丢弃不在当前文档里的旧条款，这是唯一允许清空既有判定的路径。
    确认值会回显在结果里，由 CLI 打到 stdout 留痕。
    """
    source = Path(directory)
    destination = Path(target)
    documents = claims_store.document_claims(source)
    existing = claims_store.load(destination) if destination.is_file() else None
    confirmation = ""

    if reset:
        confirmation = _operator_confirm(operator_confirm)
        data = claims_store.rebuild(documents)
        added = sorted(data["claims"])
        kept = 0
    else:
        data, added = claims_store.merge(existing, documents)
        kept = len(data["claims"]) - len(added)

    changed = existing is None or data != existing
    if write and changed:
        destination.parent.mkdir(parents=True, exist_ok=True)
        claims_store.save(destination, data)
    return {
        "target": destination.as_posix(),
        "total": len(data["claims"]),
        "added": len(added),
        "kept": kept,
        "changed": changed,
        "written": bool(write and changed),
        "reset": reset,
        "operator_confirm": confirmation,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.claims")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="逐条判定 + 覆盖闭包")
    check.add_argument("--prd", default="prd/PRD-0001.md")
    check.add_argument("--claims", default="reqdiscuss/codist/claims.json")
    check.add_argument("--project", default=None,
                       help="条款正文所在目录；缺省取 claims 文件的 project 字段，再退回 claims 文件父目录")
    check.add_argument("--strict", action="store_true",
                       help="条款级严判：拒 merged/waived、空/多 target、摘要漂移、未判定与 REQ 无人认领")
    check.add_argument("--json", action="store_true")
    init = sub.add_parser("init", help="按文档切出的条款增量合并 claims.json（只为新条款建骨架）")
    init.add_argument("--project", default="reqdiscuss/codist")
    init.add_argument("--claims", default=None)
    init.add_argument("--write", action="store_true")
    init.add_argument(
        "--reset",
        nargs="?",
        const="",
        default=None,
        metavar="CAPABILITY_REF",
        help=(f"重建：丢弃不在当前文档里的旧条款；值必须是 {CONFIRM_FORM}，"
              "缺值或格式不符即拒绝"),
    )
    args = parser.parse_args(argv)

    if args.command == "init":
        directory = Path(args.project)
        target = Path(args.claims) if args.claims else directory / "claims.json"
        try:
            result = init_merge(
                directory,
                target,
                write=args.write,
                reset=args.reset is not None,
                operator_confirm=args.reset or "",
            )
        except PermissionError as exc:
            print(f"E_CONFIRM_REQUIRED: {exc}", file=sys.stderr)
            return 2
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 2
        if result["operator_confirm"]:
            print(f"操作员确认：{result['operator_confirm']}")
        if not args.write:
            print(
                f"将生成 {result['target']}：新增 {result['added']} 条，"
                f"保留 {result['kept']} 条；加 --write 落盘"
            )
            return 0
        if not result["written"]:
            print(
                f"{result['target']}：未改动（新增 0 条，保留 {result['kept']} 条，"
                f"共 {result['total']} 条）"
            )
            return 0
        print(
            f"{result['target']}：已写（新增 {result['added']} 条，"
            f"保留 {result['kept']} 条，共 {result['total']} 条）"
        )
        return 0

    try:
        requirements = _requirements(args.prd)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"E_INPUT: {exc}")
        return 3
    claims_path = Path(args.claims)
    if not claims_path.is_file():
        error = f"{CLAIM_SHAPE_CODE}: {claims_path} 不存在"
        launcher = "py -X utf8" if shutil.which("py") else "python -X utf8"
        project = _fix_arg(args.project or claims_path.parent)
        print(f"{error} | fix: {launcher} -m codist.claims init --project {project} "
              f"--claims {_fix_arg(claims_path)} --write", file=sys.stderr)
        print(f"{error}；先跑 codist.claims init --write")
        return 2
    try:
        data = claims_store.load(claims_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        error = f"{CLAIM_SHAPE_CODE}: claims.json 不可用：{exc}"
        launcher = "py -X utf8" if shutil.which("py") else "python -X utf8"
        project = _fix_arg(args.project or claims_path.parent)
        claims_arg = _fix_arg(claims_path)
        print(f"{error} | fix: 从有效备份恢复，或用 {launcher} -m json.tool {claims_arg} "
              f"定位语法问题并修复 JSON/结构，再运行 {launcher} -m codist.claims check "
              f"--claims {claims_arg} --project {project} --prd {_fix_arg(args.prd)}", file=sys.stderr)
        print(error)
        return 2
    if args.project:
        directory = Path(args.project)
    elif isinstance(data.get("project"), str) and data["project"].strip():
        directory = Path(data["project"])
    else:
        directory = claims_path.parent
    if not directory.is_dir():
        print(f"E_INPUT: 条款正文目录不存在：{directory}")
        return 3
    documents = claims_store.document_claims(directory)
    if args.strict:
        findings = claims_check.check_strict(data["claims"], documents, requirements)
    else:
        findings = claims_check.check(data["claims"], documents, requirements)
    if findings:
        first = findings[0]
        print(f"{first['code']}: {first['path']}: {first['message']} | fix: {first['fix']}", file=sys.stderr)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
            print(f"  fix: {item['fix']}")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
