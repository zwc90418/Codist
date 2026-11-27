"""读取图纸字节与 unittest 目标的文件系统事实。"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from .drawing_parse import parse_document_bytes
from .drawing_selfproof import TargetFile as TargetFile
from .drawing_selfproof import TargetResolver as TargetResolver


def test_target_resolver(root: str | Path = ".") -> TargetResolver:
    """读取层事实：unittest 目标 → 来源文件（导入边界）+ 目录/包/``load_tests`` 事实。

    只认**可证**的一种形态（其余一律不认，宁可不认也不误放行，见 `docs/DRAWING-CODES.md`
    §8.16）：纯点号模块名、逐段按**真实目录项的大小写**匹配（Windows 的
    ``Path.is_file`` 大小写不敏感，不能用来证明可导入）、包优先于同名模块、
    非包目录不可穿、命中 ``.py`` 后**不许再有属性段**（类/方法级目标不认）。
    目标串必须原样合法：``./``、``/``、``\\``、盘符一律拒。

    ``has_load_tests`` 覆盖整条链（模块 + 途经的每个 ``__init__.py``）：只要源码里
    出现 ``load_tests`` 字样（函数、赋值、别名都算）就不认——它会改写 collect 集合。
    ``is_directory`` / ``is_package`` 同样按真实目录项判。
    """
    base = Path(root)

    def _entries(directory: Path) -> set[str] | None:
        try:
            return set(os.listdir(directory))
        except OSError:
            return None

    def _clean(token: str) -> str | None:
        text = token.strip().replace("\\", "/")
        while text.startswith("./"):
            text = text[2:]
        if not text or text.startswith("/") or re.match(r"[A-Za-z]:", text):
            return None
        parts = [part for part in text.split("/") if part]
        if not parts or any(part in (".", "..") for part in parts):
            return None
        return "/".join(parts)

    def resolve(name: str) -> TargetFile | None:
        token = name.strip()
        if not token or token.startswith(("./", "/", "\\")) or "/" in token or "\\" in token:
            return None
        if token.endswith(".py"):
            # 路径形式的测试目标由 unittest 再转成模块名导入，真实来源可能被同名
            # 模块遮蔽；这里不认它（AC 请写点号模块名，否则用显式步骤）。
            return None
        dotted = token.split(".")
        if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in dotted):
            return None
        current: list[str] = []
        hook = False
        for index, part in enumerate(dotted):
            directory = base.joinpath(*current)
            entries = _entries(directory)
            if entries is None:
                return None
            package_name = part
            module_name = f"{part}.py"
            if package_name in entries:
                package_dir = directory / package_name
                if package_dir.is_dir() and (package_dir / "__init__.py").is_file():
                    current.append(part)
                    hook = hook or _mentions_load_tests(package_dir / "__init__.py")
                    continue
            if module_name in entries:
                module_file = directory / module_name
                if index != len(dotted) - 1:
                    return None  # 后面还有属性段（类/方法）：属性级目标不认
                relative = "/".join(current + [module_name])
                return TargetFile(
                    path=relative,
                    packages=_package_dirs(base, relative),
                    has_load_tests=hook or _mentions_load_tests(module_file),
                )
            return None
        return None  # 全是包目录：目标是包本身，没有单一来源文件

    def is_directory(path: str) -> bool:
        if path.strip() in ("", ".", "./"):
            return True  # 仓库根本身
        relative = _clean(path)
        if relative is None:
            return False
        return (base / relative).is_dir()

    def is_package(path: str) -> bool:
        relative = _clean(path)
        if relative is None:
            return False
        return (base / relative / "__init__.py").is_file()

    return TargetResolver(resolve=resolve, is_directory=is_directory, is_package=is_package)


def _package_dirs(base: Path, relative: str) -> frozenset[str]:
    """``relative`` 的每一层父目录里，哪些含 ``__init__.py``（仓库相对 POSIX）。"""
    parts = relative.split("/")[:-1]
    result: list[str] = []
    for end in range(1, len(parts) + 1):
        directory = "/".join(parts[:end])
        if (base / directory / "__init__.py").is_file():
            result.append(directory)
    return frozenset(result)


def _mentions_load_tests(path: Path) -> bool:
    """文件里有没有 ``load_tests`` 字样（函数、赋值、别名、导入都算）。

    它会改写/过滤 discover 收集到的用例集合，所以只要提到就不把“被 collect”当成
    “这条 AC 的测试真跑了”；读不出来也按“有”处理（失败方向安全）。
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return True
    return "load_tests" in text


def read_document(
    path: str | Path,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """读文件字节，交给解析器切出机器块。"""
    return parse_document_bytes(Path(path).read_bytes())


def read_working_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def read_review_bytes(path: str | Path) -> bytes:
    return Path(path).read_bytes()


def _display_path(path: Path, root: str | Path) -> str:
    """报告里的路径：仓库内给相对 POSIX，仓库外给绝对 POSIX（不写机器相关分隔符）。"""
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        return path.as_posix()
