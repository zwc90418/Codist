# DRW-0023 rev10 / T07 — independent read-only re-review

Read T07 and W-08 in drawings/DRW-0023.md, REQ-160/161 and AC-186/187/190-c3 in prd/PRD-0001.md, rulings 3–4, and review-r1.json / review-r2.json in dispatch/DRW-0023/T07. Review the current T07 worktree only. Do not change files, run tests or start dispatches.

- Verify the five R2 findings against current code and actual-entry regression tests: exclusive audit receipt plus path-specific failure/fallback, active drawing chosen separately from a later validated drawing, enqueue-status DSH timeout, recursive confirmation decode, and canonical confirmed-plan fingerprint.
- Recheck the nine R1 obligations and the seven declared producer-consumer calls. Confirm protected links/ancestors cannot pass, while a directory alias wholly within the scanned tree does not hide registry modifications or block otherwise valid work. Confirm the code route sends only its current task, linked REQ/AC and module constraints plus L1/L2. The compiled drawing JSON itself has no confirmation field.
- Scope: worker.py, next.py, next_model.py, ledger_view.py, codes.py, channel_adapter.py and three corresponding changed test files. Do not treat the real-root M8 drawing assertion, reproduced using HEAD code against today's rev10 ledger, as a regression. Real DSH is enqueue-only by ruling 3; do not claim acceptance from that smoke test.

Return only JSON with verdict (pass or fail), findings (severity P0/P1/P2, file, line, issue, concrete fix), and summary. Return pass only if no P0/P1/P2 remains. Do not invent evidence.
