"""落盘后自检：逐份记录重读、schema 校验、gates 跑一遍、sha 对字节。"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import review_checks, review_schema  # noqa: E402

ITEMS = [
    ("DRW-0013", 1),
    ("DRW-0014", 1),
    ("DRW-0015", 2),
    ("DRW-0016", 4),
    ("DRW-0018", 3),
    ("DRW-0019", 4),
]

out = []
for did, rev in ITEMS:
    record_path = Path("reviews") / f"{did}.rev{rev}.review.json"
    report_path = Path("dispatch/DEBT-REVIEW-B/reviews") / f"{did}.rev{rev}.r1.md"
    raw = record_path.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    problems, _canonical = review_schema.validate_report(record)

    drawing_raw = Path(record["input"]["artifact"]["path"]).read_bytes()
    drawing_digest = hashlib.sha256(drawing_raw).hexdigest()

    materials = {}
    for label, expected in record["input"]["materials"].items():
        try:
            actual = hashlib.sha256(Path(label).read_bytes()).hexdigest()
        except OSError as exc:
            actual = f"UNREADABLE {exc}"
        materials[label] = {"match": actual == expected, "actual": actual}

    report_text = report_path.read_text(encoding="utf-8")
    declared = {
        key: int(hits[-1])
        for key in ("p0", "p1", "p2", "p3")
        if (hits := re.findall(rf"(?im)^\s*{key}\s*:\s*(\d+)\s*$", report_text))
    }
    conclusions = re.findall(
        r"(?im)^\s*conclusion\s*:\s*(pass-with-notes|pass|fail)\s*$", report_text
    )
    by_sev = {f"p{i}": 0 for i in range(4)}
    for finding in record["findings"]:
        sev_key = finding["severity"].lower()
        by_sev[sev_key] = by_sev.get(sev_key, 0) + 1

    artifact_scope = {
        "kind": record["input"]["artifact"]["kind"],
        "id": record["input"]["artifact"]["id"],
        "rev": record["input"]["artifact"]["rev"],
        "path": record["input"]["artifact"]["path"],
        "sha256": record["input"]["artifact"]["sha256"],
        "bytes_len": record["input"]["artifact"]["bytes_len"],
        "scope": {key: record["coverage"][key] for key in ("anchors", "req_refs", "ac_refs", "tasks")},
        "label": record["input"]["artifact"]["label"],
    }
    gate = review_checks.gates(
        ".", report=record, artifact=artifact_scope, owner="supervisor", due="2026-12-31"
    )

    row = {
        "id": did,
        "rev": rev,
        "record": record_path.as_posix(),
        "record_sha256": hashlib.sha256(raw).hexdigest(),
        "schema_problems": problems,
        "artifact_sha256": record["input"]["artifact"]["sha256"],
        "drawing_bytes_sha256_now": drawing_digest,
        "artifact_sha256_matches_drawing_bytes": drawing_digest
        == record["input"]["artifact"]["sha256"],
        "materials_match": {k: v["match"] for k, v in materials.items()},
        "materials_detail": materials,
        "report_declared_counts": declared,
        "record_counts_from_findings": by_sev,
        "counts_agree": declared == by_sev,
        "report_declared_conclusion": conclusions[-1] if conclusions else None,
        "record_conclusion": record["conclusion"],
        "conclusion_agrees": (conclusions[-1] if conclusions else None) == record["conclusion"],
        "registration": gate["registration"]["verdict"],
        "registration_findings": gate["registration"]["findings"],
        "dispatch_gate": gate["dispatch"]["verdict"],
        "closure_gate": gate["closure"]["verdict"],
        "at": record["at"],
        "brief_len": len(record["brief"]),
    }
    out.append(row)
    print(
        did,
        "schema_ok=", not problems,
        "sha_ok=", row["artifact_sha256_matches_drawing_bytes"],
        "materials_ok=", all(row["materials_match"].values()),
        "counts_ok=", row["counts_agree"],
        "conclusion_ok=", row["conclusion_agrees"],
        "registration=", row["registration"],
    )

Path("dispatch/DEBT-REVIEW-B/run/verify.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
