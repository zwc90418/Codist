"""把 rev42 的评审记录重命名为 rev40（内容未变，只是编号按"已注册+1"落定），并重冻 baseline pin。

- `reviews/PRD-0001.rev42.review.json` → `reviews/PRD-0001.rev40.review.json`，`artifact.rev/hash` 改到 rev40；
- `docs/prd-contract-baseline.json` 的 prd pin → rev40 / prd_hash。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEWS = ROOT / "reviews"
OLD = REVIEWS / "PRD-0001.rev42.review.json"
NEW = REVIEWS / "PRD-0001.rev40.review.json"
BASELINE = ROOT / "docs" / "prd-contract-baseline.json"
PRD_HASH = "54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd"


def main() -> int:
    data = json.loads(OLD.read_text(encoding="utf-8"))
    artifact = data.get("artifact")
    assert isinstance(artifact, dict), data
    artifact["rev"] = 40
    artifact["hash"] = PRD_HASH
    NEW.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    OLD.unlink()
    print("record ->", NEW.name, artifact)

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    baseline["prd"] = {"hash": PRD_HASH, "id": "PRD-0001", "revision": 40}
    baseline["frozen_at"] = "2026-11-25T04:40:00+08:00"
    BASELINE.write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print("baseline pin ->", baseline["prd"], "items", len(baseline["items"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
