"""File inputs for the ARCH ratchet gate."""

from pathlib import Path

from .canonical import sha256_hex as hash_bytes


def read_baseline_bytes(path: Path) -> bytes:
    return path.read_bytes()


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def source_paths(root: Path) -> list[Path]:
    return sorted(path for path in (root / "src/codist").glob("*.py") if path.is_file())


def baseline_paths(root: Path) -> list[Path]:
    directory = checked_path(root, "arch/ratchet-baselines")
    return sorted(path.relative_to(root.resolve()) for path in directory.glob("*.json") if path.is_file())


def checked_path(root: Path, relative: str) -> Path:
    root = root.resolve()
    target = root / relative
    try:
        resolved = target.resolve()
    except RuntimeError as exc:
        raise ValueError(f"{relative} 无法解析为固定路径") from exc
    if not target.is_relative_to(root) or ".." in target.parts or resolved != target:
        raise ValueError(f"{relative} 不是固定的仓库内路径")
    return target
