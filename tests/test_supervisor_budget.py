"""Offline acceptance for the supervisor config section and the T01 CLI skeleton."""

from __future__ import annotations

import io
import json
import os
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import agents_config, codes, config
from codist.drawing_codes import terminal_rows

DOC = Path(__file__).resolve().parents[1] / "docs" / "DRAWING-CODES.md"
ROW = re.compile(r"^\| `([EW]_[A-Z0-9_]+)` \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$")
NEW_CODES = (
    "E_SUPERVISOR_ALREADY_RUNNING",
    "E_SUPERVISOR_QUEUE_INVALID",
    "E_SUPERVISOR_QUEUE_CYCLE",
    "E_SUPERVISOR_WAKE_INVALID",
    "E_SUPERVISOR_BUDGET_ACTION",
)


class Config(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    @staticmethod
    def write_json(path: Path, data: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def cli(self, *argv: str, stdin: str | None = None) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            if stdin is None:
                code = config.main(list(argv))
            else:
                with patch("sys.stdin", io.StringIO(stdin)):
                    code = config.main(list(argv))
        return code, stdout.getvalue(), stderr.getvalue()

    def snapshot(self) -> dict[str, tuple[bool, bytes]]:
        return {path.relative_to(self.root).as_posix(): (path.is_dir(), path.read_bytes() if path.is_file() else b"")
                for path in self.root.rglob("*")}

    def test_supervisor_section_roundtrip_and_worker_type_axis(self) -> None:
        global_data = {
            "max_self_review_rounds": 4,
            "supervisor": {
                "task_budget_s": {"default": 900, "management": 1200},
                "max_duty_dispatches": 7,
                "on_breaker": "continue",
                "stall_timeout_s": 240,
                "tick_s": 3,
                "heartbeat_s": 6,
            },
        }
        self.write_json(self.home / "agents.json", global_data)
        try:
            resolved = agents_config.resolve(self.root)
        except agents_config.ConfigError as exc:
            self.fail(f"supervisor section rejected: {exc}")
        supervisor = resolved.supervisor
        self.assertTrue(supervisor.present)
        self.assertEqual(dict(supervisor.task_budget_s), {
            "default": 900, "requirements": 900, "arch": 900,
            "management": 1200, "code": 900,
        })
        self.assertEqual(supervisor.budget_for("management"), 1200)
        self.assertEqual(supervisor.budget_for("code"), 900)
        self.assertEqual(supervisor.max_duty_dispatches, 7)
        self.assertEqual(supervisor.on_breaker, "continue")
        self.assertEqual((supervisor.stall_timeout_s, supervisor.tick_s, supervisor.heartbeat_s), (240, 3, 6))

        code, output, error = self.cli("read", "--root", str(self.root))
        self.assertEqual((code, error), (0, ""))
        view = json.loads(output)
        self.assertEqual(view["supervisor"], supervisor.view())
        self.assertEqual(view["max_self_review_rounds"], 4)
        self.assertEqual(view["config_digest"], resolved.config_digest)
        code, output, error = self.cli("validate", "--root", str(self.root))
        self.assertEqual((code, error), (0, ""))
        self.assertTrue(json.loads(output)["ok"])

        code, output, error = self.cli(
            "write", "--scope", "global", "--root", str(self.root), stdin=json.dumps(global_data),
        )
        self.assertEqual((code, error), (0, ""))
        self.assertTrue(json.loads(output)["ok"])
        self.assertEqual(json.loads((self.home / "agents.json").read_text(encoding="utf-8")), global_data)

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {
            "task_budget_s": {"management": 1500, "code": 600},
            "max_duty_dispatches": 9,
        }})
        merged = agents_config.resolve(self.root).supervisor
        self.assertEqual(dict(merged.task_budget_s), {
            "default": 900, "requirements": 900, "arch": 900,
            "management": 1500, "code": 600,
        })
        self.assertEqual(merged.max_duty_dispatches, 9)
        self.assertEqual(merged.on_breaker, "continue")
        self.assertEqual((merged.stall_timeout_s, merged.tick_s, merged.heartbeat_s), (240, 3, 6))
        self.assertEqual(merged.budget_for("management"), 1500)
        self.assertEqual(merged.budget_for("code"), 600)
        self.assertEqual(set(merged.task_budget_s) - {"default"}, set(agents_config.WORKER_TYPES))
        from codist import supervisor_config
        self.assertEqual(set(supervisor_config.WORKER_TYPES), set(agents_config.WORKER_TYPES))
        for stage in ("milestones", "drawing"):
            self.assertEqual(merged.budget_for("management"), 1500, stage)
            self.assertNotIn(stage, merged.task_budget_s)

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {"max_duty_dispatches": None}})
        unlimited = agents_config.resolve(self.root).supervisor
        self.assertIsNone(unlimited.max_duty_dispatches)
        self.assertEqual(unlimited.on_breaker, "continue")
        self.assertEqual(unlimited.budget_for("management"), 1200)

        self.write_json(self.root / ".codist" / "agents.json", {})
        self.write_json(self.home / "agents.json", {"max_self_review_rounds": 4})
        old = agents_config.resolve(self.root)
        old_digest = old.config_digest
        self.assertEqual(old_digest, "22b00b7b31865e11df0182b888becf81695c798d65a8b83b56426d2746161313")
        self.assertFalse(old.supervisor.present)
        self.assertEqual(dict(old.supervisor.task_budget_s), {
            "default": 1800, "requirements": 1800, "arch": 1800,
            "management": 1800, "code": 1800,
        })
        self.assertEqual((old.supervisor.max_duty_dispatches, old.supervisor.on_breaker,
                          old.supervisor.stall_timeout_s, old.supervisor.tick_s, old.supervisor.heartbeat_s),
                         (None, "pause", 300, 2, 5))
        self.write_json(self.home / "agents.json", global_data)
        self.assertNotEqual(agents_config.resolve(self.root).config_digest, old_digest)
        self.write_json(self.home / "agents.json", {"max_self_review_rounds": 4})
        self.assertEqual(agents_config.resolve(self.root).config_digest, old_digest)
        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {}})
        empty = agents_config.resolve(self.root)
        self.assertTrue(empty.supervisor.present)
        self.assertEqual(empty.supervisor.view(), old.supervisor.view())
        self.assertNotEqual(empty.config_digest, old_digest)
        self.write_json(self.root / ".codist" / "agents.json", {})
        self.assertEqual(agents_config.resolve(self.root).config_digest, old_digest)

    def test_supervisor_section_roundtrip(self) -> None:
        return self.test_supervisor_section_roundtrip_and_worker_type_axis()

    def test_invalid_supervisor_section_rejected(self) -> None:
        config_file = self.home / "agents.json"
        bad = (
            {"task_budget_s": 0},
            {"task_budget_s": -1},
            {"task_budget_s": {"default": 0}},
            {"task_budget_s": {"management": -1}},
            {"task_budget_s": {"bogus": 10}},
            {"max_duty_dispatches": 0},
            {"on_breaker": "halt"},
            {"stall_timeout_s": 0},
            {"tick_s": 0},
            {"heartbeat_s": 0},
            {"unknown_key": 1},
        )
        for section in bad:
            with self.subTest(section=section):
                self.write_json(config_file, {"supervisor": section})
                before = (config_file.read_bytes(), config_file.stat().st_mtime_ns)
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertTrue(rejected.exception.path.startswith("global/supervisor"), rejected.exception)
                self.assertEqual((config_file.read_bytes(), config_file.stat().st_mtime_ns), before)
                code, output, error = self.cli("validate", "--root", str(self.root))
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_FIELD_OUT_OF_RANGE:"), error)
                code, output, error = self.cli(
                    "write", "--scope", "global", "--root", str(self.root),
                    stdin=json.dumps({"supervisor": section}),
                )
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_FIELD_OUT_OF_RANGE:"), error)
                self.assertEqual((config_file.read_bytes(), config_file.stat().st_mtime_ns), before)

        for section in ({"task_budget_s": True}, {"task_budget_s": "3"},
                        {"task_budget_s": 2.5}, {"task_budget_s": []},
                        {"max_duty_dispatches": "7"}, {"stall_timeout_s": True}):
            with self.subTest(section=section):
                self.write_json(config_file, {"supervisor": section})
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual(rejected.exception.code, "E_TYPE_MISMATCH")
                code, output, error = self.cli("validate", "--root", str(self.root))
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_TYPE_MISMATCH:"), error)


class SupervisorCli(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.write_json(self.home / "agents.json", {"supervisor": {
            "task_budget_s": 900, "max_duty_dispatches": 3, "on_breaker": "pause",
        }})

    @staticmethod
    def write_json(path: Path, data: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def snapshot(self) -> dict[str, tuple[bool, bytes]]:
        return {path.relative_to(self.root).as_posix(): (path.is_dir(), path.read_bytes() if path.is_file() else b"")
                for path in self.root.rglob("*")}

    def test_unknown_subcommand_rejected(self) -> None:
        from codist import supervisor

        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        before = self.snapshot()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["bogus"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("E_FIELD_OUT_OF_RANGE", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root)])
        self.assertEqual(code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["supervisor"], agents_config.resolve(self.root).supervisor.view())
        self.assertEqual(payload["supervisor"]["task_budget_s"]["default"], 900)
        self.assertEqual(payload["supervisor"]["max_duty_dispatches"], 3)
        self.assertEqual(payload["config_digest"], agents_config.resolve(self.root).config_digest)
        self.assertEqual(self.snapshot(), before)

        for command in ("run", "logs", "queue", "wait", "intervene"):
            with self.subTest(command=command):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main([command])
                self.assertEqual(code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("not implemented", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--root"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        for bad_argv in (["check-config", "--he"], ["run", "--he"]):
            with self.subTest(argv=bad_argv):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main(bad_argv)
                self.assertEqual(code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("E_FIELD_OUT_OF_RANGE", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        from codist import doctor
        parser = doctor._capture_parser("codist.supervisor", ["check-config", "--json"])
        self.assertIsNotNone(parser)
        assert parser is not None
        _known, extras = parser.parse_known_args(["check-config", "--json"])
        self.assertEqual(extras, [])
        help_parser = doctor._capture_parser("codist.supervisor", ["--help"])
        self.assertIsNotNone(help_parser)
        for argv in (["--help"], ["check-config", "--help"]):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = supervisor.main(argv)
            self.assertEqual(code, 0)
            self.assertTrue(stdout.getvalue().strip())
            self.assertEqual(stderr.getvalue(), "")

        self.write_json(self.home / "agents.json", {"supervisor": {"on_breaker": "halt"}})
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root)])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        document = DOC.read_text(encoding="utf-8")
        rows = {match.group(1): match.groups()[1:]
                for line in document.splitlines() if (match := ROW.match(line))}
        for name in NEW_CODES:
            with self.subTest(code=name):
                spec = codes.OTHER_CODES[name]
                self.assertEqual(spec["group"], "9.9 机器督导")
                self.assertEqual(spec["owner"], "T01")
                self.assertTrue(spec["fix"].strip())
                self.assertEqual(rows[name], (spec["group"], spec["fix"], spec["owner"]))
                self.assertEqual(terminal_rows()[name], spec)

    def test_check_config_uses_project_root_from_nested_directory(self) -> None:
        from codist import supervisor

        (self.root / ".git").mkdir()
        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {
            "task_budget_s": {"management": 1500, "code": 600}, "max_duty_dispatches": 5,
        }})
        nested = self.root / "nested" / "launch"
        nested.mkdir(parents=True)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(nested)
        expected = agents_config.resolve(self.root).supervisor.view()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json"])
        self.assertEqual(code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["supervisor"], expected)
        self.assertEqual(payload["supervisor"]["task_budget_s"]["default"], 900)
        self.assertEqual(payload["supervisor"]["task_budget_s"]["management"], 1500)
        self.assertEqual(payload["supervisor"]["max_duty_dispatches"], 5)
        self.assertEqual(payload["config_digest"], agents_config.resolve(self.root).config_digest)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = config.main(["read"])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual(json.loads(stdout.getvalue())["supervisor"], expected)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root / "missing")])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {"on_breaker": "halt"}})
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
