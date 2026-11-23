import pathlib
import re

names = [
    "test_registry_matches_all_registered_revisions",
    "test_current_prd_block_is_operator_signed",
    "test_every_prd_revision_is_confirmed_by_the_operator",
    "test_injected_capabilities_each_report_no_req",
    "test_real_inventory_of_393_has_no_unclaimed_capability",
    "test_baseline_is_exactly_the_current_inventory",
    "test_new_code_without_a_real_claim_is_rejected",
    "test_real_claims_leave_the_frozen_baseline_green",
    "test_real_req_claim_makes_a_removed_baseline_item_pass",
    "test_each_entrypoint_exits_expected",
    "test_first_line_matches_entrypoint",
    "test_real_root_enters_m8_drawing_after_m7b_closed",
    "test_all_is_clean_and_frozen_count_is_not_zero",
    "test_baseline_items_match_findings_one_to_one",
    "test_real_debt_document_is_valid",
    "test_real_debt_enumerates_every_drawing",
    "test_historical_records_are_consumed_under_the_reviewed_semantics",
    "test_m6_check_adds_no_prd_resigned_to_copy_ledger",
]
for path in sorted(pathlib.Path("tests").glob("test_*.py")):
    text = path.read_text(encoding="utf-8")
    hits = [name for name in names if re.search(rf"def {name}\b", text)]
    if hits:
        print(path.name, "->", ", ".join(hits))
