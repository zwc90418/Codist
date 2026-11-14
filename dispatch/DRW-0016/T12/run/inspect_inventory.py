from codist import checklist

items, error = checklist.load_baseline(".")
inventory = checklist.enumerate_inventory(".")
baseline = [item["capability"] for item in items]
missing = sorted(set(baseline) - set(inventory))
extra = sorted(set(inventory) - set(baseline))
print("error", error)
print("missing", missing)
print("extra", extra)
