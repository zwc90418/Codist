import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
PRD = ROOT / "prd/PRD-0001.md"
text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S)
block = json.loads(match.group(1))
req = next(item for item in block["requirements"] if item["req_id"] == "REQ-142")
old = "delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256"
assert old in req["statement"]
cands = {
    "A": "delta 前报按任务发布序取最近一份（工具定、不得改选或跳轮），绑前报 sha256 与 delta_diff sha256",
    "B": "delta 前报取任务发布序最近一份（工具定，不得改选或跳轮），绑前报 sha256 与 delta_diff sha256",
    "C": "delta 前报按任务发布序取最近一份（工具定、不得跳轮），绑前报 sha256 与 delta_diff sha256",
    "D": "delta 前报按任务发布序取最近一份（工具定，不得改选或跳轮），绑前报与 delta_diff 两个 sha256",
}
for key, value in cands.items():
    statement = req["statement"].replace(old, value)
    print(key, len(statement), "OK" if len(statement) <= 300 else f"OVER+{len(statement) - 300}")
    print("   ", statement[len(statement) - 150:])
