"""``@4`` 引用既有入口（DRW-0005 rev5）：引用形式、链式解析、加载层与真实性核验。

四层收据：

- **真 CLI 正/反例**（``tests/fixtures/references/*.md``）：静态夹具、``--root .``
  跑真仓库；``@4``、钉 PRD-0001 rev16、drawing_id 一律 DRW-0091/rev1，只有目标缺陷
  不同。每组反例只报一条目标码。
- **内存正例**：``validate_machine`` 收 ``referenced_drawings=`` 与
  ``registry_entries=``，把被引用图内容直接传进去（表驱动路径）。
- **内存单测**：引用侧九条判据各自独立、不级联（含 A→B→C→A 长环、链上缺 view、
  链式 e2e/creators 核验）；single ``resolution_by`` 缺陷只报一条码。
- **io 层**：``load_referenced_drawings`` 递归加载 + 真实性核验（产物按账本
  ``json_hash``/``drawing_hash``、md 按已注册 hash、handover 只取已注册 md）。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, prd_parse
from codist.canonical import sha256_hex
from codist.drawing_selfproof import check_references, check_selfproof
from codist.drawing_schema import drawing_hash
from codist.drawing import validate_machine

from tests.drawing_support import drawing_markdown, minimal_drawing
from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "references"
# 夹具钉的是 PRD-0001 rev16；正文升到 rev17 之后，按 REQ-37 的历史口径读那一版的
# 注册产物，而不是拿今天的正文去否定历史图（与 drawing_prd.read_prd_block 一致）。
_PINNED_PRD = json.loads(
    (ROOT / "prd" / "PRD-0001.rev16.json").read_text(encoding="utf-8")
)
PRD_BLOCK = _PINNED_PRD["machine"]

REF_INVOKE = (
    "{python} -m codist.drawing check drawings/DRW-0002.md "
    "[--stage list] [--json] [--require-checks]"
)
REF_E2E = "{python} -m codist.drawing check drawings/DRW-0002.md"
REFERENCE_HASH = "b" * 64

#: 每组夹具的期望：文件名 → (退出码, 期望码列表)。
CASES: dict[str, tuple[int, list[str]]] = {
    "00-reference-ok": (0, []),
    "01-unknown-drawing": (2, ["E_ENTRY_REF_UNKNOWN_DRAWING"]),
    "02-unknown-revision": (2, ["E_ENTRY_REF_UNKNOWN_REVISION"]),
    "03-unknown-entry": (2, ["E_ENTRY_REF_UNKNOWN_ENTRY"]),
    "04-no-dependency": (2, ["E_ENTRY_REF_NO_DEPENDENCY"]),
    "05-self-reference": (2, ["E_ENTRY_REF_SELF"]),
}


def fixture_block(name: str) -> dict:
    block, findings = drawing.read_document(FIXTURES / f"{name}.md")
    assert block is not None and not findings, findings
    return block


def run_cli(*argv: str) -> tuple[int, list[dict[str, str]]]:
    out = io.StringIO()
    with contextlib.chdir(ROOT), contextlib.redirect_stdout(out):
        code = drawing.main(list(argv))
    return code, json.loads(out.getvalue() or "[]")


def referenced_drawing(
    *,
    drawing_id: str = "DRW-0002",
    revision: int = 1,
    created_by: str = "T01",
    kind: str = "cli",
    ref: dict | None = None,
    handover: list[dict] | None = None,
    entry_overrides: dict | None = None,
    drawing_hash_value: str | None = None,
) -> dict:
    """被引用图的可读内容（内存形态，形状与 io 层一致）。"""
    entry: dict = {
        "id": "EP-01",
        "kind": kind,
        "created_by": created_by,
        "invoke": REF_INVOKE,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
    }
    if ref is not None:
        del entry["created_by"]
        del entry["invoke"]
        entry["ref"] = ref
        entry["resolution_by"] = ["T01"]
        entry["e2e"] = {"cmd": REF_E2E, "expect_exit": 0}
    if entry_overrides:
        entry.update(entry_overrides)
    return {
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": drawing_hash_value or REFERENCE_HASH,
        "tasks": [{"task_id": "T01"}],
        "entrypoints": [entry],
        "handover": list(handover or []),
    }


def references(entry: dict | None = None) -> dict:
    return {"DRW-0002@1": referenced_drawing() if entry is None else entry}


def chain_references(
    *,
    final_ref: dict | None = None,
    final_created_by: str = "T01",
) -> dict:
    """A→B→C：B 是可继续引用的中间图，C 是最终创建形式（或另一个引用）。"""
    middle = referenced_drawing(
        drawing_id="DRW-0002",
        ref={"drawing_id": "DRW-0003", "revision": 1, "entrypoint": "EP-01"},
        drawing_hash_value="b" * 64,
        handover=[
            {
                "module": "drawing",
                "to_drawing": "DRW-0001",
                "to_task": "T01",
                "capability_ref": "operator@2026-11-03:test-fixture",
            }
        ],
    )
    if final_ref is None:
        final = referenced_drawing(
            drawing_id="DRW-0003",
            created_by=final_created_by,
        )
    else:
        final = referenced_drawing(
            drawing_id="DRW-0003",
            ref=final_ref,
        )
    return {"DRW-0002@1": middle, "DRW-0003@1": final}


def registry(*pairs: tuple[str, int]) -> list:
    return [
        {
            "drawing_id": drawing_id,
            "revision": revision,
            "drawing_hash": REFERENCE_HASH,
            "prd_hash": "0" * 64,
            "at": "2026-11-03T00:00:00.000Z",
        }
        for drawing_id, revision in pairs
    ]


CHAIN_REGISTRY = registry(("DRW-0002", 1), ("DRW-0003", 1))


REGISTRY = [
    {
        "drawing_id": "DRW-0002",
        "revision": 1,
        "drawing_hash": REFERENCE_HASH,
        "prd_hash": "0" * 64,
        "at": "2026-11-03T00:00:00.000Z",
    }
]


def memory_block() -> dict:
    """``00-reference-ok`` 的内存版：drawing_id DRW-0001，ref 到 DRW-0002@1。"""
    block = fixture_block("00-reference-ok")
    block["drawing_id"] = "DRW-0001"
    block["architecture"]["entrypoints"][0]["ref"]["revision"] = 1
    return block


def reference_codes(block: dict, data: dict | None, registry: list | None = REGISTRY) -> list[str]:
    findings: list[dict[str, str]] = []
    check_references(block, findings, referenced=data, registry_entries=registry)
    return [item["code"] for item in findings]


E2E_CODES = frozenset({"E_E2E_MISMATCH", "W_E2E_COVERS_DECLARED"})


def selfproof_e2e_codes(block: dict, data: dict) -> list[str]:
    """只取 e2e 判据的两条码；引用侧别的 finding 不参与本组断言。"""
    findings: list[dict[str, str]] = []
    check_selfproof(block, PRD_BLOCK, findings, referenced=data)
    return [item["code"] for item in findings if item["code"] in E2E_CODES]


def ledger_reference() -> tuple[dict, dict]:
    """引用链最终 invoke 是真实 CLI（ledger rotate），本图 e2e 是规范 unittest 证据。"""
    final = referenced_drawing(
        entry_overrides={"invoke": "{python} -m codist.ledger rotate"}
    )
    block = memory_block()
    block["architecture"]["entrypoints"][0]["e2e"] = {
        "target": "tests.test_ledger_rotate",
        "cmd": "{python} -m unittest tests.test_ledger_rotate",
        "expect_exit": 0,
    }
    return block, references(final)


class ReferenceFixtureCliTest(unittest.TestCase):
    """B：静态夹具过真 CLI（``--root .`` 跑真仓库），每条只报一个目标码。"""

    def test_fixture_files_are_at4_and_pin_prd_rev16(self) -> None:
        self.assertEqual(sorted(CASES), sorted(path.stem for path in FIXTURES.glob("*.md")))
        for name in CASES:
            block = fixture_block(name)
            with self.subTest(fixture=name):
                self.assertEqual(block["schema"], "codist/drawing@4")
                self.assertEqual(block["drawing_id"], "DRW-0091")
                self.assertEqual(block["revision"], 1)
                self.assertEqual(block["prd"]["id"], "PRD-0001")
                self.assertEqual(block["prd"]["rev"], 16)
                self.assertEqual(
                    block["prd"]["hash"],
                    "501671f35c51b3a5e4181e328e51e5a9ca8f73ba4166ff6db15d8311c2bfda9e",
                )

    def test_each_fixture_reports_only_its_target_code(self) -> None:
        for name, (expected_exit, expected_codes) in CASES.items():
            with self.subTest(fixture=name):
                code, findings = run_cli(
                    "check", f"tests/fixtures/references/{name}.md",
                    "--root", ".", "--stage", "list", "--json",
                )
                self.assertEqual(code, expected_exit, findings)
                self.assertEqual([item["code"] for item in findings], expected_codes)

    def test_check_file_passes_ledger_events_to_the_loader(self) -> None:
        """真实性核验的数据来源：``check_file`` 必须把账本已校验事件交给加载层。"""
        real = drawing.load_referenced_drawings
        seen: list = []

        def spy(block, root=".", events=None):
            seen.append(events)
            return real(block, root, events)

        with mock.patch.object(drawing, "load_referenced_drawings", spy):
            code, findings = run_cli(
                "check", "tests/fixtures/references/00-reference-ok.md",
                "--root", ".", "--stage", "list", "--json",
            )
        self.assertEqual(code, 0, findings)
        self.assertTrue(seen and seen[0], "check_file 传的是 None，真实性核验会形同虚设")


class ReferencePositiveTest(unittest.TestCase):
    """A：``validate_machine`` 收内存引用数据与 registry 条目后放行。"""

    def test_reference_entrypoint_passes_validate_machine(self) -> None:
        block = memory_block()
        findings = validate_machine(
            block,
            stage="list",
            prd_block=PRD_BLOCK,
            registry_entries=REGISTRY,
            referenced_drawings=references(),
            root=ROOT,
            today=date(2026, 11, 19),
        )
        self.assertEqual(findings, [])

    def test_without_referenced_data_every_reference_is_unreadable(self) -> None:
        """没传 ``referenced_drawings`` 时不能静默放过：至少报“读不到产物”。"""
        codes = reference_codes(memory_block(), None)
        self.assertEqual(codes, ["E_ENTRY_REF_UNKNOWN_REVISION"])


class ReferenceCheckTest(unittest.TestCase):
    """C：引用侧九条判据的内存单测（不经过 CLI）。"""

    def test_unknown_creator_in_referenced_drawing(self) -> None:
        block = memory_block()
        codes = reference_codes(block, references(referenced_drawing(created_by="T99")))
        self.assertEqual(codes, ["E_ENTRY_REF_CREATOR_UNKNOWN"])

    def test_missing_creator_in_referenced_drawing(self) -> None:
        block = memory_block()
        entry = referenced_drawing()
        del entry["entrypoints"][0]["created_by"]
        self.assertEqual(
            reference_codes(block, references(entry)),
            ["E_ENTRY_REF_CREATOR_UNKNOWN"],
        )

    def test_reference_cycle_back_to_this_drawing(self) -> None:
        block = memory_block()
        chained = referenced_drawing(
            ref={"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"}
        )
        self.assertEqual(
            reference_codes(block, references(chained)),
            ["E_ENTRY_REF_CYCLE"],
        )

    def test_three_node_chain_cycle_back_to_this_drawing(self) -> None:
        """A→B→C→A：链上每个 view 都在内存里，必须报环而不是放行。"""
        block = memory_block()
        data = chain_references(
            final_ref={"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"}
        )
        self.assertEqual(
            reference_codes(block, data, CHAIN_REGISTRY),
            ["E_ENTRY_REF_CYCLE"],
        )

    def test_chain_with_missing_view_is_reported_not_silently_passed(self) -> None:
        """A→B→C 但 C 的 view 缺失：必须报一条 unknown，不能 `[]`。"""
        block = memory_block()
        middle = chain_references()["DRW-0002@1"]
        data = {"DRW-0002@1": middle}
        self.assertEqual(
            reference_codes(block, data, CHAIN_REGISTRY),
            ["E_ENTRY_REF_UNKNOWN_REVISION"],
        )
        self.assertEqual(
            reference_codes(block, data, REGISTRY),
            ["E_ENTRY_REF_UNKNOWN_DRAWING"],
            "REGISTRY 里没有 DRW-0003 时是 unknown drawing",
        )

    def test_chained_e2e_is_compared_with_the_final_invoke(self) -> None:
        block = memory_block()
        data = chain_references()
        findings: list[dict[str, str]] = []
        check_selfproof(block, PRD_BLOCK, findings, referenced=data)
        self.assertEqual(findings, [], "e2e 与最终 invoke 同签名时必须放行")
        block["architecture"]["entrypoints"][0]["e2e"]["cmd"] = (
            "{python} -m codist.schema check drawings/DRW-0002.md"
        )
        findings = []
        check_selfproof(block, PRD_BLOCK, findings, referenced=data)
        self.assertEqual([item["code"] for item in findings], ["E_E2E_MISMATCH"])

    def test_registered_chain_passes(self) -> None:
        """A→B→C 全部登记且 hash 一致时，链式引用必须放行。"""
        block = memory_block()
        self.assertEqual(reference_codes(block, chain_references(), CHAIN_REGISTRY), [])

    def test_chain_final_creator_must_exist_in_the_final_drawing(self) -> None:
        block = memory_block()
        data = chain_references(final_created_by="T99")
        self.assertEqual(
            reference_codes(block, data, CHAIN_REGISTRY),
            ["E_ENTRY_REF_CREATOR_UNKNOWN"],
        )

    def test_chain_cycle_not_through_this_drawing_is_still_a_cycle(self) -> None:
        """B→C→B：不经过本图的重复跳也是环，不能靠“未回到本图”放行。"""
        block = memory_block()
        data = chain_references(
            final_ref={"drawing_id": "DRW-0002", "revision": 1, "entrypoint": "EP-01"}
        )
        self.assertEqual(
            reference_codes(block, data, CHAIN_REGISTRY),
            ["E_ENTRY_REF_CYCLE"],
        )

    def test_reference_must_not_also_create(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["created_by"] = "T01"
        self.assertEqual(
            reference_codes(block, references()),
            ["E_ENTRY_REF_CONFLICT"],
        )

    def test_reference_kind_must_match(self) -> None:
        block = memory_block()
        codes = reference_codes(block, references(referenced_drawing(kind="http")))
        self.assertEqual(codes, ["E_ENTRY_REF_CONFLICT"])

    def test_reference_needs_nonempty_resolution_array(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["resolution_by"] = "T01"
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_CONFLICT"])

    def test_resolution_task_must_be_one_of_this_drawing(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T99"]
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_RESOLUTION"])

    def test_resolution_duplicate_is_rejected(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T01", "T01"]
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_RESOLUTION"])

    def test_resolution_must_cover_the_wiring_owner(self) -> None:
        block = memory_block()
        # 第二个任务拥有 wiring.to 的 authority；resolution_by 只写 T01。
        block["tasks"].append({
            "task_id": "T02",
            "declarations": {"authority_of": ["demo.domain#run"]},
        })
        block["tasks"][0]["declarations"]["authority_of"] = ["demo.refdrawing#check"]
        block["architecture"]["wiring"][0]["to"] = "demo.domain#run"
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_RESOLUTION"])

    def test_resolution_task_must_claim_a_wiring_target(self) -> None:
        block = memory_block()
        block["tasks"].append({
            "task_id": "T02",
            "declarations": {"authority_of": ["demo.other#run"]},
        })
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T01", "T02"]
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_RESOLUTION"])

    def test_reference_e2e_must_match_the_referenced_invoke(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["e2e"]["cmd"] = (
            "{python} -m codist.schema check drawings/DRW-0002.md"
        )
        findings: list[dict[str, str]] = []
        check_selfproof(block, PRD_BLOCK, findings, referenced=references())
        self.assertEqual([item["code"] for item in findings], ["E_E2E_MISMATCH"])

    def test_reference_e2e_old_spelling_without_covers_is_unchanged(self) -> None:
        """不带 covers 的旧写法：不同签名仍拒；同签名过。"""
        block, data = ledger_reference()
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])
        block["architecture"]["entrypoints"][0]["e2e"] = {
            "cmd": "{python} -m codist.ledger rotate", "expect_exit": 0,
        }
        self.assertEqual(selfproof_e2e_codes(block, data), [])

    def test_reference_e2e_covers_declared_module_is_accepted_with_warning(self) -> None:
        block, data = ledger_reference()
        block["architecture"]["entrypoints"][0]["e2e"]["covers"] = "codist.ledger"
        self.assertEqual(selfproof_e2e_codes(block, data), ["W_E2E_COVERS_DECLARED"])

    def test_reference_e2e_covers_accepts_dotted_class_and_method_targets(self) -> None:
        block, data = ledger_reference()
        e2e = block["architecture"]["entrypoints"][0]["e2e"]
        e2e["covers"] = "codist.ledger"
        for target in (
            "tests.test_ledger_rotate.Case",
            "tests.test_ledger_rotate.Case.test_rotate",
        ):
            with self.subTest(target=target):
                e2e["target"] = target
                e2e["cmd"] = f"{{python}} -m unittest {target}"
                self.assertEqual(selfproof_e2e_codes(block, data), ["W_E2E_COVERS_DECLARED"])

    def test_reference_e2e_covers_must_point_at_the_final_invoke_module(self) -> None:
        block, data = ledger_reference()
        block["architecture"]["entrypoints"][0]["e2e"]["covers"] = "codist.doctor"
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_covers_is_a_module_boundary_not_a_prefix(self) -> None:
        block, data = ledger_reference()
        block["architecture"]["entrypoints"][0]["e2e"]["covers"] = "codist.ledgerX"
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_blank_covers_is_not_a_declaration(self) -> None:
        block, data = ledger_reference()
        block["architecture"]["entrypoints"][0]["e2e"]["covers"] = "  "
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_target_is_required(self) -> None:
        block, data = ledger_reference()
        e2e = block["architecture"]["entrypoints"][0]["e2e"]
        e2e["covers"] = "codist.ledger"
        e2e.pop("target")
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_target_shape_is_dotted_only(self) -> None:
        block, data = ledger_reference()
        e2e = block["architecture"]["entrypoints"][0]["e2e"]
        e2e["covers"] = "codist.ledger"
        for target in (
            "tests.test_x -v",
            "tests.test_x[--help]",
            "tests.test_x::case",
            'tests.test_x"',
            "-tests.x",
            "tests.",
            "tests..x",
            "x.tests",
        ):
            with self.subTest(target=target):
                e2e["target"] = target
                e2e["cmd"] = f"{{python}} -m unittest {target}"
                self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_cmd_must_byte_equal_canonical_unittest_command(self) -> None:
        block, data = ledger_reference()
        e2e = block["architecture"]["entrypoints"][0]["e2e"]
        e2e["covers"] = "codist.ledger"
        for command in (
            "{python} -m unittest tests.test_ledger_rotate -v",
            "{python} -m unittest tests.test_ledger_rotate --",
            "{python} -m unittest tests.test_ledger_rotate [--help]",
            "{python} -m unittest tests.test_ledger_rotate --help",
            "{python} -m unittest tests.test_ledger_rotate -V",
            "{python} -m unittest tests.test_ledger_rotate tests.test_other",
            "{python} -m pytest tests/test_ledger_rotate.py",
            "{python} -m pytest @args.txt",
            "{python} unittest tests.test_ledger_rotate",
        ):
            with self.subTest(command=command):
                e2e["cmd"] = command
                self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_covers_uses_the_final_chain_invoke(self) -> None:
        """多跳引用：covers 比的是链上**最终** invoke，不是中间图的 invoke。"""
        middle = chain_references()["DRW-0002@1"]
        final = referenced_drawing(
            drawing_id="DRW-0003",
            entry_overrides={"invoke": "{python} -m codist.ledger rotate"},
        )
        data = {"DRW-0002@1": middle, "DRW-0003@1": final}
        block = memory_block()
        entry = block["architecture"]["entrypoints"][0]
        entry["e2e"] = {
            "target": "tests.test_ledger_rotate",
            "cmd": "{python} -m unittest tests.test_ledger_rotate",
            "expect_exit": 0,
            "covers": "codist.ledger",
        }
        self.assertEqual(selfproof_e2e_codes(block, data), ["W_E2E_COVERS_DECLARED"])
        entry["e2e"]["covers"] = "codist.doctor"
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_reference_e2e_covers_does_not_turn_a_product_command_into_a_test(self) -> None:
        block, data = ledger_reference()
        e2e = block["architecture"]["entrypoints"][0]["e2e"]
        e2e["cmd"] = "{python} -m codist.doctor run"
        e2e["covers"] = "codist.ledger"
        self.assertEqual(selfproof_e2e_codes(block, data), ["E_E2E_MISMATCH"])

    def test_ref_is_unknown_before_at4(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        block["architecture"]["entrypoints"][0]["ref"] = {
            "drawing_id": "DRW-0002",
            "revision": 21,
            "entrypoint": "EP-01",
        }
        findings = validate_machine(block, stage="list", prd_block=PRD_BLOCK, today=date(2026, 11, 19))
        self.assertEqual([item["code"] for item in findings], ["E_FIELD_UNKNOWN"])
        self.assertIn("ref 是 codist/drawing@4 的引用字段", findings[0]["message"])

    def test_reference_id_formats_are_checked(self) -> None:
        block = minimal_drawing(schema="codist/drawing@4")
        block["architecture"]["entrypoints"][0] = {
            "id": "EP-01",
            "kind": "cli",
            "ref": {"drawing_id": "DRW-2", "revision": 1, "entrypoint": "EP1"},
            "auth": "none",
            "limits": {"timeout_s": 30},
            "resolution_by": ["T01"],
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
        }
        findings = validate_machine(block, stage="list", prd_block=PRD_BLOCK, today=date(2026, 11, 19))
        self.assertEqual(
            [item["path"] for item in findings if item["code"] == "E_ID_FORMAT"],
            [
                "/architecture/entrypoints/0/ref/drawing_id",
                "/architecture/entrypoints/0/ref/entrypoint",
            ],
        )

    def test_reference_shape_is_structural(self) -> None:
        block = minimal_drawing(schema="codist/drawing@4")
        entry = block["architecture"]["entrypoints"][0]
        entry.pop("created_by")
        entry.pop("invoke")
        entry["ref"] = {"drawing_id": "DRW-0002", "entrypoint": "EP-01", "rev": 21}
        entry["resolution_by"] = ["T01"]
        findings = validate_machine(block, stage="list", prd_block=PRD_BLOCK, today=date(2026, 11, 19))
        codes = {item["code"] for item in findings}
        self.assertIn("E_FIELD_MISSING", codes)
        self.assertIn("E_FIELD_UNKNOWN", codes)

    def test_reference_resolution_order_is_checked_at5(self) -> None:
        """codex round9 P1-3：@5 引用形式自己的 resolution_by 顺序也要判。"""
        def codes_for(order: list[str]) -> list[str]:
            block = memory_block()
            block["schema"] = "codist/drawing@5"
            block["tasks"].append(
                {"task_id": "T99", "declarations": {"authority_of": ["extra#run"]}}
            )
            edge = dict(block["architecture"]["wiring"][0])
            edge.update(id="W-99", to="extra#run")
            block["architecture"]["wiring"].append(edge)
            block["architecture"]["entrypoints"][0]["resolution_by"] = order
            # 最终入口声明为 @4：本用例只测“本图引用形式自己的顺序”，
            # 不让 @5 最终入口的整链复核（另一条用例）抢答。
            final = referenced_drawing()
            final["schema"] = "codist/drawing@4"
            return reference_codes(block, references(final))

        self.assertEqual(codes_for(["T01", "T99"]), [])
        self.assertEqual(codes_for(["T99", "T01"]), ["E_RESOLUTION_ORDER"])

    def test_referenced_final_chain_is_rechecked_when_view_carries_contract(self) -> None:
        """codex round9 P1-2：view 带原图 schema+声明序 wiring 时，@5 最终入口整链复核生效。"""
        def final_view(order: list[str]) -> dict:
            view = referenced_drawing(
                drawing_id="DRW-0002",
                created_by="T03",
                entry_overrides={"resolution_by": order},
            )
            view["schema"] = "codist/drawing@5"
            view["tasks"] = [
                {"task_id": "T01", "declarations": {"authority_of": ["demo#run"]}},
                {"task_id": "T02", "declarations": {"authority_of": ["extra#run"]}},
                {"task_id": "T03", "declarations": {"authority_of": ["main#run"]}},
            ]
            view["architecture"] = {
                "wiring": [
                    {"id": "W-01", "from": "entrypoint:EP-01", "to": "demo#run"},
                    {"id": "W-02", "from": "demo#run", "to": "extra#run"},
                ]
            }
            return view

        self.assertEqual(
            reference_codes(memory_block(), references(final_view(["T01", "T02"]))), []
        )
        self.assertEqual(
            reference_codes(memory_block(), references(final_view(["T02", "T01"]))),
            ["E_ENTRY_REF_RESOLUTION"],
        )

    def test_at5_reference_cannot_pass_when_target_contract_is_unknown(self) -> None:
        """codex round10 P1-2：@5 引用的最终入口缺 schema/声明序 wiring 时，失败方向是拒绝。"""
        block = memory_block()
        block["schema"] = "codist/drawing@5"
        self.assertEqual(reference_codes(block, references()), ["E_ENTRY_REF_RESOLUTION"])

    def test_at4_reference_keeps_legacy_unknown_target_semantics(self) -> None:
        """@4 引用只做现状核验：最终 view 没有 schema 时仍按旧口径放行。"""
        block = memory_block()
        self.assertEqual(block["schema"], "codist/drawing@4")
        self.assertEqual(reference_codes(block, references()), [])


class ChainRegistrationTest(unittest.TestCase):
    """间接目标也必须过登记核验：真实 loader 的字节适配 + ``validate_machine``。

    每个 view 都由 ``load_referenced_drawings`` 从临时图纸目录与伪造账本事件里读出，
    再把读出的 map 与 REGISTRY 条目交给 ``validate_machine``——不直接伪造参数。
    """

    def _event(self, drawing_id: str, revision: int, drawing_hash_value: str) -> dict:
        return {
            "type": "drawing.validated",
            "payload": {
                "drawing_id": drawing_id,
                "revision": revision,
                "drawing_hash": drawing_hash_value,
                "json_hash": "",
            },
        }

    def _registry(
        self, drawing_id: str, revision: int, drawing_hash_value: str
    ) -> dict:
        return {
            "drawing_id": drawing_id,
            "revision": revision,
            "drawing_hash": drawing_hash_value,
            "prd_hash": "0" * 64,
            "at": "2026-11-03T00:00:00.000Z",
        }

    def _chain_root(
        self,
        directory: str,
        *,
        register_final: bool = True,
        final_registry_revision: int | None = 1,
        final_registry_hash: str | None = None,
    ) -> tuple[Path, list[dict], list[dict]]:
        root = Path(directory)
        (root / "drawings").mkdir()
        middle = {
            "schema": "codist/drawing@4",
            "drawing_id": "DRW-0002",
            "revision": 1,
            "tasks": [{"task_id": "T01"}],
            "architecture": {
                "entrypoints": [
                    {
                        "id": "EP-01",
                        "kind": "cli",
                        "ref": {
                            "drawing_id": "DRW-0003",
                            "revision": 1,
                            "entrypoint": "EP-01",
                        },
                        "auth": "none",
                        "limits": {"timeout_s": 120},
                        "resolution_by": ["T01"],
                        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                    }
                ]
            },
            "handover": [
                {
                    "module": "drawing",
                    "to_drawing": "DRW-0001",
                    "to_task": "T01",
                    "capability_ref": "operator@2026-11-03:test-fixture",
                }
            ],
        }
        final = {
            "schema": "codist/drawing@4",
            "drawing_id": "DRW-0003",
            "revision": 1,
            "tasks": [{"task_id": "T01"}],
            "architecture": {
                "entrypoints": [
                    {
                        "id": "EP-01",
                        "kind": "cli",
                        "created_by": "T01",
                        "invoke": REF_INVOKE,
                        "auth": "none",
                        "limits": {"timeout_s": 120},
                        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                    }
                ]
            },
            "handover": [],
        }
        (root / "drawings" / "DRW-0002.md").write_text(
            drawing_markdown(middle), encoding="utf-8"
        )
        (root / "drawings" / "DRW-0003.md").write_text(
            drawing_markdown(final), encoding="utf-8"
        )
        events = [self._event("DRW-0002", 1, drawing_hash(middle))]
        if register_final:
            events.append(self._event("DRW-0003", 1, drawing_hash(final)))
        registry = [self._registry("DRW-0002", 1, drawing_hash(middle))]
        if final_registry_revision is not None:
            registry.append(
                self._registry(
                    "DRW-0003",
                    final_registry_revision,
                    final_registry_hash or drawing_hash(final),
                )
            )
        return root, events, registry

    def _validate(self, **kwargs) -> tuple[list[dict[str, str]], dict]:
        block = memory_block()
        with tempfile.TemporaryDirectory() as tmp:
            root, events, registry = self._chain_root(tmp, **kwargs)
            loaded = drawing.load_referenced_drawings(block, root, events)
        findings = validate_machine(
            block,
            stage="list",
            prd_block=PRD_BLOCK,
            registry_entries=registry,
            referenced_drawings=loaded,
            root=ROOT,
            today=date(2026, 11, 19),
        )
        return findings, loaded

    def test_registered_chain_from_real_loader_passes(self) -> None:
        findings, loaded = self._validate()
        self.assertEqual(sorted(loaded), ["DRW-0002@1", "DRW-0003@1"])
        self.assertEqual(findings, [])

    def test_unregistered_indirect_drawing_is_rejected(self) -> None:
        """C 的账本已注册（view 能加载）但 REGISTRY 完全没有它 → 仍必须拒。"""
        findings, loaded = self._validate(register_final=True, final_registry_revision=None)
        self.assertEqual(sorted(loaded), ["DRW-0002@1", "DRW-0003@1"], "view 其实存在")
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_REF_UNKNOWN_DRAWING"])

    def test_indirect_revision_must_be_registered(self) -> None:
        """REGISTRY 只登记 C rev99、引用 C rev1 → 仍必须拒。"""
        findings, loaded = self._validate(register_final=True, final_registry_revision=99)
        self.assertEqual(sorted(loaded), ["DRW-0002@1", "DRW-0003@1"], "view 其实存在")
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_REF_UNKNOWN_REVISION"])

    def test_indirect_hash_must_match_the_registry(self) -> None:
        findings, loaded = self._validate(
            register_final=True, final_registry_hash="f" * 64
        )
        self.assertEqual(sorted(loaded), ["DRW-0002@1", "DRW-0003@1"], "view 其实存在")
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_REF_UNKNOWN_REVISION"])


class ResolutionSingleCodeTest(unittest.TestCase):
    """P2：单个 ``resolution_by`` 缺陷只报一条码，不叠 ``E_WIRING_UNWALKED``。"""

    def test_one_resolution_defect_reports_only_one_code(self) -> None:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T99"]
        findings = validate_machine(
            block,
            stage="list",
            prd_block=PRD_BLOCK,
            registry_entries=REGISTRY,
            referenced_drawings=references(),
            root=ROOT,
            today=date(2026, 11, 19),
        )
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_REF_RESOLUTION"])


class LoadReferencedDrawingsTest(unittest.TestCase):
    """io 层：递归加载 + 真实性核验（产物字节 / md 已注册 / handover 已注册）。"""

    def _root(self, directory: str) -> Path:
        root = Path(directory)
        (root / "drawings").mkdir()
        reference = {
            "schema": "codist/drawing@4",
            "drawing_id": "DRW-0002",
            "revision": 21,
            "tasks": [{"task_id": "T01"}],
            "architecture": {
                "entrypoints": [
                    {
                        "id": "EP-01",
                        "kind": "cli",
                        "created_by": "T01",
                        "invoke": REF_INVOKE,
                        "auth": "none",
                        "limits": {"timeout_s": 120},
                        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                    }
                ],
                # 声明序故意与 id 序相反：产物按 id 排序，可信 view 必须还原声明序。
                "wiring": [
                    {
                        "id": "W-02",
                        "from": "entrypoint:EP-01",
                        "to": "demo#run",
                        "negative_case": "夹具",
                        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                        "negative": {"cmd": REF_E2E, "expect_exit": 2},
                    },
                    {
                        "id": "W-01",
                        "from": "demo#run",
                        "to": "extra#run",
                        "negative_case": "夹具",
                        "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                        "negative": {"cmd": REF_E2E, "expect_exit": 2},
                    },
                ],
            },
            "handover": [
                {
                    "module": "drawing",
                    "to_drawing": "DRW-0001",
                    "to_task": "T01",
                    "capability_ref": "operator@2026-11-03:test-fixture",
                }
            ],
        }
        self.reference_block = reference
        (root / "drawings" / "DRW-0002.md").write_text(
            drawing_markdown(reference), encoding="utf-8"
        )
        artifact = {
            "drawing_id": "DRW-0002",
            "revision": 21,
            "drawing_hash": drawing_hash(reference),
            "tasks": [{"task_id": "T02"}],
            "architecture": {"entrypoints": reference["architecture"]["entrypoints"]},
        }
        (root / "drawings" / "DRW-0002.rev21.json").write_text(
            json.dumps(artifact), encoding="utf-8"
        )
        (root / "drawings" / "REGISTRY.json").write_text(
            json.dumps({
                "schema": "codist/drawing-registry@1",
                "entries": [
                    {
                        "drawing_id": "DRW-0002",
                        "revision": 21,
                        "drawing_hash": drawing_hash(reference),
                        "prd_hash": "0" * 64,
                        "at": "2026-11-03T00:00:00.000Z",
                    }
                ],
            }),
            encoding="utf-8",
        )
        return root

    def _events(
        self,
        root: Path,
        *,
        drawing_id: str = "DRW-0002",
        revision: int = 21,
        drawing_hash_value: str | None = None,
        json_hash: str | None = None,
    ) -> list[dict]:
        """伪造一条 ``drawing.validated``；默认对齐当前产物与 md。"""
        artifact_path = root / "drawings" / f"{drawing_id}.rev{revision}.json"
        value = drawing_hash_value
        if value is None:
            value = drawing_hash(self.reference_block)
        digest = json_hash
        if digest is None:
            digest = sha256_hex(artifact_path.read_bytes())
        return [
            {
                "type": "drawing.validated",
                "payload": {
                    "drawing_id": drawing_id,
                    "revision": revision,
                    "drawing_hash": value,
                    "json_hash": digest,
                },
            }
        ]

    def _block(self, revision: int = 21, drawing_id: str = "DRW-0002") -> dict:
        block = memory_block()
        block["architecture"]["entrypoints"][0]["ref"] = {
            "drawing_id": drawing_id,
            "revision": revision,
            "entrypoint": "EP-01",
        }
        return block

    def _advance_registered_markdown(self, root: Path) -> list[dict]:
        advanced = {
            **self.reference_block,
            "revision": 22,
            "handover": [
                {**self.reference_block["handover"][0], "to_drawing": "DRW-0003"}
            ],
        }
        drawings_dir = root / "drawings"
        digest = drawing_hash(advanced)
        artifact = json.loads((drawings_dir / "DRW-0002.rev21.json").read_bytes())
        artifact.update(revision=22, drawing_hash=digest)
        (drawings_dir / "DRW-0002.rev22.json").write_text(
            json.dumps(artifact), encoding="utf-8"
        )
        (drawings_dir / "DRW-0002.md").write_text(
            drawing_markdown(advanced), encoding="utf-8"
        )
        return self._events(root) + self._events(root, revision=22, drawing_hash_value=digest)

    def test_artifact_wins_and_markdown_supplies_handover(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            loaded = drawing.load_referenced_drawings(
                self._block(), root, self._events(root)
            )
            self.assertEqual(sorted(loaded), ["DRW-0002@21"])
            data = loaded["DRW-0002@21"]
            self.assertEqual(data["drawing_hash"], drawing_hash(self.reference_block))
            self.assertEqual([task["task_id"] for task in data["tasks"]], ["T02"])
            self.assertEqual(data["entrypoints"][0]["invoke"], REF_INVOKE)
            self.assertEqual(
                [entry["to_drawing"] for entry in data["handover"]], ["DRW-0001"]
            )

    def test_authentic_markdown_carries_schema_and_declaration_order_wiring(self) -> None:
        """codex round9 P1-2：可信 view 必须带原图 schema 与声明序 wiring。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            data = drawing.load_referenced_drawings(
                self._block(), root, self._events(root)
            )["DRW-0002@21"]
            self.assertEqual(data["schema"], "codist/drawing@4")
            self.assertEqual(
                [edge["id"] for edge in data["architecture"]["wiring"]],
                ["W-02", "W-01"],
                "产物按 id 排序；可信 view 必须还原声明序",
            )

    def test_artifact_without_authentic_markdown_does_not_guess_contract(self) -> None:
        """历史产物没有原图版本/声明序：md 不可信时不猜，宁可不做整链复核。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            (root / "drawings" / "DRW-0002.md").unlink()
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertNotIn("schema", data)
            self.assertNotIn("architecture", data)

    def test_no_events_means_nothing_is_trusted(self) -> None:
        """没有账本事件可核验：产物与 md 都不能当证据，返回空。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            self.assertEqual(drawing.load_referenced_drawings(self._block(), root), {})

    def test_tampered_artifact_content_is_rejected(self) -> None:
        """改产物入口但保留 drawing_hash：json_hash 对不上，不许当证据。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            path = root / "drawings" / "DRW-0002.rev21.json"
            tampered = json.loads(path.read_text(encoding="utf-8"))
            tampered["architecture"]["entrypoints"] = [
                {"id": "EP-99", "kind": "cli", "created_by": "T01", "invoke": REF_INVOKE}
            ]
            path.write_text(json.dumps(tampered), encoding="utf-8")
            (root / "drawings" / "DRW-0002.md").unlink()
            self.assertEqual(
                drawing.load_referenced_drawings(self._block(), root, events), {}
            )

    def test_historical_snapshot_restores_contract_after_main_md_advances(self) -> None:
        """主 md 升版后，旧 revision 的原图 schema 与声明序 wiring 由历史快照补回。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            archive = root / "drawings" / "archive"
            archive.mkdir()
            (root / "drawings" / "DRW-0002.md").replace(
                archive / "DRW-0002.rev21.md"
            )
            advanced = json.loads(json.dumps(self.reference_block))
            advanced["revision"] = 22
            (root / "drawings" / "DRW-0002.md").write_text(
                drawing_markdown(advanced), encoding="utf-8"
            )
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual(data["schema"], "codist/drawing@4")
            self.assertEqual(
                [edge["id"] for edge in data["architecture"]["wiring"]],
                ["W-02", "W-01"],
            )

    def test_historical_snapshot_must_match_the_registered_hash(self) -> None:
        """快照被改过（hash 对不上事件）时仍不猜：view 不带 schema 与声明序 wiring。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            archive = root / "drawings" / "archive"
            archive.mkdir()
            (root / "drawings" / "DRW-0002.md").replace(
                archive / "DRW-0002.rev21.md"
            )
            advanced = json.loads(json.dumps(self.reference_block))
            advanced["revision"] = 22
            (root / "drawings" / "DRW-0002.md").write_text(
                drawing_markdown(advanced), encoding="utf-8"
            )
            snapshot = archive / "DRW-0002.rev21.md"
            block = json.loads(
                snapshot.read_text(encoding="utf-8")
                .split("```codist-drawing\n", 1)[1]
                .rsplit("\n```", 1)[0]
            )
            block["title"] = "改过的快照"
            snapshot.write_text(drawing_markdown(block), encoding="utf-8")
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertNotIn("schema", data)
            self.assertNotIn("architecture", data)

    def test_handover_uses_the_referenced_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            drawings_dir = root / "drawings"
            archive = drawings_dir / "archive"
            archive.mkdir()
            (drawings_dir / "DRW-0002.md").replace(archive / "DRW-0002.rev21.md")
            events = self._advance_registered_markdown(root)
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual(data["handover"], self.reference_block["handover"])

    def test_handover_is_empty_without_the_referenced_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._advance_registered_markdown(root)
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual([task["task_id"] for task in data["tasks"]], ["T02"])
            self.assertEqual(data["handover"], [])
            self.assertNotIn("schema", data)
            self.assertNotIn("architecture", data)

    def test_tampered_artifact_falls_back_to_registered_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            path = root / "drawings" / "DRW-0002.rev21.json"
            tampered = json.loads(path.read_text(encoding="utf-8"))
            tampered["architecture"]["entrypoints"].append(
                {"id": "EP-99", "kind": "cli", "created_by": "T01", "invoke": REF_INVOKE}
            )
            path.write_text(json.dumps(tampered), encoding="utf-8")
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual(
                [entry["id"] for entry in data["entrypoints"]], ["EP-01"]
            )

    def test_markdown_is_the_fallback_when_artifact_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            (root / "drawings" / "DRW-0002.rev21.json").unlink()
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual([task["task_id"] for task in data["tasks"]], ["T01"])
            self.assertEqual(data["drawing_hash"], drawing_hash(self.reference_block))

    def test_unregistered_markdown_handover_is_empty(self) -> None:
        """改 md 的 handover（hash 变了）后未重新注册：不许拿它当依赖边证据。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            path = root / "drawings" / "DRW-0002.md"
            block = json.loads(
                path.read_text(encoding="utf-8")
                .split("```codist-drawing\n", 1)[1]
                .rsplit("\n```", 1)[0]
            )
            block["handover"] = [
                {
                    "module": "drawing",
                    "to_drawing": "DRW-0001",
                    "to_task": "T01",
                    "capability_ref": "tampered",
                }
            ]
            path.write_text(drawing_markdown(block), encoding="utf-8")
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual(data["handover"], [])

    def test_registered_markdown_handover_takes_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            path = root / "drawings" / "DRW-0002.md"
            block = json.loads(
                path.read_text(encoding="utf-8")
                .split("```codist-drawing\n", 1)[1]
                .rsplit("\n```", 1)[0]
            )
            block["handover"] = [
                {
                    "module": "drawing",
                    "to_drawing": "DRW-0003",
                    "to_task": "T01",
                    "capability_ref": "operator@2026-11-03:test-fixture",
                }
            ]
            path.write_text(drawing_markdown(block), encoding="utf-8")
            # 该 md 块自己也已注册（伪造一条同 hash 事件）。
            events = events + [
                {
                    "type": "drawing.validated",
                    "payload": {
                        "drawing_id": "DRW-0002",
                        "revision": 21,
                        "drawing_hash": drawing_hash(block),
                        "json_hash": events[0]["payload"]["json_hash"],
                    },
                }
            ]
            data = drawing.load_referenced_drawings(
                self._block(), root, events
            )["DRW-0002@21"]
            self.assertEqual(
                [entry["to_drawing"] for entry in data["handover"]], ["DRW-0003"]
            )

    def test_markdown_identity_must_match_the_referenced_drawing(self) -> None:
        """B 产物合法但 B.md 装着“已注册的 C 块”：C 的 handover 不许挂到 B 上。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            artifact_path = root / "drawings" / "DRW-0002.rev21.json"
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            artifact["tasks"] = [{"task_id": "T01"}]
            artifact_path.write_text(json.dumps(artifact), encoding="utf-8")
            events = self._events(root)  # 重算 json_hash；drawing_hash 仍对齐
            foreign = {
                "schema": "codist/drawing@4",
                "drawing_id": "DRW-0003",
                "revision": 1,
                "tasks": [{"task_id": "T01"}],
                "architecture": {"entrypoints": []},
                "handover": [
                    {
                        "module": "drawing",
                        "to_drawing": "DRW-0001",
                        "to_task": "T01",
                        "capability_ref": "foreign-drawing",
                    }
                ],
            }
            (root / "drawings" / "DRW-0002.md").write_text(
                drawing_markdown(foreign), encoding="utf-8"
            )
            events.append({
                "type": "drawing.validated",
                "payload": {
                    "drawing_id": "DRW-0003",
                    "revision": 1,
                    "drawing_hash": drawing_hash(foreign),
                    "json_hash": "",
                },
            })
            block = self._block()
            del block["handover"]
            loaded = drawing.load_referenced_drawings(block, root, events)
            self.assertEqual(loaded["DRW-0002@21"]["handover"], [])
            findings: list[dict[str, str]] = []
            check_references(
                block,
                findings,
                referenced=loaded,
                registry_entries=[
                    {
                        "drawing_id": "DRW-0002",
                        "revision": 21,
                        "drawing_hash": drawing_hash(self.reference_block),
                        "prd_hash": "0" * 64,
                        "at": "2026-11-03T00:00:00.000Z",
                    }
                ],
            )
            self.assertEqual(
                [item["code"] for item in findings], ["E_ENTRY_REF_NO_DEPENDENCY"]
            )

    def test_markdown_revision_must_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            (root / "drawings" / "DRW-0002.rev21.json").unlink()
            self.assertEqual(
                drawing.load_referenced_drawings(
                    self._block(revision=99), root, events
                ),
                {},
            )

    def test_missing_drawing_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            self.assertEqual(
                drawing.load_referenced_drawings(
                    self._block(drawing_id="DRW-0099"), root, self._events(root)
                ),
                {},
            )

    def test_broken_files_never_raise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            events = self._events(root)
            (root / "drawings" / "DRW-0002.rev21.json").write_text(
                "{not json", encoding="utf-8"
            )
            (root / "drawings" / "DRW-0002.md").write_bytes(b"\xff\xfe\x00")
            self.assertEqual(
                drawing.load_referenced_drawings(self._block(), root, events), {}
            )

    def test_chain_views_are_loaded_recursively(self) -> None:
        """本块引用 B，B 的入口又引用 C：C 的 view 也必须被加载（长环检测的前提）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            block = self._block()
            middle = {
                "schema": "codist/drawing@4",
                "drawing_id": "DRW-0002",
                "revision": 21,
                "tasks": [{"task_id": "T01"}],
                "architecture": {
                    "entrypoints": [
                        {
                            "id": "EP-01",
                            "kind": "cli",
                            "ref": {
                                "drawing_id": "DRW-0003",
                                "revision": 1,
                                "entrypoint": "EP-01",
                            },
                            "auth": "none",
                            "limits": {"timeout_s": 120},
                            "resolution_by": ["T01"],
                            "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                        }
                    ]
                },
                "handover": [],
            }
            final = {
                "schema": "codist/drawing@4",
                "drawing_id": "DRW-0003",
                "revision": 1,
                "tasks": [{"task_id": "T01"}],
                "architecture": {
                    "entrypoints": [
                        {
                            "id": "EP-01",
                            "kind": "cli",
                            "created_by": "T01",
                            "invoke": REF_INVOKE,
                            "auth": "none",
                            "limits": {"timeout_s": 120},
                            "e2e": {"cmd": REF_E2E, "expect_exit": 0},
                        }
                    ]
                },
                "handover": [],
            }
            (root / "drawings" / "DRW-0002.md").write_text(
                drawing_markdown(middle), encoding="utf-8"
            )
            (root / "drawings" / "DRW-0003.md").write_text(
                drawing_markdown(final), encoding="utf-8"
            )
            (root / "drawings" / "DRW-0002.rev21.json").unlink()
            events = [
                {
                    "type": "drawing.validated",
                    "payload": {
                        "drawing_id": "DRW-0002",
                        "revision": 21,
                        "drawing_hash": drawing_hash(middle),
                        "json_hash": "",
                    },
                },
                {
                    "type": "drawing.validated",
                    "payload": {
                        "drawing_id": "DRW-0003",
                        "revision": 1,
                        "drawing_hash": drawing_hash(final),
                        "json_hash": "",
                    },
                },
            ]
            loaded = drawing.load_referenced_drawings(block, root, events)
            self.assertEqual(sorted(loaded), ["DRW-0002@21", "DRW-0003@1"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
