# DRW-0023 rev10 / T07 — independent read-only review

Review T07's working changes, not unrelated workspace edits. Read T07 and W-08 in drawings/DRW-0023.md, REQ-160/161 and AC-186/187/190-c3 in prd/PRD-0001.md, and dispatch/DRW-0023/T07/ruling-3.md and ruling-4.md. Compare all nine findings in review-r1.json. Do not edit files, run tests, or initiate dispatches. Review by static reading.

- Scope: src/codist/worker.py, next.py, next_model.py, codes.py, ledger_view.py, channel_adapter.py, and tests/test_worker_entry.py, test_ledger_view.py, test_channel_adapter.py. The only authorized projection change is treating a bootstrap empty skeleton as zero events. Do not request fixes to unrelated tests or modules unless the change itself introduces a regression.
- Check actual wiring of all seven consumes symbols, dispatch by tool-provided axes and revision-scoped current_task versus ready-task suggestion, pinned drawing-route inputs, minimal code slice, byte-exact L1 and L2 omission. Check regressions for a second ready task, stale same-ID registrations, draft confirmation scoping, a retired module, and same-basename modules.
- Check the forbidden write set (no allowlist): added/deleted/modified, exact confirmation fields keyed by ID and revision, path-specific audit failures, linked protected paths/ancestors, and terminal inbox delivery. The compiled drawing JSON has no confirmation field. For DSH enqueue-only results, require channel_deferred / terminal_state_unverifiable, no final audit or claims of success. Different configured channel workspaces must fail explicitly.
- Check targeted tests go through worker.main, and do not confuse the known real-root test_real_root_enters_m8_drawing_after_m7b_closed failure (the real project is already past that state) with this change.

Return only a JSON object with verdict (pass or fail), findings (each severity P0/P1/P2, file, line, issue, fix), and summary. Set pass only when no P0/P1/P2 remains. Do not invent evidence.
