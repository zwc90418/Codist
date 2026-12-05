"""``codist/drawing@6`` 的 ARCH pin 门与 ``@5`` 只读兼容（REQ-82 / AC-101）。

覆盖：

- 结构：``@6`` 必填 ``architecture.arch``；``@5`` 出现 ``arch`` 仍按未定义字段拒；
  pin 形状（``ARCH-xxxx`` / 正整数 revision / 64 位小写 hash）；
- 语义：真实 ``ARCH-0001`` 正文的三方 hash 正例；缺 pin、未注册 ARCH、错 hash、
  正文被改、stale、未知模块/层全部 block；``@5`` 不跑 pin；
- 接缝：``run_checks`` / ``audit`` 对 ``@6`` 真的跑 pin，对 ``@5`` 不跑；
- ``prd_revision scan`` 只读报告 pin 过期，不写盘。
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist.code_registry import KNOWN_REJECT_CODES
from codist import arch_impact, drawing_audit, prd_revision
from codist.canonical import content_hash, prd_hash
from codist.drawing import validate_machine
from codist.drawing_arch_pin import _reviewed_drawing_bytes, arch_hash, check_arch_pin
from codist.drawing_checks import run_checks
from codist.drawing_registry import artifact_document
from codist.drawing_schema import check_structure
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger

from tests import arch_support
from tests.drawing_support import drawing_markdown, minimal_drawing
from tests.support import ROOT, codes_of, sample_block, sample_markdown
from tests.registration_support import fixture_append


REAL_ARCH = arch_support.load_arch(ROOT / "arch" / "ARCH-0001.md")
REAL_HASH = content_hash({key: value for key, value in REAL_ARCH.items() if key != "confirmation"})
REAL_REVISION = REAL_ARCH["revision"]


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def pin_block(
    *,
    arch_id: str = arch_support.TEST_ARCH_ID,
    revision: int = arch_support.TEST_ARCH_REVISION,
    digest: str = arch_support.TEST_ARCH_HASH,
    modules: tuple[str, ...] = ("demo.domain", "demo.cli"),
    layers: tuple[str, ...] = ("domain", "io", "cli"),
    module_layer: str = "domain",
) -> dict:
    block = minimal_drawing(sample_block(), schema="codist/drawing@6")
    block["architecture"]["arch"] = {
        "arch_id": arch_id,
        "revision": revision,
        "hash": digest,
    }
    block["architecture"]["layers"] = [
        {"id": layer, "may_depend_on": [], "must_not_depend_on": []} for layer in layers
    ]
    block["architecture"]["modules"] = [
        {
            "id": module,
            "layer": module_layer,
            "path_prefix": "src/codist/demo",
            "responsibility": "夹具",
            "change_reason": "夹具",
        }
        for module in modules
    ]
    return block


def real_pin_block() -> dict:
    """真实 ``ARCH-0001`` 正例：模块/层都取自 ARCH 正文。"""
    block = minimal_drawing(sample_block(), schema="codist/drawing@6")
    block["architecture"]["arch"] = {
        "arch_id": REAL_ARCH["arch_id"],
        "revision": REAL_REVISION,
        "hash": REAL_HASH,
    }
    block["architecture"]["layers"] = [
        {"id": layer["id"], "may_depend_on": [], "must_not_depend_on": []}
        for layer in REAL_ARCH["layers"]
    ]
    block["architecture"]["modules"] = [
        {
            "id": "canonical",
            "layer": "domain",
            "path_prefix": "src/codist/canonical.py",
            "responsibility": "夹具",
            "change_reason": "夹具",
        }
    ]
    return block


def events_of(root: Path) -> list[dict]:
    return Ledger(root).verified_events()


def _scan_arch_body(revision: int) -> dict:
    body = copy.deepcopy(arch_support.TEST_ARCH_BLOCK)
    body["revision"] = revision
    body["title"] = f"{body['title']} rev{revision}"
    return body


class _PinRoot(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)


class SchemaGateTest(unittest.TestCase):
    def test_at6_requires_arch(self) -> None:
        block = minimal_drawing(sample_block(), schema="codist/drawing@6")
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertIn("E_FIELD_MISSING", codes(findings))
        self.assertTrue(any(item["path"] == "/architecture/arch" for item in findings))

    def test_at5_rejects_arch_as_unknown_field(self) -> None:
        block = pin_block()
        block["schema"] = "codist/drawing@5"
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertIn("E_FIELD_UNKNOWN", codes(findings))
        self.assertTrue(any(item["path"] == "/architecture/arch" for item in findings))

    def test_pin_shape_is_checked(self) -> None:
        block = pin_block(arch_id="ARCH-1", revision=0, digest="A" * 64)
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        found = codes(findings)
        self.assertIn("E_ID_FORMAT", found)
        self.assertIn("E_FIELD_OUT_OF_RANGE", found)
        self.assertTrue(any(item["path"] == "/architecture/arch/hash" for item in findings))

    def test_artifact_keeps_the_arch_pin(self) -> None:
        block = pin_block()
        self.assertEqual(
            artifact_document(block)["architecture"]["arch"],
            block["architecture"]["arch"],
        )


class ReviewInputTest(_PinRoot):
    def test_review_bytes_preserve_crlf(self) -> None:
        block = minimal_drawing(sample_block(), schema="codist/drawing@6")
        path = self.root / "drawings" / f"{block['drawing_id']}.md"
        path.parent.mkdir(parents=True)
        raw = drawing_markdown(block).replace("\n", "\r\n").encode("utf-8")
        path.write_bytes(raw)
        self.assertEqual(
            _reviewed_drawing_bytes(
                block, path, block["drawing_id"], block["revision"]
            ),
            raw,
        )


class PinGateTest(_PinRoot):
    def test_real_arch_three_way_passes(self) -> None:
        arch_support.install(self.root, REAL_ARCH)
        block = real_pin_block()
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(findings, [])

    def test_unregistered_arch_is_unknown(self) -> None:
        arch_support.install(self.root, REAL_ARCH)
        block = pin_block(arch_id="ARCH-9999")
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(codes(findings), ["E_ARCH_PIN_UNKNOWN"])

    def test_unregistered_revision_is_unknown(self) -> None:
        arch_support.install(self.root, REAL_ARCH)
        block = pin_block(
            arch_id=REAL_ARCH["arch_id"],
            revision=REAL_REVISION + 1,
            digest=REAL_HASH,
        )
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(codes(findings), ["E_ARCH_PIN_UNKNOWN"])

    def test_wrong_pin_hash_is_refused(self) -> None:
        arch_support.install(self.root, REAL_ARCH)
        block = pin_block(
            arch_id=REAL_ARCH["arch_id"], revision=REAL_REVISION, digest="0" * 64
        )
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertIn("E_ARCH_PIN_HASH", codes(findings))

    def test_tampered_arch_body_is_refused(self) -> None:
        arch_support.install(self.root, REAL_ARCH)
        path = self.root / "arch" / f"{REAL_ARCH['arch_id']}.md"
        tampered = copy.deepcopy(REAL_ARCH)
        tampered["title"] = tampered["title"] + "（被改）"
        path.write_text(arch_support.arch_markdown(tampered), encoding="utf-8")
        block = pin_block(
            arch_id=REAL_ARCH["arch_id"], revision=REAL_REVISION, digest=REAL_HASH
        )
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertIn("E_ARCH_PIN_HASH", codes(findings))

    def test_event_without_arch_hash_is_refused(self) -> None:
        """同一版本混入一条缺 ``arch_hash`` 的事件：不许只取合法那条就放行。"""
        arch_support.install(self.root, REAL_ARCH)
        # 账本封套现在直接拒这种事件（ledger_core.validate_payload）……
        with self.assertRaises(LedgerError):
            fixture_append(Ledger(self.root),
                "arch.registered",
                {"role": "validator", "id": "codist.arch"},
                {"kind": "arch", "id": REAL_ARCH["arch_id"], "rev": REAL_REVISION},
                {"arch_id": REAL_ARCH["arch_id"], "revision": REAL_REVISION},
            )
        # ……pin 门对"读到的历史事件"同样不许只取合法那条（纵深防御）。
        events = events_of(self.root) + [{
            "type": "arch.registered",
            "seq": 999,
            "payload": {"arch_id": REAL_ARCH["arch_id"], "revision": REAL_REVISION},
        }]
        block = pin_block(
            arch_id=REAL_ARCH["arch_id"], revision=REAL_REVISION, digest=REAL_HASH
        )
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events)
        self.assertEqual(codes(findings), ["E_ARCH_PIN_HASH"])

    def test_stale_pin_is_blocked(self) -> None:
        arch_support.install(self.root)
        revision2 = copy.deepcopy(arch_support.TEST_ARCH_BLOCK)
        revision2["revision"] = 2
        revision2["title"] = revision2["title"] + " rev2"
        arch_support.install(self.root, revision2)
        block = pin_block(revision=1, digest=arch_support.TEST_ARCH_HASH)
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(codes(findings), ["E_ARCH_STALE"])

    def test_unknown_module_is_blocked(self) -> None:
        arch_support.install(self.root)
        block = pin_block(modules=("demo.domain", "not.in.arch"))
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(codes(findings), ["E_ARCH_MODULE_UNKNOWN"])

    def test_unknown_layer_is_blocked(self) -> None:
        arch_support.install(self.root)
        block = pin_block(modules=("demo.domain",), module_layer="ui")
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=events_of(self.root))
        self.assertEqual(codes(findings), ["E_ARCH_LAYER_UNKNOWN"])

    def test_at5_without_pin_is_not_judged(self) -> None:
        block = minimal_drawing(sample_block(), schema="codist/drawing@5")
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=[])
        self.assertEqual(findings, [])


class IntegrationTest(_PinRoot):
    def test_run_checks_runs_pin_gate_for_at6(self) -> None:
        arch_support.install(self.root)
        good = pin_block()
        findings: list[dict[str, str]] = []
        run_checks(
            good,
            sample_block(),
            findings,
            known_codes=KNOWN_REJECT_CODES,
            ledger_events=events_of(self.root),
            root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertFalse([code for code in codes(findings) if code.startswith("E_ARCH_")])

        bad = pin_block(digest="0" * 64)
        bad_findings: list[dict[str, str]] = []
        run_checks(
            bad,
            sample_block(),
            bad_findings,
            known_codes=KNOWN_REJECT_CODES,
            ledger_events=events_of(self.root),
            root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_ARCH_PIN_HASH", codes(bad_findings))

    def test_validate_machine_list_runs_pin_gate(self) -> None:
        arch_support.install(self.root)
        block = pin_block(digest="0" * 64)
        findings = validate_machine(
            block,
            stage="list",
            prd_block=sample_block(),
            ledger_events=events_of(self.root),
            root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_ARCH_PIN_HASH", codes(findings))

    def test_audit_at6_reports_stale_pin(self) -> None:
        arch_support.install(self.root)
        revision2 = copy.deepcopy(arch_support.TEST_ARCH_BLOCK)
        revision2["revision"] = 2
        revision2["title"] = revision2["title"] + " rev2"
        arch_support.install(self.root, revision2)
        block = pin_block(revision=1, digest=arch_support.TEST_ARCH_HASH)
        findings: list[dict[str, str]] = []
        drawing_audit.audit_block(
            block,
            sample_block(),
            known_codes=KNOWN_REJECT_CODES,
            findings=findings,
            prd_events=events_of(self.root),
            root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_ARCH_STALE", codes(findings))

    def test_registered_drawings_stay_clean(self) -> None:
        for name in ("arch", "docs", "drawings", "ledger", "prd", "src", "tests"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("__pycache__"))
        registered = arch_impact.registered_arch(events_of(self.root), "ARCH-0001")
        snapshot = registered[max(registered)]["snapshot"]["path"]
        shutil.copyfile(self.root / snapshot, self.root / "arch/ARCH-0001.md")
        expected_schema = {
            # A① 修复轮把 DRW-0001（rev30）与 DRW-0003（rev17）迁到 @7；
            # 这条断言跟当前注册事实走，不是放宽。
            "DRW-0001": "codist/drawing@7",
            "DRW-0002": "codist/drawing@7",
            "DRW-0003": "codist/drawing@7",
            "DRW-0004": "codist/drawing@7",
            # A②-1（2026-11-19）把 DRW-0008 rev5 从 @5 迁到 @7 并重钉 ARCH rev20；断言跟注册事实走。
            "DRW-0008": "codist/drawing@7",
            # A②-1（2026-11-18）把 DRW-0009 rev3 从 @4 迁到 @7；这条断言跟注册事实走。
            "DRW-0009": "codist/drawing@7",
        }
        for drawing_id in (
            "DRW-0001", "DRW-0002", "DRW-0003", "DRW-0004", "DRW-0005",
            "DRW-0007", "DRW-0008", "DRW-0009", "DRW-0010",
        ):
            with self.subTest(drawing=drawing_id):
                report = drawing_audit.audit_drawing(self.root, drawing_id, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
                self.assertEqual(
                    [item for item in report["findings"] if item.get("severity") != "warn"], []
                )
                self.assertEqual(
                    report["as_if_schema"],
                    expected_schema.get(drawing_id, "codist/drawing@5"),
                )


class ArchStaleScanTest(_PinRoot):
    def _write_scan_root(self, *, pin_revision: int, latest_revision: int) -> None:
        block = pin_block(
            revision=pin_revision,
            digest=arch_hash(_scan_arch_body(pin_revision)),
            modules=("demo.domain", "demo.cli"),
        )
        (self.root / "drawings").mkdir()
        (self.root / "drawings" / "DRW-9001.md").write_text(
            drawing_markdown(block), encoding="utf-8"
        )
        (self.root / "prd").mkdir()
        (self.root / "prd" / "PRD-0001.md").write_text(
            sample_markdown(sample_block()), encoding="utf-8"
        )
        # 该版本已经被这张图钉住（图在 registry 里精确命中），评审门按“历史覆盖”跳过。
        (self.root / "drawings" / "REGISTRY.json").write_text(
            json.dumps({
                "schema": "codist/drawing-registry@1",
                "entries": [{
                    "drawing_id": block["drawing_id"],
                    "revision": block["revision"],
                    "drawing_hash": content_hash({
                        key: value for key, value in block.items()
                        if key != "confirmation"
                    }),
                }],
            }),
            encoding="utf-8",
        )
        (self.root / "docs").mkdir()
        (self.root / "docs" / "plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": "M1", "after": []}]}),
            encoding="utf-8",
        )
        (self.root / "prd" / "REGISTRY.json").write_text(
            json.dumps({
                "schema": "codist/prd-registry@1",
                "entries": [{
                    "prd_id": "PRD-0001",
                    "revision": 1,
                    "prd_hash": prd_hash(sample_block()),
                }],
            }),
            encoding="utf-8",
        )
        for revision in range(1, latest_revision + 1):
            arch_support.install(self.root, _scan_arch_body(revision))

    def test_scan_reports_stale_arch_pin_without_writing(self) -> None:
        self._write_scan_root(pin_revision=1, latest_revision=2)
        before = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file()
        }
        findings = prd_revision.scan_findings(self.root)
        after = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file()
        }
        self.assertEqual(before, after, "scan 必须只读")
        self.assertEqual(codes(findings), ["E_ARCH_STALE"])

    def test_scan_is_clean_when_pin_is_latest(self) -> None:
        self._write_scan_root(pin_revision=2, latest_revision=2)
        self.assertEqual(prd_revision.scan_findings(self.root), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
