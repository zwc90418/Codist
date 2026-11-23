# DRW-0023 rev7 / T06 — read-only code review, round 3

Review T06 against PRD-0001 rev37 REQ-165 / AC-191, W-07, and the final rev7 supervisor ruling. Read the three machine entries and §5 of drawings/DRW-0023.md. Use task.skipped(kind=deferred) with optional resume_after; do not reinterpret the earlier rev4 dispatch.skipped wording. Only the six modified files and two created files in rev7's T06 declarations are in implementation scope. Exclude unrelated worktree changes.

Check review-r1.json and review-r2.json against the patch and the final evidence in dispatch/DRW-0023/T06/run/. For r2, explicitly verify: as-of cannot reassign sequence-resolved facts; missing or hash-mismatched exact-revision contracts cannot advertise a live hint when expiry needs that contract; new bare contextual skips are written with their verified drawing owner (real fold_skips consumer); both original and dependency are in the same registered drawing before append or hint derivation. Check that skips without resume_after still read/fold as before. Inspect surrounding code read-only as needed, but do not edit files, write Git, run test suites, or launch workers.

Review three passes: AC-191 and W-07 with offline fixtures; read compatibility, append lock, fact provenance, and retirement; AGENTS.md M1 and R1–R22. Report reproducible correctness/contract risks with repo-relative file and line, triggering conditions, and fix. Do not write report.md: it is reserved for the worker after a passing review.

Return one JSON object without Markdown: {"verdict":"pass" or "fail","counts":{"P0":0,"P1":0,"P2":0},"findings":[{"severity":"P1","rule":"R15","path":"path","line":1,"detail":"why","fix":"change"}],"summary":"..."}. Make counts match the findings and pass only with zero P0/P1/P2.
