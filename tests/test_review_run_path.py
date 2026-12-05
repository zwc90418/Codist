"""Offline regression tests for M9 D-CH7: type=code review run path with agents.json."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import unittest
from difflib import diff_bytes, unified_diff
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review, review_channel
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_review_channel import FIXTURES, SEED_AT, _call


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _build_task_bundle(root: Path, task: str = "DRW-0001/T01") -> tuple[Path, Path]:
    source = root / "example.py"
    source.write_bytes(b"value = 1\n")
    manifest = root / code_bundle.task_path(task)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    diff_file = manifest.with_name("task.diff")
    diff_file.write_bytes(b"".join(diff_bytes(
        unified_diff, [], source.read_bytes().splitlines(keepends=True),
        fromfile=b"/dev/null", tofile=b"b/example.py",
    )))
    drawing_id, task_id = task.split("/")
    bundle = code_bundle.build_bundle(
        root, drawing_id, task_id, ["example.py"], ["example.py"],
        {"diff_path": diff_file.relative_to(root).as_posix(), "arch_check": {"exit": 0}, "tests": {"exit": 0}},
        SEED_AT,
    )
    manifest.write_bytes(bundle.to_bytes())
    return manifest, diff_file


class ReviewRunPath(unittest.TestCase):
    task = "DRW-0001/T01"

    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.codist_home = base / "codist-home"
        self.root = base / "repo"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

    def _agent_group(self, *, model: str = "fake-1", priority: int = 1, read_only: bool = True) -> dict:
        group = {
            "channel": "fake",
            "provider": "offline",
            "model": model,
            "effort": "high",
            "priority": priority,
            "timeout_s": 10,
        }
        if read_only:
            group["read_only"] = True
        return group

    def test_a_agents_only_code_review_runs_and_binds_bundle(self) -> None:
        """a: 只有 agents.json（项目层或全局层）的仓库可跑通 type=code 并精确绑定 bundle/diff。"""
        for scope, config_target in (
            ("project", self.root / ".codist" / "agents.json"),
            ("global", self.codist_home / "agents.json"),
        ):
            with self.subTest(scope=scope):
                repo = self.root / scope
                repo.mkdir()
                target = repo / ".codist" / "agents.json" if scope == "project" else config_target
                confirm_discipline(repo)
                _write_json(target, {"review": [self._agent_group()]})
                manifest, diff_file = _build_task_bundle(repo, self.task)
                self.assertFalse((repo / review_channel.CONFIG_NAME).exists())
                self.assertFalse(review_channel.legacy_config_present(repo))

                adapter = FakeAdapter(baseline_answer())
                with (
                    patch.object(channel_adapter, "_default", adapter),
                    patch.object(review_channel, "reuse", side_effect=AssertionError("reuse must not be called")) as reuse_mock,
                ):
                    code, output, error = _call([
                        "run", "--type", "code", "--task", self.task, "--root", str(repo), "--json",
                    ])
                self.assertEqual(code, 0, (output, error))
                reuse_mock.assert_not_called()
                self.assertEqual(len(adapter.calls), 1)
                self.assertIs(adapter.calls[0][1].read_only, True)

                payload = json.loads(output)
                self.assertEqual(set(payload["channel"]), {"probe"})
                report_path = repo / "reviews" / payload["report"]
                self.assertTrue(report_path.is_file(), report_path)
                document = json.loads(report_path.read_bytes())

                bundle_bytes = manifest.read_bytes()
                diff_sha = hashlib.sha256(diff_file.read_bytes()).hexdigest()
                artifact = document["input"]["artifact"]
                self.assertEqual(artifact["path"], f"dispatch/{self.task}/code-bundle.json")
                self.assertEqual(artifact["sha256"], hashlib.sha256(bundle_bytes).hexdigest())
                self.assertEqual(artifact["bytes_len"], len(bundle_bytes))
                materials = document["input"]["materials"]
                self.assertEqual(materials["diff"], diff_sha)
                self.assertEqual(materials[f"file:dispatch/{self.task}/task.diff"], diff_sha)

                check_code, _, check_err = _call(["check", "--type", "code", "--root", str(repo)])
                self.assertEqual(check_code, 0, check_err)
                if scope == "global":
                    target.unlink()

    def test_b_legacy_reviewers_json_still_runs_reuse_and_probe(self) -> None:
        """b: 有 reviewers.json 的仓库仍走 reuse + probe，行为与改造前一致。"""
        repo = self.root / "legacy"
        shutil.copytree(FIXTURES / "reuse-config", repo)
        confirm_discipline(repo)
        configure_readonly(repo)
        manifest, _ = _build_task_bundle(repo, self.task)
        self.assertTrue(review_channel.legacy_config_present(repo))

        adapter = FakeAdapter(baseline_answer())
        with (
            patch.object(channel_adapter, "_default", adapter),
            patch.object(review_channel, "reuse", wraps=review_channel.reuse) as reuse_spy,
            patch.object(review_channel, "probe", wraps=review_channel.probe) as probe_spy,
        ):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(repo), "--json",
            ])
        self.assertEqual(code, 0, (output, error))
        self.assertEqual(reuse_spy.call_count, 1)
        self.assertEqual(probe_spy.call_count, 1)
        payload = json.loads(output)
        self.assertEqual(set(payload["channel"]), {"reuse", "probe"})
        for key in ("config_sha256", "probe_sha256", "prompt_sha256"):
            self.assertEqual(payload["channel"]["probe"][key], payload["channel"]["reuse"][key])
        report = json.loads((repo / "reviews" / payload["report"]).read_bytes())
        self.assertEqual(report["input"]["artifact"]["sha256"], hashlib.sha256(manifest.read_bytes()).hexdigest())
        check_code, _, check_err = _call(["check", "--type", "code", "--root", str(repo)])
        self.assertEqual(check_code, 0, check_err)

        # CODIST_HOME 存在旧 reviewers.json 时同样判定 legacy_config_present=True。
        home_only = self.root / "home-legacy"
        home_only.mkdir()
        _write_json(self.codist_home / review_channel.CONFIG_NAME, {"schema": review_channel.CONFIG_SCHEMA, "channels": []})
        self.assertTrue(review_channel.legacy_config_present(home_only))

    def test_c_agents_group_probe_mismatch_still_rejected(self) -> None:
        """c: agents.json 的 review 组与探针实际选组不一致时仍被拒，不绕过一致性校验。"""
        repo = self.root / "mismatch"
        repo.mkdir()
        confirm_discipline(repo)
        _write_json(repo / ".codist" / "agents.json", {"review": [self._agent_group(model="configured-model")]})
        _build_task_bundle(repo, self.task)
        self.assertFalse(review_channel.legacy_config_present(repo))

        mismatched_probe = {
            "ok": True,
            "code": "",
            "message": "",
            "payload": {
                "groups": 1,
                "actual_group_index": 0,
                "actual_group": {
                    "name": "group-1",
                    "kind": "fake",
                    "provider": "offline",
                    "model": "different-probed-model",
                    "effort": "high",
                    "priority": 1,
                    "timeout_s": 10,
                },
                "attempts": [{"index": 0, "name": "group-1", "ok": True, "latency_ms": 0, "reason": ""}],
                "prompt_sha256": "0" * 64,
                "prompt_path": review_channel.DEFAULT_PROMPT,
                "config_sha256": "1" * 64,
                "probe_sha256": "2" * 64,
                "probed_at": "",
            },
        }
        adapter = FakeAdapter(baseline_answer())
        with (
            patch.object(channel_adapter, "_default", adapter),
            patch.object(review_channel, "probe", return_value=mismatched_probe) as probe_mock,
            patch.object(review_channel, "reuse", side_effect=AssertionError("reuse must not run")) as reuse_mock,
        ):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(repo), "--json",
            ])
        self.assertEqual(code, 2, (output, error))
        self.assertEqual(probe_mock.call_count, 1)
        reuse_mock.assert_not_called()
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        self.assertIn("实际送审组与探针不一致", error)
        self.assertEqual(json.loads(output)[0]["path"], "/reviewer/channel")
        self.assertEqual(adapter.calls, [])
        self.assertFalse(list((repo / "reviews").glob("RV-*.json")))

        # 缺只读凭据（read_only）同样被拒。
        _write_json(repo / ".codist" / "agents.json", {"review": [self._agent_group(read_only=False)]})
        with patch.object(channel_adapter, "_default", adapter):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(repo), "--json",
            ])
        self.assertEqual(code, 2, (output, error))
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        self.assertIn("read_only: true", error)
        self.assertEqual(adapter.calls, [])

        # agents.json 未配置任何 review 组时 fail-closed（E_FIELD_MISSING），不放行。
        _write_json(repo / ".codist" / "agents.json", {"max_self_review_rounds": 3})
        with patch.object(channel_adapter, "_default", adapter):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(repo), "--json",
            ])
        self.assertEqual(code, 2, (output, error))
        self.assertIn("E_FIELD_MISSING", error)
        self.assertEqual(adapter.calls, [])
        self.assertFalse(list((repo / "reviews").glob("RV-*.json")))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
