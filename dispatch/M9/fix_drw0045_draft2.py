"""DRW-0045 草稿第二轮纠错：created 覆盖、c2 点名、W-04 负例去重。"""

import json
from pathlib import Path

PATH = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
FENCE = "```codist-drawing\n"

text = PATH.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
prose, block = text[:start], json.loads(text[start:end])

task = block["tasks"][0]
steps = task["steps"]
steps[0]["expect"] = steps[0]["expect"].replace("tests/test_review_bridge，", "tests/test_review_bridge.py，")
steps[1]["expect"] = steps[1]["expect"].replace(
    "（AC-208/c1、c2、c3、c4）", "（AC-208/c1、AC-208/c2、AC-208/c3、AC-208/c4）")

for edge in block["architecture"]["wiring"]:
    if edge["id"] == "W-04":
        edge["negative"] = {
            "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_prompt_no_inline_review",
            "expect_exit": 0,
            "error_code": "E_FIELD_OUT_OF_RANGE",
        }

body = json.dumps(block, ensure_ascii=False, indent=2)
PATH.write_text(prose + body + text[end:], encoding="utf-8", newline="\n")
print("patched", PATH.stat().st_size)
