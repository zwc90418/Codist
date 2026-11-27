import io
import re

text = io.open("tests/support.py", encoding="utf-8").read()
match = re.search(r"EXPECTED_DEBT_OUTSTANDING.*?\n\)", text, re.S)
rows = re.findall(r'\("([^"]+)",\s*(\d+),\s*"([^"]+)"\)', match.group(0))
print("rows", len(rows))
for row in rows:
    print(row)
print("TOTAL", re.search(r"EXPECTED_DEBT_TOTAL: int = (\d+)", text).group(1))
