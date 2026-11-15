import json

doc = json.load(open("dispatch/DEBT-REVIEW-B/findings.json", encoding="utf-8-sig"))
n = 0
for item in doc["items"]:
    for finding in item["findings"]:
        if finding["severity"] == "p1":
            n += 1
            print(f"| {n} | {item['drawing']} rev{item['rev']} | `{finding['path']}` | {finding['summary']} |")
print("total p1", n)
print()
m = 0
for item in doc["items"]:
    for finding in item["findings"]:
        if finding["severity"] == "p2":
            m += 1
            print(f"| {m} | {item['drawing']} rev{item['rev']} | `{finding['path']}` | {finding['summary']} |")
print("total p2", m)
