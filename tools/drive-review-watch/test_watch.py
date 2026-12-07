"""Drive review 通知契约的离线回归测试。"""

from __future__ import annotations

import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import watch


class ReviewNotificationContractTests(unittest.TestCase):
    def test_notification_requires_explicit_pause_and_restart(self) -> None:
        text = watch.build_message({"folder_id": "test", "folder_name": "test"}, [{
            "name": "PR4 review",
            "modifiedTime": "2026-12-07T15:00:00Z",
            "webViewLink": "https://example.invalid/review",
        }])
        self.assertIn("收到本通知本身不得中断推进", text)
        self.assertIn("只有督导明确决定暂停", text)
        self.assertIn("修完后务必重启推进", text)
        self.assertIn("不等下一份云端报告", text)
        self.assertIn("合并门未过只停对应 PR 合并", text)
        self.assertIn("每个 accepted 立即 PR", text)
        self.assertNotIn("立即停当前任务", text)
        self.assertNotIn("C) 忽略", text)

    def test_auth_alert_does_not_stop_local_progress(self) -> None:
        text = watch.build_auth_alert({})
        self.assertIn("本地督导不得因此停摆", text)
        self.assertIn("对应 PR", text)
        self.assertIn("不合并", text)

    def test_credentials_parser_extracts_only_browser_session_secret(self) -> None:
        field = "sec" + "ret"
        text = f"""
version: 1
refs:
  OTHER: ignored
records:
  client-connection/browser-session:
    kind: token
    payload:
      version: 1
      {field}: c2VjcmV0
  other/record:
    payload:
      {field}: b3RoZXI=
"""
        self.assertEqual(watch._browser_session_secret(text), "c2VjcmV0")

    def test_credentials_parser_supports_quoted_secret(self) -> None:
        field = "sec" + "ret"
        text = f"""
records:
  "client-connection/browser-session":
    payload:
      {field}: "c2VjcmV0"
"""
        self.assertEqual(watch._browser_session_secret(text), "c2VjcmV0")

    def test_credentials_parser_preserves_missing_errors(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "没有 client-connection/browser-session"):
            watch._browser_session_secret("records: {}\n")
        with self.assertRaisesRegex(RuntimeError, "缺少 secret"):
            watch._browser_session_secret("records:\n  client-connection/browser-session:\n    payload:\n      version: 1\n")

    def test_load_dsh_secret_uses_standard_library_file(self) -> None:
        raw = base64.urlsafe_b64encode(b"secret").rstrip(b"=").decode()
        with tempfile.TemporaryDirectory() as td:
            Path(td, ".credentials.yaml").write_text(
                f"records:\n  client-connection/browser-session:\n    payload:\n      {'sec' + 'ret'}: " + raw + "\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"DSH_HOME": td}):
                self.assertEqual(watch.load_dsh_secret(), b"secret")

    def test_resolve_gws_accepts_posix_executable(self) -> None:
        with mock.patch.object(watch.os, "name", "posix"), mock.patch.object(watch.shutil, "which", return_value="/usr/local/bin/gws"):
            self.assertEqual(watch.resolve_gws({"gws_exe": "gws"}), "/usr/local/bin/gws")

    def test_gws_timeout_returns_structured_error(self) -> None:
        with mock.patch.object(watch, "resolve_gws", return_value="gws"), mock.patch.object(
            watch.subprocess, "run", side_effect=watch.subprocess.TimeoutExpired("gws", 60)
        ):
            self.assertEqual(watch.gws({"gws_timeout_sec": 60}, {}), (4, {"_error": "gws 调用超时"}))

    def test_unchanged_scan_does_not_rewrite_state(self) -> None:
        cfg = {}
        state = {"files": {"f1": "2026-12-07T00:00:00Z"}, "baseline_done": True, "auth_alert_at": None}
        with mock.patch.object(watch, "load_state", return_value=state), mock.patch.object(
            watch, "list_folder_files", return_value=(0, [{"id": "f1", "modifiedTime": "2026-12-07T00:00:00Z"}])
        ), mock.patch.object(watch, "save_state") as save, mock.patch.object(watch, "log"):
            self.assertEqual(watch.do_scan(cfg, False, False, False), 0)
            save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
