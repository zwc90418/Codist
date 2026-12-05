"""打印某份图纸草稿的 drawing_hash、pin、模块与行尾信息。"""

import json
import re
import sys

sys.path.insert(0, "src")
from codist import drawing_schema  # noqa: E402

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
m = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
block = json.loads(m.group(1))
print("path", path)
print("hash", drawing_schema.drawing_hash(block))
print("revision", block["revision"], "tasks", [t["task_id"] for t in block["tasks"]])
print("prd", json.dumps(block["prd"], ensure_ascii=False))
print("arch", json.dumps(block["architecture"]["arch"], ensure_ascii=False))
print("modules", [x["id"] for x in block["architecture"]["modules"]])
print("crlf", text.count("\r"), "bytes", len(text.encode("utf-8")))
