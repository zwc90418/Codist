"""Compare rev30/rev31 review records: counts, issue statuses, residuals."""
import json

ROOT = r"F:\codist"
for rev in (30, 31):
    d = json.load(open(f"{ROOT}\\reviews\\PRD-0001.rev{rev}.review.json", encoding="utf-8"))
    rv = d["review"]
    print(f"== rev{rev}")
    print("  conclusion:", rv.get("conclusion"), "| severity:", rv.get("severity_counts"),
          "| all:", rv.get("all_issue_counts"))
    st = {}
    for it in d.get("issues", []):
        st[it.get("status")] = st.get(it.get("status"), 0) + 1
    print("  issue statuses:", st, "| n_issues:", len(d.get("issues", [])))
    for it in d.get("issues", []):
        if it.get("status") not in ("resolved", "closed"):
            print("   open:", it.get("id"), it.get("severity"), str(it.get("title"))[:60],
                  "| status:", it.get("status"))
    res = d.get("residuals")
    print("  residuals:", json.dumps(res, ensure_ascii=False)[:900] if res else None)
