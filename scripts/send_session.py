"""给指定的 DSH 会话投递一条提示（督导中途纠偏用）。

用法：
    py scripts/send_session.py --session-id <sid> --text-file <path>
    py scripts/send_session.py --session-id <sid> --text "..."

凭证只从 ``$DSH_HOME/.credentials.yaml`` 读进内存，不落盘、不进日志。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from codist import dsh_bridge as bridge  # noqa: E402


def _connection() -> tuple[str, str]:
    base = os.environ.get("DSH_WEB_URL", "")
    home = os.environ.get("DSH_HOME", "")
    if not base or not home:
        raise SystemExit("E_USAGE: set DSH_WEB_URL and DSH_HOME")
    base, _ = bridge._base(base)
    secret = bridge._read_secret(Path(home) / ".credentials.yaml")
    return base.rstrip("/"), bridge.sign_cookie(base, secret)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-id", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--text-file")
    args = parser.parse_args(argv)
    text = args.text if args.text is not None else Path(args.text_file).read_text(encoding="utf-8")
    if not text.strip():
        raise SystemExit("E_USAGE: empty text")
    base, cookie = _connection()
    bridge.send_prompt(base, cookie, args.session_id, text)
    print("sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
