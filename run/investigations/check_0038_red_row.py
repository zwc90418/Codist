"""预演验收里的红证核验（不写账本、不改状态）：确认 report.md 的红证据行已按契约可核。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import worker_receipt  # noqa: E402

ROOT = Path(".").resolve()
TARGET = "DRW-0038/T01"
ARTIFACT = f"dispatch/{TARGET}/code-bundle.json"
receipt = json.loads(Path("run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/receipt.json").read_text(encoding="utf-8"))
gate = {"id": "C-01", "cmd": "{python} -m unittest tests.test_channel_adapter", "expect_exit": 1}
recs, err = worker_receipt._parse_red_records(ROOT, TARGET, gate)
print("records:", recs, "| parse error:", err)
ok = worker_receipt._verify_red_evidence(ROOT, TARGET, gate, ARTIFACT, receipt["gates"][0])
print("verify:", ok)
