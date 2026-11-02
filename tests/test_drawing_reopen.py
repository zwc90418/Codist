"""重开收据（AC-93）。"""

import tempfile
import unittest
from pathlib import Path

from codist import drawing


class ReopenTest(unittest.TestCase):
    def test_reopen_requires_closed_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                drawing.reopen_drawing({"drawing_id": "DRW-9999", "revision": 1}, Path(tmp),
                                       reason="x", capability_ref="c", scope=["T01"])


if __name__ == "__main__":
    unittest.main()
