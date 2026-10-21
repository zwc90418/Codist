"""L0 覆盖检查的入口：列出锚点、生成判定账本、检查是否有沉默项。

    {python} -m codist.sources index   # 打印所有章节锚点
    {python} -m codist.sources init    # 生成 coverage.json 骨架
    {python} -m codist.sources check   # 有未判定项则 exit 2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .sources_model import (
    SourcesError,
    check_project,
    coverage_path,
    load_coverage,
    project_anchors,
    project_dirs,
    skeleton,
    SOURCES_DIR,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist.sources", description="需求讨论的覆盖检查")
    parser.add_argument("command", choices=("index", "init", "check"))
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--project", default=None, help="只处理某个项目子目录")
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
    print(f"{path}：{len(anchors)} 个锚点，其中 {len(existing)} 个保留原判定")


def _check(directory: Path, as_json: bool) -> int:
    findings = check_project(directory)
    if as_json:
        print(json.dumps({"project": directory.name, "findings": findings}, ensure_ascii=False, indent=2))
    elif findings:
        print(f"{directory.name}：{len(findings)} 个问题")
        for item in findings:
            print(f"  {item['code']}  {item['anchor']}  {item['message']}")
    else:
        print(f"{directory.name}：全部章节都有判定")
    return 2 if findings else 0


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
    status = 0
    for directory in targets:
        status = max(status, _check(directory, args.json))
    return status


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
