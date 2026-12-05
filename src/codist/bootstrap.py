"""空目录骨架生成（REQ-103 / AC-127）。

``init_skeleton`` 是 io 层的一次性写盘动作：只建目录、只写 ``OWNERS.json`` 初表。
不生成需求或设计内容，不写账本事件；任何已存在的文件一律不覆盖，因此重复执行
的目录清单与文件字节不变。

目录清单是固定常量，不依赖当前工作目录的遍历顺序；项目名只用于
``reqdiscuss/<项目>/``，不允许路径分隔符或 ``..``。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

OWNERS_SCHEMA = "codist/owners@1"
PROJECT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

#: AC-127 的固定骨架；顺序即输出顺序，保证两次执行可比。
DIRECTORIES = (
    "prd",
    "arch",
    "drawings",
    "docs",
    "reviews",
    "dispatch",
    "ledger",
)


def _project(value: str) -> str:
    if not isinstance(value, str) or not PROJECT_PATTERN.fullmatch(value):
        raise ValueError(
            "项目名必须是非空 ASCII 名称（字母/数字开头，可含 . _ -），"
            "不允许路径分隔符或 .."
        )
    return value


def owners_document() -> dict[str, Any]:
    """``OWNERS.json`` 的初表：空条目，schema 与既有 ownership 读取面一致。"""
    return {"schema": OWNERS_SCHEMA, "entries": []}


def owners_bytes() -> bytes:
    return (
        json.dumps(owners_document(), ensure_ascii=False, sort_keys=True, indent=2)
        + "\n"
    ).encode("utf-8")


def init_skeleton(root: str | Path = ".", project: str = "demo") -> dict[str, Any]:
    """在 ``root`` 下建骨架；已存在目录/文件保持原样。"""
    project = _project(project)
    base = Path(root)
    base.mkdir(parents=True, exist_ok=True)

    created_directories: list[str] = []
    for relative in (*DIRECTORIES, f"reqdiscuss/{project}"):
        path = base / relative
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created_directories.append(Path(relative).as_posix())
        elif not path.is_dir():
            raise ValueError(f"{relative} 已存在但不是目录；init 不覆盖既有内容")

    owners_path = base / "OWNERS.json"
    owners_created = False
    if not owners_path.exists():
        owners_path.write_bytes(owners_bytes())
        owners_created = True

    return {
        "root": base.as_posix(),
        "project": project,
        "directories": [Path(relative).as_posix() for relative in (*DIRECTORIES, f"reqdiscuss/{project}")],
        "created_directories": created_directories,
        "files": [
            {
                "path": "OWNERS.json",
                "created": owners_created,
            }
        ],
        "created": bool(created_directories) or owners_created,
    }
