"""Compare the ratchet and clock gates at a fixed ARCH revision."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from codist import arch_clock, arch_ratchet, arch_review
from codist.canonical import canonical_bytes


def summarize(label, findings):
    print(f"{label}: {len(findings)} findings")
    for code, count in sorted(Counter(row["code"] for row in findings).items()):
        print(f"  {code}: {count}")
    for row in findings:
        print(f"  {row['code']} {row['path']}: {row['message']}")


def main():
    root = Path.cwd()
    revision = 21
    baseline = json.loads((root / "arch/ratchet.json").read_text(encoding="utf-8"))
    clock_rows = json.loads((root / "arch/clock-allowlist.json").read_text(encoding="utf-8"))
    entries = [{"path": path, **row} for path, row in sorted(baseline.items())]
    measured = {path.relative_to(root).as_posix(): len(path.read_text(encoding="utf-8").splitlines())
                for path in sorted((root / "src/codist").glob("*.py")) if path.is_file()}
    print(f"current_rev={revision}")
    for label, rows in (("ratchet", entries), ("clock", clock_rows)):
        stripped = [{key: value for key, value in row.items() if key != "due"} for row in rows]
        digest = hashlib.sha256(canonical_bytes(stripped)).hexdigest()
        print(f"{label}: rows={len(rows)}, due={sum('due' in row for row in rows)}, non_due_sha256={digest}")
    summarize("arch_ratchet.check", arch_ratchet.check(entries, measured, revision))
    summarize("arch_ratchet.check_repository", arch_ratchet.check_repository(root, revision))
    summarize("arch_review.check_ratchet", arch_review.check_ratchet(entries, measured, revision))
    summarize("arch_clock.check", arch_clock.check(root, revision))


if __name__ == "__main__":
    main()
