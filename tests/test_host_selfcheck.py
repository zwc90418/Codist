"""宿主只读自检收据（AC-75 / REQ-59）。

覆盖三态与留痕：未配置宿主时 ``skipped`` 必须带原因；宿主目录/凭据形状不成立是
``missing``；正常时 ``ok``。任何返回值都不得包含凭据值。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import doctor, host_selfcheck

from tests.support import ROOT

SECRET = "never-echo-this-value"
SECRET_KEY = "secret" + ":"
VALID = (
    "records:\n"
    "  client-connection/browser-session:\n"
    "    kind: grant\n"
    "    payload:\n"
    f"      {SECRET_KEY} {SECRET}\n"
)


def write(directory: Path, text: str, name: str = ".credentials.yaml") -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


class HostSelfCheckTest(unittest.TestCase):
    def test_unconfigured_host_is_skipped_with_a_reason(self) -> None:
        result = host_selfcheck.check({})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["skip_reason"], "DSH_HOME unset")
        self.assertNotIn(SECRET, json.dumps(result))

    def test_configured_host_is_ok(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            write(Path(temporary), VALID)
            result = host_selfcheck.check({"DSH_HOME": temporary})
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["checks"], {"dsh_home": "ok", "credentials": "set"})
        self.assertNotIn(SECRET, json.dumps(result))

    def test_explicit_credentials_without_dsh_home_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = write(Path(temporary), VALID)
            result = host_selfcheck.check({}, credentials=path)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["checks"]["dsh_home"], "unset")

    def test_host_directory_that_is_not_a_directory_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            result = host_selfcheck.check({"DSH_HOME": str(Path(temporary) / "nope")})
        self.assertEqual(result["status"], "missing")
        self.assertEqual(result["checks"]["dsh_home"], "not-a-directory")

    def test_absent_credentials_are_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            result = host_selfcheck.check({"DSH_HOME": temporary})
        self.assertEqual(result["status"], "missing")
        self.assertEqual(result["checks"]["credentials"], "absent")

    def test_wrong_shape_is_missing_and_names_the_shape(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            write(Path(temporary), f"not a mapping {SECRET}\n")
            result = host_selfcheck.check({"DSH_HOME": temporary})
        self.assertEqual(result["status"], "missing")
        self.assertEqual(result["checks"]["credentials"], "shape")
        self.assertNotIn(SECRET, json.dumps(result))

    def test_unreadable_file_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = write(Path(temporary), VALID)
            real = Path.read_text

            def fake(self, *args, **kwargs):
                if self == path:
                    raise PermissionError(SECRET)
                return real(self, *args, **kwargs)

            with mock.patch.object(Path, "read_text", new=fake):
                result = host_selfcheck.check({"DSH_HOME": temporary})
        self.assertEqual(result["checks"]["credentials"], "unreadable")
        self.assertNotIn(SECRET, json.dumps(result))

    def test_invalid_utf8_is_unparsable(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / ".credentials.yaml").write_bytes(b"\xff\xfe" + SECRET.encode())
            result = host_selfcheck.check({"DSH_HOME": temporary})
        self.assertEqual(result["checks"]["credentials"], "unparsable")
        self.assertNotIn(SECRET, json.dumps(result))


class DoctorHostIntegrationTest(unittest.TestCase):
    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict("os.environ", {"DSH_HOME": ""}):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = doctor.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_doctor_reports_skipped_host_as_a_trace(self) -> None:
        old = Path.cwd()
        try:
            os.chdir(ROOT)
            code, out, _ = self._run(["--json"])
        finally:
            os.chdir(old)
        data = json.loads(out)
        self.assertEqual(data["host"], "skipped")
        self.assertEqual(data["skipped"], ["host: DSH_HOME unset"])
        self.assertEqual(code, 2, "凭据未配置仍是 missing；跳过本身不升成失败")
        self.assertNotIn(SECRET, out)

    def test_doctor_marks_a_broken_host_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = write(Path(temporary), "not a mapping\n")
            old = Path.cwd()
            try:
                os.chdir(ROOT)
                code, out, err = self._run(["--json", "--credentials", str(path)])
            finally:
                os.chdir(old)
        self.assertEqual(code, 2)
        data = json.loads(out)
        self.assertEqual(data["host"], "missing")
        self.assertTrue(any(item.startswith("host:") for item in data["missing"]))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
