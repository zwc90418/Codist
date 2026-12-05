"""把 run/*.out 规范为 UTF-8，并把机器路径替换成占位符。

只改编码与绝对路径前缀：断言行、计数与判定文本逐字保留；替换规则在报告里列出。
"""

from __future__ import annotations

import re
from pathlib import Path

RUN = Path("run")
RULES = (
    (re.compile(r"[A-Za-z]:\\Users\\[^\\\s]*\\AppData\\Local\\Temp\\tmp[A-Za-z0-9_]+"), "<TMP>"),
    (re.compile(r"[A-Za-z]:\\Users\\[^\\\s]*\\AppData\\Local\\Programs\\Python\\[^\s\"']*"), "<PYTHON>"),
    (re.compile(r"[A-Za-z]:\\codist", re.IGNORECASE), "<REPO>"),
    (re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\s\"'`]*"), "<ABS_PATH>"),
)


def main() -> int:
    for path in sorted(RUN.glob("*.out")):
        raw = path.read_bytes()
        text = raw.decode("utf-16-le") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8")
        cleaned = text
        for pattern, replacement in RULES:
            cleaned = pattern.sub(replacement, cleaned)
        path.write_text(cleaned, encoding="utf-8", newline="")
        hits = len(re.findall(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]", cleaned))
        print(f"{path}: {len(raw)} -> {len(cleaned)} bytes, drive_hits={hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
