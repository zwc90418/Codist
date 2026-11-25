"""REQ-100 / AC-123：历史评审债务清单可枚举条数、owner 与到期；缺清单不得声称已清账。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import review_debt

from tests import design_chain_support as support
from tests.support import ROOT


def codes(findings):
    return support.codes(findings)


def item(artifact: dict, **overrides) -> dict:
    row = {
        "artifact": artifact,
        "status": "unreviewed",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M5",
        "reason": "夹具债务",
    }
    row.update(overrides)
    return row


class RealRepositoryDebtTest(unittest.TestCase):
    """真实仓库的清单必须自洽：每张已注册图纸 + PRD + ARCH，条数可枚举。"""

    def test_real_debt_document_is_valid(self) -> None:
        # 补审裁决（2026-11-17）：结论三值都算已评审、pin 指向已注册上游、
        # drawing 绑工作稿字节；历史 25 条现在应全部被消费，另加 M7B 的 DRW-0022 真债。
        self.assertEqual(review_debt.check(ROOT), [])

    def test_real_debt_enumerates_every_drawing(self) -> None:
        rows = review_debt.rows(ROOT)
        drawings = {row["artifact"]["id"] for row in rows
                    if row["artifact"]["kind"] == "drawing"}
        expected = {
            drawing_id
            for drawing_id, _revision in review_debt.known_artifacts(ROOT)["drawing"]
        }
        self.assertEqual(drawings, expected, "债务清单必须覆盖每张已注册图纸")
        self.assertIn("ARCH-0001", {row["artifact"]["id"] for row in rows
                                    if row["artifact"]["kind"] == "arch"})
        self.assertIn("PRD-0001", {row["artifact"]["id"] for row in rows
                                   if row["artifact"]["kind"] == "prd"})
        # 随 drawing.validated#336/#381 更新：M8 两张新图各登记一条占位债，历史债仍已清；
        # rev38 PRD 与 rev32 ARCH 各一条占位债（reviews/PRD-0001.rev38.placeholder.json、
        # reviews/ARCH-0001.rev32.placeholder.json）；
        # rev39 PRD 与 rev33 ARCH 各一条占位债（M9 立项：REQ-172…181 / supervisor 组件与 12 个 planned 模块）；
        # rev34 ARCH 一条（M9 钉版：PRD pin 39→40，架构内容与 rev33 逐字节相同）；
        # DRW-0025 rev1 一条（M9a 图纸：机器督导运行时地基 6 任务，按 PRD rev40 的 19 个 case 对齐后注册）；
        # rev35 ARCH 一条（M9a：supervisor / supervisor_config 两个模块由 planned 转 existing）。
        # PRD rev40 不留债——它有真实的 codist/review@2 记录（r1–r7 到 pass）。
        self.assertEqual(len(rows), 35)
        self.assertEqual(
            [(row["artifact"]["id"], row["artifact"]["rev"], row["status"])
             for row in review_debt.outstanding(ROOT)],
            [
                ("DRW-0023", 9, "placeholder"),
                ("DRW-0024", 1, "placeholder"),
                ("PRD-0001", 38, "placeholder"),
                ("ARCH-0001", 32, "placeholder"),
                ("PRD-0001", 39, "placeholder"),
                ("ARCH-0001", 33, "placeholder"),
                ("ARCH-0001", 34, "placeholder"),
                ("DRW-0025", 1, "placeholder"),
                ("ARCH-0001", 35, "placeholder"),
            ],
        )


class DebtShapeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.write_prd_registry(self.root)
        path = self.root / "drawings" / "DRW-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# 图\n\n```codist-drawing\n"
                        + json.dumps({"schema": "codist/drawing@7", "drawing_id": "DRW-0001",
                                      "revision": 1, "prd": {"id": "PRD-0001", "rev": 19,
                                                             "hash": "f" * 64},
                                      "milestone": "M1"}) + "\n```\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, items) -> None:
        path = self.root / review_debt.PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"schema": "codist/review-debt@1",
                                    "owner": "supervisor",
                                    "updated_at": support.FIXED_AT,
                                    "items": items}), encoding="utf-8")

    def test_missing_document_is_refused(self) -> None:
        self.assertIn("E_REVIEW_DEBT_SHAPE", codes(review_debt.check(self.root)))

    def test_empty_list_claims_clean_books_without_evidence(self) -> None:
        self.write([])
        self.assertIn("E_REVIEW_DEBT_COVERAGE", codes(review_debt.check(self.root)))

    def test_drawing_must_be_covered(self) -> None:
        self.write([item({"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": "f" * 64})])
        found = codes(review_debt.check(self.root))
        self.assertIn("E_REVIEW_DEBT_COVERAGE", found)

    def test_prd_and_arch_are_required(self) -> None:
        self.write([item({"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "f" * 64})])
        found = [entry["code"] for entry in review_debt.check(self.root)]
        self.assertEqual(found.count("E_REVIEW_DEBT_COVERAGE"), 2)

    def test_unknown_artifact_is_refused(self) -> None:
        self.write([
            item({"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "f" * 64}),
            item({"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": "f" * 64}),
            item({"kind": "arch", "id": "ARCH-0001", "rev": 9, "hash": "f" * 64}),
        ])
        self.assertIn("E_REVIEW_DEBT_UNKNOWN", codes(review_debt.check(self.root)))

    def test_owner_and_due_are_required(self) -> None:
        base = {"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "f" * 64}
        self.write([
            item(base, due="下周"),
            item({"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": "f" * 64}),
            item({"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": "f" * 64}),
        ])
        self.assertIn("E_REVIEW_DEBT_SHAPE", codes(review_debt.check(self.root)))

    def test_older_drawing_revision_stays_a_known_artifact(self) -> None:
        """图纸升版后，旧 revision 的债务条目仍然成立（只看当前正文会误判成未知）。"""
        from codist.ledger_store import Ledger

        Ledger(self.root).append(
            "drawing.validated", {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": "0" * 64,
                "json_hash": "0" * 64,
                "prd": {"id": "PRD-0001", "rev": 19, "hash": "f" * 64},
                "task_ids": [],
            },
        )
        Ledger(self.root).append(
            "arch.registered", {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1},
            {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "f" * 64},
        )
        self.write([
            item({"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "0" * 64}),
            item({"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": "f" * 64}),
            item({"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": "f" * 64}),
        ])
        self.assertNotIn("E_REVIEW_DEBT_UNKNOWN", codes(review_debt.check(self.root)))

    def test_rows_are_enumerable_without_claiming_clean(self) -> None:
        self.assertEqual(review_debt.rows(self.root), [])
        self.write([item({"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "f" * 64})])
        self.assertEqual(len(review_debt.rows(self.root)), 1)
        self.assertEqual(len(review_debt.outstanding(self.root)), 1)


class DebtMutationTest(unittest.TestCase):
    def test_removing_the_coverage_check_removes_the_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "reviews").mkdir(parents=True)
            (root / review_debt.PATH).write_text(json.dumps({
                "schema": "codist/review-debt@1", "owner": "supervisor",
                "updated_at": support.FIXED_AT, "items": []}), encoding="utf-8")
            self.assertIn("E_REVIEW_DEBT_COVERAGE", codes(review_debt.check(root)))
            with mock.patch.object(review_debt, "known_artifacts",
                                   lambda _root: {kind: set() for kind in review_debt.KINDS}):
                document = review_debt.load(root)
                findings = review_debt.validate(
                    root, document,
                    known={kind: set() for kind in review_debt.KINDS})
            self.assertIn("E_REVIEW_DEBT_COVERAGE", codes(findings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
