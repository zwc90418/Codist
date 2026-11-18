"""Exercise whole-package clock scanning through the production ARCH CLI."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch, write_prd_registry
from tests.test_arch_v4_gates import cli, evidence, put

CLOCK_ALLOWLIST = "arch/clock-allowlist.json"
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


class ArchClockPackageTest(unittest.TestCase):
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

    def test_missing_and_empty_source_root_fail_closed(self):
        with TemporaryDirectory() as tmp:
            path, root = unavailable_source_case(Path(tmp))
            [message] = self.assert_clock_check(
                path, root, ["/"], ["E_ARCH_MODULE_UNREADABLE"], ignore_layer_imports=True)
            self.assertIn("无法遍历 src/codist", message)
            put(root, "src/codist/notes.txt", "date.today()\n")
            [message] = self.assert_clock_check(
                path, root, ["/"], ["E_ARCH_MODULE_UNREADABLE"], ignore_layer_imports=True)
            self.assertIn("没有 .py 文件", message)
            put(root, "src/codist/__init__.py", "")
            self.assert_clock_check(path, root, other=["E_ARCH_MODULE_UNREADABLE"], ignore_layer_imports=True)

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

    def test_root_and_nested_links_fail_closed_without_link_privileges(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root, f"{PROBE_DIR}/leaf.py")
            for location in ("src/codist", PROBE_DIR):
                for method in ("is_symlink", "is_junction"):
                    with self.subTest(location=location, method=method):
                        with mock.patch.object(Path, method, lambda entry: entry == root / location):
                            [message] = self.assert_clock_check(path, root, [location])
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
            self.assertEqual([message.split()[0] for message in messages],
                             ["date.today()", "clock.now()", "time.time()", "time()"])

    def test_calls_in_nested_code_and_with_arbitrary_receivers(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _ = clock_case(root)
            put(root, UNIMPORTED, "class Example:\n    async def check(self):\n"
                                 "        return datetime(2000, 1, 1).time()\n")
            [message] = self.assert_clock_check(path, root, [f"{UNIMPORTED}:3"])
            self.assertIn("datetime(2000, 1, 1).time()", message)
