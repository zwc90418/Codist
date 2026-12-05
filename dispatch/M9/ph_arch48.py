"""ARCH rev48 的注册占位（评审待跑）。"""

import inspect
import json
import re
from datetime import datetime
from pathlib import Path

from codist import arch_schema, review_placeholder

text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print("content_hash signature", inspect.signature(arch_schema.content_hash))
try:
    digest = arch_schema.content_hash({k: v for k, v in block.items() if k != "confirmation"})
except TypeError:
    digest = arch_schema.content_hash(block)
placeholder = review_placeholder.make_placeholder(
    "arch", "ARCH-0001", block["revision"], digest,
    reason="M9 收口：7 个 supervisor_* 模块转正 + worker-runtime 认领 REQ-182 + PRD pin 到 rev47 的独立评审待跑",
    target_milestone="M9",
    created_by="supervisor",
    at=datetime.now().astimezone().isoformat(timespec="seconds"),
)
out = Path(f"reviews/ARCH-0001.rev{block['revision']}.placeholder.json")
out.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("wrote", out, block["revision"], digest[:16])
