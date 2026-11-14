"""AC-22 / REQ-15：评审提示词原文含 P0–P3 口径与跨门槛取高。

判据不是“文件里有 P0/P1/P2/P3 四个字”：``ReviewPrompt`` 用
:func:`codist.review_debt.prompt_problems` 逐字核对策略常量要求的每个标签、
口径标记与跨门槛句子；``PolicyDrift`` 证明缺一条就会被判出来（不是空断言）。
"""

from __future__ import annotations

import unittest
from pathlib import Path

from codist import review_debt

from tests.support import ROOT

PROMPT = ROOT / "src" / "codist" / "prompts" / "review.md"


def _text() -> str:
    return PROMPT.read_text(encoding="utf-8")


class ReviewPrompt(unittest.TestCase):
    def test_c1_p0_p3_prompt(self) -> None:
        self.assertTrue(PROMPT.is_file(), f"缺提示词文件：{PROMPT}")
        text = _text()
        self.assertFalse(text.startswith("\ufeff"), "提示词必须是 UTF-8 无 BOM")
        self.assertEqual(review_debt.prompt_problems(text), [])
        # AC-22 的 file.contains 判据原文。
        self.assertIn("跨门槛", text)
        self.assertIn(review_debt.ESCALATION_PRINCIPLE, text)
        # 四档标签与口径标记都来自策略常量，不是测试里另写一份。
        for severity in review_debt.SEVERITIES:
            policy = review_debt.SEVERITY_POLICY[severity]
            self.assertIn(str(policy["label"]), text)
            for marker in policy["markers"]:
                self.assertIn(marker, text)
        # 跨门槛三对取高逐句核对。
        for low, high, chosen in review_debt.ESCALATION_RULES:
            self.assertIn(review_debt.escalation_phrase(low, high, chosen), text)
        # 阻塞语义与常量一致：P0/P1 阻塞，P2/P3 不阻塞。
        self.assertTrue(review_debt.SEVERITY_POLICY["p0"]["blocking"])
        self.assertTrue(review_debt.SEVERITY_POLICY["p1"]["blocking"])
        self.assertFalse(review_debt.SEVERITY_POLICY["p2"]["blocking"])
        self.assertFalse(review_debt.SEVERITY_POLICY["p3"]["blocking"])
        self.assertEqual(review_debt.escalate("p2", "p3"), "p2")

    def test_c2_prompt_is_the_only_severity_surface(self) -> None:
        """提示词是常量投影：四档顺序与闭集必须与 review_debt 完全一致。"""
        self.assertEqual(review_debt.SEVERITIES, ("p0", "p1", "p2", "p3"))
        self.assertEqual(set(review_debt.SEVERITY_POLICY), set(review_debt.SEVERITIES))
        self.assertEqual(
            [tuple(rule) for rule in review_debt.ESCALATION_RULES],
            [("p0", "p1", "p0"), ("p1", "p2", "p1"), ("p2", "p3", "p2")],
        )


class PolicyDrift(unittest.TestCase):
    """缺原则/缺档位/改取高档位都必须被判出来。"""

    def test_c1_missing_cross_threshold_principle_is_reported(self) -> None:
        tampered = _text().replace("跨门槛", "普通门槛")
        problems = review_debt.prompt_problems(tampered)
        self.assertTrue(any("跨门槛" in problem for problem in problems), problems)
        self.assertTrue(
            any(review_debt.ESCALATION_PRINCIPLE in problem for problem in problems),
            problems,
        )

    def test_c2_missing_p2_zeroing_marker_is_reported(self) -> None:
        tampered = _text().replace("收口必须清零", "收口可留")
        problems = review_debt.prompt_problems(tampered)
        self.assertTrue(any("收口必须清零" in problem for problem in problems), problems)

    def test_c3_dropped_escalation_rule_is_reported(self) -> None:
        tampered = _text().replace("P2/P3 取 P2", "P2/P3 取 P3")
        problems = review_debt.prompt_problems(tampered)
        self.assertTrue(any("P2/P3 取 P2" in problem for problem in problems), problems)

    def test_c4_missing_severity_label_is_reported(self) -> None:
        tampered = _text().replace("P1", "PX")
        problems = review_debt.prompt_problems(tampered)
        self.assertTrue(any("P1" in problem for problem in problems), problems)

    def test_c6_swapped_p1_rule_is_reported(self) -> None:
        """把 P1 行改成“不阻塞”必须被判出来（全文标记检查抓不到这个反转）。"""
        tampered = _text().replace(
            "- P1：阻塞继续派工", "- P1：不阻塞继续派工"
        )
        problems = review_debt.prompt_problems(tampered)
        self.assertTrue(
            any("P1 档完整口径" in problem for problem in problems), problems
        )

    def test_c5_prompt_file_is_not_silently_replaced(self) -> None:
        """路径是 AC-22 的 file 判据；改路径必须同时改 PRD，不是测试能私改的。"""
        self.assertEqual(review_debt.PROMPT_PATH.as_posix(),
                         "src/codist/prompts/review.md")
        self.assertEqual(PROMPT.resolve(),
                         (ROOT / review_debt.PROMPT_PATH).resolve())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
