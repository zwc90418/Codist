"""Offline acceptance cases for REQ-167 / AC-193."""

import io
import json
import os
import shutil
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from codist import agents_config, channel_adapter, channel_probe, config, review, review_channel, review_schema
from codist.ledger_store import Ledger
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_worker_contract import _code_bundle_fixture


class AgentsConfig(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(TemporaryDirectory())
        self.home = Path(temporary).resolve() / "home"
        self.root = Path(temporary).resolve() / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def write_json(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def code_artifact(self, source):
        confirm_discipline(self.root)
        manifest = _code_bundle_fixture(self.root, source, "2026-11-20T02:00:00+00:00")
        return manifest.relative_to(self.root).as_posix()

    def group(self, model="model", priority=1, **extra):
        return {
            "channel": "fake", "provider": "provider", "model": model,
            "effort": "high", "priority": priority, "timeout_s": 30, **extra,
        }

    def test_global_project_and_default_inheritance_with_isolated_home(self):
        for count in range(1, 6):
            with self.subTest(count=count):
                defaults = [self.group(f"model-{rank}", rank) for rank in range(count, 0, -1)]
                self.write_json(self.home / "agents.json", {"defaults": defaults})
                resolved = agents_config.resolve(self.root)
                self.assertEqual(resolved.max_self_review_rounds, 3)
                self.assertEqual(set(resolved.review), {"prd", "arch", "milestones", "drawing", "code"})
                self.assertEqual(set(resolved.worker), {"requirements", "arch", "management", "code"})
                for groups in (*resolved.review.values(), *resolved.worker.values()):
                    self.assertEqual(list(groups), [
                        dict(group, project=str(self.root)) for group in reversed(defaults)
                    ])
        self.write_json(self.home / "agents.json", {
            "defaults": [self.group("global")], "worker": {"arch": [self.group("arch")]},
            "review": {"prd": [self.group("global-prd")]},
        })
        project = self.root / ".codist" / "agents.json"
        data = {
            "defaults": [self.group("project")], "review": [self.group("review")],
            "worker": {"code": [self.group("code")]}, "max_self_review_rounds": 2,
        }
        bindings = []
        for reviews in (data["review"], {"code": data["review"]}):
            self.write_json(project, data | {"review": reviews})
            resolved = agents_config.resolve(self.root)
            self.assertEqual([group["model"] for group in resolved.review["code"]], ["review"])
            self.assertTrue(all(not resolved.review[role] for role in review_schema.TYPES if role != "code"))
            with patch.object(review_channel, "TRANSPORT", return_value={"ok": True}):
                probe = review_channel.probe(
                    known_codes=review.KNOWN_REJECT_CODES, root=str(self.root),
                    type="code", artifact="bundle.json", artifact_hash="0" * 64,
                )
            self.assertTrue(probe["ok"], probe)
            binding = probe["payload"]
            self.assertEqual(binding["config_sha256"], resolved.config_digest)
            bindings.append((resolved.review, binding["config_sha256"], binding["probe_sha256"], binding["actual_group"]))
        self.assertEqual(*bindings)
        self.assertEqual(resolved.max_self_review_rounds, 2)
        self.assertEqual({role: groups[0]["model"] for role, groups in resolved.worker.items()}, {
            "requirements": "project", "arch": "arch", "management": "project", "code": "code",
        })

    def cli(self, *argv, **kwargs):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = config.main(argv, **kwargs)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_validation_and_receipt_redaction(self):
        config_file = self.home / "agents.json"
        for data in ({"defaults": []}, {"defaults": [self.group()] * 6},
                     {"max_self_review_rounds": 0}, {"max_self_review_rounds": -1}):
            with self.subTest(data=data):
                self.write_json(config_file, data)
                before = config_file.read_bytes(), config_file.stat().st_mtime_ns
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
                code, output, error = self.cli("validate", "--root", str(self.root))
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_FIELD_OUT_OF_RANGE:"), error)
                self.assertEqual((config_file.read_bytes(), config_file.stat().st_mtime_ns), before)
                self.assertEqual(list(self.home.iterdir()), [config_file])
                self.assertEqual(list(self.root.iterdir()), [])

        for groups, code, path in (
            ({"unknown": [self.group()]}, "E_FIELD_OUT_OF_RANGE", "global/review"),
            ({"prd": []}, "E_FIELD_OUT_OF_RANGE", "global/review/prd"),
            ({"prd": [self.group()] * 6}, "E_FIELD_OUT_OF_RANGE", "global/review/prd"),
            ({"prd": [self.group(), self.group()]}, "E_FIELD_OUT_OF_RANGE", "global/review/prd/1/priority"),
            ({"prd": [self.group(priority="1")]}, "E_TYPE_MISMATCH", "global/review/prd/0/priority"),
        ):
            with self.subTest(groups=groups), patch.object(review_channel, "TRANSPORT") as transport:
                self.write_json(config_file, {"review": groups})
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual((rejected.exception.code, rejected.exception.path), (code, path))
                result = review_channel.probe(
                    known_codes=review.KNOWN_REJECT_CODES, root=str(self.root),
                    type="prd", artifact="prd.md", artifact_hash="0" * 64,
                )
                self.assertEqual((result["ok"], result["code"]), (False, code))
                transport.assert_not_called()

        secret = "credential-fixture-12345"
        private_path = str(self.root / "private")
        group = self.group(project=private_path, argv=[private_path, secret], channel="custom-cli")
        self.write_json(config_file, {"defaults": [group]})
        resolved = agents_config.resolve(self.root)
        receipt = resolved.receipt(resolved.review["code"][0])
        self.assertEqual(receipt, {"config_digest": resolved.config_digest, "actual": {
            field: group[field] for field in ("channel", "provider", "model", "effort")
        }})
        self.assertRegex(receipt["config_digest"], r"^[0-9a-f]{64}$")
        self.assertNotIn(secret, json.dumps(receipt))
        self.assertNotIn(private_path, receipt["actual"].values())
        self.assertEqual(resolved.receipt(dict(group, model=private_path))["actual"]["model"], "[redacted]")
        self.write_json(config_file, {"defaults": [dict(group, project="current", argv=["other"])]})
        self.assertEqual(agents_config.resolve(self.root).config_digest, resolved.config_digest)
        self.write_json(config_file, {"defaults": [dict(group, timeout_s=60)]})
        self.assertNotEqual(agents_config.resolve(self.root).config_digest, resolved.config_digest)

        digests = set()
        for key in ("sk-fixture-first", "hf_fixture-second", "SampleOpaqueValueWith1234567890",
                    "12345678-1234-4abc-8abc-1234567890ab", "fedcba98-9876-4cba-9cba-0987654321ab",
                    "abc123.1234567890abcdef", "def456.fedcba0987654321"):
            self.write_json(config_file, {"defaults": [dict(group, provider=key, model=f"vendor/{key}")]})
            sensitive = agents_config.resolve(self.root)
            actual = sensitive.receipt(sensitive.review["code"][0])["actual"]
            self.assertEqual((actual["provider"], actual["model"]), ("[redacted]", "[redacted]"))
            self.assertNotIn(key, json.dumps(actual))
            digests.add(sensitive.config_digest)
        self.assertEqual(len(digests), 1)

        before = config_file.read_bytes()
        with patch.object(Path, "read_text", side_effect=PermissionError(private_path)):
            code, output, error = self.cli("validate", "--root", str(self.root))
        self.assertEqual((code, output), (3, ""))
        self.assertTrue(error.startswith("E_INTERNAL:"), error)
        self.assertNotIn(private_path, error)
        self.assertEqual(config_file.read_bytes(), before)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_configured_review_limit_blocks_next_run_before_channel(self):
        self.write_json(self.home / "agents.json", {"max_self_review_rounds": 4})
        self.write_json(self.root / ".codist" / "agents.json", {"max_self_review_rounds": 2, "review": [
            self.group("fake-1", provider="offline", read_only=True, timeout_s=10),
        ]})
        artifact = self.root / "src" / "example.py"
        artifact.parent.mkdir()
        artifact.write_text("value = 1\n", encoding="utf-8")
        relative = self.code_artifact(artifact)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        argv = ["run", "--type", "code", "--artifact", relative, "--root", str(self.root), "--json"]
        args = review.build_parser().parse_args(argv)
        answer = baseline_answer()
        answer["findings"] = [dict(id="F1", lens="break", severity="P1", code="BREAK_API_CHANGED",
                                   path="src/example.py", line=1, message="pending break issue", evidence="value = 1")]
        adapter = FakeAdapter(answer)
        probe = {"ok": True, "payload": {"actual_group_index": 0, "actual_group": dict(
            kind="fixture", provider="offline", model="fake-1", effort="high", priority=1, timeout_s=10)}}
        def seed_request():
            Ledger(self.root).append("review.requested", {"role": "supervisor", "id": "fixture"},
                                    {"kind": "review", "id": "fixture-review"}, {
                "review_id": "fixture-review", "dispatch_id": "fixture-dispatch",
                "package": {"artifact": {"path": relative}}, "channels": [],
                "rubric": review_schema.RUBRIC, "checklist": {},
            }, at="2026-11-20T02:00:00+00:00")

        with (patch.object(review, "_invoke_channel", return_value=(probe, [], 0)) as channel,
              patch.object(channel_adapter, "_default", adapter),
              redirect_stdout(io.StringIO()) as output):
            self.assertEqual(review.run(args, dispatch_id="fixture-dispatch", self_review_round=1), 0)
            prior = Path("reviews") / json.loads(output.getvalue())["report"]
            seed_request()
            adapter.answer = {**answer, "findings": [{**answer["findings"][0], "recheck": "value remains 1"}]}
            args.prior_review = prior.as_posix()
            args.report = "reviews/RV-delta.json"
            channel.reset_mock()
            output.seek(0)
            output.truncate()
            self.assertEqual(review.run(args, dispatch_id="fixture-dispatch", self_review_round=2), 0)
            self.assertEqual(channel.call_count, 1)
            self.assertEqual([call.args[0] for call in channel.call_args_list], ["probe"])
            report = Path("reviews") / json.loads(output.getvalue())["report"]
            self.assertEqual(report.as_posix(), args.report)
            self.assertEqual(json.loads((self.root / report).read_bytes())["findings"], adapter.answer["findings"])
            self.assertEqual(len(adapter.calls), 2)
            channel.reset_mock()
            seed_request()
            existing_reports = set((self.root / "reviews").iterdir())
            before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
            with self.assertRaises(agents_config.ConfigError) as rejected:
                review.run(args, dispatch_id="fixture-dispatch", self_review_round=3)
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertIn("max_rounds_reached", rejected.exception.message)
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(review.main(argv + [
                    "--dispatch-id", "fixture-dispatch", "--self-review-round", "3",
                ]), 2)
            self.assertIn("E_FIELD_OUT_OF_RANGE: /self_review_round: max_rounds_reached", stderr.getvalue())
            channel.assert_not_called()
            self.assertEqual(len(adapter.calls), 2)
            self.assertEqual({path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}, before)
            self.assertEqual(set((self.root / "reviews").iterdir()), existing_reports)
            self.assertFalse((self.root / "run").exists())

    def test_rejects_zero_and_negative_review_limits(self):
        for location in (self.home / "agents.json", self.root / ".codist" / "agents.json"):
            for limit in (0, -1, -100):
                with self.subTest(location=location.parent.name, limit=limit):
                    self.write_json(location, {"max_self_review_rounds": limit})
                    with self.assertRaises(agents_config.ConfigError) as rejected:
                        agents_config.resolve(self.root)
                    self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
                    self.assertTrue(rejected.exception.path.endswith("/max_self_review_rounds"))
            for limit in (True, 2.5, "3", None):
                with self.subTest(location=location.parent.name, limit=limit):
                    self.write_json(location, {"max_self_review_rounds": limit})
                    with self.assertRaises(agents_config.ConfigError) as rejected:
                        agents_config.resolve(self.root)
                    self.assertEqual(rejected.exception.code, "E_TYPE_MISMATCH")
            self.write_json(location, {"max_self_review_rounds": 1})
            self.assertEqual(agents_config.resolve(self.root).max_self_review_rounds, 1)

    def test_config_cli_resolves_current_to_project_root_from_other_cwd(self):
        (self.root / ".git").mkdir()
        nested = self.root / "nested" / "launch"
        nested.mkdir(parents=True)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(nested)
        groups = [self.group("fallback", 2), self.group("unavailable", 1)]
        with patch("sys.stdin", io.StringIO(json.dumps({"defaults": groups}))):
            code, output, error = self.cli("write", "--scope", "global")
        self.assertEqual((code, error), (0, ""))
        self.assertTrue(json.loads(output)["ok"])
        with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":2}')):
            self.assertEqual(self.cli("write")[0], 0)
        self.assertTrue((self.home / "agents.json").is_file())
        self.assertTrue((self.root / ".codist" / "agents.json").is_file())
        self.assertFalse((nested / ".codist").exists())
        code, output, error = self.cli("read")
        self.assertEqual((code, error), (0, ""))
        effective = json.loads(output)
        self.assertEqual(effective["max_self_review_rounds"], 2)
        self.assertEqual(effective["review"]["code"][0]["project"], str(self.root))
        code, output, error = self.cli("validate", "--project", "current")
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output)["config_digest"], effective["config_digest"])

        attempted = []

        def fake_transport(group):
            attempted.append((group["model"], group["project"]))
            return {"ok": group["model"] == "fallback"}

        os.chdir(self.root.parent)
        code, output, error = self.cli("probe", "--root", str(self.root), transport=fake_transport)
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(attempted, [("unavailable", str(self.root)), ("fallback", str(self.root))])
        self.assertEqual(json.loads(output)["actual"], {
            "channel": "fake", "provider": "provider", "model": "fallback", "effort": "high",
        })

        outer = self.root / ".codist" / "agents.json"
        outer_before = outer.read_bytes()
        inner = nested / ".codist" / "agents.json"
        self.write_json(inner, {"max_self_review_rounds": 5})
        launch = nested / "inner-launch"
        launch.mkdir()
        os.chdir(launch)
        with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":1}')):
            self.assertEqual(self.cli("write")[0], 0)
        self.assertEqual(json.loads(inner.read_bytes()), {"max_self_review_rounds": 1})
        self.assertEqual(outer.read_bytes(), outer_before)

        outside = self.root.parent / "outside-config"
        outside.mkdir()
        outside_file = outside / "agents.json"
        outside_file.write_bytes(b"untouched")
        displaced = nested / "displaced-config"
        inner_before = inner.read_bytes()
        self.assertEqual(inner.parent.resolve(), nested / ".codist")
        self.assertEqual(displaced.resolve(), nested / "displaced-config")
        replace_config = os.replace
        attempted_swap = []

        def swap_config_directory(source, target, **kwargs):
            path = inner.parent
            try:
                path.rename(displaced)
            except PermissionError:
                attempted_swap.append("pinned")
            else:
                path.symlink_to(outside, target_is_directory=True)
                attempted_swap.append("swapped")
            return replace_config(source, target, **kwargs)

        with (patch.object(os, "replace", side_effect=swap_config_directory),
              patch("sys.stdin", io.StringIO('{"max_self_review_rounds":4}'))):
            code, _, error = self.cli("write")
        if os.name == "nt":
            self.assertEqual(attempted_swap, ["pinned"])
            self.assertEqual((code, error), (0, ""))
        else:
            self.assertEqual(attempted_swap, ["swapped"])
            self.assertEqual(code, 3)
            self.assertTrue(error.startswith("E_CONFIG_WRITE_CONFLICT:"), error)
            self.assertEqual(list(displaced.iterdir()), [displaced / "agents.json"])
            moved = (displaced / "agents.json").read_bytes()
            self.assertNotEqual(moved, inner_before)
            self.assertEqual(json.loads(moved), {"max_self_review_rounds": 4})
        self.assertEqual(list(outside.iterdir()), [outside_file])
        self.assertEqual(outside_file.read_bytes(), b"untouched")

        fake_home = self.root.parent / "home-like"
        global_config = fake_home / ".codist" / "agents.json"
        self.write_json(global_config, {"max_self_review_rounds": 3})
        global_before = global_config.read_bytes()
        plain_directory = fake_home / "not-a-project"
        plain_directory.mkdir()
        os.chdir(plain_directory)
        # On Windows %TEMP% sits under the real user profile, so walking start.parents
        # would otherwise reach the host's real ~/.codist (or a parent .git) outside
        # this TemporaryDirectory sandbox.
        sandbox_ancestors = frozenset(
            os.path.normcase(str(parent)) for parent in self.root.parent.resolve().parents
        )
        real_exists, real_is_dir = Path.exists, Path.is_dir

        def isolated_exists(path, *args, **kwargs):
            if path.name in (".git", ".codist") and os.path.normcase(str(path.parent)) in sandbox_ancestors:
                return False
            return real_exists(path, *args, **kwargs)

        def isolated_is_dir(path, *args, **kwargs):
            if path.name in (".git", ".codist") and os.path.normcase(str(path.parent)) in sandbox_ancestors:
                return False
            return real_is_dir(path, *args, **kwargs)

        with (patch.dict(os.environ), patch.object(Path, "home", return_value=fake_home),
              patch.object(Path, "exists", new=isolated_exists),
              patch.object(Path, "is_dir", new=isolated_is_dir)):
            os.environ.pop("CODIST_HOME", None)
            for root_args, expected_error in (((), "E_FIELD_MISSING"),
                                              (("--root", str(fake_home)), "E_CAPABILITY"),
                                              (("--root", str(fake_home), "--scope", "global"), "E_CAPABILITY")):
                with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":5}')):
                    code, output, error = self.cli("write", *root_args)
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith(expected_error + ":"), error)
        self.assertEqual(global_config.read_bytes(), global_before)
        self.assertEqual(list(plain_directory.iterdir()), [])

        global_target = self.home / "agents.json"
        for alias, destination, scope in ((outer, global_target, "global"), (global_target, outer, "project")):
            containers_before = {path: path.read_bytes() for path in (outer, global_target)}
            alias.unlink()
            try:
                alias.symlink_to(destination)
            except OSError as exc:
                if os.name != "nt" or getattr(exc, "winerror", None) != 1314:
                    raise
                resolve = Path.resolve

                def resolve_alias(path, *args, **kwargs):
                    return resolve(destination if path == alias else path, *args, **kwargs)

                resolver = patch.object(Path, "resolve", new=resolve_alias)
            else:
                resolver = patch.object(Path, "resolve", new=Path.resolve)
            try:
                with resolver, patch("sys.stdin", io.StringIO('{"max_self_review_rounds":5}')):
                    code, output, error = self.cli("write", "--root", str(self.root), "--scope", scope)
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_CAPABILITY:"), error)
                self.assertEqual(destination.read_bytes(), containers_before[destination])
            finally:
                alias.unlink(missing_ok=True)
                alias.write_bytes(containers_before[alias])

    def test_legacy_layout_readonly_unchanged_after_write(self):
        fixture = Path(__file__).resolve().parent / "fixtures" / "review-channel"
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(fixture / "reuse-config" / name, self.root / name)
        worker_file = self.root / "worker" / "default.json"
        self.write_json(worker_file, {"channels": [
            {"channel": "local", "vendor": "offline", "model": "worker-1", "effort": "high"},
            {"channel": "local", "vendor": "offline", "model": "worker-2", "effort": "high"},
        ]})
        legacy = (self.root / "reviewers.json", self.root / "review-reuse.json", worker_file)
        before = {path: path.read_bytes() for path in legacy}
        resolved = agents_config.resolve(self.root)
        self.assertTrue(all([group["model"] for group in groups] == ["fake-1", "fake-2"]
                            for groups in resolved.review.values()))
        for role, groups in resolved.worker.items():
            self.assertEqual([group["model"] for group in groups], [
                group["model"] for group in channel_probe.load_worker_plan(self.root, role).groups
            ])
            self.assertEqual([group["provider"] for group in groups], ["offline", "offline"])
        code, output, error = self.cli("probe", "--root", str(self.root))
        self.assertEqual((code, error), (0, ""))
        self.assertEqual(json.loads(output)["actual"]["model"], "fake-1")
        with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":2}')):
            self.assertEqual(self.cli("write", "--root", str(self.root))[0], 0)
        written = self.root / ".codist" / "agents.json"
        self.assertEqual({path for path in self.root.rglob("*") if path.is_file()}, {*legacy, written})
        self.assertEqual({path: path.read_bytes() for path in legacy}, before)
        self.assertEqual(agents_config.resolve(self.root).review, resolved.review)
        self.assertEqual(agents_config.resolve(self.root).worker, resolved.worker)

        source = self.root / "tests" / "fixtures" / "review-channel" / "drawing.md"
        source.parent.mkdir(parents=True)
        shutil.copyfile(fixture / "drawing.md", source)
        relative = self.code_artifact(source)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(fixture.parents[2])
        stderr = io.StringIO()
        original_config = written.read_bytes()
        configure_readonly(self.root)
        try:
            with (redirect_stdout(io.StringIO()), redirect_stderr(stderr),
                  patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer()))):
                code = review.main([
                    "run", "--type", "code", "--artifact", relative,
                    "--root", str(self.root),
                ])
        finally:
            written.write_bytes(original_config)
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual({path: path.read_bytes() for path in legacy}, before)

        read_text = Path.read_text

        def unreadable_legacy_worker(path, *args, **kwargs):
            if path == worker_file:
                raise PermissionError(str(path))
            return read_text(path, *args, **kwargs)

        before_write = written.read_bytes()
        with (patch.object(Path, "read_text", new=unreadable_legacy_worker),
              patch("sys.stdin", io.StringIO('{"max_self_review_rounds":1}'))):
            code, output, error = self.cli("write", "--root", str(self.root))
        self.assertEqual((code, output), (3, ""))
        self.assertTrue(error.startswith("E_INTERNAL:"), error)
        self.assertNotIn(str(worker_file), error)
        self.assertEqual(written.read_bytes(), before_write)
        self.assertEqual({path: path.read_bytes() for path in legacy}, before)

        declaration = self.root / "review-reuse.json"
        read_bytes = Path.read_bytes

        def unreadable_reuse(path):
            if path == declaration:
                raise PermissionError(str(path))
            return read_bytes(path)

        with patch.object(Path, "read_bytes", new=unreadable_reuse):
            for command in ("validate", "write"):
                with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":4}')):
                    code, output, error = self.cli(command, "--root", str(self.root))
                self.assertEqual((code, output), (3, ""))
                self.assertTrue(error.startswith("E_INTERNAL:"), error)
                self.assertNotIn(str(declaration), error)
        self.assertEqual(written.read_bytes(), before_write)
        self.assertEqual({path: path.read_bytes() for path in legacy}, before)

        damaged_project = self.root.parent / "damaged-project"
        damaged_project.mkdir()
        (damaged_project / "worker").write_bytes(b"not a directory")
        with patch("sys.stdin", io.StringIO('{"max_self_review_rounds":2}')):
            code, output, error = self.cli("write", "--root", str(damaged_project))
        self.assertEqual((code, output), (3, ""))
        self.assertTrue(error.startswith("E_INTERNAL:"), error)
        self.assertFalse((damaged_project / ".codist").exists())

        reviewers_file = self.root / "reviewers.json"
        unauthorized = json.loads(before[reviewers_file])
        unauthorized["channels"][0]["model"] = "unapproved-fixture"
        invoke_channel = review._invoke_channel
        review_dir = self.root / "reviews"
        reports_before = {path: path.read_bytes() for path in review_dir.iterdir()}

        def switch_reviewers_after_reuse(phase, **kwargs):
            result = invoke_channel(phase, **kwargs)
            if phase == "reuse":
                self.assertTrue(result[0]["ok"])
                self.write_json(reviewers_file, unauthorized)
            return result

        stderr = io.StringIO()
        with (redirect_stdout(io.StringIO()), redirect_stderr(stderr),
              patch.object(review, "_invoke_channel", side_effect=switch_reviewers_after_reuse),
              patch.object(review_channel, "TRANSPORT") as legacy_transport):
            code = review.main([
                "run", "--type", "code", "--artifact", relative,
                "--root", str(self.root),
            ])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())
        legacy_transport.assert_not_called()
        self.assertEqual({path: path.read_bytes() for path in review_dir.iterdir()}, reports_before)
        reviewers_file.write_bytes(before[reviewers_file])

        self.write_json(declaration, {"schema": "codist/review-reuse@1", "declarations": {}})
        missing = agents_config.resolve(self.root)
        self.assertEqual(missing.review["code"], ())
        self.assertEqual(missing.review["prd"], resolved.review["prd"])
        with patch.object(config, "_probe_transport") as transport:
            code, output, error = self.cli("probe", "--review", "code", "--root", str(self.root), transport=transport)
            self.assertEqual((code, output), (2, ""))
            self.assertTrue(error.startswith("E_FIELD_MISSING:"), error)
            transport.assert_not_called()
        self.assertEqual(self.cli("probe", "--review", "prd", "--root", str(self.root))[0], 0)
        stderr = io.StringIO()
        with (redirect_stdout(io.StringIO()), redirect_stderr(stderr),
              patch.object(review_channel, "TRANSPORT", return_value={"ok": False}) as legacy_transport):
            code = review.main([
                "run", "--type", "code", "--artifact", relative,
                "--root", str(self.root),
            ])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_MISSING:"), stderr.getvalue())
        legacy_transport.assert_not_called()
        self.assertEqual({path: path.read_bytes() for path in review_dir.iterdir()}, reports_before)
