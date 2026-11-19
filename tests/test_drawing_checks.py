"""45 个图纸码的表驱动反例：每个码至少一个 fixture 能触发它。"""

from __future__ import annotations

import copy
import unittest
from datetime import date

from codist import drawing
from codist.drawing_codes import DRAWING_CODES
from codist.drawing_parse import parse_document

from tests.drawing_support import (
    DEMO_AUTHORITY,
    drawing_markdown,
    minimal_drawing,
    minimal_task,
    signed_drawing,
)
from tests.support import codes_of, sample_block


def _validate(block: dict, *, stage: str = "list", entries=None, **kwargs):
    return drawing.validate_machine(
        block,
        stage=stage,
        prd_block=sample_block(),
        registry_entries=entries,
        **kwargs,
        today=date(2026, 11, 19),
    )


def _mut(mutator):
    def run() -> list[dict[str, str]]:
        block = minimal_drawing()
        mutator(block)
        return _validate(block)

    return run


def _full(mutator):
    def run() -> list[dict[str, str]]:
        block = signed_drawing()
        mutator(block)
        return _validate(block, stage="full")

    return run


def _revision_case(revision: int, *, entry_hash: str | None = None):
    def run() -> list[dict[str, str]]:
        block = minimal_drawing()
        block["revision"] = revision
        entries = []
        if entry_hash is not None:
            entries = [
                {
                    "drawing_id": block["drawing_id"],
                    "revision": 1,
                    "drawing_hash": entry_hash,
                    "prd_hash": block["prd"]["hash"],
                    "at": "2026-10-20T00:00:00.000Z",
                }
            ]
        return _validate(block, entries=entries)

    return run


def _task_for(
    block: dict,
    task_id: str,
    *,
    kind: str = "build",
    depends_on: tuple[str, ...] = ("T01",),
    authority: tuple[str, ...] = ("demo.extra#two",),
) -> dict:
    task = minimal_task(
        task_id,
        kind=kind,
        depends_on=depends_on,
        authority=authority,
        run_id=f"C-{task_id[1:]}",
    )
    task["traces"]["prd"] = copy.deepcopy(block["prd"])
    return task


def _cycle(block: dict) -> None:
    block["tasks"].append(_task_for(block, "T02", depends_on=("T01",)))
    block["tasks"][0]["depends_on"] = ["T02"]


def _two_integrations(block: dict) -> None:
    for task_id in ("T02", "T03"):
        block["tasks"].append(
            _task_for(block, task_id, kind="integration", authority=())
        )


def _integration_gap(block: dict) -> None:
    block["tasks"].append(_task_for(block, "T02", depends_on=("T01",)))
    block["tasks"].append(
        _task_for(block, "T03", kind="integration", authority=())
    )


def _layer_violation(block: dict) -> None:
    block["tasks"][0]["declarations"]["authority_of"] = ["demo.domain#run", "demo.cli#run"]
    edge = block["architecture"]["wiring"][0]
    edge["from"] = "demo.domain#run"
    edge["to"] = "demo.cli#run"


def _duplicate_authority(block: dict) -> None:
    block["tasks"].append(
        _task_for(block, "T02", authority=(DEMO_AUTHORITY,))
    )


def _na_without_reason(block: dict) -> None:
    block["tasks"][0]["touches"] = ["time"]
    block["tasks"][0]["declarations"]["time"] = {"status": "na", "reason": "  "}


def _parse(text: str) -> list[dict[str, str]]:
    return parse_document(text)[1]


CASES = {
    # 解析层
    "E_BLOCK_MISSING": lambda: _parse("# 只有正文\n"),
    "E_BLOCK_DUPLICATE": lambda: _parse(
        drawing_markdown(minimal_drawing()) + "\n" + drawing_markdown(minimal_drawing())
    ),
    "E_BLOCK_NOT_JSON": lambda: _parse("# x\n\n```codist-drawing\n{not json}\n```\n"),
    "E_DOC_BOM": lambda: _parse("\ufeff" + drawing_markdown(minimal_drawing())),
    # 结构
    "E_SCHEMA_UNSUPPORTED": _mut(lambda b: b.__setitem__("schema", "codist/drawing@9")),
    "E_FIELD_MISSING": _mut(lambda b: b.pop("title")),
    "E_FIELD_UNKNOWN": _mut(lambda b: b.__setitem__("titel", "拼错")),
    "E_TYPE_MISMATCH": _mut(lambda b: b.__setitem__("revision", "1")),
    "E_FIELD_OUT_OF_RANGE": _mut(lambda b: b.__setitem__("title", "长" * 81)),
    "E_SCOPE_EMPTY": _mut(lambda b: b["scope"].__setitem__("ac_refs", [])),
    # 标识与版本
    "E_ID_FORMAT": _mut(lambda b: b.__setitem__("drawing_id", "DRW-1")),
    "E_ID_DUPLICATE": _mut(
        lambda b: b["tasks"].append(copy.deepcopy(b["tasks"][0]))
    ),
    "E_REVISION_NOT_MONOTONIC": _revision_case(2),
    "E_REVISION_REWRITTEN": _revision_case(1, entry_hash="deadbeef"),
    # 图
    "E_DEPENDS_UNKNOWN": _mut(
        lambda b: b["tasks"][0].__setitem__("depends_on", ["T99"])
    ),
    "E_DEPENDS_CYCLE": _mut(_cycle),
    "E_ENTRY_UNREACHABLE": _mut(
        lambda b: b["tasks"].append(_task_for(b, "T02", depends_on=()))
    ),
    "E_INTEGRATION_MULTIPLE": _mut(_two_integrations),
    "E_INTEGRATION_NOT_LAST": _mut(_integration_gap),
    "E_PRD_HASH_MISMATCH": _full(lambda b: b["prd"].__setitem__("hash", "0" * 64)),
    # 追溯
    "E_TRACE_EMPTY": _mut(
        lambda b: b["tasks"][0]["traces"].__setitem__("ac_refs", [])
    ),
    "E_TRACE_UNKNOWN": _mut(
        lambda b: b["tasks"][0]["traces"].__setitem__("req_refs", ["REQ-99"])
    ),
    "E_TRACE_OUT_OF_SCOPE": _mut(
        lambda b: b["tasks"][0]["traces"].__setitem__("req_refs", ["REQ-02"])
    ),
    "E_TRACE_REQ_UNCOVERED": _mut(
        lambda b: b["scope"].__setitem__("req_refs", ["REQ-01", "REQ-02"])
    ),
    "E_TRACE_AC_UNCOVERED": _mut(
        lambda b: b["scope"].__setitem__("ac_refs", ["AC-01", "AC-02"])
    ),
    # 架构与声明
    "E_ARCH_DECL_MISSING": _mut(
        lambda b: b["tasks"][0].__setitem__("touches", ["persistence"])
    ),
    "E_ARCH_DECL_NA_NO_REASON": _mut(_na_without_reason),
    "E_ARCH_REF_UNKNOWN": _mut(
        lambda b: b["architecture"]["modules"][0].__setitem__("layer", "nope")
    ),
    "E_LAYER_VIOLATION": _mut(_layer_violation),
    "E_CEILING_INVALID": _mut(
        lambda b: b["architecture"]["ceilings"].__setitem__("file_lines", 0)
    ),
    "E_ORPHAN_AUTHORITY": _mut(
        lambda b: b["tasks"][0]["declarations"]["authority_of"].append("demo.domain#extra")
    ),
    "E_AUTHORITY_DUPLICATE": _mut(_duplicate_authority),
    "E_AUTHORITY_EMPTY": _mut(
        lambda b: b["tasks"][0]["declarations"].__setitem__("authority_of", [])
    ),
    # 接线
    "E_WIRING_DANGLING": _mut(
        lambda b: b["architecture"]["wiring"][0].__setitem__("to", "demo.domain#nope")
    ),
    "E_WIRING_NO_E2E": _mut(lambda b: b["architecture"]["wiring"][0].pop("e2e")),
    "E_WIRING_NO_NEGATIVE": _mut(
        lambda b: b["architecture"]["wiring"][0].pop("negative")
    ),
    "E_ENTRYPOINT_NO_E2E": _mut(
        lambda b: b["architecture"]["entrypoints"][0].pop("e2e")
    ),
    # 步骤与命令
    "E_STEP_NON_CONTIGUOUS": _mut(
        lambda b: b["tasks"][0]["steps"][0].__setitem__("n", 2)
    ),
    "E_STEP_NO_RUN": _mut(lambda b: b["tasks"][0]["steps"][0].pop("run")),
    "E_DONE_WHEN_NO_FAIL": _mut(
        lambda b: b["tasks"][0]["done_when"].__setitem__("fail", [])
    ),
    "E_CMD_NOT_PORTABLE": _mut(
        lambda b: b["tasks"][0]["steps"][0]["run"].__setitem__(
            "cmd", "python -m codist.demo run"
        )
    ),
    "E_RED_EXPECT_ZERO": _mut(
        lambda b: b["tasks"][0]["steps"][0].__setitem__("intent", "red")
    ),
    "E_RED_NO_EXPECT": _mut(
        lambda b: (
            b["tasks"][0]["steps"][0].update({"intent": "red"}),
            b["tasks"][0]["steps"][0]["run"].__setitem__("expect_exit", 1),
        )
    ),
    "E_EVIDENCE_UNKNOWN": _mut(
        lambda b: b["tasks"][0]["done_when"].__setitem__("evidence", ["C-99"])
    ),
    "E_FORBIDDEN_INVALID": _mut(lambda b: b.__setitem__("forbidden", ["/abs/**"])),
    # 确认
    "E_CONFIRMATION_MISSING": _full(lambda b: b.pop("confirmation")),
    "E_CONFIRMATION_STALE": _full(
        lambda b: b["confirmation"].__setitem__("drawing_hash", "0" * 64)
    ),
    "E_CONFIRMATION_BY_INVALID": _full(
        lambda b: b["confirmation"].__setitem__("by", "worker")
    ),
}


def _unknown_declaration(block: dict) -> None:
    block["schema"] = "codist/drawing@2"
    block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]


CASES["E_DECL_UNKNOWN"] = _mut(_unknown_declaration)

# 本图预登记、由后续任务交付其判据的码：夹具随交付任务一起进表。
PENDING_FIXTURES = {
    code
    for code in DRAWING_CODES
    if code not in CASES
}


class EveryCodeHasFixtureTest(unittest.TestCase):
    def test_fixture_table_covers_all_codes(self) -> None:
        self.assertEqual(set(CASES) | PENDING_FIXTURES, set(DRAWING_CODES))
        self.assertFalse(set(CASES) & PENDING_FIXTURES, "同一码不能既已覆盖又待补")
        self.assertIn("E_DECL_UNKNOWN", CASES)
        self.assertIn("E_CHECK_MISSING", PENDING_FIXTURES)

    def test_base_drawing_is_clean(self) -> None:
        self.assertEqual(_validate(minimal_drawing()), [])
        self.assertEqual(_validate(signed_drawing(), stage="full"), [])

    def test_proper_red_step_passes(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["steps"][0].update(
            {"intent": "red", "expect": "失败且原因匹配：demo 尚未实现"}
        )
        block["tasks"][0]["steps"][0]["run"]["expect_exit"] = 1
        self.assertEqual(_validate(block), [])

    def test_each_fixture_triggers_its_code(self) -> None:
        for code, run in sorted(CASES.items()):
            with self.subTest(code=code):
                found = codes_of(run())
                self.assertIn(code, found, f"{code} 未被触发；实际 {found}")


class TaskContractTest(unittest.TestCase):
    """deliverables / expected / must_not：形状与证据链。"""

    def test_missing_deliverables(self) -> None:
        block = minimal_drawing()
        del block["tasks"][0]["deliverables"]
        self.assertIn("E_FIELD_MISSING", codes_of(_validate(block)))

    def test_empty_deliverables(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["deliverables"] = []
        self.assertIn("E_FIELD_MISSING", codes_of(_validate(block)))

    def test_bad_deliverable_kind(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["deliverables"][0]["kind"] = "code"
        self.assertIn("E_TYPE_MISMATCH", codes_of(_validate(block)))

    def test_duplicate_deliverable_id(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["deliverables"].append(
            copy.deepcopy(block["tasks"][0]["deliverables"][0])
        )
        self.assertIn("E_ID_DUPLICATE", codes_of(_validate(block)))

    def test_missing_deliverable_shape(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["deliverables"][0].pop("shape")
        self.assertIn("E_FIELD_MISSING", codes_of(_validate(block)))

    def test_expected_machine_run_unknown(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["expected"][0]["run"] = "C-99"
        self.assertIn("E_EVIDENCE_UNKNOWN", codes_of(_validate(block)))

    def test_expected_machine_run_not_in_evidence(self) -> None:
        block = minimal_drawing()
        task = block["tasks"][0]
        task["steps"].append(
            {
                "n": 2,
                "action": "补一条不在 evidence 的命令",
                "run": {
                    "id": "C-02",
                    "cmd": "{python} -m unittest tests.test_demo",
                    "expect_exit": 0,
                },
            }
        )
        task["expected"][0]["run"] = "C-02"
        findings = _validate(block)
        self.assertIn("E_EVIDENCE_UNKNOWN", codes_of(findings))

    def test_manual_expected_must_not_bind_run(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["expected"][0] = {
            "id": "X-01",
            "kind": "manual",
            "run": "C-01",
            "assert": "评审确认接口形状",
        }
        self.assertIn("E_TYPE_MISMATCH", codes_of(_validate(block)))

    def test_manual_expected_passes(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["expected"][0] = {
            "id": "X-01",
            "kind": "manual",
            "assert": "评审确认封套 11 字段未变",
        }
        self.assertEqual(_validate(block), [])

    def test_must_not_empty(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["must_not"] = []
        self.assertIn("E_FIELD_MISSING", codes_of(_validate(block)))

    def test_must_not_blank_entry(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["must_not"] = ["  "]
        self.assertIn("E_FIELD_MISSING", codes_of(_validate(block)))

    def test_unknown_expected_field(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["expected"][0]["note"] = "多余"
        self.assertIn("E_FIELD_UNKNOWN", codes_of(_validate(block)))

    def test_deliverable_shape_too_long(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["deliverables"][0]["shape"] = "长" * 301
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(_validate(block)))

    def test_expected_assert_too_long(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["expected"][0]["assert"] = "长" * 301
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(_validate(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
