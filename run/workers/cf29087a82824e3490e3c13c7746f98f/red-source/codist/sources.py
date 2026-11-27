"""L0 覆盖检查的入口：列出锚点、生成判定账本、检查是否有沉默项。

    {python} -m codist.sources index   # 打印所有章节锚点
    {python} -m codist.sources init    # 生成 coverage.json 骨架
    {python} -m codist.sources check   # 有未判定项则 exit 2
    {python} -m codist.sources baseline --write  # 重建 docs/anchors.baseline.json

带 ``--prd`` 时额外做双向核对：每个锚点的 target 必须真实存在，每条 REQ
必须回指认领它的锚点。``prd register`` 用的就是同一套判定。默认加载
``docs/anchors.baseline.json``：锚点消失或 prd/to_prd 降级一律硬拒。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

from .prd_parse import parse_document
from .claims_check import gate as claims_gate
from .sources_model import (
    SOURCE_CODES,
    SOURCES_DIR,
    SourcesError,
    check,
    check_prd,
    coverage_path,
    load_coverage,
    prd_requirements,
    prd_undecided,
    project_anchors,
    project_dirs,
    retired_complete,
    skeleton,
    VERDICTS,
)

BASELINE_NAME = "docs/anchors.baseline.json"
BASELINE_SCHEMA = "codist/anchors-baseline@1"


def _baseline_finding(code: str, path: str, message: str) -> dict[str, str]:
    return {
        "code": code,
        "severity": "block",
        "anchor": "",
        "file": "",
        "line": "",
        "path": path,
        "message": message,
        "fix": SOURCE_CODES[code],
    }


def _recorded_verdict(entry: Any) -> str:
    """coverage 条目 → 基线快照用的判定；缺条目 / 缺 verdict / 非法值都是 pending。

    ``check_baseline`` 与 ``_snapshot`` 都只走这一个函数，避免“检查看到 None、
    快照写成 pending”两套语义。
    """
    if not isinstance(entry, dict):
        return "pending"
    verdict = entry.get("verdict")
    return verdict if isinstance(verdict, str) and verdict in VERDICTS else "pending"


#: 判定强度：只许升不许降（REQ-60 / REQ-114）。``prd`` > ``to_prd`` >
#: ``merged`` / ``out_of_scope`` / ``retired`` > 未决（``undecided`` / ``pending``）。
#: ``retired`` 与 ``out_of_scope`` 同级：两者都是**带记录的决定**（retired 还要四段），
#: 不是「未决」；真正要拒的是 ``prd``/``to_prd`` 落到更弱的一档。
VERDICT_RANK: dict[str, int] = {
    "prd": 3,
    "to_prd": 2,
    "merged": 1,
    "out_of_scope": 1,
    "retired": 1,
    "undecided": 0,
    "pending": 0,
}


def _rank(verdict: Any) -> int:
    """判定强度；基线里没有 verdict 的旧条目按“无约束”处理（-1）。"""
    return VERDICT_RANK.get(verdict, -1) if isinstance(verdict, str) else -1


def check_baseline(
    baseline: Mapping[str, Any],
    anchors: Sequence[dict[str, Any]],
    coverage: Mapping[str, Any],
    *,
    project: str | None = None,
) -> list[dict[str, str]]:
    """单调性：旧基线里的锚点不许消失，判定不许降级。

    - 旧基线有、当前 reqdiscuss 没有 → 拒（除非当前判定 retired 且 retired[] 四段齐全）；
    - 旧基线 ``prd`` / ``to_prd``，当前落到更强的未决面（``undecided`` / ``pending``，
      含 coverage 缺条目 / 缺 verdict / verdict 非法）或换成更弱的判定
      （``out_of_scope`` / ``merged`` 之类）→ 拒并写明降级（REQ-114 后半句 / AC-138 c4）；
    - 新增锚点、target 换 REQ、判定升级 → 放行（PRD 升版会移动 target）。
    - ``project`` 给定时只比较该项目的锚点（id 前缀 ``<project>/``），用于
      ``sources check --project``，不把别的项目的锚点误报成消失。
    """
    findings: list[dict[str, str]] = []
    known = {anchor["id"] for anchor in anchors}
    for anchor_id in sorted(baseline):
        if project is not None and not anchor_id.startswith(f"{project}/"):
            continue
        old = baseline[anchor_id]
        old_verdict = old.get("verdict") if isinstance(old, dict) else None
        entry = coverage.get(anchor_id)
        new_verdict = _recorded_verdict(entry)
        if anchor_id not in known:
            if new_verdict == "retired" and retired_complete(entry):
                continue
            findings.append(
                _baseline_finding(
                    "E_ANCHOR_MISSING",
                    anchor_id,
                    f"锚点 {anchor_id} 在基线里，但当前 reqdiscuss 里已不存在；"
                    "确需作废请写 retired[]（id/reason/by/at）",
                )
            )
            continue
        if _rank(new_verdict) < _rank(old_verdict):
            findings.append(
                _baseline_finding(
                    "E_ANCHOR_MISSING",
                    anchor_id,
                    f"锚点 {anchor_id} 的判定从 {old_verdict} 降级为 {new_verdict}",
                )
            )
    return findings


def _resolve(root: Path, name: str) -> Path:
    path = Path(name)
    return path if path.is_absolute() else root / path


def _read_baseline(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourcesError(f"锚点基线不可用：{path}（{exc}）") from exc
    if not isinstance(data, dict) or data.get("schema") != BASELINE_SCHEMA:
        raise SourcesError(f"锚点基线 schema 必须是 {BASELINE_SCHEMA}")
    anchors = data.get("anchors")
    if not isinstance(anchors, dict):
        raise SourcesError("锚点基线缺少 anchors 对象")
    return anchors


def _snapshot(
    anchors: Sequence[dict[str, Any]], coverage: Mapping[str, Any]
) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {}
    for anchor in anchors:
        entry = coverage.get(anchor["id"])
        target = entry.get("target") if isinstance(entry, dict) else None
        entries[anchor["id"]] = {
            "verdict": _recorded_verdict(entry),
            "target": target if isinstance(target, str) else "",
        }
    return entries


def _baseline_bytes(entries: Mapping[str, Any]) -> bytes:
    payload = {"schema": BASELINE_SCHEMA, "anchors": entries}
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return text.encode("utf-8")


def _merged(targets: Sequence[Path]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    anchors: list[dict[str, Any]] = []
    coverage: dict[str, Any] = {}
    for directory in targets:
        anchors.extend(project_anchors(directory))
        coverage.update(load_coverage(directory))
    return anchors, coverage


def _baseline_write(root: Path, targets: Sequence[Path]) -> int:
    path = root / BASELINE_NAME
    old_bytes: bytes | None = None
    old_anchors: dict[str, Any] | None = None
    if path.exists():
        old_bytes = path.read_bytes()
        old_anchors = _read_baseline(path)

    anchors, coverage = _merged(targets)
    # retired 的形状判定只有 check() 一处权威：baseline --write 也只过滤这一条，
    # 不在这里重复实现四段校验。
    invalid_retired = [
        item for item in check(anchors, coverage)
        if item["code"] == "E_SRC_RETIRED_INCOMPLETE"
    ]
    findings = invalid_retired + (
        check_baseline(old_anchors, anchors, coverage) if old_anchors is not None else []
    )
    if findings:
        for item in findings:
            print(f"  {item['code']}  {item['path']}  {item['message']}")
            print(f"      → {item['fix']}")
        print(f"{BASELINE_NAME}：{len(findings)} 个问题，未写入（旧字节保留）")
        return 2

    data = _baseline_bytes(_snapshot(anchors, coverage))
    if old_bytes == data:
        print(f"{BASELINE_NAME}：无变化")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)
    print(f"{BASELINE_NAME}：{len(anchors)} 个锚点，已写入")
    return 0


def registration_baseline(root: str | Path) -> list[dict[str, str]]:
    """PRD 新版本注册前的锚点单调基线核（REQ-114 后半句 / B4 / AC-138 c4）。

    注册门与 ``sources check --prd`` 用**同一个** ``check_baseline``：不许两条路两套判据。

    - 项目没有 ``reqdiscuss/<project>/``：未采用，返回空（与 :func:`gate_findings` 同口径）；
    - 基线文件不存在 → 拒（判不了即拒，不静默跳过）；
    - 基线不可读 / schema 不对 → 拒；
    - 历史锚点消失、判定降级 → 拒。
    """
    base = Path(root)
    directories = project_dirs(base)
    if not directories:
        return []
    path = base / BASELINE_NAME
    if not path.is_file():
        return [
            _baseline_finding(
                "E_ANCHOR_MISSING",
                BASELINE_NAME,
                f"锚点基线不存在：{BASELINE_NAME}；新版本注册前先跑 "
                "{{python}} -m codist.sources baseline --write（判不了即拒）",
            )
        ]
    try:
        old = _read_baseline(path)
    except SourcesError as exc:
        return [
            _baseline_finding(
                "E_ANCHOR_MISSING",
                BASELINE_NAME,
                f"锚点基线不可读，单调性判不了：{exc}（判不了即拒）",
            )
        ]
    anchors, coverage = _merged(directories)
    return check_baseline(old, anchors, coverage)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist.sources", description="需求讨论的覆盖检查")
    parser.add_argument("command", choices=("index", "init", "check", "baseline"))
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--project", default=None, help="只处理某个项目子目录")
    parser.add_argument("--prd", default=None, help="用一份 PRD 草稿做双向核对")
    parser.add_argument("--baseline", default=None, help=f"锚点基线路径（默认 {BASELINE_NAME}）")
    parser.add_argument("--write", action="store_true", help="baseline 子命令：重建并写盘")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    return parser


def _targets(root: Path, name: str | None) -> list[Path]:
    directories = project_dirs(root)
    if name is None:
        return directories
    picked = [path for path in directories if path.name == name]
    if not picked:
        raise SourcesError(f"{SOURCES_DIR}/ 下没有项目目录：{name}")
    return picked


def _load_prd(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SourcesError(f"读不了 PRD：{path}（{exc}）") from exc
    block, findings = parse_document(text)
    if block is None or findings:
        codes = "、".join(sorted({item["code"] for item in findings}))
        raise SourcesError(f"PRD 机器块不可用：{codes}；先跑 codist.prd check --stage list")
    return block


def _index(directory: Path, as_json: bool) -> None:
    anchors = project_anchors(directory)
    if as_json:
        print(json.dumps({"project": directory.name, "anchors": anchors}, ensure_ascii=False, indent=2))
        return
    print(f"{directory.name}：{len(anchors)} 个章节锚点")
    print()
    print("| 锚点 | 行 | 标题 |")
    print("|---|---|---|")
    for anchor in anchors:
        print(f"| {anchor['id']} | {anchor['line']} | {anchor['title']} |")


def _init(directory: Path) -> None:
    anchors = project_anchors(directory)
    try:
        existing = load_coverage(directory)
    except SourcesError:
        existing = {}
    data = skeleton(anchors, existing)
    path = coverage_path(directory)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    kept = sum(1 for anchor in anchors if anchor["id"] in existing)
    print(f"{path}：{len(anchors)} 个锚点，其中 {kept} 个保留原判定")


def _check(
    directory: Path,
    as_json: bool,
    prd: dict[str, Any] | None,
    baseline_findings: Sequence[dict[str, str]] = (),
) -> int:
    anchors = project_anchors(directory)
    coverage = load_coverage(directory)
    findings = check(anchors, coverage)
    if prd is not None:
        findings.extend(
            check_prd(
                anchors,
                coverage,
                prd_requirements(prd),
                prd_undecided(prd),
            )
        )
        # 与 prd register 的 gate_findings 同一个判定函数，CLI 与注册口不许分叉。
        findings.extend(claims_gate(directory, prd_requirements(prd)))
    findings.extend(baseline_findings)
    if as_json:
        print(json.dumps({"project": directory.name, "findings": findings}, ensure_ascii=False, indent=2))
    elif findings:
        print(f"{directory.name}：{len(findings)} 个问题")
        for item in findings:
            # 覆盖账本与 claims 的 finding 形状不同：前者有 anchor，后者只有 path。
            where = item.get("anchor") or item.get("path") or ""
            print(f"  {item['code']}  {where}  {item['message']}")
            print(f"      → {item['fix']}")
    else:
        print(f"{directory.name}：全部章节都有判定")
    return 2 if findings else 0


def _check_baseline_findings(
    root: Path,
    targets: Sequence[Path],
    option: str | None,
    prd_given: bool,
    project: str | None,
) -> list[dict[str, str]]:
    """按需加载默认或显式基线；缺文件是硬拒，不是静默跳过。"""
    if option is None and not prd_given:
        return []
    default = option is None
    path = root / BASELINE_NAME if default else _resolve(root, option)
    if not path.is_file():
        shown = BASELINE_NAME if default else option
        return [
            _baseline_finding(
                "E_ANCHOR_MISSING",
                str(shown),
                f"锚点基线不存在：{shown}；先跑 {{python}} -m codist.sources baseline --write",
            )
        ]
    old = _read_baseline(path)
    anchors, coverage = _merged(targets)
    return check_baseline(old, anchors, coverage, project=project)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)
    try:
        targets = _targets(root, args.project)
    except SourcesError as exc:
        print(str(exc), file=sys.stderr)
        return 3
    if not targets:
        print(f"{SOURCES_DIR}/ 下没有项目目录", file=sys.stderr)
        return 3
    if args.command == "index":
        for directory in targets:
            _index(directory, args.json)
        return 0
    if args.command == "init":
        for directory in targets:
            _init(directory)
        return 0
    if args.command == "baseline":
        if not args.write:
            print("codist.sources baseline 需要 --write", file=sys.stderr)
            return 3
        try:
            return _baseline_write(root, targets)
        except SourcesError as exc:
            print(str(exc), file=sys.stderr)
            return 3

    prd: dict[str, Any] | None = None
    if args.prd:
        try:
            prd = _load_prd(Path(args.prd))
        except SourcesError as exc:
            print(str(exc), file=sys.stderr)
            return 3

    try:
        baseline_findings = _check_baseline_findings(
            root, targets, args.baseline, prd is not None, args.project
        )
    except SourcesError as exc:
        print(str(exc), file=sys.stderr)
        return 3

    status = 0
    for index, directory in enumerate(targets):
        extra = baseline_findings if index == 0 else []
        status = max(status, _check(directory, args.json, prd, extra or ()))
    return status


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
