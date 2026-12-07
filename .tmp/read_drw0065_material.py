"""Print UTF-8 slices of approved DRW-0065 materials and their byte receipts."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import BinaryIO

PREFIX = b"DRW0065_READ_RECEIPT "
OUTPUT_BUDGET = 8192
ROOT = Path(__file__).resolve().parents[1]


def fragment(path: str, source: BinaryIO, start: int, limit: int) -> bytes:
    total = source.seek(0, 2)
    if start < 0 or start > total or (start == total and total) or limit < 4:
        raise ValueError("use offset 0 or the previous receipt's end, and a limit of at least 4")
    source.seek(start)
    window = source.read(limit + 1)
    if len(window) != min(limit + 1, total - start):
        raise ValueError(f"material changed during read: {path}")
    end = min(limit, len(window))
    while end < len(window) and window[end] & 0xC0 == 0x80:
        end -= 1
    if window[end - 1:end + 1] == b"\r\n":
        end -= 1
    segment = window[:end]
    segment.decode("utf-8")
    receipt = {"path": path, "start": start, "end": start + end, "total": total,
               "sha256": hashlib.sha256(segment).hexdigest()}
    header = PREFIX + json.dumps(receipt, sort_keys=True).encode("ascii") + b"\n"
    return header + segment + (b"" if segment.endswith(b"\n") else b"\n")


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
        sources = []
        for path in paths:
            source = ROOT / path
            if not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"material resolves outside the repository: {path}")
            sources.append((path, source))
        if args.batch is not None:
            budget = OUTPUT_BUDGET
            pieces = []
            for path, source in sources:
                with source.open("rb") as stream:
                    size = stream.seek(0, 2)
                    if size > budget:
                        raise ValueError("batch exceeds 8192 bytes; use smaller batches or --path")
                    pieces.append(fragment(path, stream, 0, max(4, size)))
                    if stream.seek(0, 2) != size:
                        raise ValueError(f"material size changed during read: {path}")
                budget -= size
            output = b"".join(pieces)
        else:
            limit = OUTPUT_BUDGET if args.limit is None else args.limit
            if limit > OUTPUT_BUDGET:
                raise ValueError(f"segment limit exceeds {OUTPUT_BUDGET} bytes; use --limit {OUTPUT_BUDGET} and continue at the receipt's end")
            with sources[0][1].open("rb") as stream:
                output = fragment(args.path, stream, args.offset or 0, limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
