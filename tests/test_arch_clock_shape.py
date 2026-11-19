"""Exercise whole-package clock scanning through the production ARCH CLI."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest import mock
from uuid import UUID

from codist import arch_clock, clock, ledger_store
from tests.design_chain_support import write_clock_sources
from tests.support import ROOT
from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch, write_prd_registry
from tests.test_arch_v4_gates import cli, evidence, put

CLOCK_ALLOWLIST = "arch/clock-allowlist.json"
CLOCK_SOURCE = "src/codist/clock.py"
CLOCK_BYTES = (ROOT / CLOCK_SOURCE).read_bytes()
UNIMPORTED = "src/codist/namespace/nested/leaf.py"
HIT = "from datetime import date\nvalue = date.today()\n"
PROBE_DIR = "src/codist/probe_dir"
ENCODED_HIT = b"# coding: unicode_escape\n" rb"# fixture\x0afrom datetime import date; value = date.today()" b"\n"
SHAPES = ("date.today()", "clock.now()", "time.time(123)", "time(123)")
NON_SHAPES = (
    "ctx['today']", "date.fromisoformat('2000-01-01')", "date(2000,1,1)", "obj.Today()",
    "obj.today", "'clock.now()'", "t()",
)


def clock_case(root, source=UNIMPORTED):
    block = case(root)
    block["revision"] = 2
    path = write_arch(root, block)
    put(root, source, HIT)
    row = dict(path=source, line=2, due=block["revision"], owner="supervisor", reason="fixture")
    return path, row


def unavailable_source_case(root):
    block = case(root)
    evidence(block).update(path="prd/REGISTRY.json", kind="artifact")
    for row in block["modules"]:
        row["status"] = "planned"
    block["target_state"][0]["modules"] = [row["id"] for row in block["modules"]]
    alternate = root / "alternate"
    alternate.mkdir()
    write_prd_registry(alternate)
    return write_arch(root, block), alternate


def link_probe_dir(root, *, junction=False):
    target = root / "link_target"
    put(target, "leaf.py", HIT)
    probe_dir = root / PROBE_DIR
    if junction:
        result = subprocess.run(["cmd", "/c", "mklink", "/J", str(probe_dir), str(target)],
                                capture_output=True, check=False)
        if result.returncode:
            return f"mklink /J exited {result.returncode}"
        return None
    try:
        probe_dir.symlink_to(target, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) is not None:
            return f"WinError {exc.winerror}: {exc.strerror}"
        return f"errno {exc.errno}: {exc.strerror}"
    except NotImplementedError as exc:
        return str(exc)
    return None


class ClockTest(unittest.TestCase):
    def test_epoch_values_are_typed_and_follow_the_wall_clock(self):
        for now, expected in ((clock.now_ms, [1700000000125, 1700000001250]),
                              (clock.now_epoch, [1700000000.125, 1700000001.25])):
            with self.subTest(function=now.__name__):
                with mock.patch.object(clock.time, "time", side_effect=[1700000000.125, 1700000001.25]):
                    first, second = now(), now()
                self.assertEqual([first, second], expected)
                self.assertIs(type(first), type(expected[0]))
                self.assertIs(type(second), type(expected[1]))
                self.assertLess(first, second)

    def test_utc_values_are_aware_and_follow_the_wall_clock(self):
        expected = [datetime(2026, 11, 19, second=second, tzinfo=timezone.utc) for second in (0, 1)]
        with mock.patch.object(clock, "datetime") as datetime_stub:
            datetime_stub.now.side_effect = expected
            first, second = clock.utc_now(), clock.utc_now()
        self.assertEqual(datetime_stub.now.call_args_list, [mock.call(timezone.utc)] * 2)
        self.assertEqual([first, second], expected)
        self.assertIs(type(first), datetime)
        self.assertIs(type(second), datetime)
        self.assertLess(first, second)

    def test_ledger_timestamp_truncates_millisecond_and_second_boundaries(self):
        second = datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc)
        for nanoseconds, expected in (
            (999_900, "2023-11-14T22:13:20.000Z"),
            (1_000_000, "2023-11-14T22:13:20.001Z"),
            (125_000_000, "2023-11-14T22:13:20.125Z"),
            (999_999_900, "2023-11-14T22:13:20.999Z"),
            (1_000_000_000, "2023-11-14T22:13:21.000Z"),
        ):
            with self.subTest(nanoseconds=nanoseconds):
                instant = second + timedelta(microseconds=nanoseconds // 1000)
                epoch = (1_700_000_000_000_000_000 + nanoseconds) / 1_000_000_000
                with (mock.patch.object(clock, "utc_now", return_value=instant) as utc_now,
                      mock.patch.object(clock.time, "time", return_value=epoch)):
                    self.assertEqual(ledger_store.utc_now_ms().encode("ascii"), expected.encode("ascii"))
                utc_now.assert_called_once_with()

    def test_uuid_keeps_millisecond_stamp(self):
        millis = 1700000000125
        with mock.patch.object(clock, "now_ms", return_value=millis):
            value = UUID(ledger_store.uuid7())
        self.assertEqual(value.version, 7)
        self.assertEqual(value.int >> 80, millis)


class ArchClockPackageTest(unittest.TestCase):
    def assert_seal_rejected(self, root):
        [finding] = arch_clock.check(root, 20)
        self.assertEqual((finding["code"], finding["path"]), ("E_ARCH_CLOCK_STRUCTURE", CLOCK_SOURCE))
        return finding["message"]

    def assert_clock_check(self, path, root, locations=(), other=(), *, ignore_layer_imports=False):
        status, raw = cli(path, root)
        findings = json.loads(raw)["findings"]
        codes = [row["code"] for row in findings]
        ignored = {code for code in codes if ignore_layer_imports and code.startswith("E_ARCH_LAYER_IMPORT")}
        self.assertEqual(status, 2 if locations or other or ignored else 0, raw)
        self.assertEqual([row["path"] for row in findings if row["code"] == "E_ARCH_CLOCK_READ"], list(locations))
        self.assertEqual([code for code in codes if code != "E_ARCH_CLOCK_READ" and code not in ignored], list(other))
        return [row["message"] for row in findings if row["code"] == "E_ARCH_CLOCK_READ"]

    def test_unimported_top_level_and_nested_modules_are_scanned(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, row = clock_case(root)
            self.assert_clock_check(path, root, [f"{UNIMPORTED}:2"])
            top_level = "src/codist/sibling.py"
            put(root, top_level, HIT)
            self.assert_clock_check(path, root, [f"{UNIMPORTED}:2", f"{top_level}:2"])
            put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, path=top_level)]))
            self.assert_clock_check(path, root)

    def test_nested_sources_keep_their_actual_extension_case_in_findings(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = "src/codist/sub/helper.PY"
            path, _ = clock_case(root, source)
            mixed_case = "src/codist/sub/other.Py"
            put(root, mixed_case, HIT)
            messages = self.assert_clock_check(path, root, [f"{source}:2", f"{mixed_case}:2"])
            self.assertTrue(all("未列入允许清单" in message for message in messages))

    def test_twelve_hits_require_twelve_registrations_at_the_same_positions(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, row = clock_case(root)
            extra = "src/codist/namespace/extra.py"
            put(root, extra, "date.today()\n" * 11)
            rows = [row, *(dict(row, path=extra, line=line) for line in range(1, 12))]
            put(root, CLOCK_ALLOWLIST, json.dumps(rows))
            self.assert_clock_check(path, root)
            rows[-1] = dict(rows[-1], line=12)
            put(root, CLOCK_ALLOWLIST, json.dumps(rows))
            self.assert_clock_check(path, root, [f"{extra}:11", "/clock-allowlist/11"])

    def test_root_and_nested_initializers_are_scanned_without_imports(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, case(root))
            initializers = [f"src/codist/{name}__init__.py" for name in ("", "outer/", "outer/namespace/inner/")]
            for source in initializers:
                put(root, source, HIT)
            self.assert_clock_check(path, root, [f"{source}:2" for source in initializers])

    def test_import_statements_do_not_define_scope_or_require_targets(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, case(root))
            put(root, "src/codist/__init__.py", "from .missing import *\nfrom .pkg import leaf\n")
            put(root, "src/codist/pkg/__init__.py", "from . import absent\n__all__ = ['leaf']\n")
            self.assert_clock_check(path, root, ignore_layer_imports=True)

    def test_each_exception_covers_one_call_on_its_line(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, row = clock_case(root)
            put(root, CLOCK_ALLOWLIST, json.dumps([row]))
            self.assert_clock_check(path, root)
            put(root, UNIMPORTED, HIT.rstrip() + "; extra = date.today()\n")
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:2"])
            self.assertIn("同一行第 2 次调用，未登记", message)
            put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, reason="second fixture")]))
            self.assert_clock_check(path, root)

    def test_unused_exceptions_block_at_their_list_indices(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, row = clock_case(root)
            put(root, CLOCK_ALLOWLIST, json.dumps([row, dict(row, reason="second fixture")]))
            [message] = self.assert_clock_check(path, root, ["/clock-allowlist/1"])
            self.assertIn(f"({UNIMPORTED},2) 登记了 2 条但只命中 1 次", message)
            put(root, UNIMPORTED, "value = None\n")
            put(root, CLOCK_ALLOWLIST, json.dumps([row]))
            [message] = self.assert_clock_check(path, root, ["/clock-allowlist/0"])
            self.assertIn(f"({UNIMPORTED},2) 登记了 1 条但只命中 0 次", message)
            (root / UNIMPORTED).unlink()
            self.assert_clock_check(path, root, ["/clock-allowlist/0"])

    def test_expired_exception_blocks_at_call_site(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, row = clock_case(root)
            put(root, CLOCK_ALLOWLIST, json.dumps([dict(row, due=row["due"] - 1)]))
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:2"])
            self.assertIn("date.today()", message)
            self.assertIn("例外已到期（rev1）", message)

    def test_checklist_decision_read_cannot_omit_due(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            source = "src/codist/checklist.py"
            put(root, source, "\n" * 1207 + "def check_rows(today=None):\n    day, seen = today or date.today(), set()\n")
            row = dict(path=source, line=1209, owner="supervisor", due=20, reason="fixture")
            put(root, CLOCK_ALLOWLIST, json.dumps([row]))
            self.assertEqual(arch_clock.check(root, 20), [])
            row.pop("due")
            put(root, CLOCK_ALLOWLIST, json.dumps([row]))
            invalid, unregistered = arch_clock.check(root, 20)
            self.assertEqual((invalid["code"], invalid["path"]), ("E_ARCH_CLOCK_READ", "/clock-allowlist/0"))
            self.assertIn("due", invalid["message"])
            self.assertEqual((unregistered["code"], unregistered["path"]), ("E_ARCH_CLOCK_READ", f"{source}:1209"))
            self.assertIn("未列入允许清单", unregistered["message"])

    def test_only_the_eight_dated_exceptions_expire_after_rev20(self):
        rows = json.loads((ROOT / CLOCK_ALLOWLIST).read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(row["due"] == 20 and row["path"] != CLOCK_SOURCE for row in rows))
        self.assertEqual(arch_clock.check(ROOT, 20), [])
        for revision in (21, 100):
            with self.subTest(revision=revision):
                findings = arch_clock.check(ROOT, revision)
                self.assertCountEqual(
                    [(row["code"], row["path"]) for row in findings],
                    [("E_ARCH_CLOCK_READ", f"{row['path']}:{row['line']}") for row in rows],
                )
                self.assertTrue(all("例外已到期（rev20）" in row["message"] for row in findings))

    def test_approved_bytes_are_parsed_once_and_never_scanned_for_calls(self):
        self.assertEqual(sha256(CLOCK_BYTES).hexdigest(), arch_clock.CLOCK_SEAL)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            target.write_bytes(CLOCK_BYTES)
            with (mock.patch.object(ast, "parse", wraps=ast.parse) as parse,
                  mock.patch.object(arch_clock, "_calls", wraps=arch_clock._calls) as calls):
                self.assertEqual(arch_clock.check(root, 20), [])
                parse.assert_called_once_with(CLOCK_BYTES, filename=str(target))
                calls.assert_not_called()

    def test_any_change_to_clock_bytes_breaks_the_seal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            body = CLOCK_BYTES
            millis_return = b"return int(time.time() * 1000)"
            for label, mutated in (
                ("one byte", body.replace(b"1000", b"1001")),
                ("constant return", body.replace(millis_return, b"return 0")),
                ("default reads clock", body.replace(b"now_ms()", b"now_ms(stamp=time.time())")
                 .replace(millis_return, b"return int(stamp * 1000)")),
                ("docstring", body.replace(millis_return, b'"""Milliseconds."""\n    ' + millis_return)),
                ("duplicate function", body + b"\ndef now_ms():\n    return 0\n"),
                ("renamed function", body.replace(b"def now_ms", b"def other")),
                ("missing import", body.replace(b"import time\n", b"")),
                ("CRLF", body.replace(b"\n", b"\r\n")),
            ):
                with self.subTest(label=label):
                    target.write_bytes(mutated)
                    self.assertIn("CLOCK_SEAL", self.assert_seal_rejected(root))

    def test_matching_seal_still_requires_parsable_source(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            invalid = b"def broken(\n"
            target.write_bytes(invalid)
            with mock.patch.object(arch_clock, "CLOCK_SEAL", sha256(invalid).hexdigest()):
                self.assertIn("SyntaxError", self.assert_seal_rejected(root))

    def test_seal_preflight_rejects_missing_mismatched_and_invalid_source(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            invalid = b"def broken(\n"
            for source, seal, message in (
                (None, arch_clock.CLOCK_SEAL, "普通文件"),
                (CLOCK_BYTES + b"\n", arch_clock.CLOCK_SEAL, "CLOCK_SEAL"),
                (invalid, sha256(invalid).hexdigest(), "SyntaxError"),
            ):
                with self.subTest(message=message), mock.patch.object(arch_clock, "CLOCK_SEAL", seal):
                    if source is not None:
                        target.write_bytes(source)
                    [finding] = arch_clock.check_seal(root)
                    self.assertEqual((finding["code"], finding["path"]), ("E_ARCH_CLOCK_STRUCTURE", CLOCK_SOURCE))
                    self.assertIn(message, finding["message"])

    def test_clock_requires_exact_filename_and_a_regular_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            self.assert_seal_rejected(root)
            alternate = target.with_name("Clock.PY")
            alternate.write_bytes(CLOCK_BYTES)
            self.assert_seal_rejected(root)
            alternate.unlink()
            target.mkdir()
            self.assert_seal_rejected(root)

    def test_clock_rejects_shadow_entries(self):
        for shadow in ("clock/__init__.py", "CLOCK/__init__.PY", "Clock.pYi", "clock.PYC", "CLOCK.PyD"):
            with self.subTest(shadow=shadow), TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_clock_sources(root)
                put(root, "src/codist/" + shadow, "")
                self.assertIn("同名遮蔽", self.assert_seal_rejected(root))

    def test_bare_clock_file_can_coexist_with_sealed_source(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            put(root, "src/codist/clock", "plain file\n")
            self.assertEqual(arch_clock.check(root, 20), [])

    def test_bare_clock_links_still_shadow(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            bare = (root / CLOCK_SOURCE).with_name("clock")
            bare.touch()
            for method in ("is_symlink", "is_junction"):
                with self.subTest(method=method), mock.patch.object(Path, method, lambda entry: entry == bare):
                    self.assertIn("同名遮蔽", self.assert_seal_rejected(root))

    def test_clock_rejects_case_variant_alongside_exact_name(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            target = root / CLOCK_SOURCE
            entries = [*target.parent.iterdir(), target.with_name("Clock.PY")]
            with mock.patch.object(Path, "iterdir", return_value=iter(entries)):
                self.assertIn("同名遮蔽", self.assert_seal_rejected(root))

    def test_clock_rejects_link_metadata_before_reading(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            for location in (root / CLOCK_SOURCE, root / "src/codist"):
                for method in ("is_symlink", "is_junction"):
                    with (self.subTest(location=location.name, method=method),
                          mock.patch.object(Path, method, lambda entry: entry == location),
                          mock.patch.object(Path, "read_bytes") as read):
                        self.assertIn("非链接", self.assert_seal_rejected(root))
                        read.assert_not_called()

    def test_clock_rejects_real_file_symlink_even_with_approved_target(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / CLOCK_SOURCE
            target.parent.mkdir(parents=True)
            approved = root / "approved.py"
            approved.write_bytes(CLOCK_BYTES)
            try:
                target.symlink_to(approved)
            except OSError as exc:
                error = f"WinError {exc.winerror}" if getattr(exc, "winerror", None) else f"errno {exc.errno}"
                self.skipTest(f"cannot create file symlink: {error}: {exc.strerror}")
            except NotImplementedError:
                self.skipTest("file symlinks are unavailable")
            self.assert_seal_rejected(root)

    def test_prd_confirm_cannot_reintroduce_an_unregistered_clock_read(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            source = "src/codist/prd.py"
            body = (ROOT / source).read_text(encoding="utf-8")
            stamp_line = next(line for line, text in enumerate(body.splitlines(), 1) if "stamp = at or clock.utc_now()" in text)
            mutated = body.replace("stamp = at or clock.utc_now()", "stamp = at or datetime.now(timezone.utc)")
            put(root, source, mutated)
            rows = [row for row in json.loads((ROOT / CLOCK_ALLOWLIST).read_text(encoding="utf-8")) if row["path"] == source]
            put(root, CLOCK_ALLOWLIST, json.dumps(rows))
            [finding] = arch_clock.check(root, 20)
            self.assertEqual((finding["code"], finding["path"]), ("E_ARCH_CLOCK_READ", f"{source}:{stamp_line}"))
            self.assertIn("未列入允许清单", finding["message"])

    def test_missing_clock_source_fails_closed_via_cli(self):
        with TemporaryDirectory() as tmp:
            path, root = unavailable_source_case(Path(tmp))
            for source in (None, "src/codist/notes.txt", "src/codist/__init__.py"):
                with self.subTest(source=source):
                    if source is not None:
                        put(root, source, "")
                    status, raw = cli(path, root)
                    self.assertEqual(status, 2, raw)
                    findings = json.loads(raw)["findings"]
                    self.assertIn(("E_ARCH_CLOCK_STRUCTURE", CLOCK_SOURCE),
                                  [(row["code"], row["path"]) for row in findings])

    def test_real_directory_symlink_is_rejected_without_scanning_target(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, case(root))
            reason = link_probe_dir(root)
            if reason is not None:
                self.skipTest(f"cannot create directory symlink: {reason}")
            [message] = self.assert_clock_check(path, root, [PROBE_DIR])
            self.assertIn("静态扫描不跟随", message)

    @unittest.skipUnless(os.name == "nt", "Windows junctions only")
    def test_real_directory_junction_is_rejected_without_scanning_target(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, case(root))
            reason = link_probe_dir(root, junction=True)
            if reason is not None:
                self.skipTest(f"cannot create directory junction: {reason}")
            [message] = self.assert_clock_check(path, root, [PROBE_DIR])
            self.assertIn("静态扫描不跟随", message)

    def test_plain_probe_directory_reports_call_site(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = f"{PROBE_DIR}/leaf.py"
            path, _ = clock_case(root, source)
            [message] = self.assert_clock_check(path, root, [f"{source}:2"])
            self.assertIn("date.today()", message)

    def test_nested_links_fail_closed_without_link_privileges(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root, f"{PROBE_DIR}/leaf.py")
            for method in ("is_symlink", "is_junction"):
                with self.subTest(method=method):
                    with mock.patch.object(Path, method, lambda entry: entry == root / PROBE_DIR):
                        [message] = self.assert_clock_check(path, root, [PROBE_DIR])
                    self.assertIn("静态扫描不跟随", message)

    def test_directory_symlink_is_rejected_when_walk_lists_it_as_a_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root, f"{PROBE_DIR}/leaf.py")
            walk_rows = [(root / "src/codist", [], ["probe_dir", "checklist.py", "sibling.py"])]
            with (mock.patch.object(Path, "walk", return_value=iter(walk_rows)),
                  mock.patch.object(Path, "is_symlink", lambda entry: entry == root / PROBE_DIR)):
                self.assert_clock_check(path, root, [PROBE_DIR])

    def test_declared_unicode_escape_exposes_clock_call(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            (root / UNIMPORTED).write_bytes(ENCODED_HIT)
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:3"])
            self.assertIn("date.today()", message)

    def test_utf8_without_encoding_declaration_keeps_call_site(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            put(root, UNIMPORTED, HIT.rstrip() + "  # 普通 UTF-8\n")
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:2"])
            self.assertIn("date.today()", message)

    def test_unparseable_source_fails_closed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            put(root, UNIMPORTED, "pass\ndef broken(\n")
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:2"], ignore_layer_imports=True)
            self.assertIn("SyntaxError", message)
            put(root, UNIMPORTED, "# coding: unknown_codist_codec\n" + HIT)
            [message] = self.assert_clock_check(path, root, [UNIMPORTED], ignore_layer_imports=True)
            self.assertIn("SyntaxError", message)

    def test_only_matching_call_shapes_block(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            put(root, UNIMPORTED, "\n".join(NON_SHAPES) + "\n")
            self.assert_clock_check(path, root)
            put(root, UNIMPORTED, "\n".join((*SHAPES, *NON_SHAPES)) + "\n")
            messages = self.assert_clock_check(path, root, [f"{UNIMPORTED}:{line}" for line in range(1, 5)])
            self.assertEqual([message.split()[0] for message in messages], list(SHAPES))

    def test_calls_in_nested_code_and_with_arbitrary_receivers(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            put(root, UNIMPORTED, "class Example:\n    async def check(self):\n"
                                 "        return datetime(2000, 1, 1).time()\n")
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:3"])
            self.assertIn("datetime(2000, 1, 1).time()", message)
