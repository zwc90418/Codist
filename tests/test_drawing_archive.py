"""Offline tests for codist.drawing_archive and registration archiving (D4 / T04b)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, drawing_archive
from codist.drawing_archive import archive_snapshot

from tests import change_support as support

TODAY = date(2026, 11, 19)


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
            findings = drawing.check_file(path, stage="list", root=root, today=TODAY)
            self.assertEqual(findings, [])
            self.assertFalse((root / "drawings" / "archive").exists())

    def test_rejected_full_check_produces_no_archive_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            block = support.base_block(prd, revision=1)
            block.pop("confirmation", None)
            path, _ = _write_raw_drawing(root, block, prefix="unsigned")
            findings = drawing.check_file(path, stage="full", root=root, today=TODAY)
            self.assertTrue(findings)
            self.assertFalse((root / "drawings" / "archive").exists())

    def test_full_check_and_amend_archive_exact_source_bytes_without_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            rev1 = support.base_block(prd, revision=1)
            path1, raw1 = _write_raw_drawing(root, rev1, prefix="rev1 正文保留", newline="\r\n")
            self.assertEqual(drawing.check_file(path1, stage="full", root=root, today=TODAY), [])
            arch1 = root / "drawings" / "archive" / f"{rev1['drawing_id']}.rev1.md"
            self.assertTrue(arch1.is_file())
            self.assertEqual(arch1.read_bytes(), raw1)

            # Re-running full check with different prose outside machine block does not overwrite existing archive.
            path1_alt, raw1_alt = _write_raw_drawing(root, rev1, prefix="rev1 改写正文", newline="\n")
            self.assertNotEqual(raw1_alt, raw1)
            self.assertEqual(drawing.check_file(path1_alt, stage="full", root=root, today=TODAY), [])
            self.assertEqual(arch1.read_bytes(), raw1)

            # Amend (repair) writes rev2 archive byte-for-byte while preserving rev1 archive.
            rev2 = support.resign(support.repair_candidate(rev1))
            path2, raw2 = _write_raw_drawing(root, rev2, prefix="rev2 amend 正文", newline="\r\n")
            self.assertEqual(
                drawing.amend_file(path2, reason="repair", of=1, root=root, today=TODAY),
                [],
            )
            arch2 = root / "drawings" / "archive" / f"{rev2['drawing_id']}.rev2.md"
            self.assertTrue(arch2.is_file())
            self.assertEqual(arch2.read_bytes(), raw2)
            self.assertEqual(arch1.read_bytes(), raw1)

            # Idempotent amend replay does not overwrite rev2 archive.
            path2_alt, _ = _write_raw_drawing(root, rev2, prefix="rev2 replay 正文", newline="\n")
            self.assertEqual(
                drawing.amend_file(path2_alt, reason="repair", of=1, root=root, today=TODAY),
                [],
            )
            self.assertEqual(arch2.read_bytes(), raw2)

            # Replaying check_file on an already-registered drawing without an archive file stays read-only.
            arch1.unlink()
            self.assertEqual(drawing.check_file(path1, stage="full", root=root, today=TODAY), [])
            self.assertFalse(arch1.exists())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
