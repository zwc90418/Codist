# C10-B1 report

Implemented the second read-disk migration round for `drawing_relations`, `sources_model`, and `drawing_arch_pin`.

## Changes

- Added `drawing_inputs.read_repo_drawing` and `drawing_inputs.dry_run_input`.
- Added `sources_inputs` with sorted project and document discovery, document text loading, coverage JSON loading, and pure anchor extraction.
- Added `arch_snapshot.read_working_block`.
- Added `drawing_readers.read_review_bytes` with `OSError` propagation and original-byte preservation.
- Kept service modules focused on parsing, hashing, registry facts, and findings.
- Added regression tests for invalid dry-run UTF-8, replaced-root inputs, missing versus `null` coverage, malformed coverage JSON, and CRLF review bytes.

## Evidence

- Before migration `tests.test_drawing_relations`, `tests.test_sources`, and `tests.test_drawing_arch_pin` passed 108 tests. See `run/01-baseline.out`.
- After migration the same tests plus regressions passed 114 tests. See `run/03-regression.out`.
- Real `DRW-0005` relation findings and the selected `sources` coverage verdict match byte-for-byte before and after. See `run/05-real-post.out` and `run/06-real-pre-fixed.out`.
- `codist.arch check arch/ARCH-0001.md` reports exactly three `E_ARCH_MODULE_UNMAPPED` findings for `checklist_inputs`, `review_inputs`, and `sources_inputs`. See `run/08-arch-check.out`.
- Service line counts are `399`, `428`, and `675` for the three migrated modules. `drawing_inputs` is `330` lines and `sources_inputs` is `62` lines.
- `git diff --check` passes. No commit was created.

## Review

Local self-review is recorded in `review-task-r1.md`. External supervisor review is still pending. See `blocked.md`.

STATUS: blocked
