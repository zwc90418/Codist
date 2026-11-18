"""ARCH @4 文件集完整性，使用生产检查入口。"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from codist import arch_model, arch_register
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry


def case(root: Path) -> dict:
    write_prd_registry(root)
    block = deepcopy(SAMPLE)
    block["modules"] += [
        dict(id="sibling", component="core", layer="domain", status="existing"),
        dict(id="future", component="core", layer="domain", status="planned"),
    ]
    block["target_state"][0]["modules"].append("future")
    write_arch(root, block)
    (root / "src/codist/sibling.py").write_text("value = 1\n", encoding="utf-8")
    return block


def mutations():
    return [
        ("complete", lambda block: None, []),
        ("unmapped-with-sibling", lambda block: block["modules"].pop(0), ["E_ARCH_MODULE_UNMAPPED"]),
        ("missing-source", lambda block: block["modules"][-1].update(status="existing"),
         ["E_ARCH_MODULE_MISSING_FILE"]),
        ("planned-without-target", lambda block: block["target_state"][0]["modules"].remove("future"),
         ["E_ARCH_MODULE_GHOST"]),
        ("duplicate", lambda block: block["modules"].append(block["modules"][0].copy()),
         ["E_ARCH_MODULE_DUPLICATE"]),
    ]


class ModuleCompletenessTest(unittest.TestCase):
    def test_all_planned_does_not_mask_missing_or_empty_source_root(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "missing"
            block = {"modules": [dict(id="future", status="planned")],
                     "target_state": [dict(modules=["future"])]}
            for state in ("absent", "empty", "initializer-only"):
                with self.subTest(state=state):
                    rows = arch_model.check_completeness(block, root)
                    self.assertEqual([(row["code"], row["path"]) for row in rows],
                                     [("E_ARCH_MODULE_UNREADABLE", "/modules")])
                if state == "absent":
                    (root / "src/codist").mkdir(parents=True)
                elif state == "empty":
                    (root / "src/codist/__init__.py").touch()

    def test_both_directions_via_check(self) -> None:
        for name, mutate, expected in mutations():
            with self.subTest(name=name), TemporaryDirectory() as tmp:
                root = Path(tmp)
                block = case(root)
                mutate(block)
                report = arch_register.check_report(write_arch(root, block), root)
                self.assertEqual({item["code"] for item in report["findings"]}, set(expected))


if __name__ == "__main__":
    unittest.main()
