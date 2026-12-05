"""锚点摘要收据（DRW-0005/T03）。"""

import tempfile
import unittest
from pathlib import Path

from codist import sources_model


class AnchorTest(unittest.TestCase):
    def test_anchor_ids_are_stable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text("# t\n\n## 一\n\n正文\n\n## 二\n", encoding="utf-8")
            first = sources_model.document_anchors(path, "p")
            second = sources_model.document_anchors(path, "p")
            self.assertEqual(first, second)
            self.assertEqual([a["id"] for a in first], ["p/doc#01", "p/doc#02"])


if __name__ == "__main__":
    unittest.main()
