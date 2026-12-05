"""PRD rev48 的契约债基线重冻结 + 11-30 那 4 条的授权顺延（Q5）。

- pin 从 rev47 换成 rev48（基线必须钉被检查版本，否则存量债不再降级）；
- AC-40/43/46/47 的 due 2026-11-30 → 2026-12-31，理由写明操作员授权与承接 REQ；
- 其它 49 条条目一字不动。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from codist import prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
MD = ROOT / "prd/PRD-0001.md"
BASELINE = ROOT / "docs/prd-contract-baseline.json"
EXTENDED = {"AC-40", "AC-43", "AC-46", "AC-47"}
REASON = (
    "操作员 2026-11-29 授权顺延到 M10 收口（`operator@2026-11-29:m10-scope-v2`，"
    "见 reqdiscuss/codist/2026-11-29-m10-release.md §16/Q5）；M10 内由 REQ-197 真实清偿，"
    "或经 REQ-185 性质评审豁免。原 due 2026-11-30。"
)


def main() -> None:
    block, problems = prd.read_document(MD)
    if problems or block is None:
        raise SystemExit(f"PRD 读不出：{problems[:2]}")
    if block["revision"] != 48:
        raise SystemExit(f"预期 revision=48，实际 {block['revision']}")
    document = json.loads(BASELINE.read_text(encoding="utf-8"))
    for item in document["items"]:
        if item.get("ac_id") in EXTENDED:
            item["due"] = "2026-12-31"
            item["reason"] = REASON
    document["prd"] = {"id": "PRD-0001", "revision": 48, "hash": prd_hash(block)}
    document["frozen_at"] = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    BASELINE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    changed = sum(1 for item in document["items"] if item.get("ac_id") in EXTENDED)
    print(f"基线已重冻结到 rev48（{len(document['items'])} 条，改写 {changed} 条 due）")


if __name__ == "__main__":
    main()
