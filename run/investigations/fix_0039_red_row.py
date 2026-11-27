"""把 DRW-0039/T01 report.md 里第二张汇总表的 C-01 证据格改写成契约形状。

第一张（六列）本来就是 `run/01-C-01.out`；第二张写成了 "`01-C-01.out` / `run/01-C-01.out`"，
按 `|` 切格后既不以 run/ 开头、又夹了斜杠，红证解析判 malformed。只改这一格，不动任何结论。
"""
from pathlib import Path

REPORT = Path("dispatch/DRW-0039/T01/report.md")
BAD = "`01-C-01.out` / `run/01-C-01.out`"
GOOD = "`run/01-C-01.out`"

text = REPORT.read_text(encoding="utf-8")
print("occurrences", text.count(BAD))
text = text.replace(BAD, GOOD)
REPORT.write_text(text, encoding="utf-8", newline="\n")
for n, line in enumerate(text.splitlines(), 1):
    if line.strip().startswith("| C-01"):
        print(n, line[:200])
