"""把 rev48 新 REQ 的 statement 换成 ≤300 字版本（PRD 的硬上限）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist import prd

ROOT = Path(__file__).resolve().parents[2]
MD = ROOT / "prd/PRD-0001.md"


def main() -> None:
    statements = json.loads((ROOT / "run/m10/prd_statements.json").read_text(encoding="utf-8"))
    too_long = {key: len(value) for key, value in statements.items() if len(value) > 300}
    if too_long:
        raise SystemExit(f"超过 300 字：{too_long}")
    block, problems = prd.read_document(MD)
    if problems or block is None:
        raise SystemExit(f"PRD 读不出：{problems[:2]}")
    if block["revision"] != 48:
        raise SystemExit(f"预期 revision=48，实际 {block['revision']}")
    by_id = {item["req_id"]: item for item in block["requirements"]}
    missing = [req for req in statements if req not in by_id]
    if missing:
        raise SystemExit(f"PRD 缺这些 REQ：{missing}")
    for req_id, statement in statements.items():
        by_id[req_id]["statement"] = statement
    text = MD.read_text(encoding="utf-8")
    payload = json.dumps(block, ensure_ascii=False, indent=2)
    pattern = re.compile(r"```codist-prd\n.*?\n```", re.S)
    MD.write_text(pattern.sub(lambda _: "```codist-prd\n" + payload + "\n```", text, count=1),
                  encoding="utf-8", newline="\n")
    lengths = {req: len(value) for req, value in statements.items()}
    print("替换完成；最长", max(lengths.values()), "字")


if __name__ == "__main__":
    main()
