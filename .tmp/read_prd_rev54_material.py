"""Print approved PRD rev54 material slices with raw byte receipts."""

from __future__ import annotations

import argparse
import sys
from io import BytesIO
from pathlib import Path

from read_drw0065_material import OUTPUT_BUDGET, PREFIX as DRAWING_PREFIX, fragment

PREFIX = b"PRD54_READ_RECEIPT "
ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = ".tmp/read_prd_rev54_material.py"
# Include every dated codist discussion for the baseline's anchor questions.
DISCUSSIONS = (
    "2026-10-21-decisions", "2026-10-21-delivery", "2026-10-21-milestones",
    "2026-10-21-progress-report", "2026-10-21-repair", "2026-10-21-rule-injection",
    "2026-10-21-rulings", "2026-10-21-scope-drift", "2026-10-21-skip",
    "2026-10-21-supervisor", "2026-10-21-traceability", "2026-10-22-drawing-refine",
    "2026-10-22-requirement-consistency", "2026-10-22-review-round2", "2026-10-23-closure",
    "2026-10-23-rev7", "2026-11-01-drawing-lifecycle", "2026-11-01-glossary",
    "2026-11-01-m2-executability", "2026-11-02-architecture", "2026-11-02-prd-validation",
    "2026-11-04-multihop", "2026-11-05-architecture-milestones", "2026-11-07-coldstart-gaps",
    "2026-11-08-ac-contract", "2026-11-08-audit-gaps", "2026-11-09-review-reqs",
    "2026-11-11-m5c-drawing-contract", "2026-11-11-m6-review", "2026-11-15-m7-worker",
    "2026-11-21-m7b-impact-alignment", "2026-11-23-m8-worker-review-channels",
    "2026-11-24-m8c-convergence", "2026-11-24-m9-supervisor", "2026-11-29-m10-release",
    "2026-11-29-review-execution-bridge", "2026-11-30-reopen-after-close",
    "2026-11-30-supervisor-dispatch", "2026-12-01-m10b-doc-review",
    "2026-12-05-m10c-convergence", "2026-12-06-remediation-v3",
)
MATERIAL_PATHS = (
    "prd/PRD-0001.md",
    "prd/PRD-0001.rev54.json",
    "reqdiscuss/codist/coverage.json",
    "reqdiscuss/codist/claims.json",
    "reqdiscuss/codist/DRAWING.draft.md",
    "reqdiscuss/codist/FLOW.draft.md",
    "reqdiscuss/codist/REQUIREMENTS.draft.md",
    "reqdiscuss/codist/REVIEW.draft.md",
    *(f"reqdiscuss/codist/{name}.md" for name in DISCUSSIONS),
    "docs/REMEDIATION-PLAN-V2.md",
    "docs/REMEDIATION-EXECUTION-V3.md",
    "dispatch/M10/operator-authorizations.md",
    "arch/ARCH-0001.md",
    "docs/plan.milestones.json",
    "drawings/DRW-0065.md",
    "dispatch/M10/REMEDIATION-V3/prd-review-r4.json",
    "dispatch/M10/REMEDIATION-V3/prd-review-r5.json",
    "reviews/PRD-0001.rev54.review.json",
)


def material_path(root: Path, path: str) -> Path:
    if path not in MATERIAL_PATHS:
        raise ValueError(f"path is outside the approved PRD rev54 material list: {path}")
    root = root.resolve(strict=True)
    source = root / path
    if source.resolve(strict=True) != source:
        raise ValueError(f"material is redirected: {path}")
    return source


def read_material(root: Path, paths: list[str], *, batch: bool, offset: int = 0,
                  limit: int = OUTPUT_BUDGET) -> bytes:
    sources = [(path, material_path(root, path)) for path in paths]
    if not batch:
        if len(sources) != 1 or not 4 <= limit <= OUTPUT_BUDGET:
            raise ValueError("single read requires one path and a limit between 4 and 8192")
        path, source = sources[0]
        with source.open("rb") as stream:
            return PREFIX + fragment(path, stream, offset, limit).removeprefix(DRAWING_PREFIX)
    remaining = OUTPUT_BUDGET
    pieces = []
    for path, source in sources:
        with source.open("rb") as stream:
            raw = stream.read(remaining + 1)
        if len(raw) > remaining:
            raise ValueError("batch exceeds 8192 original bytes; use --path with a byte offset")
        pieces.append(PREFIX + fragment(path, BytesIO(raw), 0, max(4, len(raw))).removeprefix(DRAWING_PREFIX))
        remaining -= len(raw)
    return b"".join(pieces)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--batch", nargs="+")
    group.add_argument("--path")
    parser.add_argument("--offset", type=int)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        if args.batch is not None and (args.offset is not None or args.limit is not None):
            raise ValueError("use --offset and --limit with --path")
        raw = read_material(
            ROOT, args.batch or [args.path], batch=args.batch is not None,
            offset=args.offset or 0, limit=OUTPUT_BUDGET if args.limit is None else args.limit,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
