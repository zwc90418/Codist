"""DSH browser-cookie authentication and one-shot session creation/prompt delivery.

Only the standard library is used. Credentials and cookies remain local to a call;
remote errors are never echoed. The CLI does not retry either POST or write files.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import uuid

from . import clock, host_selfcheck
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DAY_MS = 86400000
TIMEOUT_S = 60
MAX_RESPONSE_BYTES = 1024 * 1024
AUTH = "E_DSH_AUTH"
UNREACHABLE = "E_DSH_UNREACHABLE"
CREATE_REJECTED = "E_DSH_CREATE_REJECTED"
PROMPT_REJECTED = "E_DSH_PROMPT_REJECTED"


class BridgeError(Exception):
    """A categorized failure with a static, credential-free detail."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse's default exit is 2 and can echo arbitrary argument values.
        raise ValueError("invalid or missing command arguments")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urlopen(request: Request, *, timeout: float):
    """Do not follow redirects with an authenticated, mutating request."""
    return build_opener(_NoRedirect()).open(request, timeout=timeout)


def _base(value: str) -> tuple[str, str]:
    if not isinstance(value, str) or not value or re.search(r"[\s\\]", value):
        raise ValueError("invalid base")
    parsed = urlsplit(value if "://" in value else "http://" + value)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
            or "?" in value or "#" in value or parsed.netloc.endswith(":")):
        raise ValueError("invalid base")
    parsed.port  # Validate the port, retaining the authority actually sent as Host.
    return f"{parsed.scheme}://{parsed.netloc}", parsed.netloc


def _b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def sign_cookie(base: str, secret: bytes, *, issued_at: int | None = None,
                expires_at: int | None = None) -> str:
    """Sign BrowserAuth v1 exactly; timestamps are integer milliseconds."""
    _, authority = _base(base)
    issued = int(clock.now_epoch() * 1000) if issued_at is None else issued_at
    expires = issued + 7 * DAY_MS if expires_at is None else expires_at
    if (not isinstance(secret, bytes) or len(secret) != 32
            or type(issued) is not int or type(expires) is not int
            or not 0 < expires - issued <= 30 * DAY_MS):
        raise ValueError("invalid cookie inputs")
    payload = {"version": 1, "authority": authority, "issuedAt": issued, "expiresAt": expires}
    body = _b64url(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    sig = _b64url(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    name = "dsh-auth-" + _b64url(hashlib.sha256(authority.encode("utf-8")).digest())
    return f"{name}=v1.{body}.{sig}"


def _scalar(value: str) -> str:
    value = value.split(" #", 1)[0].strip()
    if value.startswith('"'):
        decoded = json.loads(value)
        if not isinstance(decoded, str):
            raise ValueError("invalid credential scalar")
        return decoded
    if value.startswith("'"):
        if not value.endswith("'") or len(value) < 2:
            raise ValueError("invalid credential scalar")
        return value[1:-1].replace("''", "'")
    return value


def _yaml_fields(text: str):
    """Read the DSH block mapping/list subset, rejecting duplicate field paths.

    Handles records[] and records.client-connection/browser-session without a YAML
    dependency. Only kind and payload.secret are consumed; no tags/aliases execute.
    """
    parents = [(-1, ())]
    seen = set()
    for number, line in enumerate(text.splitlines()):
        content = line.lstrip(" ")
        if not content or content.startswith("#") or content == "---":
            continue
        if "\t" in line[:len(line) - len(content) + 1]:
            raise ValueError("invalid credential indentation")
        indent = len(line) - len(content)
        sequence = content.startswith("- ")
        while parents[-1][0] >= indent:
            if sequence and parents[-1] == (indent, ("records",)):
                break  # YAML also permits an unindented records sequence.
            parents.pop()
        if sequence:
            if parents[-1][1] != ("records",):
                raise ValueError("invalid credential sequence")
            parents.append((indent, ("records", f"@{number}")))
            content, indent = content[2:], indent + 2
        key, separator, value = content.partition(":")
        if not separator:
            raise ValueError("invalid credential mapping")
        path = parents[-1][1] + (_scalar(key),)
        if path in seen:
            raise ValueError("duplicate credential field")
        seen.add(path)
        scalar = _scalar(value)
        yield path, scalar
        if not scalar:
            parents.append((indent, path))


RECORD_KEY = "client-connection/browser-session"
_LEGACY_KINDS = frozenset({"client-connection", "grant"})
_MESSAGE_MAX = 200


def _record_keys(fields: dict) -> list[str]:
    """按**记录键**认凭据，不看 kind 的取值。

    当前 DSH 写 ``kind: grant``，旧形状写 ``client-connection``：两者都是同一条记录，
    区别只在键名/下标。规范键优先；没有规范键时接受记录数组里的 @ 下标形式。
    """
    canonical = [key[:2] for key in fields
                 if len(key) == 3 and key[0] == "records" and key[1] == RECORD_KEY
                 and key[2] == "kind"]
    if canonical:
        return canonical
    return [key[:2] for key in fields
            if len(key) == 3 and key[0] == "records" and key[1].startswith("@")
            and key[2] == "kind" and fields[key] in _LEGACY_KINDS]


def _read_secret(path: Path) -> bytes:
    fields = dict(_yaml_fields(host_selfcheck.records_section(
        path.read_text(encoding="utf-8"))))
    candidates = _record_keys(fields)
    if len(candidates) != 1:
        raise ValueError("missing or ambiguous browser-session record")
    kind = fields.get(tuple(candidates[0]) + ("kind",))
    if not kind:
        raise ValueError("missing browser-session record kind")
    if kind not in _LEGACY_KINDS:
        raise ValueError("unexpected browser-session record kind")
    value = fields.get(tuple(candidates[0]) + ("payload", "secret"), "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", value):
        raise ValueError("invalid browser-session secret")
    secret = base64.urlsafe_b64decode(value + "=")
    if len(secret) != 32 or _b64url(secret) != value:
        raise ValueError("invalid browser-session secret")
    return secret


def _unquote_key(value: str) -> str:
    """Strip one pair of matching YAML quotes from a key; otherwise return it as-is."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _credential_state_text(text: str) -> str:
    """Judge the canonical record path from already-read text (R6/F1).

    Canonical is decided by the line walk only: ``records`` must be at indent 0 and
    the record key's ancestor stack must be exactly ``[(0, "records")]``. Quoted keys
    are unquoted first; any line whose indentation prefix contains a tab is out.
    ``_record_keys`` is kept only for the old ``records/@<index>`` array form.
    """
    text = host_selfcheck.records_section(text)
    try:
        fields = dict(_yaml_fields(text))
    except (ValueError, RecursionError):
        fields = None
    if fields is not None:
        canonical_present = any(
            len(key) >= 2 and key[0] == "records" and key[1] == RECORD_KEY
            for key in fields)
        # ``_record_keys`` prefers canonical keys; only its legacy array branch is
        # still authoritative here. Canonical goes through the line walk below.
        if not canonical_present and _record_keys(fields):
            return "set"
    stack: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = raw.lstrip()
        if not stripped or stripped.startswith("#") or stripped == "---":
            continue
        indent_text = raw[:len(raw) - len(stripped)]
        if "\t" in indent_text:
            continue
        if stripped.startswith("- "):
            stripped = stripped[2:]
        key, separator, _ = stripped.partition(":")
        if not separator:
            continue
        key = _unquote_key(key.strip())
        while stack and stack[-1][0] >= len(indent_text):
            stack.pop()
        if key == RECORD_KEY and stack == [(0, "records")]:
            return "set"
        stack.append((len(indent_text), key))
    return "unset"


def credential_state(path: str | Path) -> str:
    """Return only ``"set"`` or ``"unset"`` for the browser-session record key.

    The record key is the whole judgement (R3/F1): the canonical
    ``records/client-connection/browser-session`` path is enough, even without a
    ``kind`` field or with an unparsable value. ``_record_keys`` is only consulted
    for legacy ``records/@<index>`` entries, which need ``kind`` to be identified.
    The value is never returned, formatted, or put into an exception message.
    Missing/unreadable files are ``"unset"``.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, ValueError, UnicodeError, RecursionError):
        return "unset"
    return _credential_state_text(text)


def _server_message(result: dict) -> str:
    """服务端拒绝时的 message：截断到 ≤200 字符，控制字符换空格，绝不回显凭据。

    服务端可能把收到的 cookie 或密钥原样回显在错误里，所以这里先按"看起来像凭据"
    的形状打码：任何 32 字符以上的 base64url 片段、以及 ``dsh-auth-`` / ``v1.`` 开头
    的片段都替换成 ``<redacted>``。
    """
    error = result.get("error")
    raw = error.get("message") if isinstance(error, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        return ""
    cleaned = "".join(" " if ord(char) < 32 else char for char in raw).strip()
    cleaned = re.sub(r"[A-Za-z0-9_-]{32,}", "<redacted>", cleaned)
    cleaned = re.sub(r"(dsh-auth-\S+|v1\.\S+)", "<redacted>", cleaned)
    return cleaned[:_MESSAGE_MAX]


def _check_status(status: int, rejected: str) -> None:
    if status == 401:
        raise BridgeError(AUTH, "DSH authentication rejected (HTTP 401)")
    if status >= 500:
        raise BridgeError(UNREACHABLE, "DSH service unavailable")
    if not 200 <= status < 300:
        raise BridgeError(rejected, "DSH HTTP request rejected")


def _post(base: str, cookie: str, method: str, request: dict, rejected: str,
          timeout: float) -> dict:
    if timeout <= 0:
        raise BridgeError(UNREACHABLE, "DSH command deadline exceeded")
    normalized, _ = _base(base)
    body = {"type": "client-request", "rpcId": uuid.uuid4().hex, "method": method,
            "payload": {"args": {"request": request}}}
    req = Request(normalized + "/api/" + method, method="POST",
                  data=json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                  headers={"Content-Type": "application/json", "Cookie": cookie})
    try:
        with urlopen(req, timeout=min(timeout, TIMEOUT_S)) as response:
            _check_status(response.status, rejected)
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        try:
            _check_status(exc.code, rejected)
        finally:
            exc.close()
        raise BridgeError(rejected, "DSH HTTP request rejected") from None
    except (URLError, OSError, HTTPException):
        raise BridgeError(UNREACHABLE, "DSH connection failed or timed out") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise BridgeError(rejected, "DSH response exceeds size limit")
    try:
        result = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        raise BridgeError(rejected, "DSH returned invalid JSON") from None
    if not isinstance(result, dict) or not isinstance(result.get("result"), dict):
        raise BridgeError(rejected, "DSH returned an invalid response")
    result = result["result"]
    if result.get("ok") is not True:
        message = _server_message(result)
        raise BridgeError(rejected, f"DSH operation rejected: {message}" if message
                          else "DSH operation rejected")
    return result


def create_session(base: str, cookie: str, workspace_id: str, *,
                   timeout: float = TIMEOUT_S) -> str:
    result = _post(base, cookie, "session/create",
                   {"workspaceId": workspace_id, "agentPreset": "standard"},
                   CREATE_REJECTED, timeout)
    value = result.get("value")
    session_id = value.get("sessionId") if isinstance(value, dict) else None
    if not isinstance(session_id, str) or not session_id.strip():
        raise BridgeError(CREATE_REJECTED, "DSH create response has no sessionId")
    return session_id


def send_prompt(base: str, cookie: str, session_id: str, text: str, *,
                timeout: float = TIMEOUT_S) -> None:
    _post(base, cookie, "session/prompt",
          {"requestId": uuid.uuid4().hex, "sessionId": session_id, "mode": "queue",
           "content": [{"type": "text", "text": text}]}, PROMPT_REJECTED, timeout)


def _arguments(argv: list[str] | None):
    parser = _Parser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new")
    for option in ("title", "prompt-file", "workspace"):
        new.add_argument("--" + option, required=True)
    new.add_argument("--base")
    new.add_argument("--credentials")
    args = parser.parse_args(argv)
    if not all(value.strip() for value in (args.title, args.prompt_file, args.workspace)):
        raise ValueError("empty command argument")
    return args


def main(argv: list[str] | None = None) -> int:
    try:
        deadline = time.monotonic() + TIMEOUT_S
        args = _arguments(argv)
        base = args.base if args.base is not None else os.environ.get("DSH_WEB_URL", "")
        if not base:
            raise BridgeError(UNREACHABLE, "set --base or DSH_WEB_URL")
        base, _ = _base(base)
        credentials = args.credentials
        if credentials is None:
            dsh_home = os.environ.get("DSH_HOME")
            if not dsh_home:
                raise BridgeError(AUTH, "set --credentials or DSH_HOME")
            credentials = Path(dsh_home) / ".credentials.yaml"
        # Read the prompt before authentication: invalid input cannot create a session.
        text = Path(args.prompt_file).read_text(encoding="utf-8")
        try:
            secret = _read_secret(Path(credentials))
        except (ValueError, OSError, UnicodeError, RecursionError):
            raise BridgeError(AUTH, "DSH credentials unavailable") from None
        cookie = sign_cookie(base, secret)
        session_id = create_session(base, cookie, args.workspace,
                                    timeout=deadline - time.monotonic())
        send_prompt(base, cookie, session_id, text, timeout=deadline - time.monotonic())
        print(json.dumps({"sessionId": session_id, "workspaceId": args.workspace}, ensure_ascii=False))
        return 0
    except BridgeError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError, UnicodeError, RecursionError):
        print("E_USAGE: invalid arguments or unreadable/invalid input files", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
