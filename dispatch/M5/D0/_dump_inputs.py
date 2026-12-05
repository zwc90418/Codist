"""Dump inputs for codex architecture / atomicity review rounds."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.prd_parse import parse_document  # noqa: E402
from codist.prd_duplicates import atomicity_candidates  # noqa: E402
from codist.drawing_parse import parse_document as parse_drawing  # noqa: E402
from codist.evaluate import _produced  # noqa: E402

OUT = ROOT / "dispatch" / "M5" / "D0"
block, findings = parse_document((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
assert block is not None, findings

reqs = block["requirements"]
cands = atomicity_candidates(reqs)
(OUT / "_candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1) + "\n",
                                      encoding="utf-8")

rows = [{"req_id": r["req_id"], "statement": r.get("statement", ""),
         "source_refs": r.get("source_refs", []), "acceptance": r.get("acceptance", [])}
        for r in reqs]
(OUT / "_reqs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n",
                                encoding="utf-8")

drawings = []
for path in sorted((ROOT / "drawings").glob("DRW-*.md")):
    dblock, dfind = parse_drawing(path.read_text(encoding="utf-8"))
    assert dblock is not None, (path, dfind)
    drawings.append(dblock)

produced = _produced(drawings)
detail = {}
for d in drawings:
    for task in d.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        for key in ("produces", "deliverables"):
            for item in task.get(key) or []:
                if not isinstance(item, dict):
                    continue
                rows2 = item.get("produces") if key == "deliverables" else item
                for row in rows2 if isinstance(rows2, list) else []:
                    if isinstance(row, dict):
                        for field in ("id", "name", "ref"):
                            if isinstance(row.get(field), str):
                                detail.setdefault(row[field], []).append(
                                    {"drawing": d.get("drawing_id"), "rev": d.get("revision"),
                                     "task": task.get("task_id")})
                infra = item.get("infrastructure")
                if isinstance(infra, dict) and isinstance(infra.get("capability"), str):
                    detail.setdefault(infra["capability"], []).append(
                        {"drawing": d.get("drawing_id"), "rev": d.get("revision"),
                         "task": task.get("task_id"), "infrastructure": True})
(OUT / "_produced.json").write_text(
    json.dumps({"produced": sorted(produced), "detail": detail}, ensure_ascii=False, indent=1) + "\n",
    encoding="utf-8")
print("candidates", len(cands), "reqs", len(rows), "produced", sorted(produced))
