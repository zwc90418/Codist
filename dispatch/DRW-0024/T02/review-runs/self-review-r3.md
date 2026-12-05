# DRW-0024/T02 — focused read-only re-review

Review the current worktree implementation for AC-18/c1–c5 and AC-19. Do not edit, run tests, write Git, or run a real review channel; the only required success path here uses a fake Adapter (ruling 10). Stay in the bounded files below rather than inspecting the dirty workspace generally.

Read `src/codist/review_lenses.py`, `tests/test_review_lenses.py`, `src/codist/review.py` around `command_run`, `_run_report`, `_report_findings`, `review_channel.py` around `review_once`, and the diffs of `agents_config.py` and `review_model.py`. Consult T02 `ruling-10.md` through `ruling-14.md` and `review-r1.json` for the precise acceptance contract. Ruling 14 supersedes the schema edit; the receipt is `input.lens_answer`. Do not equate the running record with a release report.

Audit the real fake-Adapter execute counts, fail-closed malformed/missing/partial file answers, confirmed rules, trace and known-defect coverage, file+range delta and open finding rechecks, the ledger-derived same-dispatch round and cap, two persistent prior path shapes, current-byte/hash checks including custom report names, and actual group/readonly evidence including the review default. Judge native channels that cannot write the prescribed file by safe refusal, not by whether they complete the fake-only success case. Review real P0/P1/P2 regressions or bypasses, not unrelated worktree items. Cite reproducible reasoning and file:line for any finding.

Return exactly one JSON object: {"conclusion":"pass|changes-required","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"message":"...","evidence":"..."}]}. Use `pass` with `[]` only if no material finding remains.
