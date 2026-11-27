"""机器无关的规范化与内容哈希。

契约见 ``reqdiscuss/codist/REQUIREMENTS.draft.md`` §3.5 与 ``docs/PRD.draft.md`` §3.3：

    canonical(x) = json.dumps(x, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":")).encode("utf-8")
    digest   = sha256(canonical({"requirements": ..., "acceptance": ...}))
    prd_hash = sha256(canonical(机器块去掉 confirmation))

三条硬约束：

- 只依赖 JSON 值与 UTF-8 字节，不含绝对路径、盘符、主机名、时间戳；
- ``confirmation`` 不进 ``prd_hash``：重新签同一份内容不产生新版本；
- 序列化参数固定，重复计算结果逐字节一致（R22 确定性）。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    """把 JSON 值转成唯一确定的 UTF-8 表示。"""
    text = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return text.encode("utf-8")


def sha256_hex(data: bytes) -> str:
    """返回小写十六进制 sha256。"""
    return hashlib.sha256(data).hexdigest()


def content_hash(value: Any) -> str:
    """对任意 JSON 值取内容哈希。"""
    return sha256_hex(canonical_bytes(value))


def prd_digest(requirements: Any, acceptance: Any) -> str:
    """「需求 + 验收」投影的摘要（操作员确认的那段）。"""
    return content_hash({"requirements": requirements, "acceptance": acceptance})


def prd_hash(machine: dict[str, Any]) -> str:
    """机器块的内容哈希；签名（``confirmation``）不参与。"""
    body = {key: value for key, value in machine.items() if key != "confirmation"}
    return content_hash(body)
