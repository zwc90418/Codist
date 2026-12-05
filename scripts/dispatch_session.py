"""在 DSH 里新建会话派工：建会话 -> 钉模型 -> 投提示 -> 可选等待。

这不是 codist 账本的一部分，是督导的派工桥。凭证只从 ``$DSH_HOME/.credentials.yaml``
读进内存、不落盘、不进日志。用法见 ``docs/roles/SUPERVISOR.md`` §3「派工与会话桥」。

    py scripts/dispatch_session.py new --title T --prompt-file P [--workspace-path .]
    py scripts/dispatch_session.py wait --session-id S --until-file F [--timeout 7200]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from pathlib import Path
from urllib.request import Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from codist import dsh_bridge as bridge, supervisor_queue  # noqa: E402

DEFAULT_PROVIDER = "deepseek-account"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_EFFORT = "high"


def _config() -> tuple[str, str]:
    base = os.environ.get("DSH_WEB_URL", "")
    home = os.environ.get("DSH_HOME", "")
    if not base or not home:
        raise SystemExit("E_USAGE: set DSH_WEB_URL and DSH_HOME")
    secret = bridge._read_secret(Path(home) / ".credentials.yaml")
    return base.rstrip("/"), bridge.sign_cookie(base, secret)


def _call(base: str, cookie: str, method: str, request: dict) -> dict:
    key = "_request" if method == "session/list" else "request"
    body = {"type": "client-request", "rpcId": uuid.uuid4().hex, "method": method,
            "payload": {"args": {key: request}}}
    req = Request(base + "/api/" + method, method="POST", data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json", "Cookie": cookie})
    with build_opener().open(req, timeout=60) as response:
        result = json.loads(response.read())["result"]
    if result.get("ok") is not True:
        raise SystemExit(f"E_DSH: {method} rejected: {result.get('error', {}).get('code')}")
    return result["value"]


def _workspace_id(workspace_path: str) -> str:
    home = Path(os.environ["DSH_HOME"])
    table = json.loads((home / "storages" / "workspace.json").read_text(encoding="utf-8"))
    target = str(Path(workspace_path).resolve()).lower().rstrip("\\/")
    for workspace_id, item in table["tables"]["workspaces"].items():
        if str(item.get("path", "")).lower().rstrip("\\/") == target:
            return workspace_id
    raise SystemExit("E_USAGE: workspace path not found in workspace.json")


def cmd_new(args: argparse.Namespace) -> int:
    base, cookie = _config()
    text = Path(args.prompt_file).read_text(encoding="utf-8")
    workspace = args.workspace or _workspace_id(args.workspace_path)
    value = _call(base, cookie, "session/create",
                  {"workspaceId": workspace, "agentPreset": "standard"})
    session_id = value["sessionId"]
    _call(base, cookie, "session/selectModel",
          {"sessionId": session_id, "provider": args.provider, "model": args.model,
           "reasoningEffort": args.effort})
    _call(base, cookie, "session/prompt",
          {"requestId": uuid.uuid4().hex, "sessionId": session_id, "mode": "queue",
           "content": [{"type": "text", "text": text}]})
    print(json.dumps({"sessionId": session_id, "workspaceId": workspace,
                      "provider": args.provider, "model": args.model,
                      "effort": args.effort, **supervisor_queue.delegate_anchor()},
                     ensure_ascii=False))
    return 0


def cmd_wait(args: argparse.Namespace) -> int:
    base, cookie = _config()
    target = Path(args.until_file)
    started = time.time()
    idle = 0
    while True:
        if target.exists():
            print(json.dumps({"state": "ready", "seconds": int(time.time() - started)}))
            return 0
        items = _call(base, cookie, "session/list", {"_request": {}})["items"]
        running = next((item.get("running") for item in items
                        if item["sessionId"] == args.session_id), None)
        if running is False and time.time() - started > 300:
            idle += 1
            if idle >= 3:
                print(json.dumps({"state": "idle-without-file",
                                  "seconds": int(time.time() - started)}))
                return 4
        else:
            idle = 0
        if time.time() - started > args.timeout:
            print(json.dumps({"state": "timeout", "seconds": int(time.time() - started)}))
            return 3
        time.sleep(args.interval)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new")
    new.add_argument("--title", required=True)
    new.add_argument("--prompt-file", required=True)
    new.add_argument("--workspace", default="")
    new.add_argument("--workspace-path", default=".")
    new.add_argument("--provider", default=DEFAULT_PROVIDER)
    new.add_argument("--model", default=DEFAULT_MODEL)
    new.add_argument("--effort", default=DEFAULT_EFFORT)
    wait = sub.add_parser("wait")
    wait.add_argument("--session-id", required=True)
    wait.add_argument("--until-file", required=True)
    wait.add_argument("--timeout", type=int, default=7200)
    wait.add_argument("--interval", type=int, default=60)
    args = parser.parse_args(argv)
    return cmd_new(args) if args.command == "new" else cmd_wait(args)


if __name__ == "__main__":
    raise SystemExit(main())
