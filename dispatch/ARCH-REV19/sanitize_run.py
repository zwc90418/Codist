"""把 run 证据里的主机绝对路径替换成占位符（portability 只允许仓库相对路径）。"""
from __future__ import annotations

import re
from pathlib import Path

#: 盘符绝对路径（Windows）与 /Users、/home 等 POSIX 绝对路径。
_ABSOLUTE = re.compile(r"(?:[A-Za-z]:[\\/][^\s\"'<>]*|/(?:Users|home|tmp|var|opt)/[^\s\"'<>]*)")

for name in ("run/04-unittest-all.out",):
    path = Path(name)
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    path.write_text(_ABSOLUTE.sub("<abs>", text), encoding="utf-8", newline="\n")
    print(name, len(path.read_bytes()))
