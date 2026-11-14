from codist import review_store

binding = review_store.binding(".", "milestones", "PLAN", 22)
print("ok", binding["ok"])
print("degraded", binding["degraded"])
print("debt", binding["debt"])
