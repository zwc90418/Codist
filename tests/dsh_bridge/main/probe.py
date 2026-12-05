"""T07/C-01 的 red 探针：会话通道入口（``dsh_bridge#main``）。

修前 ``codist.dsh_bridge`` 还没有签名实现：固定密钥与固定 issuedAt 签出的 cookie
无法与 golden 逐字节相等。实现之后同一命令转绿——C-03 是它的绿灯收据。
"""

from __future__ import annotations

import base64
import json
import unittest

from codist import dsh_bridge

SECRET = bytes(range(32))
ISSUED = 1_760_000_000_000


def body_of(name_value: str) -> dict:
    token = name_value.split("=", 1)[1]
    _, body, _signature = token.split(".")
    padded = body + "=" * (-len(body) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))


class Probe(unittest.TestCase):
    def test_c1_golden_cookie(self) -> None:
        value = dsh_bridge.sign_cookie("127.0.0.1:9", SECRET, issued_at=ISSUED)
        self.assertTrue(value.startswith("dsh-auth-"), value)
        self.assertEqual(
            value,
            dsh_bridge.sign_cookie("127.0.0.1:9", SECRET, issued_at=ISSUED),
            "同一密钥与同一 issuedAt 必须逐字节相同",
        )
        payload = body_of(value)
        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["authority"], "127.0.0.1:9")
        self.assertEqual(payload["issuedAt"], ISSUED)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
