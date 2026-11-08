"""生成 T02 的静态夹具（可重跑；只写 tests/fixtures/audit/{identity,resign}/）。

REQ-108 / AC-132 / AC-133 的输入夹具：
- identity/PRD-0001.md：operator 署名但没有授权来源（C-03 的负例，必须退 2）；
- identity/delegated/PRD-0001.md：agent 代签 + 显式授权来源（正例对照）；
- resign/PRD-0001.md：正文已改、旧 confirmation 摘要不再相符（T03 C-04 的输入）。
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import prd_schema  # noqa: E402
from tests.support import sample_block, sample_markdown  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "audit"


def _write(relative: str, block: dict) -> Path:
    path = FIXTURES / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
    return path


def _copy(block: dict) -> dict:
    return json.loads(json.dumps(block, ensure_ascii=False))


def main() -> int:
    base = sample_block()
    base["revision"] = 1
    digest = prd_schema.confirmation_hash(base)

    unauthorized = _copy(base)
    unauthorized["confirmation"] = {
        "by": "operator",
        "at": "2026-11-08T19:10:00+08:00",
        "digest": digest,
    }
    print(_write("identity/PRD-0001.md", unauthorized))

    delegated = _copy(base)
    delegated["confirmation"] = {
        "by": "agent",
        "at": "2026-11-08T19:10:00+08:00",
        "digest": digest,
        "authorization": (
            "operator@2026-11-08T19:05:00+08:00:操作员授权 agent 代签本轮 PRD（夹具）"
        ),
    }
    print(_write("identity/delegated/PRD-0001.md", delegated))

    stale = _copy(base)
    stale["goal"] = stale["goal"] + "（升版后正文已改，旧签名摘要不再相符）"
    stale["confirmation"] = {
        "by": "operator",
        "at": "2026-11-07T00:00:00+08:00",
        "digest": digest,
        "authorization": "operator@2026-11-07T00:00:00+08:00:操作员确认旧版内容（夹具）",
    }
    print(_write("resign/PRD-0001.md", stale))
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    raise SystemExit(main())
