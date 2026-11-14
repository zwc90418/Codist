"""DRW-0016/T12-fix：``resign`` 只跳注册门，不跳身份门（AC-156 的对象是注册）。

回归现场：``prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`` 曾按
“review-aware 根缺本次对象的评审记录”退 2。``resign`` 不注册新版本（REQ-111），
它只重算摘要、写新签名、把旧签名送进 ``prd.resigned`` 历史，所以注册门不适用。

三条断言缺一不可：

1. ``resign=True`` 且根里没有评审记录 → 通过（注册门不适用）；
2. **同一根** ``resign=False`` 且没有评审记录 → 仍拒（没有把门放宽）；
3. ``resign=True`` 时身份/授权校验照旧（跳过的只是注册门）。
"""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from codist import prd_registration
from tests.support import sample_block, sample_markdown

AT = "2026-11-07T00:00:00+08:00"
OLD_AT = "2026-01-01T00:00:00+08:00"
OLD_DIGEST = "0" * 64
OLD_AUTHORIZATION = "operator@2026-01-01T00:00:00+08:00:旧版内容（夹具）"


def _stale_block() -> dict:
    """带一个与正文不符的旧签名：只有 ``resign=True`` 才走得下去。"""
    block = copy.deepcopy(sample_block())
    block["confirmation"] = {
        "by": "operator",
        "at": OLD_AT,
        "digest": OLD_DIGEST,
        "authorization": OLD_AUTHORIZATION,
    }
    return block


def _unsigned_block(prd_id: str) -> dict:
    block = copy.deepcopy(sample_block())
    block["prd_id"] = prd_id
    block.pop("confirmation", None)
    return block


class ResignRegistrationGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "root"
        # review-aware：存在 reviews/ 目录，但**没有**本次对象的评审记录。
        (self.root / "reviews").mkdir(parents=True)
        self.signed = self.root / "prd" / "PRD-0001.md"
        self.signed.parent.mkdir(parents=True)
        self.signed.write_text(
            sample_markdown(_stale_block()), encoding="utf-8", newline="\n")

    def test_resign_passes_without_review_record_and_plain_register_still_refused(
        self,
    ) -> None:
        seen: list[tuple[dict[str, str], str]] = []

        def record(block: dict, superseded: dict[str, str], digest: str) -> None:
            seen.append((superseded, digest))

        result = prd_registration.write_confirmation(
            self.signed, by="agent", at=AT, resign=True,
            root=self.root, record=record,
        )
        self.assertTrue(result["wrote"], result)
        self.assertFalse(result["already"])
        # 注册门没被“判绿”，而是整条不适用：没有 verdict，也不落债。
        self.assertIsNone(result["registration"])
        self.assertEqual(result["debt"], [])
        self.assertEqual(len(seen), 1, "resign 必须先把旧签名交给账本")
        self.assertEqual(seen[0][0]["digest"], OLD_DIGEST)
        self.assertEqual(seen[0][0]["at"], OLD_AT)
        self.assertEqual(list((self.root / "reviews").iterdir()), [],
                         "resign 不该往共享债表写注册门的债")

        # 同一根的普通注册路径：没有评审记录仍然必须拒（门没被放宽）。
        plain = self.root / "prd" / "PRD-0002.md"
        plain.write_text(
            sample_markdown(_unsigned_block("PRD-0002")),
            encoding="utf-8", newline="\n",
        )
        before = plain.read_bytes()
        with self.assertRaises(prd_registration.RegistrationRefused) as caught:
            prd_registration.write_confirmation(
                plain, by="agent", at=AT, root=self.root,
            )
        self.assertEqual(caught.exception.findings[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(plain.read_bytes(), before, "被拒不写盘")

    def test_resign_keeps_identity_and_authorization_checks(self) -> None:
        """跳过的是注册门；operator 无授权、越权身份仍照旧拒且不写盘。"""
        before = self.signed.read_bytes()
        called: list[str] = []

        def record(block: dict, superseded: dict[str, str], digest: str) -> None:
            called.append(digest)

        for by, authorization in (("operator", None), ("supervisor", None)):
            with self.subTest(by=by):
                with self.assertRaises(prd_registration.IdentityError):
                    prd_registration.write_confirmation(
                        self.signed, by=by, at=AT, authorization=authorization,
                        resign=True, root=self.root, record=record,
                    )
                self.assertEqual(self.signed.read_bytes(), before)
        self.assertEqual(called, [], "身份被拒时不得先写账本")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
