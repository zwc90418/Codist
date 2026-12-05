"""REQ-06 / REQ-07：flow_model 的状态闭集、出口、依赖门与四档表。

这些用例只依赖纯函数，不碰账本、不碰文件；注入坏表证明检查器真的在看表。
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from codist import flow_model as fm


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "codist" / "flow_model.py"


def codes(issues: tuple[fm.Issue, ...]) -> list[str]:
    return [issue.code for issue in issues]


class StateMachineTest(unittest.TestCase):
    def test_states_are_six_non_terminal_plus_two_terminal(self) -> None:
        self.assertEqual(len(fm.STATES), 8)
        self.assertEqual(len(set(fm.STATES)), 8)
        self.assertEqual(
            set(fm.STATES),
            {
                "pending",
                "current",
                "completed",
                "reviewing",
                "repairing",
                "blocked",
                "accepted",
                "skipped",
            },
        )
        self.assertEqual(len(fm.NON_TERMINAL_STATES), 6)
        self.assertEqual(set(fm.TERMINAL_STATES), {"accepted", "skipped"})
        self.assertEqual(fm.states(), fm.STATES)

    def test_every_non_terminal_state_has_an_exit_to_another_state(self) -> None:
        for state in fm.NON_TERMINAL_STATES:
            with self.subTest(state=state):
                targets = {item.target for item in fm.exits(state)}
                self.assertTrue(targets - {state}, f"{state} 只有自环或没有出口")

    def test_terminal_states_have_no_outgoing_transition(self) -> None:
        for state in fm.TERMINAL_STATES:
            with self.subTest(state=state):
                self.assertEqual(fm.exits(state), ())

    def test_pending_can_block_before_activation(self) -> None:
        self.assertEqual(fm.next_states("pending", "task.blocked"), ("blocked",))

    def test_default_state_machine_has_no_dead_ends(self) -> None:
        self.assertEqual(fm.dead_ends(), ())

    def test_terminal_outgoing_transition_is_detected(self) -> None:
        table = fm.TRANSITIONS + (fm.Transition("accepted", "pending", "task.unblocked"),)
        issues = fm.dead_ends(transitions_table=table)
        self.assertTrue(any("终态" in issue.detail for issue in issues), issues)

    def test_transition_table_only_uses_closed_states(self) -> None:
        known = set(fm.STATES)
        for item in fm.TRANSITIONS:
            with self.subTest(transition=(item.source, item.target)):
                self.assertIn(item.source, known)
                self.assertIn(item.target, known)

    def test_dead_end_is_detected_when_a_state_loses_its_exits(self) -> None:
        table = tuple(item for item in fm.TRANSITIONS if item.source != "completed")
        issues = fm.dead_ends(transitions_table=table)
        self.assertIn(fm.DEAD_END, codes(issues))
        self.assertTrue(any("completed" in issue.detail for issue in issues))

    def test_self_loop_does_not_count_as_an_exit(self) -> None:
        table = tuple(item for item in fm.TRANSITIONS if item.source != "reviewing")
        table += (fm.Transition("reviewing", "reviewing", "review.received"),)
        issues = fm.dead_ends(transitions_table=table)
        self.assertTrue(any("reviewing" in issue.detail for issue in issues), issues)

    def test_unknown_transition_endpoint_is_detected(self) -> None:
        table = fm.TRANSITIONS + (fm.Transition("pending", "teleported", "task.activated"),)
        issues = fm.dead_ends(transitions_table=table)
        self.assertTrue(any("teleported" in issue.detail for issue in issues), issues)

    def test_duplicate_state_is_detected(self) -> None:
        issues = fm.dead_ends(state_table=fm.STATES + ("pending",))
        self.assertTrue(any("重复" in issue.detail for issue in issues), issues)

    def test_next_states_keeps_all_unblock_targets(self) -> None:
        self.assertEqual(fm.next_states("pending", "task.activated"), ("current",))
        self.assertEqual(fm.next_states("reviewing", "task.accepted"), ("accepted",))
        self.assertEqual(
            set(fm.next_states("blocked", "task.unblocked")),
            {"pending", "current", "completed", "reviewing", "repairing"},
        )

    def test_terminal_state_has_no_next_state(self) -> None:
        self.assertEqual(fm.next_states("accepted", "task.activated"), ())


class DependencyGateTest(unittest.TestCase):
    def test_only_all_accepted_opens_the_gate(self) -> None:
        self.assertEqual(fm.dependency_gate(()), "ready")
        self.assertEqual(fm.dependency_gate(("accepted",)), "ready")
        self.assertEqual(fm.dependency_gate(("accepted", "accepted")), "ready")
        for status in ("pending", "current", "completed", "reviewing", "repairing", "blocked", "skipped"):
            with self.subTest(status=status):
                self.assertEqual(fm.dependency_gate((status,)), "pending")

    def test_mixed_upstream_stays_pending(self) -> None:
        self.assertEqual(fm.dependency_gate(("accepted", "completed")), "pending")

    def test_dependency_gate_never_returns_blocked(self) -> None:
        for status in fm.STATES:
            with self.subTest(status=status):
                self.assertNotEqual(fm.dependency_gate((status,)), "blocked")

    def test_unknown_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            fm.dependency_gate(("teleported",))


class LadderTest(unittest.TestCase):
    def test_four_tiers_with_only_tier_four_blocking(self) -> None:
        self.assertEqual(len(fm.TIERS), 4)
        self.assertEqual([tier.level for tier in fm.TIERS], [1, 2, 3, 4])
        for tier in fm.TIERS:
            with self.subTest(level=tier.level):
                if tier.level == 4:
                    self.assertTrue(tier.produces_blocked)
                    self.assertTrue(tier.waits_for_human)
                    self.assertTrue(tier.changes_state)
                else:
                    self.assertFalse(tier.produces_blocked)
                    self.assertFalse(tier.waits_for_human)

    def test_blocked_codes_are_exactly_the_eight_known_codes(self) -> None:
        self.assertEqual(len(fm.BLOCKED_CODES), 8)
        self.assertEqual(
            fm.BLOCKED_CODES,
            frozenset(
                {
                    "BLOCK_CONFIRM_REQUIRED",
                    "BLOCK_AMEND_BUDGET",
                    "BLOCK_SCOPE_CHANGE",
                    "BLOCK_AUTH_REQUIRED",
                    "BLOCK_REVIEW_WAIVER",
                    "BLOCK_REQUIREMENT_CONFLICT",
                    "BLOCK_VERDICT_CONFLICT",
                    "BLOCK_LEDGER_UNRECOVERABLE",
                }
            ),
        )
        for code in fm.BLOCKED_CODES:
            self.assertTrue(code.startswith("BLOCK_"), code)
        self.assertEqual(fm.blocked_codes(), fm.BLOCKED_CODES)

    def test_task_and_loop_scopes_match_flow_draft(self) -> None:
        self.assertEqual(fm.TASK_BLOCKED_CODES, fm.BLOCKED_CODES - {"BLOCK_LEDGER_UNRECOVERABLE"})
        self.assertIn("BLOCK_LEDGER_UNRECOVERABLE", fm.LOOP_BLOCKED_CODES)
        self.assertNotIn("BLOCK_LEDGER_UNRECOVERABLE", fm.TASK_BLOCKED_CODES)

    def test_ladder_covers_every_blocked_code(self) -> None:
        covered = {
            case.code for case in fm.LADDER if case.tier == 4 and case.code is not None
        }
        self.assertEqual(covered, set(fm.BLOCKED_CODES))
        self.assertEqual(fm.ladder(), fm.LADDER)

    def test_default_ladder_has_no_issues(self) -> None:
        self.assertEqual(fm.ladder_issues(), ())

    def test_handle_failure_only_tier_four_blocks(self) -> None:
        for case in fm.LADDER:
            with self.subTest(case=(case.stage, case.problem, case.tier)):
                outcome = fm.handle_failure(case)
                if case.tier == 4:
                    self.assertTrue(outcome.blocked)
                    expected = "blocked" if case.object_kind == "task" else "stopped"
                    self.assertEqual(outcome.next_state, expected)
                    self.assertTrue(outcome.human_required)
                    self.assertEqual(outcome.code, case.code)
                else:
                    self.assertFalse(outcome.blocked)
                    self.assertIsNone(outcome.code)
                    self.assertFalse(outcome.human_required)
                    self.assertEqual(outcome.next_state, "current")

    def test_unknown_tier_is_rejected_by_handle_failure(self) -> None:
        with self.assertRaises(ValueError):
            fm.handle_failure(fm.LadderCase("x", "y", 5))

    def test_handle_failure_rejects_code_outside_closed_set(self) -> None:
        with self.assertRaises(ValueError):
            fm.handle_failure(fm.LadderCase("施工", "x", 4, "BLOCK_INVENTED"))

    def test_handle_failure_rejects_wrong_object_scope(self) -> None:
        with self.assertRaises(ValueError):
            fm.handle_failure(
                fm.LadderCase("崩溃", "x", 4, "BLOCK_LEDGER_UNRECOVERABLE", "task")
            )


class LadderInjectionTest(unittest.TestCase):
    def test_missing_code_is_rejected(self) -> None:
        cases = fm.LADDER + (fm.LadderCase("施工", "x", 4, None),)
        issues = fm.ladder_issues(cases=cases)
        self.assertIn(fm.BLOCK_CODE_INVALID, codes(issues))

    def test_code_outside_closed_set_is_rejected(self) -> None:
        cases = fm.LADDER + (fm.LadderCase("施工", "x", 4, "BLOCK_INVENTED"),)
        issues = fm.ladder_issues(cases=cases)
        self.assertTrue(any("BLOCK_INVENTED" in issue.detail for issue in issues), issues)

    def test_code_on_tier_one_to_three_is_rejected(self) -> None:
        cases = fm.LADDER + (fm.LadderCase("施工", "x", 3, "BLOCK_AUTH_REQUIRED"),)
        issues = fm.ladder_issues(cases=cases)
        self.assertTrue(any("档 1–3" in issue.detail for issue in issues), issues)

    def test_code_on_wrong_object_is_rejected(self) -> None:
        cases = fm.LADDER + (
            fm.LadderCase("崩溃", "x", 4, "BLOCK_LEDGER_UNRECOVERABLE", "task"),
        )
        issues = fm.ladder_issues(cases=cases)
        self.assertTrue(any("只适用于" in issue.detail for issue in issues), issues)

    def test_code_count_must_be_eight(self) -> None:
        issues = fm.ladder_issues(codes=fm.BLOCKED_CODES - {"BLOCK_AMEND_BUDGET"})
        self.assertTrue(any("恰好 8 个" in issue.detail for issue in issues), issues)
        self.assertTrue(any("BLOCK_AMEND_BUDGET" in issue.detail for issue in issues), issues)

    def test_missing_tier_four_coverage_is_rejected(self) -> None:
        cases = tuple(case for case in fm.LADDER if case.tier != 4)
        issues = fm.ladder_issues(cases=cases)
        for code in fm.BLOCKED_CODES:
            with self.subTest(code=code):
                self.assertTrue(any(code in issue.detail for issue in issues), (code, issues))

    def test_broken_tier_table_is_rejected(self) -> None:
        table = tuple(
            fm.Tier(1, "retry", "x", False, False, True) if tier.level == 1 else tier
            for tier in fm.TIERS
        )
        issues = fm.ladder_issues(tier_table=table)
        self.assertTrue(any("档 1" in issue.detail for issue in issues), issues)

    def test_duplicate_tier_is_rejected(self) -> None:
        table = fm.TIERS + (fm.Tier(1, "retry", "x", False, False, False),)
        issues = fm.ladder_issues(tier_table=table)
        self.assertTrue(any("唯一" in issue.detail for issue in issues), issues)

    def test_broken_dependency_gate_is_rejected(self) -> None:
        issues = fm.ladder_issues(gate=lambda upstream: "blocked")
        self.assertIn(fm.DEAD_END, codes(issues))

    def test_broken_case_tier_is_rejected(self) -> None:
        cases = fm.LADDER + (fm.LadderCase("施工", "x", 5),)
        issues = fm.ladder_issues(cases=cases)
        self.assertTrue(any("不在 1..4" in issue.detail for issue in issues), issues)


class PurityTest(unittest.TestCase):
    def test_domain_module_has_no_io_or_clock_imports(self) -> None:
        tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        forbidden = {
            "argparse",
            "datetime",
            "io",
            "json",
            "os",
            "pathlib",
            "shutil",
            "subprocess",
            "tempfile",
            "time",
        }
        self.assertFalse(imported & forbidden, imported & forbidden)
        self.assertFalse(
            any(
                isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open"
                for node in ast.walk(tree)
            )
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
