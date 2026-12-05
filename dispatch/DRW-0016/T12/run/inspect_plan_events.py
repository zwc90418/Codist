from codist.ledger_store import Ledger

events = [e for e in Ledger(".").verified_events() if e["type"] == "milestones.confirmed"]
for event in events[-4:]:
    print("plan_rev", event["object"].get("rev"), "plan_digest", event["payload"].get("plan_digest"))
