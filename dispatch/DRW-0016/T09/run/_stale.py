"""评审前后制品哈希与 coverage 对照（T09 收据）。

复用 ``tests.test_m6_review`` 的临时夹具构造（已注册 PRD/ARCH/图纸 + 材料），
真实调用 ``review_checks.bind_inputs``：先放行，改制品字节后判 stale 并拒。
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from codist import review_checks  # noqa: E402
from tests.test_m6_review import (  # noqa: E402
    _input_report, _input_root, _SCOPE,
)


def main() -> int:
    with tempfile.TemporaryDirectory() as temporary:
        root, bindings, material = _input_root(temporary)
        report = _input_report(bindings, material)
        target = root / "drawings" / "DRW-0001.rev1.json"
        before_bytes = target.read_bytes()
        before_hash = hashlib.sha256(before_bytes).hexdigest()
        before = review_checks.bind_inputs(root, report, _SCOPE)
        print(
            f"before sha256={before_hash} bytes={len(before_bytes)} "
            f"bind_ok={before['ok']} stale={before['stale']}"
        )
        target.write_bytes(before_bytes + b"tampered\n")
        after_bytes = target.read_bytes()
        after_hash = hashlib.sha256(after_bytes).hexdigest()
        after = review_checks.bind_inputs(root, report, _SCOPE)
        print(
            f"after  sha256={after_hash} bytes={len(after_bytes)} "
            f"bind_ok={after['ok']} stale={after['stale']} code={after['code']}"
        )
        coverage = before["coverage"]
        for field, items in _SCOPE.items():
            covered = sorted(set(items) & set(coverage[field]))
            missing = sorted(set(items) - set(coverage[field]))
            print(f"coverage {field}: covered={covered} missing={missing}")
        return 0 if (before["ok"] and not after["ok"] and after["stale"]) else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
