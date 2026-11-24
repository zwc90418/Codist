"""Inspect what review_store.read_registered returns for PRD-0001 rev40."""

import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import review_store  # noqa: E402

for kind, art, rev in (("prd", "PRD-0001", 40), ("arch", "ARCH-0001", 34)):
    try:
        cur = review_store.read_registered(".", kind, art, rev)
    except Exception as exc:  # noqa: BLE001
        print(kind, "raised", exc)
        continue
    print(kind, {k: cur[k] for k in ("label", "sha256", "bytes_len", "path") if k in cur})
