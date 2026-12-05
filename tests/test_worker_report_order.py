"""Regression tests for DRW-0034/T01: order eligible @2 code reports by publication order."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from codist import review_schema, worker


DISPATCH_ID = "D-order-0034"
TARGET = "DRW-0034/T01"


def _make_report(
    *,
    dispatch_id: str = DISPATCH_ID,
    target: str = TARGET,
    at: str = "2026-11-27T18:00:00+08:00",
    bundle_sha: str = "a" * 64,
    schema: str = review_schema.SCHEMA,
    report_type: str = "code",
    round_num: int | None = None,
) -> dict:
    lenses: dict[str, object] = {"dispatch_id": dispatch_id}
    if round_num is not None:
        lenses["round"] = round_num
    return {
        "schema": schema,
        "type": report_type,
        "at": at,
        "input": {
            "artifact": {
                "kind": "code",
                "id": target,
                "rev": 1,
                "sha256": bundle_sha,
            }
        },
        "rubric": {
            "lenses": lenses,
        },
        "findings": [],
        "conclusion": "pass",
    }


def _write_json(root: Path, relative: str, payload: object) -> bytes:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, sort_keys=True).encode("utf-8")
    path.write_bytes(raw)
    return raw


def _make_run(root: Path, *, dispatch_id: str = DISPATCH_ID, target: str = TARGET) -> SimpleNamespace:
    run_dir = root / "run" / "workers" / "run-order-test"
    run_dir.mkdir(parents=True, exist_ok=True)
    return SimpleNamespace(
        root=root,
        run_dir=run_dir,
        dispatch_id=dispatch_id,
        route={"target": target},
        gates=(),
    )


class ReportOrder(unittest.TestCase):
    def _fresh_root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def test_latest_round_wins(self):
        root = self._fresh_root()
        stale_sha, fresh_sha = "1" * 64, "2" * 64
        _write_json(
            root,
            f"reviews/{DISPATCH_ID}.json",
            _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha=stale_sha),
        )
        r2_raw = _write_json(
            root,
            f"reviews/{DISPATCH_ID}-r2.json",
            _make_report(at="2026-11-27T18:05:00+08:00", bundle_sha=fresh_sha),
        )
        run = _make_run(root)

        matched = worker._round_report(run)
        self.assertIsNotNone(matched)
        path, raw, report = matched
        self.assertEqual(path, f"reviews/{DISPATCH_ID}-r2.json")
        self.assertEqual(raw, r2_raw)
        self.assertEqual(report["input"]["artifact"]["sha256"], fresh_sha)

        # Cross-timezone comparison uses exact UTC instant: 10:06:00Z == 18:06:00+08:00 > 18:05:00+08:00.
        r3_sha = "3" * 64
        r3_raw = _write_json(
            root,
            f"reviews/{DISPATCH_ID}-r3.json",
            _make_report(at="2026-11-27T10:06:00Z", bundle_sha=r3_sha),
        )
        matched_r3 = worker._round_report(run)
        self.assertIsNotNone(matched_r3)
        self.assertEqual(matched_r3[0], f"reviews/{DISPATCH_ID}-r3.json")
        self.assertEqual(matched_r3[1], r3_raw)
        self.assertEqual(matched_r3[2]["input"]["artifact"]["sha256"], r3_sha)

    def test_single_bare_report_unchanged(self):
        root = self._fresh_root()
        run = _make_run(root)
        self.assertIsNone(worker._round_report(run))

        # Ineligible reports must still be ignored without relaxing eligibility rules.
        _write_json(root, "reviews/other-dispatch.json", _make_report(dispatch_id="D-other"))
        _write_json(root, "reviews/other-target.json", _make_report(target="DRW-0034/T02"))
        _write_json(root, "reviews/wrong-schema.json", _make_report(schema="codist/review@1"))
        _write_json(root, "reviews/wrong-type.json", _make_report(report_type="drawing"))
        (root / "reviews" / "corrupt.json").write_text("{not json", encoding="utf-8")
        self.assertIsNone(worker._round_report(run))

        bare_raw = _write_json(
            root,
            f"reviews/{DISPATCH_ID}.json",
            _make_report(at=review_schema.AT_UNSPECIFIED, bundle_sha="4" * 64),
        )
        matched = worker._round_report(run)
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}.json")
        self.assertEqual(matched[1], bare_raw)
        self.assertEqual(matched[2]["input"]["artifact"]["sha256"], "4" * 64)

    def test_same_timestamp_orders_by_round_suffix_and_uncomparable_rejects(self):
        with self.subTest("same_at_bare_vs_r2"):
            root = self._fresh_root()
            _write_json(root, f"reviews/{DISPATCH_ID}.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="1" * 64))
            _write_json(root, f"reviews/{DISPATCH_ID}-r2.json", _make_report(at="2026-11-27T10:00:00Z", bundle_sha="2" * 64))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}-r2.json")

        with self.subTest("same_at_numeric_suffix_r10_beats_r2"):
            root = self._fresh_root()
            _write_json(root, f"reviews/{DISPATCH_ID}-r2.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="2" * 64))
            _write_json(root, f"reviews/{DISPATCH_ID}-r10.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="a" * 64))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}-r10.json")

        with self.subTest("missing_or_naive_at_falls_back_to_round_suffix"):
            root = self._fresh_root()
            _write_json(root, f"reviews/{DISPATCH_ID}.json", _make_report(at="2026-11-27T18:05:00", bundle_sha="1" * 64))
            _write_json(root, f"reviews/{DISPATCH_ID}-r2.json", _make_report(at=review_schema.AT_UNSPECIFIED, bundle_sha="2" * 64))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}-r2.json")

        with self.subTest("same_at_orders_by_lenses_round_over_non_suffixed_prior"):
            root = self._fresh_root()
            _write_json(root, f"reviews/R1-{DISPATCH_ID}.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="1" * 64, round_num=1))
            _write_json(root, f"reviews/{DISPATCH_ID}.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="2" * 64, round_num=2))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}.json")

        with self.subTest("same_round_stamped_dispatch_file_beats_unstamped_auto_file"):
            root = self._fresh_root()
            _write_json(root, "reviews/RV-code-0123456789ab.json", _make_report(at=review_schema.AT_UNSPECIFIED, bundle_sha="1" * 64, round_num=1))
            _write_json(root, f"reviews/{DISPATCH_ID}.json", _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="2" * 64, round_num=1))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{DISPATCH_ID}.json")

        with self.subTest("eliminated_older_unstamped_round_does_not_mask_newer_timestamps"):
            root = self._fresh_root()
            _write_json(root, "reviews/RV-code-0123456789ab.json", _make_report(at=review_schema.AT_UNSPECIFIED, bundle_sha="1" * 64, round_num=1))
            _write_json(root, "reviews/RV-code-abcdef012345.json", _make_report(at="2026-11-27T10:05:00Z", bundle_sha="2" * 64, round_num=2))
            _write_json(root, f"reviews/{DISPATCH_ID}-r2.json", _make_report(at="2026-11-27T10:04:00Z", bundle_sha="3" * 64, round_num=2))
            matched = worker._round_report(_make_run(root))
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], "reviews/RV-code-abcdef012345.json")
            self.assertEqual(matched[2]["input"]["artifact"]["sha256"], "2" * 64)

        with self.subTest("same_round_non_canonical_names_still_reject"):
            for left_path, right_path in (
                ("reviews/manual-r7.json", "reviews/notes.json"),
                (f"reviews/{DISPATCH_ID}.json", "reviews/notes.json"),
            ):
                root = self._fresh_root()
                _write_json(root, left_path, _make_report(at="2026-11-27T18:00:00+08:00", bundle_sha="1" * 64, round_num=1))
                _write_json(root, right_path, _make_report(at=review_schema.AT_UNSPECIFIED, bundle_sha="2" * 64, round_num=1))
                with self.assertRaises(worker.WorkerError) as ctx:
                    worker._round_report(_make_run(root))
                self.assertEqual(ctx.exception.code, "BLOCK_WORKER_CONTEXT")

        uncomparable_cases = (
            (
                "same_at_no_suffix",
                ("reviews/RV-code-aaa.json", "2026-11-27T18:00:00+08:00"),
                ("reviews/RV-code-bbb.json", "2026-11-27T18:00:00+08:00"),
            ),
            (
                "same_at_same_round_bare_and_r1",
                (f"reviews/{DISPATCH_ID}.json", "2026-11-27T18:00:00+08:00"),
                (f"reviews/{DISPATCH_ID}-r1.json", "2026-11-27T18:00:00+08:00"),
            ),
            (
                "naive_at_no_suffix",
                ("reviews/RV-code-aaa.json", "2026-11-27T18:00:00"),
                ("reviews/RV-code-bbb.json", "2026-11-27T18:05:00"),
            ),
            (
                "partial_at_no_suffix",
                ("reviews/RV-code-aaa.json", "2026-11-27T18:05:00+08:00"),
                ("reviews/RV-code-bbb.json", review_schema.AT_UNSPECIFIED),
            ),
        )
        for label, (left_path, left_at), (right_path, right_at) in uncomparable_cases:
            with self.subTest(label):
                root = self._fresh_root()
                _write_json(root, left_path, _make_report(at=left_at, bundle_sha="1" * 64))
                _write_json(root, right_path, _make_report(at=right_at, bundle_sha="2" * 64))
                run = _make_run(root)
                with self.assertRaises(worker.WorkerError) as ctx:
                    worker._round_report(run)
                self.assertEqual(ctx.exception.code, "BLOCK_WORKER_CONTEXT")

        with self.subTest("release_evidence_fails_closed_on_ambiguous_reports"):
            root = self._fresh_root()
            _write_json(root, "reviews/RV-code-aaa.json", _make_report(at=review_schema.AT_UNSPECIFIED))
            _write_json(root, "reviews/RV-code-bbb.json", _make_report(at=review_schema.AT_UNSPECIFIED))
            run = _make_run(root)
            (run.run_dir / "denylist.json").write_bytes(b"{}")
            path, receipt, notes, _evidence = worker._release_evidence(
                run, {}, {}, "2026-11-27T18:10:00+08:00", "denylist.json"
            )
            self.assertIsNone(path)
            self.assertIsNone(receipt)
            self.assertTrue(any("BLOCK_WORKER_CONTEXT" in note for note in notes), notes)


if __name__ == "__main__":
    unittest.main()
