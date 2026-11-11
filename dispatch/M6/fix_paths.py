"""把仓库文档里的机器绝对路径换成不可执行的描述（R 可移植性）。"""

from __future__ import annotations

import pathlib
import re

BASE = pathlib.Path(r"F:\codist")
TARGETS = [
    BASE / "docs" / "TODO.md",
    BASE / "docs" / "M6-REVIEW-REQUIREMENTS.md",
    BASE / "dispatch" / "M6" / "arch-impact.md",
    BASE / "dispatch" / "M6" / "reviewer-prompt.md",
    BASE / "reqdiscuss" / "codist" / "2026-11-11-m5c-drawing-contract.md",
    BASE / "reqdiscuss" / "codist" / "2026-11-11-m6-review.md",
]
PATTERN = re.compile(r"[A-Za-z]:\\[^\s`）)]*")
REPLACE = {
    "C:\\Users": "（操作员机器）\\Users",
    "E:\\codist_run5": "（仓库外 RUN5 沙箱）",
    "F:\\codist": "（仓库根）",
}
for path in TARGETS:
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    fixed = text
    for old, new in REPLACE.items():
        fixed = fixed.replace(old, new)
    fixed = PATTERN.sub("（机器路径）", fixed)
    if fixed != text:
        path.write_text(fixed, encoding="utf-8", newline="\n")
        print("fixed", path.name)
