"""Print review_debt.binding_report with the corresponding debt item (read-only)."""
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import review_debt  # noqa: E402

ROOT = "."
table = review_debt.load(ROOT)
items = table["items"]
report = review_debt.binding_report(ROOT)
for idx, status in sorted(report.items()):
    art = items[idx]["artifact"]
    print(status, art["kind"], art["id"], "rev" + str(art["rev"]), items[idx].get("status"))
print("unbound indexes:", [i for i in range(len(items)) if i not in report])
