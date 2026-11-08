"""生成 T03 的账本夹具（可重跑；只写 ``tests/fixtures/audit/waived/`` 与 ``waived-bad/``）。

``waived/``：``review.waived``（AC-134 / 占位放行）+ ``grant.recorded``（T03 / 授权）各一条
合法事件，带可复算的链与 HEAD，``{python} -m codist.ledger verify --schema --root
tests/fixtures/audit/waived`` 必须退 0。

``waived-bad/``：两条**故意坏**的事件——第一条是闭集内类型但 payload 缺 ``expires_at``
（D-05 的「点名缺的字段」），第二条是闭集外的 ``review.waiver``。``--schema`` 必须在
第一条就退 2 并点名 ``expires_at``。

事件逐字节确定：``event_id`` / ``at`` 由本脚本注入，不取墙钟也不取随机数（R22）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import ledger_core  # noqa: E402
from codist.canonical import canonical_bytes  # noqa: E402
from codist.ledger_store import HEAD_SCHEMA  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "audit"
AT_OLD = "2026-11-07T00:00:00+08:00"
AT = "2026-11-08T19:00:00+08:00"
EXPIRES = "2026-12-31T00:00:00+08:00"
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员同意本轮占位/授权（夹具）"
SUPERVISOR = {"role": "supervisor", "id": "supervisor"}
ZERO = "0" * 64


def _event(
    seq: int,
    event_type: str,
    actor: dict[str, str],
    obj: dict[str, object],
    payload: dict[str, object],
    *,
    at: str,
    prev: str,
) -> dict:
    event: dict = {
        "v": 1,
        "seq": seq,
        "event_id": f"fixture-{seq:06d}",
        "type": event_type,
        "at": at,
        "actor": actor,
        "object": obj,
        "cause_seq": None,
        "payload": payload,
        "prev_hash": prev,
    }
    event["hash"] = ledger_core.envelope_hash(event)
    return event


def _chain(items: list[dict]) -> list[dict]:
    events, prev = [], ZERO
    for index, item in enumerate(items, start=1):
        event = _event(index, prev=prev, **item)
        events.append(event)
        prev = event["hash"]
    return events


def _write_ledger(directory: Path, events: list[dict]) -> None:
    ledger = directory / "ledger"
    ledger.mkdir(parents=True, exist_ok=True)
    ledger.joinpath("current.jsonl").write_bytes(
        b"".join(canonical_bytes(event) + b"\n" for event in events))
    head = {
        "schema": HEAD_SCHEMA,
        "segment": "current.jsonl",
        "first_seq": 1,
        "last_seq": events[-1]["seq"],
        "last_hash": events[-1]["hash"],
    }
    ledger.joinpath("HEAD.json").write_bytes(canonical_bytes(head) + b"\n")


def _waiver_payload(kind: str, object_id: str, revision: int, reason: str) -> dict:
    return ledger_core.review_fact_payload(
        object_kind=kind,
        object_id=object_id,
        revision=revision,
        reason=reason,
        expires_at=EXPIRES,
        authorization=AUTHORIZATION,
    )


def main() -> int:
    good = _chain([
        {
            "event_type": ledger_core.REVIEW_WAIVED,
            "actor": SUPERVISOR,
            "obj": {"kind": "ac", "id": "AC-134", "rev": 28},
            "payload": _waiver_payload(
                "ac", "AC-134", 28, "占位放行：M6 首轮未评审，登记为债务"),
            "at": AT,
        },
        {
            "event_type": ledger_core.GRANT_RECORDED,
            "actor": SUPERVISOR,
            "obj": {"kind": "task", "id": "T03", "rev": 1},
            "payload": _waiver_payload(
                "task", "T03", 1, "operator 授权 T03 在 M6 内扩权"),
            "at": AT,
        },
    ])
    _write_ledger(FIXTURES / "waived", good)

    broken_payload = _waiver_payload("ac", "AC-134", 28, "缺到期字段的坏事件")
    del broken_payload["expires_at"]
    bad = _chain([
        {
            "event_type": ledger_core.GRANT_RECORDED,
            "actor": SUPERVISOR,
            "obj": {"kind": "ac", "id": "AC-134", "rev": 28},
            "payload": broken_payload,
            "at": AT,
        },
        {
            # 闭集外的类型：即使第一条被绕过，这条也不得被 --schema 放行。
            "event_type": "review.waiver",
            "actor": SUPERVISOR,
            "obj": {"kind": "ac", "id": "AC-134", "rev": 28},
            "payload": _waiver_payload("ac", "AC-134", 28, "闭集外的事件类型"),
            "at": AT_OLD,
        },
    ])
    _write_ledger(FIXTURES / "waived-bad", bad)

    for name in ("waived", "waived-bad"):
        print(f"{name}: {(FIXTURES / name / 'ledger' / 'current.jsonl').relative_to(ROOT)}")
    print(json.dumps(good[0]["payload"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
