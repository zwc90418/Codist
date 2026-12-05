"""把 worker 生成的 run 证据统一成 UTF-8，并把主机绝对路径换成占位符。

``py`` 在 Windows 控制台按代码页（本机 cp936）输出；PowerShell 的 ``>`` 还会写成
UTF-16。两种都不允许进仓库（portability 只接受 UTF-8 + 仓库相对路径）。这里只
改编码与主机路径，不改退出码、不改测试结论。
"""
from __future__ import annotations

import re
from pathlib import Path

_ABSOLUTE = re.compile(
    r"(?:[A-Za-z]:[\\/][^\s\"'<>]*|/(?:Users|home|tmp|var|opt)/[^\s\"'<>]*)"
)

TARGETS = (
    "run/01-review-check.out",
    "run/02-debt-check.out",
    "run/03-retro-tests.out",
    "run/04-unittest-all.out",
    "run/05-ledger.out",
)


def decode(data: bytes) -> str:
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16-le")
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16-be")
    # 同一份输出可能混着 UTF-8（测试名）与控制台代码页（子进程 stdout）。
    # 逐行判定，避免一处坏字节拖垮整份证据。
    parts: list[str] = []
    for line in data.splitlines(keepends=True):
        for encoding in ("utf-8", "cp936"):
            try:
                parts.append(line.decode(encoding))
                break
            except UnicodeDecodeError:
                continue
        else:
            parts.append(line.decode("utf-8", errors="replace"))
    return "".join(parts)


for name in TARGETS:
    path = Path(name)
    if not path.exists():
        continue
    text = _ABSOLUTE.sub("<abs>", decode(path.read_bytes()))
    path.write_text(text, encoding="utf-8", newline="\n")
    print(name, len(path.read_bytes()))
