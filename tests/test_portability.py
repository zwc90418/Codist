"""T06 / AC-09: portability scan evidence (five hit classes, exemptions, counts)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import portability

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "portability"
LEAKY = FIXTURES / "leaky"
TRACKED = FIXTURES / "tracked.txt"
TRACKED_LEAKY = FIXTURES / "tracked-leaky.txt"
SCHEMA = "codist/portability-exemptions@1"


def run(*args: str, cwd: Path | None = None):
    out, err = io.StringIO(), io.StringIO()
    previous = Path.cwd()
    try:
        if cwd is not None:
            os.chdir(cwd)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = portability.main(list(args))
    finally:
        os.chdir(previous)
    return code, out.getvalue(), err.getvalue()


def write_table(root: Path, names: list[str]) -> Path:
    table = root / "paths.txt"
    table.write_text("\n".join(names) + "\n", encoding="utf-8")
    return table


def write_exemptions(root: Path, entries: list[dict]) -> None:
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    payload = {"schema": SCHEMA, "entries": entries}
    (docs / "PORTABILITY-EXEMPTIONS.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def entry(path: str, reason: str | None = "necessary literal",
          due: str | None = "2099-12-31") -> dict:
    item: dict[str, str] = {"path": path}
    if reason is not None:
        item["reason"] = reason
    if due is not None:
        item["due"] = due
    return item


class PortabilityTest(unittest.TestCase):
    def test_all_is_clean_and_frozen_count_is_not_zero(self) -> None:
        code, out, err = run("check", "--all", cwd=ROOT)
        self.assertEqual(code, 0, err)
        self.assertIn("清理 0 处", out)
        self.assertNotIn("E_PORT_", out)
        frozen = out.split("冻结 ", 1)[1].split(" 处", 1)[0]
        self.assertGreater(int(frozen), 0)

    def test_leaky_fixture_exits_2_with_file_and_line(self) -> None:
        code, out, err = run("check", "--paths-from", str(TRACKED_LEAKY),
                             "--root", str(LEAKY))
        self.assertEqual(code, 2)
        for expected in ("absolute.txt:1", "drive.txt:1", "host.txt:1",
                         "secret.txt:2", "secret.txt:3"):
            with self.subTest(expected=expected):
                self.assertIn(expected, out)
        self.assertIn("E_PORT_PATH", out)
        self.assertIn("E_PORT_HOSTNAME", out)
        self.assertIn("E_PORT_SECRET", out)
        self.assertNotIn("fake-password-value", out + err)
        self.assertNotIn("fake-bearer-value", out + err)
        self.assertIn("清理 6 处", out)

    def test_clean_table_exits_0(self) -> None:
        code, out, err = run("check", "--paths-from", str(TRACKED), "--root", str(LEAKY))
        self.assertEqual(code, 0, err)
        self.assertIn("清理 0 处", out)
        self.assertIn("冻结 0 处", out)

    def test_five_hit_classes_are_each_named(self) -> None:
        cases = (
            ("drive.txt", "C:\\work\\repo\n", "E_PORT_PATH"),
            ("absolute.txt", "/home/example/repo\n", "E_PORT_PATH"),
            ("host.txt", "DESKTOP-EXAMPLE\n", "E_PORT_HOSTNAME"),
            ("secret.txt", "password=example-value\n", "E_PORT_SECRET"),
            ("unregistered.txt", "C:\\work\\repo\n", "E_PORT_PATH"),
        )
        for name, text, expected in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / name).write_text(text, encoding="utf-8")
                table = write_table(root, [name])
                code, out, _ = run("check", "--paths-from", str(table), "--root", str(root))
                self.assertEqual(code, 2)
                self.assertIn(f"{expected} {name}:1", out)

    def test_hit_not_registered_in_exemptions_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [entry("other.txt")])
            table = write_table(root, ["notes.txt"])
            code, out, _ = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2)
        self.assertIn("E_PORT_PATH notes.txt:1", out)
        self.assertIn("清理 1 处", out)
        self.assertIn("冻结 0 处", out)

    def test_valid_exemption_is_frozen_and_separately_counted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [entry("notes.txt")])
            table = write_table(root, ["notes.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 0, err)
        self.assertIn("清理 0 处", out)
        self.assertIn("冻结 1 处", out)
        self.assertNotIn("E_PORT_", out)

    def test_exemption_without_reason_is_rejected(self) -> None:
        self._check_bad_exemption([entry("notes.txt", reason=None)], "reason")

    def test_exemption_without_due_is_rejected(self) -> None:
        self._check_bad_exemption([entry("notes.txt", due=None)], "due")

    def test_expired_exemption_is_rejected(self) -> None:
        self._check_bad_exemption([entry("notes.txt", due="2000-01-01")], "expired")

    def test_duplicate_exemption_is_rejected(self) -> None:
        self._check_bad_exemption([entry("notes.txt"), entry("notes.txt")], "duplicate")

    def test_exemption_path_must_be_relative_posix(self) -> None:
        self._check_bad_exemption([entry("..\\notes.txt")], "POSIX")

    def _check_bad_exemption(self, entries: list[dict], needle: str) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("clean\n", encoding="utf-8")
            write_exemptions(root, entries)
            table = write_table(root, ["notes.txt"])
            code, _, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn(needle, err)

    def test_paths_from_resolves_under_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            table = write_table(root, ["notes.txt"])
            code, out, _ = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2)
        self.assertIn("notes.txt:1", out)

    def test_git_unavailable_exits_3(self) -> None:
        with mock.patch("codist.portability.subprocess.run",
                        side_effect=FileNotFoundError("git")):
            code, _, err = run("check", "--all", "--root", str(ROOT))
        self.assertEqual(code, 3)
        self.assertIn("git ls-files", err)

    def test_all_excludes_dispatch_and_reqdiscuss(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("dispatch/bad.txt", "reqdiscuss/bad.txt", "src/bad.txt"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("C:\\work\\repo\n", encoding="utf-8")
            fake = mock.Mock(returncode=0,
                             stdout="dispatch/bad.txt\0reqdiscuss/bad.txt\0src/bad.txt\0")
            with mock.patch("codist.portability.subprocess.run", return_value=fake):
                code, out, _ = run("check", "--all", "--root", str(root))
        self.assertEqual(code, 2)
        self.assertIn("src/bad.txt:1", out)
        self.assertNotIn("dispatch/bad.txt", out)
        self.assertNotIn("reqdiscuss/bad.txt", out)

    def test_requires_exactly_one_input_mode(self) -> None:
        for args in (("check",), ("check", "--all", "--paths-from", str(TRACKED))):
            with self.subTest(args=args):
                code, _, err = run(*args, cwd=ROOT)
                self.assertEqual(code, 3)
                self.assertIn("E_USAGE", err)

    def test_unreadable_inputs_exit_3(self) -> None:
        code, _, err = run("check", "--paths-from", str(ROOT / "missing.txt"), cwd=ROOT)
        self.assertEqual(code, 3)
        self.assertIn("unreadable", err)
        code, _, err = run("check", "--all", "--root", str(ROOT / "missing-dir"))
        self.assertEqual(code, 3)
        self.assertIn("root", err)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
