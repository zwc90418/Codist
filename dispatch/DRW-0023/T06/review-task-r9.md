# DRW-0023 rev8 / T06 — read-only code review, round 9

Review T06 for REQ-165, AC-191 c1/c2, W-07 and §5 SKIP_EVENT. Scope is exactly T06's registered rev8 paths. Compare with T05 baseline 91608ae; HEAD contains most T06 code, and the working tree contains corrections. Read the final ruling in dispatch/DRW-0023/T06/prompt.md and review-r8.json.

Verify R8 closure: plan_model.task_state now uses the same explicit lifecycle owner as fold_skips and L2, so a bare historical defer does not mark either drawing skipped and a bare resume does not clear an independently owned deferral. Other task states retain their previous behavior. Inspect the new red and green proof in run/. Confirm the earlier findings are closed, both AC-191 cases and W-07 hold, the field stays optional on old reads without rewriting ledger bytes, and no state is added. Apply the AGENTS.md M1/R1–R22 baseline to concrete failures. Ignore unrelated working changes.

Read only. Do not edit files, write Git, run tests, launch workers or write report.md. Output one JSON object without Markdown: {"verdict":"pass" or "fail","counts":{"P0":0,"P1":0,"P2":0},"findings":[{"severity":"P1","rule":"R15","path":"path","line":1,"detail":"reproduction and impact","fix":"change"}],"summary":"..."}. Use pass only with zero findings and matching counts.
