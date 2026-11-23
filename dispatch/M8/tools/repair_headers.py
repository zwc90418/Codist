"""给 REPAIR-01 五份 prompt 加 preflight 机器头（幂等：已有则替换）。"""

import json
import re
from pathlib import Path

BASE = Path("dispatch/M8/REPAIR-01")
PATTERN = re.compile(r"^<!-- preflight: .*-->\n", re.MULTILINE)

for task in ("F01", "F02", "F03", "F04", "F05"):
    order = json.loads((BASE / task / "order.json").read_text(encoding="utf-8"))
    header = (f"<!-- preflight: task={order['task']} order={BASE.as_posix()}/{task}/order.json"
              f" stage=build write={','.join(order['write'])} -->\n")
    prompt = BASE / task / "prompt.md"
    text = PATTERN.sub("", prompt.read_text(encoding="utf-8"))
    lines = text.split("\n", 1)
    text = lines[0] + "\n\n" + header + lines[1].lstrip("\n")
    prompt.write_text(text, encoding="utf-8", newline="\n")
    print(task, "header bytes", len(header), "lines", text.count("\n"))
