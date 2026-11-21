import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import call, patch


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "review_sandbox.py"
SPEC = importlib.util.spec_from_file_location("review_sandbox", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
review_sandbox = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_sandbox)


class ReviewSandboxTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.workspace = Path(temporary).resolve()
        self.root = self.workspace / "empty sandbox"
        self.root.mkdir()
        self.prompt = self.workspace / "review task.md"
        self.prompt.write_bytes(b"Review the sandbox.\n")
        self.out = self.workspace / "new reports" / "codex-r1.md"

    def test_build_argv_keeps_option_and_add_dir_order(self) -> None:
        first_dir = self.workspace / "dispatch one"
        second_dir = self.workspace / "dispatch two"
        argv = review_sandbox.build_argv(self.root, self.out, [first_dir, second_dir], "other-model")
        self.assertEqual(
            argv,
            [
                "codex", "exec", "-m", "other-model", "-c", "model_reasoning_effort=high",
                "-s", "read-only", "--skip-git-repo-check", "-C", str(self.root),
                "--add-dir", str(first_dir), "--add-dir", str(second_dir), "-o", str(self.out), "-",
            ],
        )
        self.assertEqual(
            review_sandbox.build_argv(
                self.root, self.out, [first_dir, second_dir], "other-model", codex="C:/tools/codex.cmd",
            ),
            ["C:/tools/codex.cmd", *argv[1:]],
        )

    def test_resolve_codex_prefers_cmd_then_exe_then_bare(self) -> None:
        names = ("codex.cmd", "codex.exe", "codex")
        paths = [str(Path("tools") / name) for name in names]
        for index, name in enumerate(names):
            with self.subTest(name=name), patch.object(shutil, "which") as which:
                which.side_effect = [None] * index + paths[index:]
                self.assertEqual(review_sandbox.resolve_codex(), str(Path(paths[index]).absolute()))
                self.assertEqual(which.call_args_list, [call(candidate) for candidate in names[:index + 1]])

        with patch.object(shutil, "which", return_value=None) as which:
            with self.assertRaisesRegex(FileNotFoundError, "^codex executable not found$"):
                review_sandbox.resolve_codex()
            self.assertEqual(which.call_args_list, [call(name) for name in names])

    def test_validate_rejects_missing_or_wrong_type_root_and_prompt(self) -> None:
        missing = self.workspace / "missing"
        for root, prompt, option in (
            (missing, self.prompt, "--root"),
            (self.prompt, self.prompt, "--root"),
            (self.root, missing, "--prompt"),
            (self.root, self.root, "--prompt"),
        ):
            with self.subTest(root=root, prompt=prompt):
                with self.assertRaisesRegex(ValueError, option):
                    review_sandbox.validate(root, prompt, self.out)

    def test_validate_rejects_file_in_output_parent_chain(self) -> None:
        with self.assertRaisesRegex(ValueError, "--out"):
            review_sandbox.validate(self.root, self.prompt, self.prompt / "subdir" / "report.md")

    def test_dry_run_only_prints_argv(self) -> None:
        stdout = io.StringIO()
        with (
            patch.object(review_sandbox, "resolve_codex", return_value="codex") as resolve_codex,
            patch.object(review_sandbox.subprocess, "run") as run,
            redirect_stdout(stdout),
        ):
            status = review_sandbox.main([
                "--root", str(self.root), "--prompt", str(self.prompt), "--out", str(self.out),
                "--add-dir", str(self.workspace), "--dry-run",
            ])

        self.assertEqual(status, 0)
        resolve_codex.assert_called_once_with()
        run.assert_not_called()
        self.assertFalse(self.out.parent.exists())
        self.assertEqual(
            json.loads(stdout.getvalue()),
            review_sandbox.build_argv(self.root, self.out, [self.workspace], "gpt-6.2-astra", codex="codex"),
        )

    def test_main_returns_exec_error_when_codex_missing(self) -> None:
        stderr = io.StringIO()
        with (
            patch.object(
                review_sandbox, "resolve_codex", side_effect=FileNotFoundError("codex executable not found"),
            ),
            patch.object(review_sandbox.subprocess, "run") as run,
            redirect_stderr(stderr),
        ):
            status = review_sandbox.main([
                "--root", str(self.root), "--prompt", str(self.prompt), "--out", str(self.out),
            ])

        self.assertEqual(status, 1)
        self.assertEqual(stderr.getvalue(), "E_EXEC: codex executable not found\n")
        run.assert_not_called()
