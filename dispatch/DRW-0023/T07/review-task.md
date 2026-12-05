# DRW-0023 rev9 / T07 — independent read-only review

Review the current working changes for T07, not unrelated workspace changes. Read `drawings/DRW-0023.md` T07 and W-08, `prd/PRD-0001.md` REQ-160/161 and AC-186/187/190-c3, and `dispatch/DRW-0023/T07/ruling-3.md`. Do not edit files, run tests or initiate dispatches. Judge by static reading.

- Review `src/codist/worker.py`, `src/codist/next.py`, `src/codist/next_model.py`, `src/codist/codes.py`, `src/codist/channel_adapter.py`, `tests/test_worker_entry.py`, and `tests/test_channel_adapter.py`.
- Check five artifact routes plus an align task; stage from `next` only, invalid shape vs valid-but-wrong route, no ledger writes on refusal. Check minimal inputs on each route and registered pins / scoping for REQ/AC and ARCH module constraints.
- Trace all seven `consumes` symbols. Verify byte-for-byte L1 and omission of L2 with no active items, and the actual T06 deferred-resume call through L1/L2.
- Check added/deleted/modified protected objects, confirmation scope vs drafts, absence of a write allowlist, audit before acceptance, and absence of final audit or success when DSH only confirms enqueue. Check no bridge change and terminal inbox delivery.
- Check proof quality (tests exercise actual code through `worker.main`, including negative cases). Existing real-root `test_real_root_enters_m8_drawing_after_m7b_closed` also fails at HEAD because DRW-0023 is now registered/active; do not treat this as introduced by T07.

Return only a JSON object with `verdict` (`pass` or `fail`), `findings` (each `severity` P0/P1/P2, `file`, `line`, `issue`, and concrete `fix`), and `summary`. Use `pass` only when there are no remaining P0/P1/P2. Do not invent evidence.
