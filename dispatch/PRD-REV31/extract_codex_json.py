"""从 codex 最终回复（codex-r1.md）里抽出评审 JSON，落成 review-rev31.codex.json。

codex 以只读沙箱运行，不能自己写 JSON；最终回复里给了完整 JSON 代码块。
"""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(r"F:\codist")
SOURCE = ROOT / "dispatch" / "PRD-REV31" / "codex-r1.md"
OUT = ROOT / "dispatch" / "PRD-REV31" / "review-rev31.codex.json"


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    blocks = re.findall(r"```json\n(.*?)\n```", text, re.S)
    if not blocks:
        raise SystemExit("codex-r1.md 里没有 ```json 代码块")
    data = json.loads(blocks[-1])
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT.name, "conclusion", data.get("conclusion"),
          "issues", len(data.get("issues") or []),
          "prior", len(data.get("prior_issue_dispositions") or []))


if __name__ == "__main__":
    main()
