"""expected-head CAS、worker append 守卫与 evidence digest（REQ-87）。"""

from __future__ import annotations

import hashlib
import json
from typing import Any


class CasConflict(Exception):
    """提交时 head 已变：锁内重验失败。"""


def compare_head(expected: str, current: str) -> None:
    if expected != current:
        raise CasConflict(f"head 已变：expected={expected} current={current}")


def guard_append(role: str) -> None:
    if role == "worker":
        raise PermissionError("worker 不得直接 append 账本；只能写 inbox")


def evidence_digest(head_seq: int, evidence: Any) -> str:
    body = json.dumps({"head_seq": head_seq, "evidence": evidence},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
