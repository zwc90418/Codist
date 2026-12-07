"""Print approved DRW-0065 material slices with 64 KiB raw-byte receipts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from read_drw0065_material import fragment

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_BUDGET = 65536


def main() -> int:
    sys.dont_write_bytecode = True
    from register_drw0065 import MATERIAL_PATHS

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--batch", nargs="+")
    group.add_argument("--path")
    parser.add_argument("--offset", type=int)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        paths = args.batch if args.batch is not None else [args.path]
        if any(path not in MATERIAL_PATHS for path in paths):
            raise ValueError("request contains a path outside MATERIAL_PATHS")
        if args.batch is not None and (args.offset is not None or args.limit is not None):
            raise ValueError("use offsets and limits with --path")
        if args.batch is not None:
            budget = OUTPUT_BUDGET
            pieces = []
            for path in paths:
                source = ROOT / path
                if not source.resolve().is_relative_to(ROOT):
                    raise ValueError(f"material resolves outside the repository: {path}")
                with source.open("rb") as stream:
                    size = stream.seek(0, 2)
                    if size > budget:
                        raise ValueError("batch exceeds 65536 bytes; use smaller batches or --path")
                    pieces.append(fragment(path, stream, 0, max(4, size)))
                    if stream.seek(0, 2) != size:
                        raise ValueError(f"material size changed during read: {path}")
                budget -= size
            output = b"".join(pieces)
        else:
            limit = OUTPUT_BUDGET if args.limit is None else args.limit
            if limit > OUTPUT_BUDGET:
                raise ValueError(f"segment limit exceeds {OUTPUT_BUDGET} bytes")
            source = ROOT / args.path
            if not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"material resolves outside the repository: {args.path}")
            with source.open("rb") as stream:
                output = fragment(args.path, stream, args.offset or 0, limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
