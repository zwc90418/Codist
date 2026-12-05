import io

p = 'tests/test_review_lenses.py'
s = io.open(p, encoding='utf-8').read()
add = '''

class CrossDispatchPriorTest(unittest.TestCase):
    """R29：修复轮可以沿用同一任务更早一轮的报告（跨派工）。"""

    ARTIFACT = "dispatch/DRW-9901/T01/code-bundle.json"

    def test_prior_path_accepts_review_record_for_earlier_round(self):
        base = "dispatch/DRW-9901/T01/review-runs/D-new"
        self.assertEqual(review_lenses.prior_path("reviews/D-old.json", base, 2), "reviews/D-old.json")
        for bad in ("reviews/D-old.json", "dispatch/DRW-9901/T01/other.json", "../reviews/D-old.json"):
            with self.subTest(path=bad):
                with self.assertRaises(review_lenses.LensError):
                    review_lenses.prior_path(bad, base, 1 if bad.startswith("reviews/") else 2)

    def test_prior_findings_accepts_earlier_round_from_another_dispatch(self):
        prior = {
            "schema": "codist/review@2", "type": "code",
            "input": {"artifact": {"id": "T01", "path": self.ARTIFACT}},
            "rubric": {"lenses": {"round": 1, "dispatch_id": "D-old"}},
            "findings": [{"id": "F-01", "lens": "break", "severity": "P2", "status": "open",
                          "code": "BREAK_API_CHANGED", "path": "src/example.py", "line": 1,
                          "message": "旧未结项", "evidence": "src/example.py:1 旧证据"}],
        }
        kept = review_lenses._prior_findings(prior, "T01", self.ARTIFACT, 2, "D-new")
        self.assertEqual([item["id"] for item in kept], ["F-01"])
        with self.assertRaises(review_lenses.LensError):
            review_lenses._prior_findings({**prior, "rubric": {"lenses": {"round": 2, "dispatch_id": "D-old"}}}, "T01", self.ARTIFACT, 2, "D-new")
        with self.assertRaises(review_lenses.LensError):
            review_lenses._prior_findings({**prior, "input": {"artifact": {"id": "T02", "path": self.ARTIFACT}}}, "T01", self.ARTIFACT, 2, "D-new")
'''
if 'class CrossDispatchPriorTest' not in s:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s.rstrip('\n') + add)
    print('appended')
else:
    print('already present')
