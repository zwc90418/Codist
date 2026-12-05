"""T07 / AC-71: fixed cookie bytes and strictly offline CLI/HTTP evidence."""

from __future__ import annotations

import base64
import builtins
import contextlib
import io
import json
import os
import runpy
import socket
import sys
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

import codist.dsh_bridge as bridge

FIXTURES = Path(__file__).parent / "fixtures/dsh"
BASE = "http://127.0.0.1:9"
SECRET = bytes(range(32))  # Public fixture, never read real credentials.
SECRET_TEXT = base64.urlsafe_b64encode(SECRET).decode().rstrip("=")
GOLDEN_NAME = "dsh-auth-7aZxrzArsIMdz4qd2f2hbwdPJMwGKvlIGlZy64mNke4"
GOLDEN_VALUE = (
    "v1.eyJ2ZXJzaW9uIjoxLCJhdXRob3JpdHkiOiIxMjcuMC4wLjE6OSIsImlzc3VlZEF0"
    "IjoxNzAwMDAwMDAwMDAwLCJleHBpcmVzQXQiOjE3MDA2MDQ4MDAwMDB9."
    "396QcpX__JHjSlG-TMRq2_FRL_hiQZOlj5uc--i7FW4"
)


def response(name: str | None = None, *, value: object = None, status: int = 200):
    body = ((FIXTURES / name).read_bytes() if name else
            json.dumps(value if value is not None else {"result": {"ok": True}}).encode())
    result = io.BytesIO(body)
    result.status = status
    return result


def http_error(name: str) -> HTTPError:
    value = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    return HTTPError(BASE, value["status"], SECRET_TEXT, {},
                     io.BytesIO(json.dumps(value["body"]).encode()))


class DshBridgeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for target in ("socket.socket.connect", "socket.socket.connect_ex",
                       "socket.create_connection", "socket.getaddrinfo"):
            guard = self.stack.enter_context(mock.patch(
                target, side_effect=AssertionError("real networking forbidden")))
            self.addCleanup(guard.assert_not_called)
        self.stack.enter_context(mock.patch.dict(os.environ, {
            "DSH_WEB_URL": "", "DSH_HOME": "", "PYTHONDONTWRITEBYTECODE": "1"}))

    def args(self, *extra: str) -> list[str]:
        return ["new", "--title", "t", "--prompt-file", str(FIXTURES / "prompt.txt"),
                "--workspace", "W", "--credentials", str(FIXTURES / "credentials.yaml"),
                "--base", "127.0.0.1:9", *extra]

    def run_cli(self, effects=(), *, args=None, entry=False):
        out, err = io.StringIO(), io.StringIO()
        original_open, original_io_open = builtins.open, io.open

        def readonly(opener):
            def checked(file, mode="r", *a, **kw):
                self.assertFalse(any(flag in mode for flag in "wax+"), "unexpected write")
                return opener(file, mode, *a, **kw)
            return checked

        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(out))
            stack.enter_context(contextlib.redirect_stderr(err))
            stack.enter_context(mock.patch("builtins.open", side_effect=readonly(original_open)))
            stack.enter_context(mock.patch("io.open", side_effect=readonly(original_io_open)))
            for target in ("pathlib.Path.write_text", "pathlib.Path.write_bytes", "os.open",
                           "os.mkdir", "os.replace", "os.rename", "os.remove", "os.unlink"):
                stack.enter_context(mock.patch(target, side_effect=AssertionError("unexpected write")))
            opened = stack.enter_context(mock.patch.object(bridge, "urlopen", side_effect=effects))
            argv = self.args() if args is None else args
            if entry:
                # Execute the same __main__ path as -m, keeping all guards in this process.
                stack.enter_context(mock.patch.object(sys, "argv", ["codist.dsh_bridge", *argv]))
                stack.enter_context(mock.patch.dict(sys.modules))
                sys.modules.pop("codist.dsh_bridge", None)
                stack.enter_context(mock.patch("urllib.request.build_opener",
                                               return_value=mock.Mock(open=opened)))
                with self.assertRaises(SystemExit) as stopped:
                    runpy.run_module("codist.dsh_bridge", run_name="__main__", alter_sys=True)
                code = stopped.exception.code
            else:
                code = bridge.main(argv)
        for text in (out.getvalue(), err.getvalue()):
            self.assertNotIn(SECRET_TEXT, text)
            self.assertNotIn(repr(SECRET), text)
            self.assertNotIn("dsh-auth-", text)
            self.assertNotIn("Traceback", text)
        return code, out.getvalue(), err.getvalue(), opened

    def assert_failure(self, effects, code: str, calls: int = 1, **kwargs):
        exit_code, out, err, opened = self.run_cli(effects, **kwargs)
        self.assertEqual(exit_code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.splitlines()[0].startswith(code + ":"), err)
        self.assertEqual(opened.call_count, calls)

    def test_golden_cookie_name_value_and_seven_day_expiry(self) -> None:
        cookie = bridge.sign_cookie(BASE, SECRET, issued_at=1700000000000)
        name, value = cookie.split("=", 1)
        self.assertEqual(name, GOLDEN_NAME)
        self.assertEqual(value, GOLDEN_VALUE)
        self.assertEqual(cookie.encode(), (GOLDEN_NAME + "=" + GOLDEN_VALUE).encode())
        body = value.split(".")[1]
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        self.assertEqual(payload, {"version": 1, "authority": "127.0.0.1:9",
                                  "issuedAt": 1700000000000, "expiresAt": 1700604800000})

    def test_cookie_authority_and_injected_expiry(self) -> None:
        original = bridge.sign_cookie(BASE, SECRET, issued_at=1700000000000)
        self.assertEqual(original, bridge.sign_cookie("127.0.0.1:9", SECRET,
                                                     issued_at=1700000000000))
        self.assertNotEqual(original, bridge.sign_cookie("127.0.0.1:10", SECRET,
                                                        issued_at=1700000000000))
        self.assertNotEqual(original, bridge.sign_cookie(BASE, SECRET,
                            issued_at=1700000000000, expires_at=1700000000001))

    def test_default_cookie_clock_is_injectable(self) -> None:
        with mock.patch.object(bridge.time, "time", return_value=1700000000):
            self.assertEqual(bridge.sign_cookie(BASE, SECRET), GOLDEN_NAME + "=" + GOLDEN_VALUE)

    def test_invalid_cookie_inputs(self) -> None:
        for kwargs in ({"expires_at": 1700000000000}, {"expires_at": 1700000000000 - 1},
                       {"expires_at": 1700000000000 + 31 * 86400000}, {"issued_at": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                bridge.sign_cookie(BASE, SECRET, **({"issued_at": 1700000000000} | kwargs))
        with self.assertRaises(ValueError):
            bridge.sign_cookie(BASE, b"too short")

    def test_auth_401_at_either_stage(self) -> None:
        self.assert_failure([http_error("auth-401.json")], "E_DSH_AUTH")
        self.assert_failure([response("create-ok.json"), http_error("auth-401.json")],
                            "E_DSH_AUTH", 2)

    def test_connection_failure_and_timeout(self) -> None:
        for failure in (URLError(SECRET_TEXT), ConnectionRefusedError(SECRET_TEXT),
                        TimeoutError(SECRET_TEXT)):
            with self.subTest(failure=type(failure).__name__):
                self.assert_failure([failure], "E_DSH_UNREACHABLE")

    def test_create_business_rejection(self) -> None:
        self.assert_failure([response("create-rejected.json")], "E_DSH_CREATE_REJECTED")

    def test_create_http_rejection(self) -> None:
        self.assert_failure([http_error("prompt-4xx.json")], "E_DSH_CREATE_REJECTED")

    def test_prompt_http_rejection(self) -> None:
        self.assert_failure([response("create-ok.json"), http_error("prompt-4xx.json")],
                            "E_DSH_PROMPT_REJECTED", 2)

    def test_prompt_business_rejection(self) -> None:
        self.assert_failure([response("create-ok.json"), response("create-rejected.json")],
                            "E_DSH_PROMPT_REJECTED", 2)

    def test_prompt_transport_failure(self) -> None:
        self.assert_failure([response("create-ok.json"), URLError(SECRET_TEXT)],
                            "E_DSH_UNREACHABLE", 2)

    def test_success_two_posts_and_output(self) -> None:
        code, out, err, opened = self.run_cli([response("create-ok.json"), response()])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), {"sessionId": "session-test", "workspaceId": "W"})
        self.assertEqual(opened.call_count, 2)
        create, prompt = [call.args[0] for call in opened.call_args_list]
        self.assertEqual([req.full_url for req in (create, prompt)],
                         [BASE + "/api/session/create", BASE + "/api/session/prompt"])
        for call in opened.call_args_list:
            req = call.args[0]
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(req.get_header("Content-type"), "application/json")
            self.assertTrue(req.get_header("Cookie").startswith(GOLDEN_NAME + "=v1."))
            self.assertGreater(call.kwargs["timeout"], 0)
            self.assertLessEqual(call.kwargs["timeout"], 60)
        self.assertEqual(create.get_header("Cookie"), prompt.get_header("Cookie"))
        first, second = json.loads(create.data), json.loads(prompt.data)
        for body, method in ((first, "session/create"), (second, "session/prompt")):
            self.assertEqual(set(body), {"type", "rpcId", "method", "payload"})
            self.assertEqual(body["type"], "client-request")
            self.assertEqual(body["method"], method)
            self.assertTrue(body["rpcId"])
            self.assertEqual(set(body["payload"]), {"args"})
            self.assertEqual(set(body["payload"]["args"]), {"request"})
        self.assertNotEqual(first["rpcId"], second["rpcId"])
        self.assertEqual(first["payload"]["args"]["request"],
                         {"workspaceId": "W", "agentPreset": "standard"})
        request = second["payload"]["args"]["request"]
        self.assertTrue(request.pop("requestId"))
        self.assertEqual(request, {"sessionId": "session-test", "mode": "queue", "content": [
            {"type": "text", "text": (FIXTURES / "prompt.txt").read_text(encoding="utf-8")}]})
        self.assertNotIn(SECRET_TEXT, prompt.data.decode())

    def test_main_entry_unreachable_c02(self) -> None:
        self.assert_failure([URLError("offline connection refused")], "E_DSH_UNREACHABLE",
                            entry=True)

    def test_environment_defaults_and_explicit_overrides(self) -> None:
        args = self.args()[:-4]  # omit --credentials and --base
        with mock.patch.dict(os.environ, {"DSH_WEB_URL": BASE, "DSH_HOME": str(FIXTURES)}):
            with mock.patch.object(bridge.Path, "read_text", autospec=True,
                                   side_effect=lambda path, **kw: (
                                       (FIXTURES / "credentials.yaml").read_bytes().decode()
                                       if path.name == ".credentials.yaml" else "prompt")) as read:
                self.assertEqual(self.run_cli([response("create-ok.json"), response()], args=args)[0], 0)
                self.assertIn(FIXTURES / ".credentials.yaml", [c.args[0] for c in read.call_args_list])
        with mock.patch.dict(os.environ, {"DSH_WEB_URL": "invalid", "DSH_HOME": "missing"}):
            self.assertEqual(self.run_cli([response("create-ok.json"), response()])[0], 0)

    def test_missing_environment_fails_closed(self) -> None:
        for args, expected in ((self.args()[:-2], "E_DSH_UNREACHABLE"),
                               (self.args()[:-4] + self.args()[-2:], "E_DSH_AUTH")):
            with self.subTest(expected=expected):
                code, out, err, opened = self.run_cli(args=args)
                self.assertEqual((code, out), (2, ""))
                self.assertTrue(err.splitlines()[0].startswith(expected + ":"), err)
                opened.assert_not_called()

    def test_missing_credentials_auth_without_http(self) -> None:
        code, out, err, opened = self.run_cli(
            args=self.args("--credentials", str(FIXTURES / "missing.yaml")), entry=True)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "E_DSH_AUTH: DSH credentials unavailable\n")
        opened.assert_not_called()

    def test_credentials_read_failures_auth_without_http(self) -> None:
        for failure in (FileNotFoundError(2, SECRET_TEXT, SECRET_TEXT),
                        PermissionError(13, SECRET_TEXT, SECRET_TEXT),
                        UnicodeDecodeError("utf-8", b"\xff", 0, 1, SECRET_TEXT),
                        RecursionError(SECRET_TEXT)):
            with self.subTest(failure=type(failure).__name__):
                with mock.patch.object(bridge.Path, "read_text", side_effect=["prompt", failure]):
                    code, out, err, opened = self.run_cli()
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err, "E_DSH_AUTH: DSH credentials unavailable\n")
                opened.assert_not_called()

    def test_cli_missing_parameters(self) -> None:
        for args in ([], ["new"], self.args()[:3] + self.args()[5:],
                     self.args()[:5] + self.args()[7:], self.args() + ["--unknown"]):
            with self.subTest(args=args):
                code, out, err, opened = self.run_cli(args=args)
                self.assertEqual((code, out), (3, ""))
                self.assertTrue(err.startswith("E_USAGE:"))
                opened.assert_not_called()

    def test_missing_prompt_is_usage_error_without_http(self) -> None:
        for credentials in ("credentials.yaml", "missing.yaml"):
            with self.subTest(credentials=credentials):
                code, out, err, opened = self.run_cli(args=self.args(
                    "--prompt-file", str(FIXTURES / "missing.txt"),
                    "--credentials", str(FIXTURES / credentials)))
                self.assertEqual((code, out), (3, ""))
                self.assertTrue(err.splitlines()[0].startswith("E_USAGE:"), err)
                opened.assert_not_called()

    def test_unreadable_or_invalid_utf8_prompt(self) -> None:
        for failure in (FileNotFoundError(SECRET_TEXT), PermissionError(SECRET_TEXT),
                        UnicodeError(SECRET_TEXT)):
            with self.subTest(failure=type(failure).__name__):
                with mock.patch.object(bridge.Path, "read_text", side_effect=failure):
                    code, _, err, opened = self.run_cli()
                self.assertEqual(code, 3)
                self.assertTrue(err.startswith("E_USAGE:"))
                opened.assert_not_called()

    def test_invalid_base_is_usage_error_without_http(self) -> None:
        for base in ("ftp://127.0.0.1:9", "http://user:pass@127.0.0.1:9",
                     BASE + "/api", BASE + "?token=bad", BASE + "#fragment",
                     "http://", "127.0.0.1:99999", "127.0.0.1:9\nsecret"):
            with self.subTest(base=base):
                code, _, err, opened = self.run_cli(args=self.args("--base", base))
                self.assertEqual(code, 3)
                self.assertTrue(err.startswith("E_USAGE:"))
                opened.assert_not_called()

    def test_credentials_mapping_and_quotes(self) -> None:
        credentials = ('records:\n  unrelated:\n    kind: other\n    payload:\n'
                       '      secret: ignored\n  client-connection/browser-session:\n'
                       '    kind: client-connection\n    payload:\n'
                       f'      secret: "{SECRET_TEXT}" # public fixture\n')
        original = bridge.Path.read_text
        with mock.patch.object(bridge.Path, "read_text", autospec=True,
                               side_effect=lambda path, **kw: credentials if path.suffix == ".yaml"
                               else original(path, **kw)):
            self.assertEqual(self.run_cli([response("create-ok.json"), response()])[0], 0)

    def test_top_level_refs_are_not_parsed(self) -> None:
        """顶层 ``refs:`` 段不参与解析：值跨行或不合法都不该拖垮 records。"""
        base = ('records:\n  client-connection/browser-session:\n'
                '    kind: client-connection\n    payload:\n'
                f'      secret: "{SECRET_TEXT}"\n')
        for credentials in (
            base + 'refs:\n  SOME_ACCOUNT:\n    value: "{"\n',
            'refs:\n  SOME_ACCOUNT:\n    value: "{"\n' + base,
        ):
            with self.subTest(order="refs-after" if credentials.endswith(base) else "refs-before"):
                original = bridge.Path.read_text
                with mock.patch.object(bridge.Path, "read_text", autospec=True,
                                       side_effect=lambda path, **kw: credentials
                                       if path.suffix == ".yaml" else original(path, **kw)):
                    self.assertEqual(self.run_cli([response("create-ok.json"), response()])[0], 0)

    def test_invalid_or_ambiguous_credentials_fail_before_http(self) -> None:
        valid = (FIXTURES / "credentials.yaml").read_text(encoding="utf-8")
        original = bridge.Path.read_text
        for credentials in ("records: []", valid.replace("client-connection", "other"),
                            valid.replace(SECRET_TEXT, "bad"), valid + valid,
                            valid.replace(SECRET_TEXT, '"unterminated'),
                            valid.replace(SECRET_TEXT, SECRET_TEXT + "="),
                            valid.replace(SECRET_TEXT, SECRET_TEXT[:-1] + "9"),
                            valid.replace("    payload:", "    other:"),
                            valid + f"      secret: {SECRET_TEXT}\n"):
            with self.subTest(credentials="invalid fixture"):
                with mock.patch.object(bridge.Path, "read_text", autospec=True,
                                       side_effect=lambda path, **kw: (
                                           credentials if path.suffix == ".yaml"
                                           else original(path, **kw))):
                    code, out, err, opened = self.run_cli()
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err, "E_DSH_AUTH: DSH credentials unavailable\n")
                opened.assert_not_called()

    def test_malformed_response_is_rejected_without_retry(self) -> None:
        for value in ([], {}, {"result": []}, {"result": {"ok": 1}},
                      {"result": {"ok": True}}, {"result": {"ok": True, "value": []}},
                      {"result": {"ok": True, "value": {"sessionId": ""}}}):
            with self.subTest(value=value):
                self.assert_failure([response(value=value)], "E_DSH_CREATE_REJECTED")
        bad_json = io.BytesIO(b"not JSON")
        bad_json.status = 200
        self.assert_failure([bad_json], "E_DSH_CREATE_REJECTED")

    def test_http_status_without_exception(self) -> None:
        for status, code in ((401, "E_DSH_AUTH"), (403, "E_DSH_CREATE_REJECTED"),
                             (302, "E_DSH_CREATE_REJECTED"), (503, "E_DSH_UNREACHABLE")):
            with self.subTest(status=status):
                self.assert_failure([response(status=status)], code)

    def test_shared_sixty_second_deadline(self) -> None:
        with mock.patch.object(bridge.time, "monotonic", side_effect=[0, 10, 25]):
            code, _, _, opened = self.run_cli([response("create-ok.json"), response()])
        self.assertEqual(code, 0)
        self.assertEqual([call.kwargs["timeout"] for call in opened.call_args_list], [50, 35])

    def test_deadline_exhaustion_prevents_prompt(self) -> None:
        with mock.patch.object(bridge.time, "monotonic", side_effect=[0, 1, 61]):
            self.assert_failure([response("create-ok.json")], "E_DSH_UNREACHABLE")

    def test_redirect_handler_does_not_forward_cookie(self) -> None:
        # Exercise the real opener's redirect policy without opening a socket.
        fake_opener = mock.Mock()
        with mock.patch.object(bridge, "build_opener", return_value=fake_opener) as build:
            request = bridge.Request(BASE, method="POST")
            bridge.urlopen(request, timeout=1)
        handler, = build.call_args.args
        self.assertIsNone(handler.redirect_request(request, None, 302, "redirect", {},
                                                   "http://example.invalid/"))
        fake_opener.open.assert_called_once_with(request, timeout=1)


if __name__ == "__main__":
    unittest.main()
