"""严格门收据（AC-83 / REQ-64）：不可达 AC 在注册侧只 warning，出图与收口是 block。

同一份输入跑两次（``strict=True`` / ``strict=False``）是这条收据的核心：
如果实现把 ``strict`` 摘掉（或让开关失效），``strict=False`` 那次会报出
``E_AC_UNREACHABLE``，``assertEqual([], ...)`` 立刻失败——开关因此有真实消费者。
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, prd_consistency

ROOT = Path(__file__).resolve().parents[1]
DRAWING = ROOT / "drawings" / "DRW-0005.md"
MISSING_TEST = "{python} -m unittest tests.test_definitely_missing_xyz"
MISSING_MODULE = "{python} -m codist.definitely_missing --json"


def _prd(ac_id: str, cmd: str) -> dict:
    return {
        "requirements": [{"req_id": "REQ-64", "statement": ""}],
        "acceptance": [
            {"ac_id": ac_id, "criterion": "c",
             "verify": {"kind": "command", "cmd": cmd, "expect_exit": 0}}
        ],
    }


def _project_root(parent: str) -> Path:
    """最小项目根：有 src/codist 才会做可达性判定；模块本身故意不建。"""
    root = Path(parent)
    (root / "src" / "codist").mkdir(parents=True, exist_ok=True)
    return root


class RegistrationSideTest(unittest.TestCase):
    def test_unreachable_ac_is_named_in_a_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings: list[dict[str, str]] = []
            prd_consistency.check_requirement_refs(
                _prd("AC-83", MISSING_TEST), _project_root(tmp), findings)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(len(hits), 1, findings)
        self.assertEqual(hits[0]["severity"], "warn", "注册侧只能是 warning（REQ-64）")
        self.assertIn("AC-83", hits[0]["message"], "warning 必须点名是哪条 AC")

    def test_unreachable_module_is_also_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings: list[dict[str, str]] = []
            prd_consistency.check_requirement_refs(
                _prd("AC-84", MISSING_MODULE), _project_root(tmp), findings)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(len(hits), 1, findings)
        self.assertIn("AC-84", hits[0]["message"])


class DrawingGateTest(unittest.TestCase):
    """出图校验：本图 scope 内的不可达 AC 必须 block，scope 外的不算本图缺口。"""

    def setUp(self) -> None:
        self.block, parse = drawing.read_document(DRAWING)
        self.assertEqual(parse, [], "DRW-0005 的机器块必须可解析")
        self.ac_id = self.block["scope"]["ac_refs"][0]
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = _project_root(self._tmp.name)

    def _validate(self, prd: dict, *, strict: bool, root: Path | None = None) -> list[dict[str, str]]:
        with mock.patch.object(drawing, "run_attached_checks", return_value=[]), \
                mock.patch.object(drawing, "run_checks", lambda *a, **k: None), \
                mock.patch.object(drawing, "check_prd_consistency", lambda *a, **k: None):
            return drawing.validate_machine(
                self.block, stage="list", prd_block=prd,
                root=root if root is not None else self.root, strict=strict,
                today=date(2026, 11, 19),
            )

    def test_scoped_unreachable_ac_blocks_and_is_named(self) -> None:
        findings = self._validate(_prd(self.ac_id, MISSING_TEST), strict=True)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(len(hits), 1, findings)
        self.assertEqual(hits[0]["severity"], "block", "出图侧必须是 block（REQ-64）")
        self.assertIn(self.ac_id, hits[0]["message"])

    def test_dropping_strict_drops_the_gate(self) -> None:
        """证明 ``--strict`` 有消费者：开关关掉后这条 block 必须消失。"""
        findings = self._validate(_prd(self.ac_id, MISSING_TEST), strict=False)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(hits, [], "strict=False 时不应报；报了就说明开关没被消费")

    def test_reachable_ac_passes_under_strict(self) -> None:
        findings = self._validate(
            _prd(self.ac_id, "{python} -m codist.drawing --help"), strict=True, root=ROOT)
        self.assertEqual(
            [item for item in findings if item["code"] == "E_AC_UNREACHABLE"], [])

    def test_out_of_scope_ac_is_not_this_drawing_gap(self) -> None:
        prd = _prd(self.ac_id, "{python} -m codist.drawing --help")
        prd["acceptance"].append(
            {"ac_id": "AC-999", "criterion": "c",
             "verify": {"kind": "command", "cmd": MISSING_TEST, "expect_exit": 0}})
        findings = self._validate(prd, strict=True, root=ROOT)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(hits, [], "别的里程碑的 AC 由它自己的收口判定")


if __name__ == "__main__":
    unittest.main()
