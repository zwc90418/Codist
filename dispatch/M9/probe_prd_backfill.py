"""探针：把 27 条 manual AC 机械补 why/judge/due 后，PRD 校验还剩什么。只写 probe 文件，不动正本。"""

import json
import re
from pathlib import Path

raw = Path("prd/PRD-0001.md").read_text(encoding="utf-8")
m = re.search(r"```codist-prd\n(.*?)\n```", raw, re.S)
block = json.loads(m.group(1))
patched = 0
for ac in block["acceptance"]:
    v = ac.get("verify") or {}
    if v.get("kind") == "manual" and not all(k in v for k in ("why", "judge", "due")):
        v["why"] = "该条依赖真实进程、整段账本回放或人工环境，离线单测无法判定同构"
        v["judge"] = "operator"
        v["due"] = "2026-12-31"
        patched += 1
Path("dispatch/M9/PRD-probe.md").write_text(
    "# probe\n\n```codist-prd\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n",
    encoding="utf-8", newline="\n")
print("patched", patched)
