"""只读基线门禁：固定 245 条旧用例必须在场并全部成功。"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path


BASELINE = Path(__file__).with_name("baseline-ids.txt")
BASELINE_COUNT = 245


def case_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from case_ids(item)
        else:
            yield item.id()


def read_baseline() -> tuple[list[str], dict[str, str]]:
    ids, renames = [], {}
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        if line.startswith("rename: "):
            old, new = line.removeprefix("rename: ").split(" -> ")
            if old in renames:
                raise AssertionError(f"重复 rename: {old}")
            renames[old] = new
        else:
            ids.append(line)
    return ids, renames


def compare_ids(baseline: list[str], available: list[str], renames: dict[str, str] | None = None) -> list[str]:
    if len(baseline) != BASELINE_COUNT or len(set(baseline)) != BASELINE_COUNT or baseline != sorted(baseline):
        raise AssertionError("基线必须保留排序的 245 个唯一 id")
    if len(available) != len(set(available)):
        raise AssertionError("发现重复用例 id")
    renames = renames or {}
    inventory = set(available)
    if set(renames) - set(baseline) or len(set(renames.values())) != len(renames):
        raise AssertionError("rename 来源不在基线或目标重复")
    if any(old in inventory or new in baseline for old, new in renames.items()):
        raise AssertionError("rename 必须是旧 id 消失后迁往新的 id")
    resolved = [renames.get(case, case) for case in baseline]
    missing = sorted(set(resolved) - inventory)
    if missing:
        raise AssertionError(f"基线 id 缺失或改名未登记: {missing}")
    if any(case.startswith("tests.test_baseline_gate.") for case in resolved):
        raise AssertionError("基线不得包含门禁自身")
    return resolved


class BaselineGateTest(unittest.TestCase):
    def test_baseline_ids_are_present_and_pass(self) -> None:
        ids, renames = read_baseline()
        loader = unittest.TestLoader()
        inventory = list(case_ids(loader.discover("tests", top_level_dir=".")))
        resolved = compare_ids(ids, inventory, renames)
        selected = loader.loadTestsFromNames(resolved)
        self.assertEqual(sorted(case_ids(selected)), sorted(resolved))
        result = unittest.TestResult()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            selected.run(result)
        self.assertEqual(result.testsRun, BASELINE_COUNT)
        self.assertFalse(result.skipped)
        self.assertFalse(result.expectedFailures)
        self.assertTrue(result.wasSuccessful(), repr(result.errors + result.failures))

    def test_removed_baseline_line_fails(self) -> None:
        ids, _ = read_baseline()
        with self.assertRaises(AssertionError):
            compare_ids(ids[:-1], ids)

    def test_missing_discovered_id_fails(self) -> None:
        ids, _ = read_baseline()
        with self.assertRaises(AssertionError):
            compare_ids(ids, ids[:-1])

    def test_unregistered_rename_fails(self) -> None:
        ids, _ = read_baseline()
        renamed = ids[:-1] + [ids[-1] + "_renamed"]
        with self.assertRaises(AssertionError):
            compare_ids(ids, renamed)

    def test_registered_rename_resolves_explicitly(self) -> None:
        ids, _ = read_baseline()
        new = ids[-1] + "_renamed"
        self.assertEqual(compare_ids(ids, ids[:-1] + [new], {ids[-1]: new})[-1], new)


if __name__ == "__main__":
    unittest.main()
