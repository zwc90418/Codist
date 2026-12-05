"""把 DRW-0038/T01 红证据行按契约改写（督导侧只做证据镜像与行内路径修正，不改 worker 结论）。

- 把运行目录里的 01-C-01.out 镜像到 dispatch/DRW-0038/T01/run/，并保留原始 mtime（红证必须早于实现改动）
- 报告里两处 C-01 行的证据格统一写成 run/01-C-01.out（契约要求的形状）
"""
import os
from pathlib import Path

SRC = Path("run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/01-C-01.out")
DST = Path("dispatch/DRW-0038/T01/run/01-C-01.out")
REPORT = Path("dispatch/DRW-0038/T01/report.md")
WORKER_REF = "run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/01-C-01.out"

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_bytes(SRC.read_bytes())
st = SRC.stat()
os.utime(DST, ns=(st.st_atime_ns, st.st_mtime_ns))
print("dst mtime preserved:", DST.stat().st_mtime_ns == st.st_mtime_ns)

text = REPORT.read_text(encoding="utf-8")
before = text
text = text.replace(f"| 1 | {WORKER_REF} |", "| 1 | run/01-C-01.out |")
text = text.replace("| `01-C-01.out` |", "| `run/01-C-01.out` |")
REPORT.write_text(text, encoding="utf-8", newline="\n")
print("rewritten:", before != text, "| leftover worker refs:", text.count(WORKER_REF))
for n, line in enumerate(text.splitlines(), 1):
    if line.strip().startswith("| C-01"):
        print(n, line[:220])
