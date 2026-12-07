"""Drive review 通知契约的离线回归测试。"""

from __future__ import annotations

import unittest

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


if __name__ == "__main__":
    unittest.main()
