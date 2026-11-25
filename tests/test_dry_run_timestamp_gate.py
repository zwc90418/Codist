"""DRW-0027 T03 / REQ-171 / AC-197 c2: 首次注册干跑 at 不得晚于注册时刻。"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import dispatch, dry_run
from codist.drawing_parse import parse_document
from codist.drawing_relations import check_relations
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]
RELATIONS_FIXTURE = ROOT / "tests" / "fixtures" / "relations" / "baseline-with-mustnot.md"
DRY_RUN_FIXTURES = ROOT / "tests" / "fixtures" / "worker" / "dry-run"
CHANNEL_FIXTURE = ROOT / "tests" / "fixtures" / "worker" / "channels" / "local.json"
REG_AT = "2026-11-05T00:00:00.000Z"


def _signed_block(at: str = REG_AT) -> dict:
    block, errors = parse_document(RELATIONS_FIXTURE.read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    result = copy.deepcopy(block)
    result["drawing_id"] = "DRW-9971"
    result["revision"] = 1
    result.pop("confirmation", None)
    result["confirmation"] = {"by": "operator", "at": at, "drawing_hash": drawing_hash(result)}
    return result


def _write_repo_drawing(root: Path, block: dict) -> None:
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# repo drawing\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")


def _write_dry_run(root: Path, block: dict, header: str, body: str = "# 干跑结论：无缺口\n") -> None:
    path = root / "dispatch" / str(block["drawing_id"]) / "dry-run.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + body, encoding="utf-8")


def _write_registry(root: Path, block: dict) -> None:
    path = root / "drawings" / "REGISTRY.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"drawing_id": block["drawing_id"], "revision": block["revision"], "drawing_hash": drawing_hash(block)}
    path.write_text(json.dumps({"schema": "codist/drawing-registry@1", "entries": [entry]}), encoding="utf-8")


def _check_findings(block: dict, root: Path, **kwargs: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_relations(block, findings, root, **kwargs)
    return findings


def _dry_run_findings(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    return [item for item in findings if item["code"].startswith("E_DRY_RUN_")]


class DryRunTimestampGate(unittest.TestCase):
    def _assert_blocked(self, findings: list[dict[str, str]], code: str = "E_DRY_RUN_OPEN") -> None:
        ok = any(item["code"] == code and item["severity"] == "block" for item in findings)
        self.assertTrue(ok, findings)

    def test_dry_run_at_after_registration_is_blocked(self) -> None:
        block = _signed_block(at="2026-11-05T00:00:00.0000000Z")
        digest = drawing_hash(block)
        cases = (
            ("one_second_later_utc", f"drawing_hash: {digest}\nat: 2026-11-05T00:00:01Z\n"),
            ("one_day_later_utc", f"drawing_hash: {digest}\nat: 2026-11-06T00:00:00Z\n"),
            ("cross_tz_plus_08_late", f"drawing_hash: {digest}\nat: 2026-11-05T08:00:01+08:00\n"),
            ("cross_tz_minus_05_late", f"drawing_hash: {digest}\nat: 2026-11-04T19:00:01-05:00\n"),
            ("sub_microsecond_late", f"drawing_hash: {digest}\nat: 2026-11-05T00:00:00.0000001Z\n"),
            ("comma_fraction_late", f"drawing_hash: {digest}\nat: 2026-11-05T00:00:00,1Z\n"),
            ("year_9999_boundary_late", f"drawing_hash: {digest}\nat: 9999-12-31T23:59:59-01:00\n"),
            ("mixed_early_and_late_at", f"drawing_hash: {digest}\nat: 2026-11-04T23:00:00Z\nat: 2026-11-05T00:00:01Z\n"),
        )
        for label, header in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                _write_repo_drawing(root, block)
                _write_dry_run(root, block, header)
                self._assert_blocked(_check_findings(block, root))

    def test_dry_run_at_before_or_equal_registration_passes(self) -> None:
        block = _signed_block(at=REG_AT)
        digest = drawing_hash(block)
        cases = (
            ("equal_utc", "2026-11-05T00:00:00Z"),
            ("equal_sub_microsecond_zeros", "2026-11-05T00:00:00.0000000Z"),
            ("equal_comma_fraction", "2026-11-05T00:00:00,0Z"),
            ("equal_cross_tz_plus_08", "2026-11-05T08:00:00+08:00"),
            ("equal_cross_tz_minus_05", "2026-11-04T19:00:00-05:00"),
            ("earlier_one_second", "2026-11-04T23:59:59Z"),
            ("earlier_cross_tz", "2026-11-05T07:59:59+08:00"),
            ("year_0001_boundary_early", "0001-01-01T00:00:00+01:00"),
        )
        for label, dry_at in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                _write_repo_drawing(root, block)
                _write_dry_run(root, block, f"drawing_hash: {digest}\nat: {dry_at}\n")
                self.assertEqual(_dry_run_findings(_check_findings(block, root)), [])

    def test_explicit_now_and_invalid_confirmation_at_fail_closed(self) -> None:
        block = _signed_block(at="2026-11-10T00:00:00Z")
        unsigned = copy.deepcopy(block)
        unsigned.pop("confirmation", None)
        bad_ts = ("", "2026-11-05T00:00:00", "2026-11-05X00:00:00Z",
                  "2026-11-05T01:00:00+00:60", "2026-11-05T00:00:00.\uff11Z", "not-a-timestamp")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_repo_drawing(root, block)
            _write_dry_run(root, block, f"drawing_hash: {drawing_hash(block)}\nat: 2026-11-05T00:00:01Z\n")
            self._assert_blocked(_check_findings(block, root, now=REG_AT))
            self.assertEqual(_dry_run_findings(_check_findings(block, root, now="2026-11-05T08:00:01+08:00")), [])
            _write_repo_drawing(root, unsigned)
            _write_dry_run(root, unsigned, f"drawing_hash: {drawing_hash(unsigned)}\nat: 2026-11-05T00:00:01Z\n")
            self._assert_blocked(_check_findings(unsigned, root, now=REG_AT))
            for bad_now in bad_ts:
                with self.subTest(now=bad_now), self.assertRaises(ValueError):
                    check_relations(block, [], root, now=bad_now)
            for bad_conf_at in bad_ts[:5]:
                with self.subTest(confirmation_at=bad_conf_at):
                    bad_block = _signed_block(at=bad_conf_at)
                    _write_repo_drawing(root, bad_block)
                    _write_dry_run(root, bad_block, f"drawing_hash: {drawing_hash(bad_block)}\nat: 2026-11-06T00:00:00Z\n")
                    self._assert_blocked(_check_findings(bad_block, root))

    def test_valid_at_with_wrong_hash_and_legacy_gates_unchanged(self) -> None:
        block = _signed_block(at=REG_AT)
        digest = drawing_hash(block)
        wrong_hash = ("0" if digest[0] != "0" else "1") + digest[1:]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_repo_drawing(root, block)
            self._assert_blocked(_check_findings(block, root), "E_DRY_RUN_MISSING")
            _write_dry_run(root, block, f"drawing_hash: {wrong_hash}\nat: 2026-11-04T23:00:00Z\n")
            self._assert_blocked(_check_findings(block, root))
            for bad_hdr in (f"drawing_hash: {digest}\n", f"drawing_hash: {digest}\nat: 2026-11-04T23:00:00\n",
                            f"drawing_hash: {digest}\nat: 2026-11-04X23:00:00Z\n",
                            f"drawing_hash: {digest}\nat: 2026-11-05T01:00:00+00:60\n",
                            f"drawing_hash: {digest}\nat: 2026-11-05T00:00:00.\uff11Z\n"):
                _write_dry_run(root, block, bad_hdr)
                self._assert_blocked(_check_findings(block, root))
            _write_dry_run(root, block, f"drawing_hash: {digest}\nat: 2026-11-04T23:00:00Z\n",
                           "# 干跑\n\n## 缺口\n\n1. open gap\n\n## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 未处置 |\n")
            self._assert_blocked(_check_findings(block, root))
            _write_registry(root, block)
            _write_dry_run(root, block, f"drawing_hash: {digest}\nat: 2026-11-09T00:00:00Z\n")
            self.assertEqual(_dry_run_findings(_check_findings(block, root)), [])

    def test_dry_run_runner_late_after_registration_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "drawings").mkdir()
            (root / "worker").mkdir()
            drawing_file = root / "drawings" / "DRW-9910.md"
            shutil.copyfile(DRY_RUN_FIXTURES / "drawing.md", drawing_file)
            shutil.copyfile(DRY_RUN_FIXTURES / "prompt.md", root / "prompt.md")
            shutil.copyfile(CHANNEL_FIXTURE, root / "worker" / "default.json")

            def make_spec(dispatch_id: str, *, readonly: bool = True) -> dispatch.DispatchSpec:
                return dispatch.parse_spec({
                    "schema": dispatch.SCHEMA, "dispatch_id": dispatch_id, "kind": "worker",
                    "target": "DRW-9910/T01", "timeout_s": 30, "prompt": {"path": "prompt.md"},
                    "runner": {"channel": "local", "vendor": "offline", "model": "dry-run-fixture", "readonly": readonly},
                    "worker_type": "code", "artifact_kind": "drawing", "stage": "drawing",
                    "drawing_id": "DRW-9910", "drawing_revision": 1,
                }, root)

            runner = lambda spec, ws: dispatch.RawResult(0, json.dumps({"gaps": []}))
            with self.assertRaises(dry_run.DryRunError) as cap_err:
                dry_run.run(root, make_spec("D-cap", readonly=False), at=REG_AT, runner=runner)
            self.assertEqual(cap_err.exception.code, "E_CAPABILITY")

            reg_block, findings = parse_document(drawing_file.read_text(encoding="utf-8"))
            assert reg_block is not None and not findings, findings
            payload = {"drawing_id": "DRW-9910", "revision": 1, "drawing_hash": drawing_hash(reg_block),
                       "json_hash": "b" * 64, "prd": {"id": "PRD-fixture", "rev": 1, "hash": "c" * 64},
                       "task_ids": ["T01", "T02"]}
            Ledger(root).append("drawing.validated", {"role": "validator", "id": "dry-run-fixture"},
                                {"kind": "drawing", "id": "DRW-9910"}, payload, at=REG_AT)
            with self.assertRaises(dry_run.DryRunError) as late_err:
                dry_run.run(root, make_spec("D-late"), at="2026-11-05T00:00:01Z", runner=runner)
            self.assertEqual(late_err.exception.code, "E_DRY_RUN_LATE")
            self.assertFalse((root / "dispatch" / "DRW-9910" / "dry-run.md").exists())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
