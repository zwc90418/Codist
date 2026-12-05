"""为 (PRD rev30, ARCH rev16) 生成影响面记录。"""

from __future__ import annotations

import json
import re
import subprocess
import pathlib

from codist import arch_impact
from codist.arch_schema import parse as parse_arch

ROOT = pathlib.Path(r"F:\codist")
base_text = subprocess.run(
    ["git", "-C", str(ROOT), "show", "HEAD:arch/ARCH-0001.md"], capture_output=True
).stdout.decode("utf-8")
head_text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")


def block_of(text: str) -> dict:
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    return json.loads(match.group(1))


base, head = block_of(base_text), block_of(head_text)
diff = arch_impact.diff_blocks(base, head)
candidates = arch_impact.candidate_set(diff)
print("diff keys", list(diff))
print(json.dumps(diff, ensure_ascii=False)[:1200])
print("candidates", {key: sorted(value) for key, value in candidates.items()})
