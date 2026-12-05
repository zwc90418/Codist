from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

HERE = Path(__file__).resolve().parent
OUT = HERE / "review-brief.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    files = [
        "prd/PRD-0001.md",
        "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md",
        "docs/prd-contract-baseline.json",
        "dispatch/M8/PRECHECK.md",
        "reqdiscuss/codist/coverage.json",
        "reqdiscuss/codist/claims.json",
    ]
    brief = {
        "artifact": {
            "path": "prd/PRD-0001.md",
            "sha256": sha(Path("prd/PRD-0001.md")),
            "bytes_len": Path("prd/PRD-0001.md").stat().st_size,
        },
        "materials": {p: sha(Path(p)) for p in files},
    }
    OUT.write_text(json.dumps(brief, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(brief, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
