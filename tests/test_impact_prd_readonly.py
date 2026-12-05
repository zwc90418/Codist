"""AC-131 / T07：候选集只读，不写账本、不写影响面记录。"""

from __future__ import annotations

import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from codist import impact

ROOT = Path(__file__).resolve().parents[1]


def _state() -> dict[str, object]:
    files = [
        ROOT / "prd" / "REGISTRY.json",
        ROOT / "drawings" / "REGISTRY.json",
    ]
    ledger = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((ROOT / "ledger").rglob("*"))
        if path.is_file()
    }
    return {
        "files": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files
            if path.is_file()
        },
        "ledger": ledger,
        "impacts": sorted(path.name for path in (ROOT / "arch" / "impacts").glob("*")),
        "top": sorted(path.name for path in ROOT.iterdir()),
    }


class ReadonlyTest(unittest.TestCase):
    def test_candidates_write_nothing_and_are_deterministic(self) -> None:
        before = _state()
        outputs = []
        for _ in range(2):
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = impact.main(
                    (
                        "prd-candidates",
                        str(ROOT / "prd" / "PRD-0001.md"),
                        "--root",
                        str(ROOT),
                        "--json",
                    )
                )
            self.assertEqual(code, 0)
            document = json.loads(buffer.getvalue())
            outputs.append(json.dumps(document, ensure_ascii=False, sort_keys=True))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(_state(), before)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
