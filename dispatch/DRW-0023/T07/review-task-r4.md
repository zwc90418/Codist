# DRW-0023 rev10 / T07 — independent read-only re-review

Read T07 in drawings/DRW-0023.md and the two findings in dispatch/DRW-0023/T07/review-r3.json. Review current T07 changes and the tests. Do not write files, run tests, or dispatch a worker. Ignore unrelated worktree changes.

- Confirm that after the DSH bridge is invoked, a local timeout, unavailable result, or cleanup failure cannot become a verified remote terminal. Check that an injected runner with cleanup failure exercises the actual adapter via worker.main, delivers channel_deferred, and skips the final audit. Check pre-invocation failures and non-DSH terminal handling stay distinct.
- Confirm next's normal and preflight action use the same active drawing / task identity as the executable target. Without an active task the ready task is explicitly an activation candidate. Check both multiple-ready and later-validated-drawing cases.
- Recheck earlier findings from R1 and R2 for regressions. Preserve the scope of rulings 3 and 4 and the known HEAD real-root assertion exclusion. Flag any remaining contract violation with a concrete path and fix.

Return only JSON with verdict (pass/fail), findings (severity P0/P1/P2, file, line, issue, concrete fix), and summary. Use pass only when P0/P1/P2 are all zero.
