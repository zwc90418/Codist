"""一次性探针：用 T03 真实证据干跑修好后的红证据核验（只读，不改任何文件）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from codist import worker_receipt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TASK = "DRW-0027/T03"
RUN = "run/workers/29df0a6ef58647d6a1a4cb73a9083611"
GATE = {
    "id": "C-01",
    "cmd": "{python} -m unittest tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_at_after_registration_is_blocked",
    "expect_exit": 1,
}
receipt = json.loads((ROOT / RUN / "receipt.json").read_text(encoding="utf-8"))
recs, err = worker_receipt._parse_red_records(ROOT, TASK, GATE)
print("report recs:", recs, "err:", err)
bundle = json.loads((ROOT / f"dispatch/{TASK}/code-bundle.json").read_text(encoding="utf-8"))
print("bundle changed:", bundle.get("changed"))
verified = worker_receipt._verify_red_evidence(
    ROOT, TASK, GATE, f"dispatch/{TASK}/code-bundle.json", receipt["gates"][0]
)
print("verify:", verified)
