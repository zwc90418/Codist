"""Join the two escape-split lines in OPS-LOG §37, then scan for other orphans."""

import io
import re
import sys

PATH = "dispatch/M8/OPS-LOG.md"
sys.stdout.reconfigure(encoding="utf-8")
lines = io.open(PATH, encoding="utf-8").read().splitlines()

# 逐对合并：`` `r `` 被吃成换行后，下半行以被截断的单词开头。
joins = {
    "3. REQ-174 直接 ": ("eviewing 状态；", "`reviewing` 状态；"),
    '4. REQ-178"督导不得写制品正文"与 REQ-38（': ("epair 图纸 md 由督导改）冲突；", "`repair` 图纸 md 由督导改）冲突；"),
}

out = []
skip = set()
for idx, line in enumerate(lines):
    if idx in skip:
        continue
    tail, replacement = joins.get(line, (None, None))
    nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
    if tail is not None and nxt == tail:
        out.append(line + replacement)
        skip.add(idx + 1)
        print("joined:", idx + 1, "+", idx + 2)
        continue
    out.append(line)

print("orphan scan (lines starting with a lone lowercase fragment):")
for idx, line in enumerate(out):
    if re.match(r"^[a-z]{1,6}\b[^`]{0,3}", line) and not line.startswith(("http", "codex")) and len(line) < 80:
        print(f"  {idx + 1}| {line!r}")

io.open(PATH, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("lines:", len(lines), "->", len(out))
