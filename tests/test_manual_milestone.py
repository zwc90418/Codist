"""T05 收据：manual AC 判定按里程碑取，不再写死 M1。

三条合同：

1. ``manual_ac_ids(".", "M1")`` 与既有 ``MANUAL_AC_IDS`` 相等（12 条），
   ``dispatch/M1/manual.jsonl`` 仍按老路径读出并判定；``manual_path`` 只接受
   ``M<1-2 位数字>``，M1 的路径逐字节等于旧常量。
2. M2 的 6 条 manual AC 由 plan 的 ``requirement_milestone`` 与 PRD 的
   ``acceptance[].verify.kind == "manual"`` 推出，能用 ``dispatch/M2/manual.jsonl``
   判 verified（临时 root，不碰真仓库的记录）。
3. 没有记录（文件缺失或只有 ``open``）就是 ``unverified``，``pending_manual``
   列出它；推导不出 REQ/AC 集时抛 ``ValueError``，不拿空集当全绿。
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import checklist

from tests.support import ROOT

TODAY = date(2026, 10, 24)
GOLDEN_MANUAL_AC = ("AC-02", "AC-05", "AC-07", "AC-33", "AC-34", "AC-37",
                    "AC-54", "AC-57", "AC-58", "AC-59", "AC-60", "AC-61")
GOLDEN_M2_MANUAL_AC = ("AC-44", "AC-50", "AC-51", "AC-52", "AC-53", "AC-55")
MANUAL_M1 = ROOT / "dispatch" / "M1" / "manual.jsonl"


def plan_root(tmp: str | Path) -> Path:
    """临时 root：只带 plan 与 PRD（推导 manual AC 用），不带任何 manual 记录。"""
    root = Path(tmp) / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "prd").mkdir()
    shutil.copy2(ROOT / "docs" / "plan.milestones.json", root / "docs" / "plan.milestones.json")
    shutil.copy2(ROOT / "prd" / "PRD-0001.md", root / "prd" / "PRD-0001.md")
    return root


def write_manual(root: Path, milestone: str, records: list[dict]) -> Path:
    directory = root / "dispatch" / milestone
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "manual.jsonl"
    path.write_text(
        "\n".join(json.dumps(record, ensure_ascii=False) for record in records) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return path


def verified(ac_id: str) -> dict:
    return {
        "ac_id": ac_id,
        "owner": "supervisor",
        "due": "2026-12-31",
        "by": "operator",
        "at": "2026-11-02T15:00:00+08:00",
        "evidence": "dispatch/M2/manual-review.md",
        "status": "verified",
    }


class MilestonePathTest(unittest.TestCase):
    def test_m1_path_is_the_legacy_literal(self) -> None:
        self.assertEqual(checklist.manual_path("M1"), "dispatch/M1/manual.jsonl")
        self.assertEqual(checklist.manual_path("M1"), checklist.MANUAL_PATH)
        self.assertEqual(checklist.manual_path("M2"), "dispatch/M2/manual.jsonl")
        self.assertEqual(checklist.manual_path("M12"), "dispatch/M12/manual.jsonl")

    def test_only_m_digit_ids_are_accepted(self) -> None:
        for bad in ("", "M", "M123", "m1", "M1/../M2", "M1 ", None, 1):
            with self.subTest(milestone=bad):
                with self.assertRaises(ValueError):
                    checklist.manual_path(bad)


class M1ManualAcTest(unittest.TestCase):
    def test_derived_m1_set_equals_frozen_constant(self) -> None:
        self.assertEqual(tuple(GOLDEN_MANUAL_AC), checklist.MANUAL_AC_IDS)
        self.assertEqual(checklist.manual_ac_ids(ROOT, "M1"), checklist.MANUAL_AC_IDS)
        self.assertEqual(checklist.manual_ac_ids(ROOT, "M1"), GOLDEN_MANUAL_AC)

    def test_legacy_m1_records_are_still_read_and_judged(self) -> None:
        records, findings = checklist.load_manual(ROOT)
        self.assertEqual(findings, [])
        self.assertEqual([record["ac_id"] for record in records], list(GOLDEN_MANUAL_AC))
        self.assertEqual(len(MANUAL_M1.read_text(encoding="utf-8").splitlines()), 12)
        self.assertEqual(checklist.check_manual(ROOT, today=TODAY), [])
        self.assertEqual(checklist.pending_manual(ROOT, today=TODAY), ["AC-02", "AC-61"])
        self.assertEqual(checklist.manual_status(ROOT, "AC-05", today=TODAY), "verified")
        self.assertEqual(checklist.manual_status(ROOT, "AC-02", today=TODAY), "unverified")

    def test_explicit_m1_argument_matches_the_default(self) -> None:
        self.assertEqual(
            checklist.pending_manual(ROOT, "M1", today=TODAY),
            checklist.pending_manual(ROOT, today=TODAY),
        )
        self.assertEqual(
            checklist.check_manual(ROOT, "M1", today=TODAY),
            checklist.check_manual(ROOT, today=TODAY),
        )


class M2ManualAcTest(unittest.TestCase):
    def test_derived_m2_set_is_the_six_manual_acs(self) -> None:
        self.assertEqual(checklist.manual_ac_ids(ROOT, "M2"), GOLDEN_M2_MANUAL_AC)
        self.assertEqual(len(GOLDEN_M2_MANUAL_AC), 6)

    def test_m2_record_in_its_own_file_is_verified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = plan_root(tmp)
            self.assertEqual(checklist.pending_manual(root, "M2", today=TODAY), list(GOLDEN_M2_MANUAL_AC))
            self.assertEqual(checklist.manual_status(root, "AC-44", "M2", today=TODAY), "unverified")
            write_manual(root, "M2", [verified("AC-44")])
            records, findings = checklist.load_manual(root, "M2")
            self.assertEqual(findings, [])
            self.assertEqual([record["ac_id"] for record in records], ["AC-44"])
            self.assertEqual(checklist.check_manual(root, "M2", today=TODAY), [])
            self.assertEqual(checklist.manual_status(root, "AC-44", "M2", today=TODAY), "verified")
            pending = checklist.pending_manual(root, "M2", today=TODAY)
            self.assertNotIn("AC-44", pending)
            self.assertEqual(len(pending), 5)
            # 里程碑隔离：M1 的默认路径读不到 M2 的记录
            self.assertEqual(checklist.manual_status(root, "AC-44", today=TODAY), "unverified")
            self.assertEqual(checklist.load_manual(root), ([], []))


class MissingRecordTest(unittest.TestCase):
    def test_no_records_is_unverified_and_pending_lists_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = plan_root(tmp)
            self.assertEqual(checklist.load_manual(root, "M2"), ([], []))
            self.assertEqual(checklist.check_manual(root, "M2", today=TODAY), [])
            for ac_id in GOLDEN_M2_MANUAL_AC:
                with self.subTest(ac_id=ac_id):
                    self.assertEqual(checklist.manual_status(root, ac_id, "M2", today=TODAY), "unverified")
            self.assertEqual(checklist.pending_manual(root, "M2", today=TODAY), list(GOLDEN_M2_MANUAL_AC))

    def test_open_record_is_unverified_and_pending_lists_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = plan_root(tmp)
            record = verified("AC-44")
            record.update({"status": "open", "by": "", "at": "", "evidence": ""})
            write_manual(root, "M2", [record])
            self.assertEqual(checklist.check_manual(root, "M2", today=TODAY), [])
            self.assertEqual(checklist.manual_status(root, "AC-44", "M2", today=TODAY), "unverified")
            self.assertIn("AC-44", checklist.pending_manual(root, "M2", today=TODAY))

    def test_bare_root_has_no_manual_facts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(checklist.load_manual(root, "M2"), ([], []))
            self.assertEqual(checklist.manual_status(root, "AC-44", "M2", today=TODAY), "unverified")
            for ac_id in GOLDEN_MANUAL_AC:
                self.assertEqual(checklist.manual_status(root, ac_id, today=TODAY), "unverified")

    def test_underivable_set_raises_instead_of_going_green(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(Path(tmp), "M2")  # 没有 plan
            root = plan_root(tmp)
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(root, "M99")  # plan 里没有这个里程碑
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(ROOT, "M0")  # 形状合法但 plan 里没有
            (root / "prd" / "PRD-0001.md").unlink()
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(root, "M2")  # PRD 读不到


def tiny_root(tmp: str | Path, *, acceptance=(("AC-01",),), verify: object = None) -> Path:
    """最小 plan+PRD 临时根：用来造“推导不出来”的三种输入。"""
    root = Path(tmp) / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "prd").mkdir()
    plan = {
        "schema": "codist/plan@1", "milestones": [{"id": "M2", "after": ["M1"]}],
        "requirement_milestone": {"REQ-01": "M2"},
    }
    (root / "docs" / "plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
    reqs = [{"req_id": f"REQ-{index:02d}", "acceptance": list(refs)}
            for index, refs in enumerate(acceptance, 1)]
    prd = {
        "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1,
        "requirements": reqs,
        "acceptance": [{"ac_id": "AC-01", "verify": {"kind": "manual"} if verify is None else verify}],
    }
    (root / "prd" / "PRD-0001.md").write_text(
        "```codist-prd\n" + json.dumps(prd, ensure_ascii=False) + "\n```\n", encoding="utf-8")
    return root


class UnderivableManualSetTest(unittest.TestCase):
    """codex P1/P2：推导失败/非法 milestone 不能变成空集。"""

    def test_tiny_root_is_derivable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(checklist.manual_ac_ids(tiny_root(tmp), "M2"), ("AC-01",))

    def test_missing_verify_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(tiny_root(tmp, verify={}), "M2")

    def test_missing_acceptance_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(tiny_root(tmp, acceptance=((),)), "M2")

    def test_non_string_acceptance_ref_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                checklist.manual_ac_ids(tiny_root(tmp, acceptance=((None,),)), "M2")

    def test_invalid_milestone_raises(self) -> None:
        with self.assertRaises(ValueError):
            checklist.manual_ac_ids(ROOT, "M1/../M2")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
