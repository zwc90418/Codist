# C10-A1 r2: P1/P2 fixes

## Changes

- Restored manual_ac_ids to plan_inputs.load_prd(Path(root)). repo_capability_claims continues to use first_claim_prd, so the two callers retain their original parsing contracts.
- Replaced dynamic module loading in checklist.py and review_model.py with explicit relative imports.
- Moved the existing package probe behind checklist_inputs.package_installed while preserving the public checklist.package_installed entry point.
- Kept the input-reader split from r1 in checklist_inputs.py, review_inputs.py, plan_inputs.py, drawing_inputs.py, and drawing_readers.py.

## Evidence

- dispatch/C10-A1/run/07-manual-tests-before.out records the current-tree manual test result and compares the loader with git show HEAD:src/codist/checklist.py. No stash or checkout was used.
- dispatch/C10-A1/run/08-manual-tests-after.out records tests.test_manual_milestone, 16 tests, OK.
- dispatch/C10-A1/run/09-imports.out records the import smoke test as OK and an empty rg -n importlib|import_module result for the two target files.
- dispatch/C10-A1/run/10-targeted-after.out records the requested five-module regression set, 88 tests, OK.
- dispatch/C10-A1/run/11-diff.out records the focused A1 status and diff stat.

## Size

- checklist.py: 1222 lines.
- review_model.py: 617 lines.
- drawing_inputs.py: 339 lines.
- New modules: checklist_inputs.py 40 lines, review_inputs.py 14 lines, drawing_readers.py 143 lines.

## ARCH result

- dispatch/C10-A1/run/12-arch-r2.out records the direct arch check result.
- It reports the expected two E_ARCH_MODULE_UNMAPPED findings for the new input modules, plus two E_ARCH_LAYER_IMPORT_INPUT findings because those modules are not registered in the current ARCH machine block.
- The task forbids modifying arch/ and the ARCH checker, so those two additional static-edge findings remain recorded instead of being hidden or suppressed.

## Scope

- No Git commit was created.
- No full discover run or nested Codex review was run.
- No files under arch/, ledger/, prd/, drawings/, or docs/ were changed.
- Existing unrelated worktree changes were left untouched.

STATUS: done
