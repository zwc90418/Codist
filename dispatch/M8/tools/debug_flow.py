from codist import ledger_view, flow_model

print("TASK_EVENTS:", sorted(ledger_view._TASK_EVENTS))
print("TASK_TARGETS:", ledger_view._TASK_TARGETS)
print("PENDING:", flow_model.PENDING, "CURRENT:", flow_model.CURRENT)
print("transitions:")
for row in flow_model.TRANSITIONS:
    print("  ", row)
