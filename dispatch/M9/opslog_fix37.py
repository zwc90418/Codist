"""Repair escape residue left by an earlier PowerShell heredoc in OPS-LOG §37."""

import io

PATH = "dispatch/M8/OPS-LOG.md"
text = io.open(PATH, encoding="utf-8").read()

fixes = [
    ("直接 \task.completed", "直接 `task.completed`"),
    ("REQ-142 的 eviewing 状态", "REQ-142 的 `reviewing` 状态"),
    ("REQ-38（epair 图纸 md", "REQ-38（`repair` 图纸 md"),
]

changed = 0
for old, new in fixes:
    if old in text:
        text = text.replace(old, new)
        changed += 1
        print("fixed:", repr(old))
    else:
        print("MISS  :", repr(old))

if changed:
    io.open(PATH, "w", encoding="utf-8", newline="\n").write(text)
print("changed:", changed)
