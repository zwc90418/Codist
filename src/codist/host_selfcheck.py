"""外部宿主只读自检（REQ-59 / AC-75）。

只判当前宿主，不联网、不打印任何值：

- ``DSH_HOME`` 未设置且没有显式凭据路径 → ``skipped``，并把原因留在结果里
  （跳过必须留痕，不许静默不跑）；
- ``DSH_HOME`` 不是目录、凭据文件不可读或形状不符 → ``missing``；
- 宿主目录与凭据形状都成立 → ``ok``。

``doctor`` 是生产消费者：它把本自检作为一个摘要项，并把跳过原因打进输出。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

STATUSES = ("ok", "skipped", "missing")


def mapping_shape(text: str) -> bool:
    """凭据文件应是 mapping/sequence：每个非注释行带 ``:`` 或以 ``-`` 开头。"""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line and not line.startswith("-"):
            return False
    return True


def check(
    env: Mapping[str, str] | None = None,
    *,
    credentials: str | Path | None = None,
) -> dict[str, Any]:
    """只读判定当前宿主；返回值只含状态与形状，不含任何凭据值。"""
    source = os.environ if env is None else env
    result: dict[str, Any] = {
        "ok": False,
        "status": "skipped",
        "skip_reason": None,
        "checks": {},
    }
    home = source.get("DSH_HOME")
    if home:
        root = Path(home)
        if not root.is_dir():
            result["checks"]["dsh_home"] = "not-a-directory"
            result["status"] = "missing"
            return result
        result["checks"]["dsh_home"] = "ok"
        target = Path(credentials) if credentials is not None else root / ".credentials.yaml"
    elif credentials is not None:
        target = Path(credentials)
        result["checks"]["dsh_home"] = "unset"
    else:
        result["skip_reason"] = "DSH_HOME unset"
        return result

    if not target.is_file():
        result["checks"]["credentials"] = "absent"
        result["status"] = "missing"
        return result
    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeError:
        result["checks"]["credentials"] = "unparsable"
        result["status"] = "missing"
        return result
    except OSError:
        result["checks"]["credentials"] = "unreadable"
        result["status"] = "missing"
        return result
    if not mapping_shape(text):
        result["checks"]["credentials"] = "shape"
        result["status"] = "missing"
        return result
    result["checks"]["credentials"] = "set"
    result.update(ok=True, status="ok")
    return result
