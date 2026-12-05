"""为 amend 候选图纸重算 confirmation（只改 confirmation 四字段）。"""

import json
import re
import sys
from datetime import datetime

from codist import drawing_schema

path = sys.argv[1]
capability = sys.argv[2]
raw = open(path, encoding="utf-8").read()
fence = "```" + "codist-drawing"
start = raw.index(fence) + len(fence)
end = raw.index("```", start)
block = json.loads(raw[start:end])
block.pop("confirmation", None)
digest = drawing_schema.drawing_hash(block)
at = datetime.now().astimezone().isoformat(timespec="seconds")
patched = re.sub(
    r'"confirmation": \{[^}]*\}',
    '"confirmation": {\n    "by": "supervisor",\n    "at": "%s",\n    "capability_ref": "%s",\n    "drawing_hash": "%s"\n  }' % (at, capability, digest),
    raw[: end],
    count=1,
) + raw[end:]
open(path, "w", encoding="utf-8", newline="\n").write(patched)
print(digest)
print(at)
