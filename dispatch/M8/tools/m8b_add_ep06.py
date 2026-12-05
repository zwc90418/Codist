"""DRW-0024 候选块修订：补 EP-06（AC-23 的 CLI 入口）与 W-06 接线。"""

import json
import pathlib

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
arch = block["architecture"]

if not any(entry.get("id") == "EP-06" for entry in arch["entrypoints"]):
    arch["entrypoints"].append({
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.review check reviews/RV-0007 --blast",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "calls": ["review_report#check"],
    })

if not any(edge.get("id") == "W-06" for edge in arch["wiring"]):
    arch["wiring"].append({
        "id": "W-06",
        "from": "entrypoint:EP-06",
        "to": "review_report#check",
        "negative_case": "reviews/RV-0007 的受审字节被改动后 check 判 stale（E_REVIEW_RECORD_STALE），不返 0",
        "e2e": {"cmd": "{python} -m codist.review check reviews/RV-0007 --blast", "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest tests.test_review_report.ReviewReport.test_deterministic_check_and_no_failed_artifacts",
            "expect_exit": 0,
            "error": "E_REVIEW_BLAST_UNREPORTED",
        },
    })

digest = drawing_hash(block)
block["confirmation"]["drawing_hash"] = digest
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("entrypoints:", [e["id"] for e in arch["entrypoints"]])
print("wiring:", [w["id"] for w in arch["wiring"]])
print("drawing_hash:", digest)
