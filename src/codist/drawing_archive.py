"""图纸注册归档快照（T04b）：首次注册原子落盘，已存在不重写。"""
from __future__ import annotations

import os
import tempfile
from contextlib import suppress
from pathlib import Path

from .canonical import sha256_hex

ARCHIVE_DIR = Path("drawings") / "archive"


def signed_archive_matches(events, drawing_id, revision, reviewed_sha, archive_sha) -> bool:
    """Accept a signed derivative only when registration bound both byte sequences."""
    identity = {"kind": "drawing", "id": drawing_id, "rev": revision}
    return any(
        event["type"] == "drawing.validated" and event["object"] == identity
        and event["actor"].get("reviewed_source_sha256") == reviewed_sha
        and event["actor"].get("signed_archive_sha256") == archive_sha
        for event in events
    )


def archive_matches(events, drawing_id, revision, reviewed, archived) -> bool:
    if reviewed is None or reviewed == archived:
        return True
    return signed_archive_matches(events(), drawing_id, revision, sha256_hex(reviewed), sha256_hex(archived))


def archive_snapshot(
    root: str | Path, drawing_id: str, revision: int, source: bytes
) -> Path | None:
    """将注册时的原始图纸字节原子写入 ``drawings/archive/<id>.rev<rev>.md``。

    目标已存在则返回 ``None`` 且不重写；不存在则同目录临时文件 + ``os.replace``
    原子落盘并返回目标路径。
    """
    if (
        not isinstance(drawing_id, str)
        or not drawing_id.strip()
        or drawing_id in (".", "..")
        or "/" in drawing_id
        or "\\" in drawing_id
        or "\0" in drawing_id
        or Path(drawing_id).name != drawing_id
    ):
        raise ValueError(f"invalid drawing_id: {drawing_id!r}")
    if type(revision) is not int or revision < 1:
        raise ValueError(f"invalid revision: {revision!r}")
    if not isinstance(source, bytes):
        raise TypeError("source must be bytes")
    target = Path(root) / ARCHIVE_DIR / f"{drawing_id}.rev{revision}.md"
    if os.path.lexists(target):
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent,
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(source)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path is not None:
            with suppress(OSError):
                tmp_path.unlink()
        raise
    return target
