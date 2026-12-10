"""Offline tests for codist.drawing_archive and registration archiving (D4 / T04b)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import drawing, drawing_archive
from codist.drawing_archive import archive_snapshot

from tests import change_support as support

def _write_raw_drawing(root: Path, block: dict, *, prefix: str, newline: str = "\r\n") -> tuple[Path, bytes]:
    support.write_dry_run(root, block)
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    raw = f"# {block['drawing_id']} {prefix}{newline}{newline}```codist-drawing{newline}{body}{newline}```{newline}".encode("utf-8")
    path.write_bytes(raw)
    return path, raw


class DrawingArchiveUnitTest(unittest.TestCase):
    def test_creates_byte_identical_snapshot_and_does_not_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = b"\xef\xbb\xbf# DRW-0001 \xe4\xb8\xad\xe6\x96\x87\r\n\r\nverbatim bytes\r\n"
            written = archive_snapshot(root, "DRW-0001", 1, original)
            expected = root / "drawings" / "archive" / "DRW-0001.rev1.md"
            self.assertEqual(written, expected)
            self.assertTrue(expected.is_file())
            self.assertEqual(expected.read_bytes(), original)
            self.assertEqual(sorted(p.name for p in expected.parent.iterdir()), ["DRW-0001.rev1.md"])

            second = archive_snapshot(root, "DRW-0001", 1, b"replacement bytes should be ignored")
            self.assertIsNone(second)
            self.assertEqual(expected.read_bytes(), original)

    def test_atomic_replace_uses_same_dir_and_cleans_up_temp_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_dir = root / "drawings" / "archive"
            seen: list[tuple[Path, Path]] = []
            real_replace = os.replace

            def spy_replace(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
                seen.append((Path(src), Path(dst)))
                real_replace(src, dst)

            with mock.patch.object(drawing_archive.os, "replace", side_effect=spy_replace):
                path = archive_snapshot(root, "DRW-0002", 3, b"payload")
            self.assertEqual(path, archive_dir / "DRW-0002.rev3.md")
            self.assertEqual(len(seen), 1)
            self.assertEqual(seen[0][0].parent, archive_dir)
            self.assertEqual(seen[0][1], archive_dir / "DRW-0002.rev3.md")

            with mock.patch.object(drawing_archive.os, "replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    archive_snapshot(root, "DRW-0002", 4, b"payload-4")
            self.assertFalse((archive_dir / "DRW-0002.rev4.md").exists())
            self.assertEqual(sorted(p.name for p in archive_dir.glob("*.tmp")), [])

    def test_rejects_invalid_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for bad_id in ("", "   ", ".", "..", "a/b", "a\\b", "DRW\x001", 123):
                with self.subTest(drawing_id=bad_id):
                    with self.assertRaises(ValueError):
                        archive_snapshot(root, bad_id, 1, b"x")  # type: ignore[arg-type]
            for bad_rev in (0, -1, True, False, "1", None):
                with self.subTest(revision=bad_rev):
                    with self.assertRaises(ValueError):
                        archive_snapshot(root, "DRW-0001", bad_rev, b"x")  # type: ignore[arg-type]
            for bad_source in ("text", None, 123):
                with self.subTest(source=bad_source):
                    with self.assertRaises(TypeError):
                        archive_snapshot(root, "DRW-0001", 1, bad_source)  # type: ignore[arg-type]


class DrawingArchiveRegistrationTest(unittest.TestCase):
    def test_stage_list_produces_no_archive_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            block = support.base_block(prd, revision=1)
            path, _ = _write_raw_drawing(root, block, prefix="list-only")
            findings = drawing.check_file(path, stage="list", root=root, now="2026-11-19T12:00:00+00:00")
            self.assertEqual(findings, [])
            self.assertFalse((root / "drawings" / "archive").exists())

    def test_rejected_full_check_produces_no_archive_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            block = support.base_block(prd, revision=1)
            block.pop("confirmation", None)
            path, _ = _write_raw_drawing(root, block, prefix="unsigned")
            findings = drawing.check_file(path, stage="full", root=root)
            self.assertTrue(findings)
            self.assertFalse((root / "drawings" / "archive").exists())

    def test_full_check_and_amend_archive_exact_source_bytes_without_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            rev1 = support.base_block(prd, revision=1)
            path1, raw1 = _write_raw_drawing(root, rev1, prefix="rev1 正文保留", newline="\r\n")
            self.assertEqual(drawing.check_file(path1, stage="full", root=root), [])
            arch1 = root / "drawings" / "archive" / f"{rev1['drawing_id']}.rev1.md"
            self.assertTrue(arch1.is_file())
            self.assertEqual(arch1.read_bytes(), raw1)

            # Re-running full check with different prose outside machine block conflicts (R-05/R-07) and never overwrites archive.
            path1_alt, raw1_alt = _write_raw_drawing(root, rev1, prefix="rev1 改写正文", newline="\n")
            self.assertNotEqual(raw1_alt, raw1)
            alt1_findings = drawing.check_file(path1_alt, stage="full", root=root)
            self.assertIn("E_HEAD_MISMATCH", [f["code"] for f in alt1_findings], alt1_findings)
            self.assertEqual(arch1.read_bytes(), raw1)
            # Re-running with exact registered bytes succeeds idempotently without overwriting archive.
            path1_exact, _ = _write_raw_drawing(root, rev1, prefix="rev1 正文保留", newline="\r\n")
            self.assertEqual(drawing.check_file(path1_exact, stage="full", root=root), [])
            self.assertEqual(arch1.read_bytes(), raw1)

            # Amend (repair) writes rev2 archive byte-for-byte while preserving rev1 archive.
            rev2 = support.resign(support.repair_candidate(rev1))
            path2, raw2 = _write_raw_drawing(root, rev2, prefix="rev2 amend 正文", newline="\r\n")
            self.assertEqual(
                drawing.amend_file(path2, reason="repair", of=1, root=root),
                [],
            )
            arch2 = root / "drawings" / "archive" / f"{rev2['drawing_id']}.rev2.md"
            self.assertTrue(arch2.is_file())
            self.assertEqual(arch2.read_bytes(), raw2)
            self.assertEqual(arch1.read_bytes(), raw1)

            # Amend replay with altered prose conflicts and preserves rev2 archive; exact bytes replay succeeds.
            path2_alt, _ = _write_raw_drawing(root, rev2, prefix="rev2 replay 正文", newline="\n")
            alt2_findings = drawing.amend_file(path2_alt, reason="repair", of=1, root=root)
            self.assertIn("E_HEAD_MISMATCH", [f["code"] for f in alt2_findings], alt2_findings)
            self.assertEqual(arch2.read_bytes(), raw2)
            path2_exact, _ = _write_raw_drawing(root, rev2, prefix="rev2 amend 正文", newline="\r\n")
            self.assertEqual(drawing.amend_file(path2_exact, reason="repair", of=1, root=root), [])
            self.assertEqual(arch2.read_bytes(), raw2)

            # R-05: deleting an event-bound archive and replaying exact bytes restores archive with +0 events.
            arch1.unlink()
            path1_exact.write_bytes(raw1)
            self.assertEqual(drawing.check_file(path1_exact, stage="full", root=root), [])
            self.assertTrue(arch1.is_file())
            self.assertEqual(arch1.read_bytes(), raw1)

    def test_visible_replay_restores_event_bound_archive_and_refuses_mismatch(self) -> None:
        from datetime import datetime, timedelta, timezone
        from codist import clock, ledger_store, review_placeholder, supervisor_queue

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t0 = datetime(2026, 12, 10, 8, 0, 0, tzinfo=timezone.utc)
            with mock.patch.object(clock, "utc_now", return_value=t0):
                prd = support.seed_project(root)
                block = support.base_block(prd, revision=1)
                block.pop("confirmation")
                path, raw = _write_raw_drawing(root, block, prefix="绑定签名正文", newline="\n")
                identity = {"kind": "drawing", "id": block["drawing_id"], "revision": 1}
                review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                    "drawing", block["drawing_id"], 1, drawing.drawing_hash(block),
                    reason="archive replay fixture", target_milestone=block["milestone"],
                    created_by="supervisor", at=t0.isoformat(),
                ))
                grant, _ = ledger_store.Ledger(root).record_grant(
                    {
                        "object": identity,
                        "authorization": f"operator@{t0.isoformat()}:design confirmation",
                        "reason": "archive replay fixture",
                        "expires_at": (t0 + timedelta(hours=2)).isoformat(),
                    },
                    actor={"role": "supervisor", "id": "fixture-supervisor"},
                )
                findings = supervisor_queue.register_drawing_candidate(root, identity, grant, t0, drawing.check_file)
                self.assertEqual(findings, [])
                arch = root / "drawings" / "archive" / f"{block['drawing_id']}.rev1.md"
                bound_bytes = arch.read_bytes()
                events_before = ledger_store.Ledger(root).verified_events()

                # Delete archive: replay with arbitrary different prose OR mismatched plain actor must fail closed.
                arch.unlink()
                signed_block, errs = drawing.parse_document_bytes(bound_bytes)
                self.assertEqual(errs, [])
                path_bad, _ = _write_raw_drawing(root, signed_block, prefix="任意改写正文", newline="\n")
                bad_findings = drawing.check_file(path_bad, stage="full", root=root, register=True)
                self.assertIn("E_HEAD_MISMATCH", [f["code"] for f in bad_findings], bad_findings)
                self.assertFalse(arch.exists())

                # Replay via original supervisor delegation path restores exact event-bound archive with +0 events.
                path_unsigned = root / "drawings" / f"{block['drawing_id']}.md"
                path_unsigned.write_bytes(raw)
                self.assertEqual(supervisor_queue.register_drawing_candidate(root, identity, grant, t0, drawing.check_file), [])
                self.assertTrue(arch.is_file())
                self.assertEqual(arch.read_bytes(), bound_bytes)
                self.assertEqual(ledger_store.Ledger(root).verified_events(), events_before)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
