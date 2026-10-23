"""T07 rev22 的收据：凭据按记录键认（grant / legacy 两种形状）与拒绝时按 message 报。

放在独立文件里，因为这两条是 rev22 新加的合同（D-05/D-06），
不改动 rev21 已有的 test_dsh_bridge 断言。
"""

from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import codist.dsh_bridge as bridge

FIXTURES = Path(__file__).parent / "fixtures/dsh"
BASE = "http://127.0.0.1:9"
SECRET = bytes(range(32))
SECRET_TEXT = base64.urlsafe_b64encode(SECRET).decode().rstrip("=")


def write_credentials(tmp: Path, name: str, text: str) -> Path:
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


def canonical(kind: str) -> str:
    return (f"records:\n  client-connection/browser-session:\n    kind: {kind}\n"
            f"    payload:\n      secret: {SECRET_TEXT}\n")


def listed(kind: str) -> str:
    return f"records:\n  - kind: {kind}\n    payload:\n      secret: {SECRET_TEXT}\n"


class RecordKeyTest(unittest.TestCase):
    def test_grant_shape_matches_legacy_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            grant = bridge._read_secret(write_credentials(directory, "grant.yaml", canonical("grant")))
            legacy = bridge._read_secret(
                write_credentials(directory, "legacy.yaml", canonical("client-connection")))
        self.assertEqual(grant, legacy)
        self.assertEqual(grant, SECRET)

    def test_indexed_list_shape_still_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            listed_legacy = bridge._read_secret(
                write_credentials(Path(tmp), "listed.yaml", listed("client-connection")))
        self.assertEqual(listed_legacy, SECRET)

    def test_fixture_files_agree(self) -> None:
        legacy = bridge._read_secret(FIXTURES / "credentials.yaml")
        grant = bridge._read_secret(FIXTURES / "credentials-grant.yaml")
        self.assertEqual(legacy, grant)

    def test_wrong_record_key_is_auth_error(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            wrong = write_credentials(
                Path(tmp), "wrong.yaml",
                f"records:\n  wrong/key:\n    kind: grant\n    payload:\n      secret: {SECRET_TEXT}\n")
            with mock.patch.dict(os.environ, {"DSH_WEB_URL": "", "DSH_HOME": ""}), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = bridge.main(["new", "--title", "t",
                                    "--prompt-file", str(FIXTURES / "prompt.txt"),
                                    "--workspace", "W", "--credentials", str(wrong),
                                    "--base", "127.0.0.1:9"])
        self.assertEqual(code, 2)
        self.assertTrue(err.getvalue().startswith("E_DSH_AUTH: "), err.getvalue())

    def test_unknown_kind_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_credentials(Path(tmp), "odd.yaml", canonical("weird"))
            with self.assertRaises(ValueError):
                bridge._read_secret(path)


class ServerMessageTest(unittest.TestCase):
    def _rejected(self, message: object) -> bridge.BridgeError:
        payload = {"result": {"ok": False, "error": {"message": message}}}
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200
        with mock.patch.object(bridge, "urlopen", return_value=response):
            with self.assertRaises(bridge.BridgeError) as caught:
                bridge._post(BASE, "cookie", "session/create", {}, bridge.CREATE_REJECTED, 5)
        return caught.exception

    def test_message_is_included(self) -> None:
        error = self._rejected("session already exists")
        self.assertIn("session already exists", str(error))
        self.assertEqual(error.code, bridge.CREATE_REJECTED)

    def test_message_is_truncated_and_flattened(self) -> None:
        error = self._rejected("x" * 500 + "\n" + "y")
        text = str(error)
        self.assertLessEqual(len(text.rsplit(": ", 1)[1]), 200)
        self.assertNotIn("\n", text)

    def test_missing_message_uses_fixed_wording(self) -> None:
        error = self._rejected(None)
        self.assertIn("DSH operation rejected", str(error))
        self.assertNotIn("E_", str(error))

    def test_error_detail_never_echoes_secret(self) -> None:
        error = self._rejected(f"bad token {SECRET_TEXT}")
        self.assertNotIn(SECRET_TEXT, str(error))


if __name__ == "__main__":
    unittest.main()
