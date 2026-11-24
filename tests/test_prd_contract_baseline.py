"""PRD 契约债棘轮基线：六个方向 + 真实 PRD 的一一对应。

六个方向（派工要求）：

1. 基线内 → warn + 整体 exit 0；
2. 基线外新增 → 保持 block；
3. 已修好但条目还在 → stale block；
4. 条目缺 owner/due/reason、rule 不在闭集、due 不是 ISO 日期 → shape block；
5. PRD 版本与 baseline pin 不符 → pin block；
6. due 已过期（注入 today）→ overdue block。

``today`` 一律由测试注入固定日期；只有“CLI 整体退出码”这一条会经过
``prd.main``（它的“今天”按设计取系统日期），所以第 1 条的 due 用 2099 年，
避免测试结果随墙钟翻红。
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd, prd_contract_baseline
from codist.canonical import prd_hash
from codist.prd_schema import check_cases_contract

from tests.support import ROOT, sample_block, sample_markdown

TODAY = date(2026, 11, 14)
RELATIVE = prd_contract_baseline.RELATIVE_PATH
SCHEMA = prd_contract_baseline.SCHEMA


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _manual_block() -> tuple[dict, str]:
    """样例 PRD：把唯一一条 manual 的 ``why`` 拿掉，制造一条 manual_fields 债。"""
    block = sample_block()
    for acceptance in block["acceptance"]:
        verify = acceptance.get("verify")
        if isinstance(verify, dict) and verify.get("kind") == "manual":
            verify.pop("why", None)
            return block, acceptance["ac_id"]
    raise AssertionError("样例 PRD 没有 manual 验收，夹具失效")


def _item(ac_id: str, rule: str = "manual_fields", **overrides) -> dict:
    item = {
        "ac_id": ac_id,
        "rule": rule,
        "owner": "supervisor",
        "due": "2026-12-31",
        "reason": "测试夹具：按 R1 棘轮登记，不在本轮修",
    }
    item.update(overrides)
    return item


def _baseline(block: dict, items: list[dict]) -> dict:
    return {
        "schema": SCHEMA,
        "frozen_at": "2026-11-14",
        "prd": {
            "id": block["prd_id"],
            "revision": block["revision"],
            "hash": prd_hash(block),
        },
        "items": items,
    }


def _write_root(tmp: str, block: dict, baseline: dict | None) -> tuple[Path, Path]:
    root = Path(tmp)
    path = root / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True)
    path.write_text(sample_markdown(block), encoding="utf-8")
    if baseline is not None:
        target = root / RELATIVE
        target.parent.mkdir(parents=True)
        target.write_text(
            json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return path, root


def _check(path: Path, root: Path, today: date = TODAY) -> list[dict[str, str]]:
    return prd.check_file(
        path, stage="list", root=root, include_warnings=True, today=today
    )


def _blocks(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    return [item for item in findings if item["severity"] == "block"]


class BaselineMatchTest(unittest.TestCase):
    def test_baseline_match_is_warn_and_exit_zero(self) -> None:
        block, ac_id = _manual_block()
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(
                tmp, block, _baseline(block, [_item(ac_id, due="2099-12-31")])
            )
            findings = _check(path, root)
            self.assertNotIn("E_AC_UNVERIFIABLE", _codes(findings), findings)
            debt = [
                item for item in findings
                if item["code"] == "E_PRD_CONTRACT_DEBT"
            ]
            self.assertEqual(len(debt), 1, findings)
            self.assertEqual(debt[0]["severity"], "warn")
            self.assertIn(f"owner=supervisor", debt[0]["message"])
            self.assertIn("due=2099-12-31", debt[0]["message"])
            self.assertIn(ac_id, debt[0]["message"])
            self.assertEqual(_blocks(findings), [], findings)

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = prd.main(
                    ["check", str(path), "--stage", "list", "--root", str(root)]
                )
            self.assertEqual(code, 0, stdout.getvalue())
            payload = json.loads(stdout.getvalue())
            self.assertIn("E_PRD_CONTRACT_DEBT", _codes(payload))


class BaselineNewFindingTest(unittest.TestCase):
    def test_new_finding_outside_baseline_stays_block(self) -> None:
        block, ac_id = _manual_block()
        with tempfile.TemporaryDirectory() as tmp:
            # 基线钉了版本但 items 为空：这条 manual 债不在基线里 = 新增。
            path, root = _write_root(tmp, block, _baseline(block, []))
            findings = _check(path, root)
            self.assertEqual(
                [(item["code"], item["path"]) for item in _blocks(findings)],
                [("E_AC_UNVERIFIABLE", "/acceptance/6/verify/why")],
                findings,
            )
            self.assertNotIn("E_PRD_CONTRACT_DEBT", _codes(findings))
            self.assertIn(ac_id, findings[0]["message"])


class BaselineStaleTest(unittest.TestCase):
    def test_fixed_item_left_in_baseline_is_stale_block(self) -> None:
        block = sample_block()  # 全部 manual 字段齐全：没有对应 finding
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(tmp, block, _baseline(block, [_item("AC-07")]))
            findings = _check(path, root)
            stale = [
                item for item in findings
                if item["code"] == "E_PRD_BASELINE_STALE"
            ]
            self.assertEqual(len(stale), 1, findings)
            self.assertEqual(stale[0]["severity"], "block")
            self.assertIn("AC-07", stale[0]["message"])
            self.assertIn("删掉", stale[0]["message"])
            self.assertEqual(
                [item["code"] for item in _blocks(findings)],
                ["E_PRD_BASELINE_STALE"],
                findings,
            )


class BaselineShapeTest(unittest.TestCase):
    def _shape_findings(self, item: dict) -> list[dict[str, str]]:
        block, _ac_id = _manual_block()
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(tmp, block, _baseline(block, [item]))
            return [
                finding for finding in _check(path, root)
                if finding["code"] == "E_PRD_BASELINE_SHAPE"
            ]

    def test_missing_owner_due_reason_is_shape_block(self) -> None:
        block, ac_id = _manual_block()
        shape = self._shape_findings({"ac_id": ac_id, "rule": "manual_fields"})
        self.assertEqual(len(shape), 1, shape)
        self.assertEqual(shape[0]["severity"], "block")
        for field in ("owner", "due", "reason"):
            self.assertIn(field, shape[0]["message"])
        self.assertIn(ac_id, shape[0]["message"])

    def test_rule_outside_closed_set_is_shape_block(self) -> None:
        block, ac_id = _manual_block()
        shape = self._shape_findings(_item(ac_id, rule="made_up_rule"))
        self.assertEqual(len(shape), 1, shape)
        self.assertIn("rule", shape[0]["message"])
        self.assertIn("made_up_rule", shape[0]["message"])

    def test_non_iso_due_is_shape_block(self) -> None:
        block, ac_id = _manual_block()
        shape = self._shape_findings(_item(ac_id, due="2026/12/31"))
        self.assertEqual(len(shape), 1, shape)
        self.assertIn("due", shape[0]["message"])
        self.assertIn("ISO", shape[0]["message"])


class BaselinePinTest(unittest.TestCase):
    def test_revision_mismatch_blocks_and_keeps_finding_block(self) -> None:
        block, ac_id = _manual_block()
        baseline = _baseline(block, [_item(ac_id)])
        baseline["prd"]["revision"] = block["revision"] + 1
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(tmp, block, baseline)
            findings = _check(path, root)
            pin = [
                item for item in findings
                if item["code"] == "E_PRD_BASELINE_PIN"
            ]
            self.assertEqual(len(pin), 1, findings)
            self.assertEqual(pin[0]["severity"], "block")
            self.assertIn("重新冻结", pin[0]["message"])
            # 版本不符时基线整体失效：原来的契约 finding 不许被降级。
            self.assertIn("E_AC_UNVERIFIABLE", _codes(findings))
            self.assertNotIn("E_PRD_CONTRACT_DEBT", _codes(findings))

    def test_hash_mismatch_blocks(self) -> None:
        block, ac_id = _manual_block()
        baseline = _baseline(block, [_item(ac_id)])
        baseline["prd"]["hash"] = "0" * 64
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(tmp, block, baseline)
            findings = _check(path, root)
            self.assertIn("E_PRD_BASELINE_PIN", _codes(findings))
            self.assertIn("E_AC_UNVERIFIABLE", _codes(findings))


class BaselineOverdueTest(unittest.TestCase):
    def test_overdue_is_injected_today_dependent(self) -> None:
        block, ac_id = _manual_block()
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(
                tmp, block, _baseline(block, [_item(ac_id, due="2026-11-30")])
            )
            before = _check(path, root, today=date(2026, 11, 30))
            self.assertNotIn("E_PRD_BASELINE_OVERDUE", _codes(before), before)
            self.assertIn("E_PRD_CONTRACT_DEBT", _codes(before))

            after = _check(path, root, today=date(2026, 12, 1))
            overdue = [
                item for item in after
                if item["code"] == "E_PRD_BASELINE_OVERDUE"
            ]
            self.assertEqual(len(overdue), 1, after)
            self.assertEqual(overdue[0]["severity"], "block")
            self.assertIn(ac_id, overdue[0]["message"])
            self.assertIn("2026-11-30", overdue[0]["message"])
            self.assertIn("2026-12-01", overdue[0]["message"])
            # 过期不取消“命中基线”的事实：同一条债仍以 warn 出现，另加 block。
            self.assertIn("E_PRD_CONTRACT_DEBT", _codes(after))


class BaselineCodesTest(unittest.TestCase):
    def test_codes_are_closed_and_every_code_has_a_fix(self) -> None:
        self.assertEqual(
            set(prd_contract_baseline.BASELINE_CODES),
            {
                "E_PRD_CONTRACT_DEBT",
                "E_PRD_BASELINE_PIN",
                "E_PRD_BASELINE_STALE",
                "E_PRD_BASELINE_SHAPE",
                "E_PRD_BASELINE_OVERDUE",
            },
        )
        for code, spec in prd_contract_baseline.BASELINE_CODES.items():
            with self.subTest(code=code):
                self.assertTrue(spec.fix.strip(), f"{code} 缺 fix")
                self.assertIn(spec.severity, {"block", "warn"})


class RealPrdBaselineTest(unittest.TestCase):
    """真实 PRD rev31 与基线必须一一对应：多一条 stale、少一条就是新增。"""

    def _policy_findings(self) -> tuple[dict, list[dict[str, str]]]:
        _text, block, parse_findings = prd.read_source(ROOT / "prd" / "PRD-0001.md")
        self.assertEqual(parse_findings, [])
        assert block is not None
        findings: list[dict[str, str]] = []
        for index, acceptance in enumerate(block["acceptance"]):
            check_cases_contract(acceptance, f"/acceptance/{index}/verify", findings)
        return block, findings

    def _expected_keys(self, block: dict, findings: list[dict[str, str]]) -> set[tuple[str, str]]:
        keys: set[tuple[str, str]] = set()
        for item in findings:
            match = re.match(r"^/acceptance/(\d+)/verify(?:/|$)", item["path"])
            if match is None:
                continue
            ac_id = block["acceptance"][int(match.group(1))]["ac_id"]
            rule = item.get("rule")
            if isinstance(rule, str):
                keys.add((ac_id, rule))
        return keys

    def test_baseline_items_match_findings_one_to_one(self) -> None:
        block, findings = self._policy_findings()
        baseline = prd_contract_baseline.load(ROOT / RELATIVE)
        self.assertIsNotNone(baseline)
        assert baseline is not None
        registered = {
            (item["ac_id"], item["rule"]) for item in baseline["items"]
        }
        self.assertEqual(self._expected_keys(block, findings), registered)
        # 随 ff16fae 更新：PRD rev37 重冻删除 4 个已清偿的基线键和 8 条政策发现。
        self.assertEqual(len(registered), 53)
        self.assertEqual(len(findings), 109)

    def test_real_prd_has_no_contract_block_under_the_pinned_baseline(self) -> None:
        block, findings = self._policy_findings()
        baseline = prd_contract_baseline.load(ROOT / RELATIVE)
        assert baseline is not None
        result = prd_contract_baseline.evaluate(findings, block, baseline, today=TODAY)
        self.assertEqual(_blocks(result), [], result)
        self.assertEqual(
            len([item for item in result if item["code"] == "E_PRD_CONTRACT_DEBT"]),
            len(findings),
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
