"""Read-only probe of the remaining acceptance steps for DRW-0033/T01's ended dispatch."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("F:/codist")
sys.path.insert(0, str(ROOT / "src"))
from codist import review_debt, review_schema, submit, supervisor_wake as sw  # noqa: E402

DID = "D-24d8b22554354feb940cf70e3720d4f6"
TARGET = "DRW-0033/T01"


class Fake:
    def __init__(self, root):
        self.root = root

    def verified_events(self):
        return _events()


def _events():
    rows = []
    for line in (ROOT / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    rows.sort(key=lambda ev: ev["seq"])
    return rows


events = _events()
req = sw._event(events, "dispatch.requested", DID)
end = sw._event(events, "dispatch.ended", DID)
started = sw._event(events, "dispatch.started", DID)
print("requested", req["at"], "started", started["at"], "ended", end["at"])

read = lambda rel, limit=65536: (ROOT / rel).read_bytes()
path, base, report_path, receipt, report_sha = sw.worker_receipt.terminal_evidence(read, req, started, end)
print("base", base)
print("report_path", report_path, "receipt sha match", report_sha)

payload = req["payload"]
submission = {k: payload[k] for k in ("dispatch_id", "worker_type", "artifact_kind", "stage")} | {
    "receipt": receipt, "artifact": {"path": sw.code_bundle.task_path(TARGET), "sha256": receipt["artifact"]["hash"]}}
binding = submit._artifact(ROOT, submission)
print("binding", binding)
try:
    report_doc, digest, _ = submit._report(ROOT, submission | {"report_path": report_path}, "code", binding, dispatch=DID)
    print("submit._report OK digest", digest, "conclusion", report_doc["conclusion"])
except submit.SubmitError as exc:
    print("submit._report FAIL", exc.code, exc)
    report_doc = json.loads((ROOT / report_path).read_text(encoding="utf-8"))
    digest = report_sha

try:
    submit._check_receipt_report(receipt, digest)
    print("_check_receipt_report OK")
except submit.SubmitError as exc:
    print("_check_receipt_report FAIL", exc.code, exc)

at = datetime.now(timezone.utc)
argued, blocking, open_p2 = sw._classify_findings(report_doc["findings"], at, events, report_path, digest, DID)
print("argued", argued)
print("blocking", blocking)
print("open_p2", [fid for fid, _ in open_p2])
handoff = receipt["review"].get("handoff")
print("handoff", handoff, "covered", all(fid in set(handoff or ()) for fid, _ in open_p2))

try:
    submit._release_basis(report_doc)
    print("release_basis OK")
except submit.SubmitError as exc:
    print("release_basis FAIL", exc.code, exc)

task = sw.plan_model.task_state(events, *TARGET.split("/"))
print("task_state", task)

drawing = json.loads((ROOT / "drawings" / "DRW-0033.md").read_text(encoding="utf-8").split("```codist-drawing\n")[1].split("\n```")[0])
steps = [s for s in drawing["tasks"][0]["steps"] if s.get("run")]
gates = [s["run"] for s in steps]
got = sw.SupervisorWake.gate_receipts(ROOT / base, gates) if hasattr(sw.SupervisorWake, "gate_receipts") else None
print("gate_receipts matches receipt:", got == receipt["gates"] if got is not None else "n/a")
if got != receipt["gates"]:
    print("  receipt", receipt["gates"])
    print("  filed  ", got)
