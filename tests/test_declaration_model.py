"""AC-77：声明键闭集、版本门控与新增键的三件套（DRW-0002 / T01 D-01、D-02）。

收据边界：

- 21 键闭集里没有 ``forced``；每个键都登记了 REQ/AC、since_schema 与可复跑收据。
- ``@2`` 判闭集：未登记键报 ``E_DECL_UNKNOWN``；``@1`` 只读兼容、不判闭集。
- 未知 schema 值报 ``E_SCHEMA_UNSUPPORTED``（版本表是唯一事实）。
- 新增键缺 REQ/AC、缺收据或缺版本升位，各自报 ``E_DECL_NOT_REGISTERED``。
"""

from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from codist import declarations, prd_parse
from codist.drawing import validate_machine
from codist.drawing_codes import DRAWING_CODES

from tests.drawing_support import minimal_drawing
from tests.support import ROOT, codes_of

EXPECTED_KEYS = [
    "authority_of",
    "import_only",
    "writes",
    "created",
    "materialized",
    "generated",
    "modified",
    "owners",
    "decisions",
    "decision_refs",
    "checklist",
    "idempotency",
    "concurrency",
    "time",
    "config",
    "states",
    "new_types",
    "determinism",
    "retire",
    "contracts",
    "error_taxonomy",
]


def prd_block() -> dict:
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block, findings = prd_parse.parse_document(text)
    assert not findings and block is not None, findings
    return block


def validate(block: dict, *, stage: str = "list") -> list[dict[str, str]]:
    return validate_machine(block, stage=stage, prd_block=prd_block(), today=date(2026, 11, 19))


class DeclarationModelTest(unittest.TestCase):
    def test_closed_set_is_exactly_the_contract_keys(self) -> None:
        self.assertEqual(list(declarations.DECLARATION_KEYS), EXPECTED_KEYS)
        self.assertEqual(len(declarations.DECLARATION_KEYS), 21)
        self.assertNotIn("forced", declarations.DECLARATION_KEYS)

    def test_every_key_has_three_pieces(self) -> None:
        prd = prd_block()
        ids = {item["req_id"] for item in prd["requirements"]}
        acs = {item["ac_id"] for item in prd["acceptance"]}
        for key, spec in declarations.DECLARATION_KEYS.items():
            with self.subTest(key=key):
                self.assertTrue(spec.req_refs, f"{key} 缺 REQ")
                self.assertTrue(spec.ac_refs, f"{key} 缺 AC")
                self.assertTrue(set(spec.req_refs) <= ids, f"{key} 的 REQ 不在 PRD 里")
                self.assertTrue(set(spec.ac_refs) <= acs, f"{key} 的 AC 不在 PRD 里")
                self.assertIsInstance(spec.since_schema, int)
                self.assertTrue(1 <= spec.since_schema <= declarations.LATEST_SCHEMA)
                target = spec.receipt.split("::", 1)[0]
                self.assertTrue((ROOT / target).is_file(), f"{key} 的收据不存在：{target}")

    def test_schema_version_table(self) -> None:
        self.assertEqual(declarations.SCHEMA_VERSIONS, {
            "codist/drawing@1": 1,
            "codist/drawing@2": 2,
            "codist/drawing@3": 3,
            "codist/drawing@4": 4,
            "codist/drawing@5": 5,
            "codist/drawing@6": 6,
            "codist/drawing@7": 7,
        })
        self.assertEqual(declarations.schema_version("codist/drawing@1"), 1)
        self.assertEqual(declarations.schema_version("codist/drawing@2"), 2)
        self.assertEqual(declarations.schema_version("codist/drawing@3"), 3)
        self.assertEqual(declarations.schema_version("codist/drawing@4"), 4)
        self.assertEqual(declarations.schema_version("codist/drawing@5"), 5)
        self.assertEqual(declarations.schema_version("codist/drawing@6"), 6)
        self.assertEqual(declarations.schema_version("codist/drawing@7"), 7)

    def test_at2_rejects_unregistered_key(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        findings = validate(block)
        self.assertIn("E_DECL_UNKNOWN", codes_of(findings))
        self.assertIn("forced", findings[0]["path"])

    def test_at1_does_not_judge_the_closed_set(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        self.assertNotIn("E_DECL_UNKNOWN", codes_of(validate(block)))

    def test_unknown_schema_is_unsupported(self) -> None:
        block = minimal_drawing()
        block["schema"] = "codist/drawing@9"
        self.assertIn("E_SCHEMA_UNSUPPORTED", codes_of(validate(block)))

    def test_new_key_needs_all_three_pieces(self) -> None:
        complete = dict(
            req_refs=["REQ-61"],
            ac_refs=["AC-77"],
            receipt="tests/test_declaration_model.py",
            since_schema=declarations.LATEST_SCHEMA + 1,
        )
        self.assertEqual(declarations.validate_new_key("dry_run", **complete), [])
        cases = {
            "缺 REQ/AC": {"req_refs": [], "ac_refs": [], "receipt": complete["receipt"],
                        "since_schema": complete["since_schema"]},
            "缺收据": {"req_refs": ["REQ-61"], "ac_refs": ["AC-77"], "receipt": " ",
                     "since_schema": complete["since_schema"]},
            "缺升位": {"req_refs": ["REQ-61"], "ac_refs": ["AC-77"],
                     "receipt": complete["receipt"], "since_schema": declarations.LATEST_SCHEMA},
        }
        for label, kwargs in cases.items():
            with self.subTest(label=label):
                findings = declarations.validate_new_key("dry_run", **kwargs)
                self.assertIn("E_DECL_NOT_REGISTERED", codes_of(findings))

    def test_declaration_codes_have_fixes(self) -> None:
        for code in ("E_SCHEMA_UNSUPPORTED", "E_DECL_UNKNOWN", "E_DECL_NOT_REGISTERED"):
            with self.subTest(code=code):
                self.assertIn(code, DRAWING_CODES)
                self.assertTrue(DRAWING_CODES[code].fix.strip())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
