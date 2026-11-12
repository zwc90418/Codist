"""Classify M6 closure gaps into 4 buckets."""
import json
from collections import Counter

p = r"F:\codist\dispatch\DRW-0016\rev3\m6-gaps.json"
data = json.loads(open(p, encoding="utf-8-sig").read())
blocks = data["gaps"]

claimed = [f"AC-{n}" for n in list(range(132, 141)) + list(range(152, 165))]


def bucket(b):
    s = b["subject"]
    if s.startswith("DRW-0016/"):
        return "drawing-task"
    base = s.split("/")[0]
    if base in claimed:
        return "claimed-ac-unbuilt"
    return "milestone-scope-unclaimed"


counts = Counter()
det = {}
for b in blocks:
    k = bucket(b)
    counts[k] += 1
    det.setdefault(k, Counter())[b["subject"]] += 1

print("total", len(blocks))
for k, n in counts.most_common():
    print(f"\n{k}: {n}")
    for s, m in sorted(det[k].items()):
        print(f"   {s}: {m}")
