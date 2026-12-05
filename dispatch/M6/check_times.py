"""核对 PRD rev30 评审记录的时间与注册时点。"""

from __future__ import annotations

import json
import pathlib

record = json.loads(pathlib.Path(r"F:\codist\reviews\PRD-0001.rev30.review.json").read_text(encoding="utf-8"))
print("blind at:", record["blind_extraction"]["at"])
print("review at:", record["review"]["at"])
lines = pathlib.Path(r"F:\codist\ledger\current.jsonl").read_text(encoding="utf-8").splitlines()
for line in lines:
    event = json.loads(line)
    if event.get("type") == "prd.registered" and event.get("payload", {}).get("revision") == 30:
        print("registered at:", event["at"], "seq", event["seq"])
