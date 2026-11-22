"""补齐 M8 文档 6 个补充锚点的判定（`#12`…`#17` 各承载一条新 REQ）。

与 fill_notes.py 分工：那边管原始 11 节 / 96 条款，这边只补追加的 6 节。
用法：python dispatch/M8/tools/fill_m8_extra.py [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DOC = "codist/2026-11-23-m8-worker-review-channels"
COVERAGE = Path("reqdiscuss/codist/coverage.json")
CLAIMS = Path("reqdiscuss/codist/claims.json")

PAIRS = {
    "#12": "REQ-159",
    "#13": "REQ-161",
    "#14": "REQ-163",
    "#15": "REQ-165",
    "#16": "REQ-167",
    "#17": "REQ-169",
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    coverage = json.loads(COVERAGE.read_text(encoding="utf-8"))
    anchors = coverage["anchors"]
    claims_doc = json.loads(CLAIMS.read_text(encoding="utf-8"))
    claims = claims_doc["claims"]

    miss_a = [f"{DOC}{k}" for k in PAIRS if f"{DOC}{k}" not in anchors]
    miss_c = [f"{DOC}{k}#c01" for k in PAIRS if f"{DOC}{k}#c01" not in claims]
    if miss_a or miss_c:
        raise SystemExit(f"缺骨架：anchors={miss_a} claims={miss_c}；先跑 sources init / claims init --write")

    for sec, req in PAIRS.items():
        entry = anchors[f"{DOC}{sec}"]
        entry["verdict"] = "prd"
        entry["target"] = req
        entry.pop("reason", None)
        claim = claims[f"{DOC}{sec}#c01"]
        claim["verdict"] = "prd"
        claim["target"] = req
        claim.pop("reason", None)

    print("补充锚点：")
    for sec, req in PAIRS.items():
        print(f"  {sec} -> {req}  (title={anchors[f'{DOC}{sec}'].get('title','')[:28]})")
    if not args.write:
        print("（dry-run：加 --write 落盘）")
        return 0
    for path, data in ((COVERAGE, coverage), (CLAIMS, claims_doc)):
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
    print("已写盘 coverage.json 与 claims.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
