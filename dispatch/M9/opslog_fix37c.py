"""Join the remaining escape-split pair (line ending in 'REQ-142 的 ' + 'eviewing 状态；')."""

import io

PATH = "dispatch/M8/OPS-LOG.md"
lines = io.open(PATH, encoding="utf-8").read().splitlines()

out = []
idx = 0
while idx < len(lines):
    line = lines[idx]
    nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
    if line.endswith("REQ-142 的 ") and nxt.startswith("eviewing 状态"):
        out.append(line + "`reviewing` 状态；")
        print("joined:", idx + 1, "+", idx + 2)
        idx += 2
        continue
    out.append(line)
    idx += 1

io.open(PATH, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("lines:", len(lines), "->", len(out))
