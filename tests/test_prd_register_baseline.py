"""注册与校验共用同一份契约债基线判定（R1 / AC-141）。

四个方向（派工要求）：

1. 基线命中的存量债降级为 warn，不阻断注册；
2. 基线外的新债仍是 block，注册拒绝且不留事件；
3. 基线 pin 指向旧版本 → 注册拒绝（升版必须重新冻结）；
4. ``check_file(include_warnings=False)`` 与注册拒绝的 findings 同源同集合。

所有夹具都在临时根里；不读写真实仓库的 ``ledger/``、``prd/REGISTRY.json``
与 ``docs/prd-contract-baseline.json``。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd, prd_contract_baseline
from codist.canonical import prd_digest, prd_hash
from codist.ledger_store import Ledger, LedgerError

from tests.support import codes_of, sample_block, sample_markdown

RELATIVE = prd_contract_baseline.RELATIVE_PATH


def _refresh_digest(block: dict) -> None:
    """改了机器块就重算 confirmation 摘要，免得被确认摘要门先行拦下。"""
    block["confirmation"]["digest"] = prd_digest(
        block["requirements"], block["acceptance"]
    )


def _manual_debt_block() -> tuple[dict, str]:
    """样例 PRD：拿掉唯一一条 manual 的 ``why``，制造一条 manual_fields 债。"""
    block = sample_block()
    for acceptance in block["acceptance"]:
        verify = acceptance.get("verify")
        if isinstance(verify, dict) and verify.get("kind") == "manual":
            verify.pop("why", None)
            _refresh_digest(block)
            return block, acceptance["ac_id"]
    raise AssertionError("样例 PRD 没有 manual 验收，夹具失效")


def _add_readonly_debt(block: dict) -> None:
    """再加一条基线外的债：把 AC-01 的命令换成未登记只读入口。"""
    for acceptance in block["acceptance"]:
        if acceptance.get("ac_id") != "AC-01":
            continue
        verify = acceptance.get("verify")
        assert isinstance(verify, dict)
        verify["cmd"] = "{python} -m codist.prd confirm prd/PRD-0001.md"
        _refresh_digest(block)
        return
    raise AssertionError("样例 PRD 缺少 AC-01，夹具失效")


def _item(ac_id: str, rule: str = "manual_fields", **overrides: object) -> dict:
    item = {
        "ac_id": ac_id,
        "rule": rule,
        "owner": "supervisor",
        "due": "2099-12-31",
        "reason": "测试夹具：按 R1 棘轮登记，不在本轮修",
    }
    item.update(overrides)
    return item


def _baseline(block: dict, items: list[dict], *, revision: int | None = None) -> dict:
    return {
        "schema": prd_contract_baseline.SCHEMA,
        "frozen_at": "2026-11-16",
        "prd": {
            "id": block["prd_id"],
            "revision": block["revision"] if revision is None else revision,
            "hash": prd_hash(block),
        },
        "items": items,
    }


def _write_root(
    tmp: str, block: dict, baseline: dict | None
) -> tuple[Path, Path]:
    root = Path(tmp)
    path = root / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True)
    path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
    if baseline is not None:
        target = root / RELATIVE
        target.parent.mkdir(parents=True)
        target.write_text(
            json.dumps(baseline, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return path, root


def _events(root: Path) -> list[dict]:
    """读假账本；被拒的注册只留下锁文件，没有账本段按零事件处理。"""
    try:
        return Ledger(root).events()
    except LedgerError:
        return []


class BaselineAllowsRegisterTest(unittest.TestCase):
    """t1：基线命中的存量债不阻断注册。"""

    def test_registered_debt_is_downgraded_and_register_succeeds(self) -> None:
        block, ac_id = _manual_debt_block()
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(
                tmp, block, _baseline(block, [_item(ac_id)])
            )
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))

            self.assertTrue(result["ok"], result)
            events = _events(root)
            self.assertEqual(
                [event["type"] for event in events], ["prd.registered"]
            )
            self.assertEqual(events[0]["payload"]["prd_hash"], prd_hash(block))
            self.assertIn("E_PRD_CONTRACT_DEBT", codes_of(result["warnings"]))
            self.assertNotIn(
                "E_AC_UNVERIFIABLE", codes_of(result["warnings"]), result
            )
            self.assertTrue((root / result["artifact"]).is_file())


class BaselineRejectsNewDebtTest(unittest.TestCase):
    """t2：基线外的新债仍是 block，注册拒绝且不留事件。"""

    def test_new_debt_outside_baseline_is_rejected(self) -> None:
        block, ac_id = _manual_debt_block()
        _add_readonly_debt(block)
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(
                tmp, block, _baseline(block, [_item(ac_id)])
            )
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))

            self.assertFalse(result["ok"], result)
            self.assertIn("E_AC_UNVERIFIABLE", codes_of(result["findings"]))
            self.assertNotIn(
                "E_PRD_CONTRACT_DEBT", codes_of(result["findings"]), result
            )
            self.assertEqual(_events(root), [])
            self.assertFalse((root / "prd" / "REGISTRY.json").exists())


class BaselinePinRejectsRegisterTest(unittest.TestCase):
    """t3：旧 pin 不能复用，升版必须重新冻结基线。"""

    def test_old_pin_is_rejected(self) -> None:
        block, ac_id = _manual_debt_block()
        stale = _baseline(block, [_item(ac_id)], revision=block["revision"] - 1)
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(tmp, block, stale)
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))

            self.assertFalse(result["ok"], result)
            codes = codes_of(result["findings"])
            self.assertIn("E_PRD_BASELINE_PIN", codes)
            self.assertIn("E_AC_UNVERIFIABLE", codes)
            self.assertEqual(_events(root), [])
            self.assertFalse((root / "prd" / "REGISTRY.json").exists())


class VerdictIsSharedTest(unittest.TestCase):
    """t4：check 与 register 的判定同源，不是两套基线逻辑。"""

    def test_check_and_register_report_the_same_findings(self) -> None:
        block, ac_id = _manual_debt_block()
        _add_readonly_debt(block)
        with tempfile.TemporaryDirectory() as tmp:
            path, root = _write_root(
                tmp, block, _baseline(block, [_item(ac_id)])
            )
            checked = prd.check_file(path, root=root, include_warnings=False, today=date(2026, 11, 19))
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))

            self.assertFalse(result["ok"], result)
            self.assertTrue(checked, "夹具必须真的产生一条 block，否则同源无从验证")
            self.assertEqual(checked, result["findings"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
