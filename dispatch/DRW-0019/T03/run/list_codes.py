"""只读：打印全仓码表，便于为 plan/rules/skills 的拒绝面选**已登记**的码。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))

from codist.code_registry import KNOWN_REJECT_CODES  # noqa: E402

for code in sorted(KNOWN_REJECT_CODES):
    print(code)
