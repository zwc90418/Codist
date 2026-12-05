"""Capture verified T01 dispatch events from the temporary offline fixture roots."""

import json
from contextlib import ExitStack
from hashlib import sha256

from codist import worker_receipt
from tests.test_worker_contract import Channels, ROOT


def capture(outcomes):
    with ExitStack() as cleanup:
        case = Channels()
        cleanup.callback(case.doCleanups)
        case.setUp()
        if outcomes == "all-failed":
            case.config.rename(case.config.with_name("default.json"))
        result = case._once(outcomes)
        events = case.store.verified_events()
        data = {
            "exit_code": result.exit_code, "duration_s": result.duration_s,
            "events": [event["type"] for event in events],
        }
        if outcomes == "all-failed":
            data["deferred"] = events[-1]["payload"]
            data["deferred_at"] = events[-1]["at"]
            return data
        requested, started, ended = events
        actual = started["payload"]
        data["started"] = actual
        data["requested_config_digest"] = requested["payload"]["config_digest"]
        fixture = ROOT / "tests/fixtures/worker/receipt/pending.json"
        receipt = json.loads(fixture.read_text(encoding="utf-8"))["receipt"]
        receipt.update(config={
            **{key: actual[key] for key in ("group_id", "config_digest", "prompt_sha256")},
            "worker_md_sha256": None,
        }, at=ended["at"], budget={
            "started_at": started["at"], "ended_at": ended["at"], "duration_s": result.duration_s,
        })
        try:
            worker_receipt.require_receipt_for_submit({
                "receipt": receipt, "started": started, "ended": ended, "first_submission": True,
            }, requested)
        except worker_receipt.ReceiptError as exc:
            data["worker_receipt_error"] = {"code": exc.code, "keys": exc.keys}
        else:
            data["worker_receipt_error"] = None
        return data


if __name__ == "__main__":
    source = ROOT / "src/codist/channel_probe.py"
    print(json.dumps({"channel_probe_sha256": sha256(source.read_bytes()).hexdigest(),
                      "priority": capture("priority"), "all_failed": capture("all-failed")}, indent=2))
