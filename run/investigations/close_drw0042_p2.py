"""核销 DRW-0042/T01 修好的 6 条 P2（review_debt.close_p2 是唯一写入口）。

证据：reviews/D-7b71a743f7dc4374b2d8c8e84ca1daf2-r3.json（同三模块全量复审，pass-with-notes）
+ dispatch/DRW-0042/T01/run/R02-C-02.out（13 项用例全绿，逐条覆盖下列 6 个行为）。
"""

import sys

sys.path.insert(0, "src")

from codist import review_debt

IDS = [
    "D-dda81180d03144b2843f5ccc3f564d2d:F-01",
    "D-dda81180d03144b2843f5ccc3f564d2d:F-02",
    "D-061b953385144ce0b5ff42e71e4c193d:F-09",
    "D-061b953385144ce0b5ff42e71e4c193d:F-10",
    "D-061b953385144ce0b5ff42e71e4c193d:F-11",
    "D-061b953385144ce0b5ff42e71e4c193d:F-12",
]

for item_id in IDS:
    row = review_debt.close_p2(".", item_id)
    print(item_id, "->", None if row is None else row["status"])
