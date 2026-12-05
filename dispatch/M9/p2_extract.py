import glob
import json

debt = json.load(open("reviews/P2-DEBT.json", encoding="utf-8"))
items = [i for i in debt["items"] if i.get("status") == "open"]
for it in items:
    did, fid = it["id"].split(":")
    recs = sorted(glob.glob(f"reviews/{did}*.json"))
    found = None
    for r in recs:
        try:
            d = json.load(open(r, encoding="utf-8"))
        except Exception:
            continue
        for f in d.get("findings") or []:
            if f.get("id") == fid:
                found = (r, f)
    print("=" * 100)
    print(it["id"], "|", it["artifact"], "|", it.get("due"))
    print("SUMMARY:", it["summary"])
    if found:
        r, f = found
        print("RECORD:", r)
        print("CODE:", f.get("code"), "| LENS:", f.get("lens"), "| PATH:", f.get("path"), ":", f.get("line"))
        print("MESSAGE:", f.get("message"))
        print("EVIDENCE:", f.get("evidence"))
        print("OBSERVATION:", f.get("observation"))
        print("REPRODUCTION:", f.get("reproduction"))
    else:
        print("RECORD: not found")
