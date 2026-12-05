"""Supervisor-only: list DSH sessions and print status for a given session id.

Reads the browser-session secret from $DSH_HOME/.credentials.yaml in memory only;
never prints or persists it. Usage: py -3 dispatch/M4/session_status.py <sessionId>
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist import dsh_bridge as bridge  # noqa: E402


def list_sessions(base: str, cookie: str) -> list[dict]:
    body = {"type": "client-request", "rpcId": uuid.uuid4().hex, "method": "session/list",
            "payload": {"args": {"_request": {}}}}
    req = Request(base + "/api/session/list", method="POST",
                  data=json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                  headers={"Content-Type": "application/json", "Cookie": cookie})
    with urlopen(req, timeout=20) as response:
        result = json.loads(response.read())
    result = result.get("result") or {}
    if result.get("ok") is not True:
        raise SystemExit("list rejected: " + str(result)[:300])
    return ((result.get("value") or {}).get("items")) or []


def main() -> int:
    target = sys.argv[1] if len(sys.argv) > 1 else ""
    home_value = os.environ.get("DSH_HOME")
    base = os.environ.get("DSH_WEB_URL")
    if not home_value or not base:
        raise SystemExit("set DSH_HOME and DSH_WEB_URL first")
    home = Path(home_value)
    secret = bridge._read_secret(home / ".credentials.yaml")
    cookie = bridge.sign_cookie(base, secret)
    items = list_sessions(base, cookie)
    found = False
    for item in items:
        sid = str(item.get("sessionId") or "")
        if target and sid != target:
            continue
        found = True
        title = ((item.get("projections") or {}).get("values") or {}).get("title")
        print(json.dumps({"sessionId": sid, "title": title, "running": item.get("running"),
                          "blank": item.get("blank"), "cwd": item.get("cwd")}, ensure_ascii=False))
    if target and not found:
        print(f"NOT FOUND: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
