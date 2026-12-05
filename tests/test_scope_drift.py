"""T05 / AC-67：只读越界判定、出边认领与 import_only 的离线收据。"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.drawing_parse import parse_document
from codist.scope_drift import SCOPE_CODES, judge, parse_diff

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/scope-drift"
DRAWING = "drawings/DRW-0001.md"


def diff(path: str, before: str = "value = 1", after: str = "value = 2",
         line: int = 7, *, new: bool = False, deleted: bool = False) -> str:
    metadata = "deleted file mode 100644\n" if deleted else ""
    old = "/dev/null" if new else f"a/{path}"
    target = "/dev/null" if deleted else f"b/{path}"
    old_range = "0,0" if new else str(line)
    new_range = "0,0" if deleted else str(line)
    body = ("" if new else f"-{before}\n") + ("" if deleted else f"+{after}\n")
    return (f"diff --git a/{path} b/{path}\n{metadata}"
            f"--- {old}\n+++ {target}\n@@ -{old_range} +{new_range} @@\n{body}")


class ScopeDriftTest(unittest.TestCase):
    def setUp(self) -> None:
        self.drawing, findings = parse_document((ROOT / DRAWING).read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}

    def fixture(self, name: str) -> str:
        return (FIXTURES / name).read_text(encoding="utf-8")

    def check(self, text: str, task: str | dict = "T01") -> list[dict]:
        return judge(parse_diff(text), self.drawing, self.tasks[task] if isinstance(task, str) else task)

    def cli(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
                           PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, "-m", "codist.scope_drift", *args],
                              cwd=ROOT, env=environment, capture_output=True,
                              timeout=30, check=False)

    def fixture_cli(self, name: str) -> subprocess.CompletedProcess[bytes]:
        return self.cli("check", "--diff", f"tests/fixtures/scope-drift/{name}",
                        "--drawing", DRAWING, "--task", "T01")

    def test_import_only_single_line_is_allowed(self) -> None:
        self.assertEqual(self.check(self.fixture("import-only.diff")), [])

    def test_import_only_implementation_names_file_and_line(self) -> None:
        finding, = self.check(self.fixture("impl-line.diff"))
        self.assertEqual((finding["code"], finding["path"], finding["line"]),
                         ("E_SCOPE_DRIFT", "src/codist/drawing.py", 80))
        self.assertIn("已声明 import_only 却改了实现行", finding["detail"])

    def test_undeclared_file_is_refused(self) -> None:
        finding, = self.check(self.fixture("undeclared.diff"))
        self.assertEqual((finding["code"], finding["path"], finding["line"]),
                         ("E_SCOPE_DRIFT", "src/codist/prd_checks.py", 37))

    def test_ledger_test_belongs_to_t01(self) -> None:
        self.assertEqual(self.check(diff("tests/test_ledger.py")), [])

    def test_new_files_still_go_through_owner_derivation(self) -> None:
        """REQ-113 / B2：新建不等于免检（``is_new`` 不再整段放行）。

        ``src/codist/new_module.py`` 不在本图任何 ``path_prefix`` 下、也没有任务声明它，
        所以按规则⑦拒；声明成本任务的 ``created`` 后才放行。prd/drawings/.git 仍拒。
        """
        finding, = self.check(diff("src/codist/new_module.py", new=True))
        self.assertEqual((finding["code"], finding["path"]),
                         ("E_SCOPE_DRIFT", "src/codist/new_module.py"))
        self.assertIn("未被本任务声明", finding["detail"])
        declared = copy.deepcopy(self.tasks["T01"])
        declared["declarations"]["created"] = [
            {"path": "src/codist/new_module.py", "reason": "新模块"}]
        self.assertEqual(self.check(diff("src/codist/new_module.py", new=True), declared), [])
        for path in ("prd/NEW.md", "drawings/NEW.md", ".git/config"):
            with self.subTest(path=path):
                finding, = self.check(diff(path, new=True))
                self.assertEqual(finding["code"], "E_SCOPE_DRIFT")
                self.assertEqual(finding["path"], path)
        self.drawing["forbidden"] = []
        self.assertEqual(self.check(diff("prd/NEW.md", new=True))[0]["code"], "E_SCOPE_DRIFT")

    def test_multiline_import_is_not_provable(self) -> None:
        text = ("diff --git a/src/codist/drawing.py b/src/codist/drawing.py\n"
                "--- a/src/codist/drawing.py\n+++ b/src/codist/drawing.py\n"
                "@@ -41 +41,4 @@\n-from .ledger import Ledger\n"
                "+from .ledger_store import (\n+    Ledger,\n+    LedgerBusy,\n+)\n")
        finding, = self.check(text)
        self.assertEqual((finding["code"], finding["line"]), ("E_SCOPE_DRIFT", 41))

    def test_forbidden_import_only_declaration_is_invalid(self) -> None:
        task = copy.deepcopy(self.tasks["T01"])
        for path in ("drawings/NEW.md", "prd/NEW.md", ".git/config"):
            with self.subTest(path=path):
                task["declarations"]["import_only"] = [path]
                finding, = self.check("", task)
                self.assertEqual((finding["code"], finding["path"]),
                                 ("E_SCOPE_DECL_INVALID", path))

    def test_deleted_files_are_always_refused(self) -> None:
        for path in ("src/codist/ledger_store.py", "src/codist/drawing.py", ".git/config"):
            with self.subTest(path=path):
                finding, = self.check(diff(path, deleted=True))
                self.assertEqual((finding["code"], finding["path"], finding["line"]),
                                 ("E_SCOPE_DRIFT", path, 7))
        mode_only = "diff --git a/src/codist/ledger_store.py b/src/codist/ledger_store.py\ndeleted file mode 100644\n"
        self.assertEqual(self.check(mode_only)[0]["code"], "E_SCOPE_DRIFT")

    def test_t02_does_not_own_ledger_test(self) -> None:
        finding, = self.check(diff("tests/test_ledger.py"), "T02")
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")

    def test_scope_codes_are_closed_and_have_fix(self) -> None:
        self.assertEqual(set(SCOPE_CODES), {"E_SCOPE_DRIFT", "E_SCOPE_DECL_INVALID"})
        for spec in SCOPE_CODES.values():
            self.assertIsInstance(spec["fix"], str)
            self.assertTrue(spec["fix"].strip())

    def test_w18_w19_incoming_edges_do_not_claim_drawing_or_milestones(self) -> None:
        edges = {edge["id"]: (edge["from"], edge["to"])
                 for edge in self.drawing["architecture"]["wiring"]}
        self.assertEqual(edges["W-18"], ("drawing#main", "ledger_store#events"))
        self.assertEqual(edges["W-19"], ("milestones#main", "ledger_store#events"))
        task = copy.deepcopy(self.tasks["T01"])
        task["declarations"]["import_only"] = []  # 不让 import_only 掩盖错误认领。
        for module in ("drawing", "milestones"):
            with self.subTest(module=module):
                finding, = self.check(diff(f"src/codist/{module}.py"), task)
                self.assertEqual(finding["code"], "E_SCOPE_DRIFT")
        self.assertEqual(self.fixture_cli("impl-line.diff").returncode, 2)

    def test_w23_authority_symbol_does_not_grant_write(self) -> None:
        """AC-78 rev11：authority_of 只作引用，写权只按“模块声明 + path_prefix”判。"""
        task = {"declarations": {"authority_of": ["ledger_store#events"]}}
        self.assertEqual(self.check(diff("src/codist/ledger_store.py"), task), [])
        finding, = self.check(diff("src/codist/ledger_codes.py"), task)
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")

    def test_wiring_is_exact_symbol_outgoing_one_hop_and_ignores_entrypoints(self) -> None:
        task = {"declarations": {"authority_of": ["ledger_store#events"]}}
        self.drawing["architecture"]["wiring"].extend([
            {"from": "ledger_store#other", "to": "drawing#main"},
            {"from": "ledger_codes#spec", "to": "milestones#main"},
            {"from": "ledger_store#events", "to": "entrypoint:EP-05#main"},
        ])
        self.drawing["architecture"]["modules"].append(
            {"id": "entrypoint:EP-05", "path_prefix": "src/codist/entry.py"})
        for name in ("drawing", "milestones", "entry"):
            with self.subTest(name=name):
                self.assertEqual(self.check(diff(f"src/codist/{name}.py"), task)[0]["code"],
                                 "E_SCOPE_DRIFT")

    def test_import_only_precedes_owned_module_and_test_rules(self) -> None:
        task = {"declarations": {"authority_of": ["drawing#main"],
                                 "import_only": ["src/codist/drawing.py", "tests/test_drawing_contract.py"]}}
        for path in task["declarations"]["import_only"]:
            with self.subTest(path=path):
                self.assertEqual(self.check(diff(path), task)[0]["code"], "E_SCOPE_DRIFT")
                self.assertEqual(self.check(diff(path, "import old", "import new"), task), [])

    def test_invalid_import_only_shapes_are_findings(self) -> None:
        invalid = (None, "src/a.py", {}, [None], [3], [""], [" "],
                   ["/tmp/a.py"], ["C:/a.py"], ["C:a.py"], ["\\\\host\\a.py"],
                   ["src/../a.py"], ["src\\..\\a.py"])
        for value in invalid:
            with self.subTest(value=value):
                task = {"declarations": {"authority_of": [], "import_only": value}}
                findings = self.check("", task)
                self.assertTrue(findings)
                self.assertTrue(all(item["code"] == "E_SCOPE_DECL_INVALID" for item in findings))
                self.assertTrue(all(item["fix"] for item in findings))

    def test_forbidden_precedes_module_claim(self) -> None:
        self.drawing["forbidden"].append("src/codist/ledger_store.py")
        self.assertEqual(self.check(diff("src/codist/ledger_store.py"))[0]["code"], "E_SCOPE_DRIFT")

    def test_longest_module_test_prefix_and_exact_module_path(self) -> None:
        task = {"declarations": {"authority_of": ["ledger#main"]}}
        self.drawing["architecture"]["wiring"] = []
        for path in ("tests/test_ledger.py", "tests/test_ledger_split.py"):
            self.assertEqual(self.check(diff(path), task), [])
        for path in ("tests/test_ledger_store.py", "tests/test_ledger_store_read.py",
                     "tests/test_ledgers.py", "tests/nested/test_ledger.py",
                     "src/codist/ledger.py.extra", "src/codist/ledger_core.py"):
            with self.subTest(path=path):
                self.assertEqual(self.check(diff(path), task)[0]["code"], "E_SCOPE_DRIFT")

    def test_parse_multiple_files_hunks_context_and_both_line_numbers(self) -> None:
        text = ("diff --git a/other.py b/other.py\n--- a/other.py\n+++ b/other.py\n"
                "@@ -10,3 +20,3 @@ context\n unchanged\n-old = 1\n+new = 2\n tail\n"
                "@@ -30 +40 @@\n---- literal\n++++ literal\n"
                "\\ No newline at end of file\n") + self.fixture("impl-line.diff")
        files = parse_diff(text)
        self.assertEqual([item.path for item in files], ["other.py", "src/codist/drawing.py"])
        self.assertEqual([(item.line, item.kind, item.text) for item in files[0].changes],
                         [(11, "-", "old = 1"), (21, "+", "new = 2"),
                          (30, "-", "--- literal"), (40, "+", "+++ literal")])

    def test_parse_quoted_git_paths(self) -> None:
        text = ('diff --git "a/file name.py" "b/file name.py"\n'
                '--- "a/file name.py"\n+++ "b/file name.py"\n'
                '@@ -1 +1 @@\n-old = 1\n+new = 2\n')
        self.assertEqual(parse_diff(text)[0].path, "file name.py")

    def test_malformed_diff_is_not_silently_allowed(self) -> None:
        valid = diff("unknown.py")
        invalid = ("not a diff", valid.replace("@@ -7 +7 @@", "@@ -7,2 +7 @@"),
                   valid.replace("+++ b/unknown.py\n", ""),
                   diff("../escape.py"), diff("/absolute.py"), valid + "+extra\n",
                   valid.replace("@@ -7 +7 @@", "@@ malformed @@"))
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_diff(text)

    def test_single_line_import_validation_covers_removals_and_compound_code(self) -> None:
        for statement in ("import os, sys", "from .module import value as alias # comment",
                          "    from .module import (value, other)"):
            self.assertEqual(self.check(diff("src/codist/drawing.py", statement, "import new")), [])
        for statement in ("import os; value = 1", "# import os", "", "import os \\",
                          "value = 1 # import os", "from .module import ("):
            with self.subTest(statement=statement):
                for before, after in ((statement, "import new"), ("import old", statement)):
                    self.assertEqual(self.check(diff("src/codist/drawing.py", before, after))[0]["code"],
                                     "E_SCOPE_DRIFT")

    def test_mode_only_import_only_change_is_not_provable(self) -> None:
        text = "diff --git a/src/codist/drawing.py b/src/codist/drawing.py\nold mode 100644\nnew mode 100755\n"
        self.assertEqual(self.check(text)[0]["code"], "E_SCOPE_DRIFT")

    def test_rename_checks_source_and_destination_paths(self) -> None:
        for source, target, rejected in (
            ("prd/OLD.md", "src/codist/ledger_store.py", "prd/OLD.md"),
            ("unknown.py", "src/codist/ledger_store.py", "unknown.py"),
            ("src/codist/ledger_store.py", "unknown.py", "unknown.py"),
            ("src/codist/drawing.py", "src/codist/ledger_store.py", "src/codist/drawing.py"),
            ("src/codist/ledger_store.py", "src/codist/ledger_core.py", None),
        ):
            with self.subTest(source=source, target=target):
                text = (f"diff --git a/{source} b/{target}\nsimilarity index 100%\n"
                        f"rename from {source}\nrename to {target}\n")
                findings = self.check(text)
                self.assertEqual([item["path"] for item in findings], [] if rejected is None else [rejected])

    def test_judge_and_parser_are_pure_and_do_not_mutate_inputs(self) -> None:
        text = self.fixture("impl-line.diff")
        files = parse_diff(text)
        before = copy.deepcopy((files, self.drawing, self.tasks["T01"]))
        with mock.patch("builtins.open", side_effect=AssertionError("unexpected IO")), \
                mock.patch.object(Path, "read_text", side_effect=AssertionError("unexpected IO")), \
                mock.patch("subprocess.run", side_effect=AssertionError("unexpected process")):
            self.assertEqual(parse_diff(text), files)
            first = judge(files, self.drawing, self.tasks["T01"])
            self.assertEqual(judge(files, self.drawing, self.tasks["T01"]), first)
        self.assertEqual((files, self.drawing, self.tasks["T01"]), before)

    def test_findings_sort_by_path_line_and_code(self) -> None:
        fragments = [diff("z.py", line=9), diff("a.py", line=12), diff("a.py", line=2)]
        first = self.check("".join(fragments))
        self.assertEqual([(item["path"], item["line"]) for item in first],
                         [("a.py", 2), ("a.py", 12), ("z.py", 9)])
        self.assertEqual(first, self.check("".join(reversed(fragments))))

    def test_cli_import_implementation_pair_and_undeclared(self) -> None:
        for name, code in (("import-only.diff", 0), ("impl-line.diff", 2), ("undeclared.diff", 2)):
            with self.subTest(name=name):
                result = self.fixture_cli(name)
                self.assertEqual(result.returncode, code, result.stderr.decode("utf-8"))
                self.assertEqual(result.stderr, b"")
                if code:
                    self.assertIn(b"E_SCOPE_DRIFT", result.stdout.splitlines()[0])
        self.assertIn(b"src/codist/drawing.py:80", self.fixture_cli("impl-line.diff").stdout.splitlines()[0])

    def test_cli_stdout_is_byte_identical_and_relative(self) -> None:
        first = self.fixture_cli("impl-line.diff")
        second = self.fixture_cli("impl-line.diff")
        self.assertEqual((first.returncode, second.returncode), (2, 2))
        self.assertEqual(first.stdout, second.stdout)
        self.assertNotIn(str(ROOT).encode("utf-8"), first.stdout)
        self.assertNotIn(b"Traceback", first.stderr + second.stderr)

    def test_cli_input_errors_are_three_without_traceback(self) -> None:
        base = ("check", "--diff", "tests/fixtures/scope-drift/import-only.diff", "--drawing", DRAWING)
        cases = ((), ("check",), (*base, "--task", "missing"),
                 (*base, "--task", "T01", "--bogus"),
                 ("check", "--diff", "nope.diff", "--drawing", DRAWING, "--task", "T01"),
                 ("check", "--diff", "nope.diff", "--drawing", "nope.md", "--task", "T01"))
        for args in cases:
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertEqual(result.returncode, 3)
                self.assertNotIn(b"Traceback", result.stdout + result.stderr)
                self.assertNotIn(str(ROOT).encode("utf-8"), result.stdout + result.stderr)

    def test_cli_root_resolves_inputs_without_writes_and_rejects_bad_drawing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "patch.diff").write_text(self.fixture("impl-line.diff"), encoding="utf-8")
            (root / "drawing.md").write_bytes((ROOT / DRAWING).read_bytes())
            before = {path.name: path.read_bytes() for path in root.iterdir()}
            args = ("check", "--root", str(root), "--diff", "patch.diff",
                    "--drawing", "drawing.md", "--task", "T01")
            result = self.cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual({path.name: path.read_bytes() for path in root.iterdir()}, before)
            (root / "drawing.md").write_text("not a drawing", encoding="utf-8")
            invalid = self.cli(*args)
            self.assertEqual(invalid.returncode, 3)
            self.assertNotIn(b"Traceback", invalid.stdout + invalid.stderr)

    def test_cli_invalid_import_only_is_two_without_absolute_path_leak(self) -> None:
        self.tasks["T01"]["declarations"]["import_only"] = [ROOT.as_posix() + "/private.py"]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "patch.diff").write_text("", encoding="utf-8")
            block = json.dumps(self.drawing, ensure_ascii=False)
            (root / "drawing.md").write_text(f"```codist-drawing\n{block}\n```\n", encoding="utf-8")
            result = self.cli("check", "--root", str(root), "--diff", "patch.diff",
                              "--drawing", "drawing.md", "--task", "T01")
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"E_SCOPE_DECL_INVALID", result.stdout.splitlines()[0])
            self.assertNotIn(ROOT.as_posix().encode("utf-8"), result.stdout)
            self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
