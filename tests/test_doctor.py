"""T06 / AC-08: offline doctor evidence (three credential states, no value echo)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import doctor
from codist.dsh_bridge import credential_state

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "dsh"
SET_FILE = FIXTURES / "credentials.yaml"
NO_RECORD = FIXTURES / "credentials-no-record.yaml"
MISSING = FIXTURES / "missing.yaml"


def run(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None):
    out, err = io.StringIO(), io.StringIO()
    previous = Path.cwd()
    try:
        if cwd is not None:
            os.chdir(cwd)
        with mock.patch.dict(os.environ, {"DSH_HOME": ""} if env is None else env):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = doctor.main(list(args))
    finally:
        os.chdir(previous)
    return code, out.getvalue(), err.getvalue()


SECRET_KEY = "secret" + ":"


def secret_value() -> str:
    for line in SET_FILE.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith(SECRET_KEY):
            return stripped.split(":", 1)[1].strip()
    raise AssertionError("fixture has no secret value")


class DoctorTest(unittest.TestCase):
    def test_set_fixture_is_ok_and_json_has_fixed_keys(self) -> None:
        code, out, err = run("--json", "--credentials", str(SET_FILE))
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(list(data), ["interpreter", "package", "repository",
                                      "credentials", "host", "missing", "skipped"])
        self.assertEqual(data["credentials"], "set")
        self.assertEqual(data["missing"], [])

    def test_human_summary_keeps_the_same_order(self) -> None:
        code, out, err = run("--credentials", str(SET_FILE))
        self.assertEqual(code, 0, err)
        labels = [line.split(":", 1)[0] for line in out.strip().splitlines()]
        self.assertEqual(labels, list(doctor.SUMMARY_KEYS))

    def test_missing_file_is_unset_and_exits_2(self) -> None:
        code, out, err = run("--json", "--credentials", str(MISSING))
        self.assertEqual(code, 2)
        data = json.loads(out)
        self.assertEqual(data["credentials"], "unset")
        self.assertIn("credentials", data["missing"][0])
        self.assertIn("E_DOCTOR_MISSING", err)
        self.assertIn("credentials", err)

    def test_no_record_fixture_is_unset_and_exits_2(self) -> None:
        self.assertEqual(credential_state(NO_RECORD), "unset")
        code, out, err = run("--credentials", str(NO_RECORD))
        self.assertEqual(code, 2)
        self.assertIn("credentials: unset", out)
        self.assertIn("E_DOCTOR_MISSING", err)
        self.assertIn("record key absent", err)

    def test_repository_gap_names_what_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            code, out, err = run("--json", "--credentials", str(SET_FILE),
                                 cwd=Path(temporary))
        self.assertEqual(code, 2)
        data = json.loads(out)
        self.assertEqual(data["repository"], "missing")
        self.assertTrue(any(item.startswith("repository:") for item in data["missing"]))
        self.assertIn("E_DOCTOR_MISSING", err)
        self.assertIn("src/", err)

    def test_output_never_contains_a_fixture_value(self) -> None:
        value = secret_value()
        outputs = [
            run("--json", "--credentials", str(SET_FILE)),
            run("--json", "--credentials", str(NO_RECORD)),
            run("--json", "--credentials", str(MISSING)),
        ]
        for code, out, err in outputs:
            with self.subTest(code=code):
                self.assertNotIn(value, out + err)

    def test_malformed_structure_with_record_key_is_set(self) -> None:
        marker = "never-echo-this-value"
        with tempfile.TemporaryDirectory() as temporary:
            broken = Path(temporary) / "broken.yaml"
            lines = [
                "records:",
                "  client-connection/browser-session:",
                "    kind: grant",
                "    kind: grant",
                "      " + "secret" + ": " + marker,
                "",
            ]
            broken.write_text("\n".join(lines), encoding="utf-8")
            self.assertEqual(credential_state(broken), "set")
            code, out, err = run("--json", "--credentials", str(broken))
        self.assertEqual(code, 0)
        self.assertNotIn(marker, out + err)

    def test_record_key_without_kind_is_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "no-kind.yaml"
            target.write_text(
                "records:\n"
                "  client-connection/browser-session:\n"
                "    payload:\n"
                "      note: fixture\n",
                encoding="utf-8",
            )
            self.assertEqual(credential_state(target), "set")
            code, out, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["credentials"], "set")
        self.assertNotIn("E_DOCTOR_MISSING", err)

    def test_malformed_value_with_record_key_is_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "bad-value.yaml"
            lines = [
                "records:",
                "  client-connection/browser-session:",
                "    kind: grant",
                "    payload:",
                "      " + "secret" + ": " + '"unterminated',
                "",
            ]
            target.write_text("\n".join(lines), encoding="utf-8")
            self.assertEqual(credential_state(target), "set")
            code, out, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 0)
        self.assertNotIn("unterminated", out + err)

    def test_empty_and_other_records_are_unset(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            empty = root / "empty.yaml"
            empty.write_text("", encoding="utf-8")
            other = root / "other.yaml"
            other.write_text("records:\n  wrong/key:\n    kind: grant\n", encoding="utf-8")
            self.assertEqual(credential_state(empty), "unset")
            self.assertEqual(credential_state(other), "unset")
            for target in (empty, other):
                code, out, err = run("--json", "--credentials", str(target))
                self.assertEqual(code, 2)
                self.assertIn("record key absent", err)

    def test_credentials_details_distinguish_reasons(self) -> None:
        _, _, absent = run("--json", "--credentials", str(MISSING))
        self.assertIn("credentials: absent", absent)
        _, _, no_record = run("--json", "--credentials", str(NO_RECORD))
        self.assertIn("record key absent", no_record)

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "unreadable.yaml"
            target.write_text("records:\n", encoding="utf-8")
            real = Path.read_text
            def fake(self, *args, **kwargs):
                if self == target:
                    raise PermissionError("must-not-leak")
                return real(self, *args, **kwargs)
            with mock.patch.object(Path, "read_text", new=fake):
                code, _, err = run("--json", "--credentials", str(target))
            self.assertEqual(code, 2)
            self.assertIn("credentials: unreadable", err)
            self.assertNotIn("must-not-leak", err)

            bad = Path(temporary) / "bad-utf8.yaml"
            bad.write_bytes(b"\xff\xfe" + b"not valid utf-8")
            code, _, err = run("--json", "--credentials", str(bad))
            self.assertEqual(code, 2)
            self.assertIn("credentials: unparsable", err)
            self.assertNotIn("UnicodeDecodeError", err)

    def test_wrong_level_record_key_is_unset(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "wrong-level.yaml"
            target.write_text(
                "records:\n"
                "  wrong/key:\n"
                "    client-connection/browser-session:\n"
                "      payload:\n"
                "        note: fixture\n",
                encoding="utf-8",
            )
            self.assertEqual(credential_state(target), "unset")
            code, _, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 2)
        self.assertIn("record key absent", err)

    def test_quoted_record_key_with_malformed_value_is_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "quoted.yaml"
            lines = [
                "records:",
                '  "client-connection/browser-session":',
                "    payload:",
                "      " + "secret" + ': "unterminated',
                "",
            ]
            target.write_text("\n".join(lines), encoding="utf-8")
            self.assertEqual(credential_state(target), "set")
            code, _, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 0)
        self.assertNotIn("E_DOCTOR_MISSING", err)

    def test_not_mapping_is_unparsable(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "not-yaml.yaml"
            target.write_text("not valid yaml\n", encoding="utf-8")
            code, _, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 2)
        self.assertIn("credentials: unparsable", err)

    def test_comment_plus_records_is_record_key_absent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "comment.yaml"
            target.write_text("# 记录键注释\nrecords:\n", encoding="utf-8")
            code, _, err = run("--json", "--credentials", str(target))
        self.assertEqual(code, 2)
        self.assertIn("record key absent", err)
        self.assertNotIn("unparsable", err)

    def test_tab_indentation_lines_are_not_judged(self) -> None:
        for label, indent in (("space-tab", "  \t"), ("tab", "\t")):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                target = Path(temporary) / f"{label}.yaml"
                target.write_text(
                    "records:\n"
                    f"{indent}client-connection/browser-session:\n"
                    "    payload:\n"
                    "      note: fixture\n",
                    encoding="utf-8",
                )
                self.assertEqual(credential_state(target), "unset")

    def test_records_must_be_the_root_ancestor(self) -> None:
        cases = (
            ("one-space", " records:\n  client-connection/browser-session:\n    payload: {}\n"),
            ("two-spaces", "  records:\n    client-connection/browser-session:\n      payload: {}\n"),
            ("tab-records", "\trecords:\n  client-connection/browser-session:\n    payload: {}\n"),
            ("outer-records", "outer:\n  records:\n    client-connection/browser-session:\n      payload: {}\n"),
        )
        for label, text in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                target = Path(temporary) / f"{label}.yaml"
                target.write_text(text, encoding="utf-8")
                self.assertEqual(credential_state(target), "unset")

    def test_legacy_array_record_still_sets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "array.yaml"
            target.write_text(
                "records:\n"
                "  - kind: grant\n"
                "    payload:\n"
                "      " + "secret" + ": fixture\n",
                encoding="utf-8",
            )
            self.assertEqual(credential_state(target), "set")

    def test_credentials_three_states(self) -> None:
        self.assertEqual(credential_state(SET_FILE), "set")
        self.assertEqual(credential_state(NO_RECORD), "unset")
        self.assertEqual(credential_state(MISSING), "unset")

    def test_refs_section_does_not_change_the_verdict(self) -> None:
        """顶层 ``refs:`` 是被截断/跨行的别的凭据，不该把整份判成 unparsable。"""
        text = SET_FILE.read_text(encoding="utf-8")
        for tail in ('refs:\n  SOME_ACCOUNT:\n    value: "{"\n',
                     'refs:\n  SOME_ACCOUNT:\n    value: {\n      "https://a": 1\n    }\n  li"}\'\n'):
            with self.subTest(tail=tail.splitlines()[-1]):
                with tempfile.TemporaryDirectory() as temporary:
                    target = Path(temporary) / ".credentials.yaml"
                    target.write_text(text + tail, encoding="utf-8")
                    code, out, _ = run("--json", env={"DSH_HOME": temporary})
                    self.assertEqual(code, 0)
                    self.assertEqual(json.loads(out)["credentials"], "set")

    def test_dsh_home_is_used_only_when_no_explicit_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            shutil.copyfile(SET_FILE, home / ".credentials.yaml")
            code, out, _ = run("--json", env={"DSH_HOME": str(home)})
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["credentials"], "set")
            code, out, err = run("--json", env={"DSH_HOME": ""})
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(out)["credentials"], "unset")
            self.assertIn("DSH_HOME unset", err)

    def test_no_writes_and_no_state_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for part in doctor.REPO_PARTS:
                (root / part).mkdir()
            (root / "keep.txt").write_text("unchanged\n", encoding="utf-8")
            before = sorted((str(path.relative_to(root)), path.stat().st_size,
                             path.stat().st_mtime_ns)
                            for path in root.rglob("*") if path.is_file())
            code, _, err = run("--credentials", str(SET_FILE), cwd=root)
            after = sorted((str(path.relative_to(root)), path.stat().st_size,
                            path.stat().st_mtime_ns)
                           for path in root.rglob("*") if path.is_file())
        self.assertEqual(code, 0, err)
        self.assertEqual(before, after)

    def test_bad_arguments_exit_3(self) -> None:
        code, _, err = run("--not-an-option")
        self.assertEqual(code, 3)
        self.assertIn("E_USAGE", err)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
