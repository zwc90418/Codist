"""T06 / AC-09: portability scan evidence (five hit classes, exemptions, counts)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from codist import clock, portability

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "portability"
LEAKY = FIXTURES / "leaky"
TRACKED = FIXTURES / "tracked.txt"
TRACKED_LEAKY = FIXTURES / "tracked-leaky.txt"
SCHEMA = "codist/portability-exemptions@1"
TODAY = date(2026, 11, 19)


def run(*args: str, cwd: Path | None = None):
    out, err = io.StringIO(), io.StringIO()
    previous = Path.cwd()
    try:
        if cwd is not None:
            os.chdir(cwd)
        with (mock.patch.object(clock, "utc_now", return_value=datetime(2026, 11, 19, 12).astimezone()),
              contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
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

    def test_expired_exemption_is_a_finding_and_the_path_is_scanned_again(self) -> None:
        """过期豁免不能让整张表不可用：退 2、报码、路径重新参与扫描并命中。"""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [entry("notes.txt", due="2000-01-01")])
            table = write_table(root, ["notes.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2, err)
        self.assertIn("E_PORT_EXEMPTION_EXPIRED", out)
        self.assertIn("notes.txt", out)
        self.assertIn("2000-01-01", out)
        self.assertIn("E_PORT_PATH notes.txt:1", out)
        self.assertIn("清理 1 处，冻结 0 处", out)

    def test_valid_and_expired_exemptions_coexist(self) -> None:
        """只有过期的那条不生效；未过期的仍计入 frozen。"""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            (root / "keep.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [
                entry("notes.txt", due="2000-01-01"),
                entry("keep.txt", due="2099-12-31"),
            ])
            table = write_table(root, ["notes.txt", "keep.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2, err)
        self.assertIn("E_PORT_PATH notes.txt:1", out)
        self.assertNotIn("E_PORT_PATH keep.txt", out)
        self.assertIn("清理 1 处，冻结 1 处", out)

    def test_expired_exemption_without_a_hit_still_exits_2(self) -> None:
        """过期本身就是一个 finding：即使被它豁免的路径已经干净，也不许静默。"""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("clean\n", encoding="utf-8")
            write_exemptions(root, [entry("notes.txt", due="2000-01-01")])
            table = write_table(root, ["notes.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2, err)
        self.assertIn("E_PORT_EXEMPTION_EXPIRED", out)
        self.assertIn("清理 0 处，冻结 0 处", out)

    def test_invalid_exemption_json_is_still_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("clean\n", encoding="utf-8")
            docs = root / "docs"
            docs.mkdir()
            (docs / "PORTABILITY-EXEMPTIONS.json").write_text("{not json", encoding="utf-8")
            table = write_table(root, ["notes.txt"])
            code, _, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn("not valid JSON", err)

    def test_wrong_exemption_schema_is_still_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("clean\n", encoding="utf-8")
            docs = root / "docs"
            docs.mkdir()
            (docs / "PORTABILITY-EXEMPTIONS.json").write_text(
                json.dumps({"schema": "codist/other@9", "entries": []}), encoding="utf-8")
            table = write_table(root, ["notes.txt"])
            code, _, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn("schema", err)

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

    def test_inline_credentials_are_reported_without_echo(self) -> None:
        cases = (
            ("GET /?token=FAKE1", "E_PORT_SECRET"),
            ('x = "password=FAKE2"', "E_PORT_SECRET"),
            ("url?api_key=FAKE3", "E_PORT_SECRET"),
            ("secret: FAKE4", "E_PORT_SECRET"),
            ("Authorization: Bearer FAKE5", "E_PORT_SECRET"),
            ("-----BEGIN RSA PRIVATE KEY-----", "E_PORT_SECRET"),
            ("(token=R7_MARK)", "E_PORT_SECRET"),
            ("{x: 1, secret: R7_MARK}", "E_PORT_SECRET"),
            ("password=set-R7_MARK", "E_PORT_SECRET"),
            ("url?api_key=unset.R7_MARK", "E_PORT_SECRET"),
            ("password=<VAR>-R7", "E_PORT_SECRET"),
            ("password={VAR}-R7", "E_PORT_SECRET"),
            ("password=$VAR-R7", "E_PORT_SECRET"),
            ("password=${VAR}-R7", "E_PORT_SECRET"),
            ("password=%VAR%-R7", "E_PORT_SECRET"),
            ("password=<A>-<B>", "E_PORT_SECRET"),
            ("password={A}-{B}", "E_PORT_SECRET"),
            ("password=%A%-%B%", "E_PORT_SECRET"),
            ("password=$A$B", "E_PORT_SECRET"),
        )
        for text, expected in cases:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "sample.txt").write_text(text + "\n", encoding="utf-8")
                table = write_table(root, ["sample.txt"])
                code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
                self.assertEqual(code, 2)
                self.assertIn(f"{expected} sample.txt:1", out)
                self.assertNotIn("FAKE", out + err)

    def test_placeholders_and_set_unset_are_not_credentials(self) -> None:
        cases = (
            "password=set",
            "secret: unset",
            "api_key=",
            "token=<placeholder>",
            "secret:",
            "secret: # comment",
            "?token=",
            'password=""',
            'password="set"',
            "url?token=&x=1",
            "def f(a, secret: bytes)",
            "password=<VAR>",
            "password={VAR}",
            "password=$VAR",
            "password=${VAR}",
            "password=%VAR%",
            "password=<A>",
            "password={A}",
            "password=%A%",
            "password=$A",
            "password=${A}",
        )
        for text in cases:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "sample.txt").write_text(text + "\n", encoding="utf-8")
                table = write_table(root, ["sample.txt"])
                code, out, _ = run("check", "--paths-from", str(table), "--root", str(root))
                self.assertEqual(code, 0)
                self.assertIn("清理 0 处", out)

    def test_urls_are_not_drive_paths_but_drives_still_are(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "sample.txt").write_text(
                "https://example.com\nhttp://127.0.0.1:55087\nF:\\workspace\nC:/workspace\n",
                encoding="utf-8",
            )
            table = write_table(root, ["sample.txt"])
            code, out, _ = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2)
        self.assertIn("E_PORT_PATH sample.txt:3", out)
        self.assertIn("E_PORT_PATH sample.txt:4", out)
        self.assertNotIn("sample.txt:1", out)
        self.assertNotIn("sample.txt:2", out)

    def test_bad_utf8_is_input_error_with_static_message(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "bad.txt").write_bytes(b"\xff\xfeFAKE-CONTENT")
            table = write_table(root, ["bad.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn("bad.txt", err)
        self.assertIn("valid UTF-8", err)
        self.assertNotIn("FAKE-CONTENT", out + err)
        self.assertNotIn("UnicodeDecodeError", err)

    def test_unreadable_file_is_input_error_with_static_message(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "locked.txt"
            target.write_text("clean\n", encoding="utf-8")
            table = write_table(root, ["locked.txt"])
            real = Path.read_text

            def fake(self, *args, **kwargs):
                if self == target:
                    raise PermissionError("must-not-leak")
                return real(self, *args, **kwargs)

            with mock.patch.object(Path, "read_text", new=fake):
                code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn("locked.txt", err)
        self.assertIn("unreadable", err)
        self.assertNotIn("must-not-leak", out + err)

    def test_path_table_entry_escaping_root_via_junction_is_3(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            outside = base / "outside"
            outside.mkdir()
            (outside / "leak.txt").write_text("clean\n", encoding="utf-8")
            root = base / "root"
            root.mkdir()
            link = root / "link"
            if os.name == "nt":
                done = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                    capture_output=True, text=True,
                )
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            else:
                link.symlink_to(outside, target_is_directory=True)
            table = write_table(root, ["link/leak.txt"])
            code, _, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn("escapes root", err)

    def test_absolute_and_dotdot_table_entries_are_rejected(self) -> None:
        for value in ("../escape.txt", "C:/escape.txt", "/escape.txt"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                table = write_table(root, [value])
                code, _, err = run("check", "--paths-from", str(table), "--root", str(root))
                self.assertEqual(code, 3)
                self.assertIn("path table entry", err)

    def test_exemption_due_today_is_still_valid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [entry("notes.txt", due=TODAY.isoformat())])
            table = write_table(root, ["notes.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 0, err)
        self.assertIn("清理 0 处", out)
        self.assertIn("冻结 1 处", out)

    def test_exemption_due_yesterday_is_a_finding_not_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "notes.txt").write_text("C:\\work\\repo\n", encoding="utf-8")
            write_exemptions(root, [entry("notes.txt", due=date.fromordinal(
                TODAY.toordinal() - 1).isoformat())])
            table = write_table(root, ["notes.txt"])
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 2, err)
        self.assertIn("E_PORT_EXEMPTION_EXPIRED", out)
        self.assertIn("E_PORT_PATH notes.txt:1", out)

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

    def test_bad_encoding_path_table_names_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            table = root / "table.txt"
            table.write_bytes(b"\xff\xfeR7_MARK")
            code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn(str(table), err)
        self.assertIn("not valid UTF-8", err)
        self.assertNotIn("R7_MARK", out + err)

    def test_unreadable_path_table_names_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            table = write_table(root, ["clean.txt"])
            real = Path.read_text

            def fake(self, *args, **kwargs):
                if self == table:
                    raise PermissionError("must-not-leak")
                return real(self, *args, **kwargs)

            with mock.patch.object(Path, "read_text", new=fake):
                code, out, err = run("check", "--paths-from", str(table), "--root", str(root))
        self.assertEqual(code, 3)
        self.assertIn(str(table), err)
        self.assertIn("unreadable", err)
        self.assertNotIn("must-not-leak", out + err)

    def test_unreadable_inputs_exit_3(self) -> None:
        missing = ROOT / "missing.txt"
        code, _, err = run("check", "--paths-from", str(missing), cwd=ROOT)
        self.assertEqual(code, 3)
        self.assertIn("unreadable", err)
        self.assertIn(str(missing), err)
        code, _, err = run("check", "--all", "--root", str(ROOT / "missing-dir"))
        self.assertEqual(code, 3)
        self.assertIn("root", err)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
