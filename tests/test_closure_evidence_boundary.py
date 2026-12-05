"""DRW-0057/T18: closure evidence boundary, read-only staged Git view, and isolation guard."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from codist import closure, ledger_store, test_isolation
from tests import test_milestone_close as closure_fixture


def _git(cwd: Path, *args: str, check: bool = True, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True, encoding="utf-8", timeout=15, env=env)


class ClosureEvidenceBoundary(unittest.TestCase):
    def test_close_evidence_unwrapped(self) -> None:
        scratch = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (scratch / "probe_ok.py").write_text(
            "import os, pathlib, unittest\n"
            "class Ok(unittest.TestCase):\n"
            "    def test_env(self):\n"
            "        self.assertEqual(os.environ.get('GIT_OPTIONAL_LOCKS'), '0')\n"
            "        self.assertEqual(pathlib.Path.cwd().resolve(), pathlib.Path(__file__).resolve().parent)\n",
            encoding="utf-8",
        )
        cmd, seen_cmds, real_run = "{python} -m unittest probe_ok", [], subprocess.run

        def spy_run(command, *args, **kwargs):
            seen_cmds.append(list(command))
            return real_run(command, *args, **kwargs)

        # 1) close_evidence=True + unittest: does not wrap via test_isolation.command
        with (patch.object(closure.test_isolation, "command", wraps=closure.test_isolation.command) as wrap,
              patch.object(closure.subprocess, "run", side_effect=spy_run)):
            receipt = closure._run_command({"cmd": cmd}, scratch, {"close_evidence": True})
        self.assertEqual(receipt["actual_exit"], 0, receipt)
        self.assertFalse(receipt["isolation_violation"])
        wrap.assert_not_called()
        self.assertEqual(seen_cmds[-1][:3], [sys.executable, "-m", "unittest"])
        self.assertNotIn(str(test_isolation.SOURCE), seen_cmds[-1])

        # 2) Ordinary state={} still wraps via test_isolation.command
        with (patch.object(closure.test_isolation, "command", wraps=closure.test_isolation.command) as wrap,
              patch.object(closure.subprocess, "run", side_effect=spy_run)):
            ordinary = closure._run_command({"cmd": cmd}, scratch, {})
        self.assertEqual(ordinary["actual_exit"], 0, ordinary)
        wrap.assert_called_once()
        self.assertIn(str(test_isolation.SOURCE), seen_cmds[-1])

        # 3) Unsupported Python flags still go through test_isolation.command
        bad = closure._run_command({"cmd": "{python} -X presite=probe_ok -m unittest probe_ok"}, scratch, {"close_evidence": True})
        self.assertEqual((bad["actual_exit"], bad["actual_code"]), (test_isolation.DENIED_EXIT, test_isolation.DENIED))

        # 4) Full _collect runs unittest in staged cwd and still catches input drift
        root = closure_fixture.build_root(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "test_staged_drift.py").write_text(
            "import pathlib, unittest\n"
            "class Drift(unittest.TestCase):\n"
            "    def test_mutate(self): pathlib.Path('docs/marker.txt').write_text('mutated', encoding='utf-8')\n",
            encoding="utf-8",
        )
        drawing = closure_fixture.read_drawing(root)
        drawing["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest test_staged_drift"
        closure_fixture.write_drawing(root, drawing)
        with self.assertRaises(closure.InputError) as caught:
            closure._collect(root, "M1", today=date(2026, 12, 1))
        self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
        self.assertEqual((root / "docs/marker.txt").read_text(encoding="utf-8"), "ok\n")

    def test_staged_git_view_read_only(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        src = base / "repo"
        src.mkdir()
        _git(src, "init", "--quiet", "--template=")
        (src / "tracked.txt").write_text("frozen-value\n", encoding="utf-8")
        _git(src, "-c", "core.autocrlf=false", "add", "--", "tracked.txt")
        rev = _git(src, "-c", "user.name=Fixture", "-c", "user.email=offline@example.invalid",
                   "commit-tree", _git(src, "write-tree").stdout.strip(), "-m", "frozen").stdout.strip()
        _git(src, "update-ref", "refs/heads/main", rev)
        _git(src, "symbolic-ref", "HEAD", "refs/heads/main")

        # Tamper working tree + git replace + packed refs/replace/; staged view must still read frozen object
        (src / "tracked.txt").write_text("tampered-live\n", encoding="utf-8")
        _git(src, "-c", "core.autocrlf=false", "add", "--", "tracked.txt")
        fake_rev = _git(src, "-c", "user.name=Fixture", "-c", "user.email=offline@example.invalid",
                        "commit-tree", _git(src, "write-tree").stdout.strip(), "-m", "fake").stdout.strip()
        _git(src, "replace", rev, fake_rev)
        _git(src, "pack-refs", "--all")
        (src / ".git/packed-refs").write_bytes((src / ".git/packed-refs").read_bytes() + f"{fake_rev} refs/replace/{rev}\n^{rev}\n".encode("utf-8"))

        # Linked worktree (gitdir: + commondir)
        wt_meta = src / ".git/worktrees/linked"
        wt_meta.mkdir(parents=True)
        (wt_meta / "commondir").write_text("../..\n", encoding="utf-8")
        (wt_meta / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        worktree = base / "linked"
        worktree.mkdir()
        (worktree / ".git").write_text(f"gitdir: {wt_meta.as_posix()}\n", encoding="utf-8")
        (worktree / "tracked.txt").write_text("working-copy\n", encoding="utf-8")

        for label, origin in (("direct", src), ("linked-worktree", worktree)):
            with self.subTest(kind=label):
                staged = base / f"staged-{label}"
                staged.mkdir()
                (staged / "tracked.txt").write_text("staged-copy\n", encoding="utf-8")
                view = closure._stage_git_view(origin, staged)
                self.assertIsNotNone(view)
                assert view is not None
                self.addCleanup(closure._unprotect_git_view, view)

                # Borrows objects via alternates (no object copy, no refs/replace, excluded from input snapshot)
                self.assertTrue((view / "objects/info/alternates").is_file())
                self.assertEqual([p for p in (view / "objects").rglob("*") if p.is_file() and p.name != "alternates"], [])
                self.assertFalse((view / "refs/replace").exists())
                if (view / "packed-refs").is_file():
                    self.assertNotIn(b"refs/replace/", (view / "packed-refs").read_bytes())
                snap = ledger_store._waiver_tree(staged, waiver=False)
                self.assertFalse(any(k == ".git" or k.startswith(".git/") for k in snap))

                # Frozen object readable; writes to index/refs/replace/objects rejected
                env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
                self.assertEqual(_git(staged, "--no-replace-objects", "show", f"{rev}:tracked.txt", env=env).stdout, "frozen-value\n")
                for bad_args in (("add", "tracked.txt"), ("update-ref", "refs/heads/forged", rev),
                                 ("update-ref", "refs/heads/main", fake_rev), ("replace", rev, fake_rev), ("hash-object", "-w", "tracked.txt")):
                    self.assertNotEqual(_git(staged, *bad_args, check=False, env=env).returncode, 0, f"expected refusal for {bad_args}")
                with self.assertRaises(PermissionError):
                    (view / "index").write_bytes(b"forged")

        # Parent Git routing env vars (GIT_DIR/GIT_INDEX_FILE/GIT_WORK_TREE/etc.) must be stripped in _run_command
        staged_env = base / "staged-env"
        staged_env.mkdir()
        (staged_env / "tracked.txt").write_text("staged-env\n", encoding="utf-8")
        view_env = closure._stage_git_view(src, staged_env)
        self.assertIsNotNone(view_env)
        self.addCleanup(closure._unprotect_git_view, view_env)
        (staged_env / "probe_git_env.py").write_text(
            "import os, subprocess, unittest\n"
            "class EnvGuard(unittest.TestCase):\n"
            "    def test_stripped(self):\n"
            "        for k in ('GIT_DIR','GIT_COMMON_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_REPLACE_REF_BASE','GIT_CONFIG','GIT_TRACE','GIT_TRACE2_EVENT'):\n"
            "            self.assertNotIn(k, os.environ)\n"
            "        for args in (('update-ref','refs/heads/escaped','HEAD'), ('add','tracked.txt'), ('config','user.name','evil')):\n"
            "            self.assertNotEqual(subprocess.run(['git',*args], capture_output=True).returncode, 0)\n",
            encoding="utf-8",
        )
        trace_file = src / ".git/trace-escape.log"
        poisoned = {
            "GIT_DIR": str(src / ".git"), "GIT_COMMON_DIR": str(src / ".git"), "GIT_WORK_TREE": str(src),
            "GIT_INDEX_FILE": str(src / ".git/index"), "GIT_OBJECT_DIRECTORY": str(src / ".git/objects"),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(src / ".git/objects"), "GIT_REPLACE_REF_BASE": "refs/replace",
            "GIT_CONFIG": str(src / ".git/config"), "GIT_CONFIG_PARAMETERS": "'core.hooksPath=/tmp'",
            "GIT_TRACE": str(trace_file), "GIT_TRACE2_EVENT": str(trace_file),
        }
        with patch.dict(os.environ, poisoned):
            rec = closure._run_command({"cmd": "{python} -m unittest probe_git_env"}, staged_env, {"close_evidence": True})
        self.assertEqual(rec["actual_exit"], 0, rec)
        self.assertFalse((src / ".git/refs/heads/escaped").exists())
        self.assertFalse(trace_file.exists())

    def test_isolation_denial_still_enforced(self) -> None:
        scratch = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        ledger_path = test_isolation.PROJECT / "ledger" / "current.jsonl"
        (scratch / "probe_deny.py").write_text(
            "import subprocess, unittest\n"
            "from pathlib import Path\n"
            "class Deny(unittest.TestCase):\n"
            f"    def test_read_live_ledger(self): Path({str(ledger_path)!r}).read_bytes()\n"
            "    def test_non_python_subprocess(self): subprocess.run(['git', '--version'], check=True)\n",
            encoding="utf-8",
        )
        for case in ("test_read_live_ledger", "test_non_python_subprocess"):
            with self.subTest(case=case):
                receipt = closure._run_command({"cmd": f"{{python}} -m unittest probe_deny.Deny.{case}"}, scratch, {})
                self.assertEqual(receipt["actual_exit"], test_isolation.DENIED_EXIT, receipt)
                self.assertEqual(receipt["actual_code"], test_isolation.DENIED, receipt)
                self.assertTrue(receipt["isolation_violation"], receipt)

    def test_staged_tree_mirrors_run_dir(self) -> None:
        root = closure_fixture.build_root(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "test_probe_run.py").write_text(
            "import os, pathlib, unittest\nclass Probe(unittest.TestCase):\n    def test_run_shape(self):\n"
            "        run_dir = pathlib.Path.cwd().resolve() / 'run'\n"
            "        if os.environ.get('CODIST_EXPECT_RUN') == '1':\n"
            "            self.assertTrue(run_dir.is_dir() and not run_dir.is_symlink() and not run_dir.is_junction())\n"
            "            self.assertEqual(list(run_dir.iterdir()), [])\n"
            "            (run_dir / 'ephemeral.log').write_text('x', encoding='utf-8')\n"
            "        else: self.assertFalse(run_dir.exists())\n",
            encoding="utf-8",
        )
        drawing = closure_fixture.read_drawing(root)
        drawing["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest test_probe_run"
        closure_fixture.write_drawing(root, drawing)
        (root / "run" / "sub").mkdir(parents=True)
        (root / "run" / "legacy.log").write_text("old-log\n", encoding="utf-8")
        (root / "run" / "sub" / "old.txt").write_text("old-sub\n", encoding="utf-8")
        base_tree = ledger_store._waiver_tree(root, waiver=False)
        base_digest = closure.waiver_snapshot.identity_digest(base_tree)
        self.assertFalse(any(k == "run" or k.startswith("run/") for k in base_tree))
        observed, real_fixed = [], closure._collect_fixed
        def spy_fixed(staged, *args, **kwargs):
            before = ledger_store._waiver_tree(staged, waiver=False)
            out = real_fixed(staged, *args, **kwargs)
            observed.append((before, ledger_store._waiver_tree(staged, waiver=False), (staged / "run" / "ephemeral.log").is_file()))
            return out
        with patch.object(closure, "_collect_fixed", side_effect=spy_fixed), patch.dict(os.environ, {"CODIST_EXPECT_RUN": "1"}):
            with_run = closure._collect(root, "M1", today=date(2026, 12, 1))
        before_snap, after_snap, wrote_ephemeral = observed[-1]
        self.assertEqual((with_run["gaps"], with_run["input_snapshot"], wrote_ephemeral), ([], base_digest, True))
        self.assertEqual((before_snap, after_snap, closure.waiver_snapshot.diff(before_snap, after_snap)), (base_tree, base_tree, []))
        self.assertEqual(closure.waiver_snapshot.identity_digest(before_snap), closure.waiver_snapshot.identity_digest(after_snap))
        self.assertFalse((root / "run" / "ephemeral.log").exists())
        for p in (root / "run" / "sub" / "old.txt", root / "run" / "legacy.log"): p.unlink()
        (root / "run" / "sub").rmdir(); (root / "run").rmdir()
        with patch.dict(os.environ, {"CODIST_EXPECT_RUN": "0"}):
            without_run = closure._collect(root, "M1", today=date(2026, 12, 1))
        self.assertEqual((without_run["gaps"], without_run["input_snapshot"]), ([], base_digest))


if __name__ == "__main__":
    unittest.main()
