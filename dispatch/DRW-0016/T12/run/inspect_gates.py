from codist import review_checks, review_store

problems = review_store.split_decision_problems(".")
print("splits", len(problems))
print("first", problems[0] if problems else None)
gates = review_checks.gates(".")
print("closure", gates["closure"]["verdict"], len(gates["closure"]["findings"]))
print("dispatch", gates["dispatch"]["verdict"])
print("binding", gates["binding"])
