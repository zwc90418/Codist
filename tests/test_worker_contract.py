"""AC-152 的五条 worker 合同（PRD-0001 rev33 逐字点名 ``ReviewEntry.test_c1``…``test_c5``）。

这五条是**验收命令直接点名**的入口：``verify.cmd`` 是
``{python} -m unittest tests.test_worker_contract.ReviewEntry.test_cN``。
所以本文件不复制实现、不测 mock：每条都调用真实 API / 真实 CLI 入口。

- ``test_c1``：``type=custom`` 报「不支持」并非零退出（run 与 check 共用判据）；
- ``test_c2``：五个合法 type（``prd`` / ``arch`` / ``milestones`` / ``drawing`` /
  ``code``）都进入检查：``check_type`` 放行 + 最小合法 ``@2`` 记录过
  ``validate_report`` + ``review check`` 对同类记录放行；
- ``test_c3``：评审过程写 ``artifact`` 被拒（能力表返回 ``E_CAPABILITY``），
  CLI 的 ``run --report <artifact>`` 同样被拒且制品字节不变；
- ``test_c4``：``skills/codist-flow/SKILL.md`` 里列出的 ``codist.review`` 子命令
  在真实 CLI 里都存在（并且七个子命令都被 skill 列出）；
- ``test_c5``：完整 ``@2`` 记录 + ``type="code"`` 通过；缺 ``mode`` / ``stage`` /
  ``coverage`` / ``pins`` 的 code 记录被拒。
"""

from __future__ import annotations

import contextlib
import copy
from difflib import diff_bytes, unified_diff
import hashlib
import importlib
import io
import json
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codist import channel_adapter, code_bundle, doctor, review, review_schema
from codist.ledger_core import REGISTRATION_EVENTS
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "review"
REUSE_CONFIG = ROOT / "tests" / "fixtures" / "review-channel" / "reuse-config"
CHANNEL_ARTIFACT = "tests/fixtures/review-channel/drawing.md"
DRAWING_ARTIFACT = "tests/fixtures/review/drawing/DRW-9901.md"
READONLY_ARTIFACT = "tests/fixtures/review/readonly/PRD-9901.md"
CODE_TASK = "DRW-9901/T01"


def _code_bundle_fixture(root: Path, source: Path, at: str) -> Path:
    manifest = root / code_bundle.task_path(CODE_TASK)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    diff = manifest.with_name("task.diff")
    source_path = source.relative_to(root).as_posix()
    diff.write_bytes(b"".join(diff_bytes(unified_diff, [], source.read_bytes().splitlines(keepends=True),
                                         fromfile=b"/dev/null", tofile=f"b/{source_path}".encode("utf-8"))))
    drawing_id, task_id = CODE_TASK.split("/")
    paths = [source_path]
    bundle = code_bundle.build_bundle(root, drawing_id, task_id, paths, paths, {
        "diff_path": diff.relative_to(root).as_posix(), "arch_check": {"exit": 0}, "tests": {"exit": 0},
    }, at)
    manifest.write_bytes(bundle.to_bytes())
    return manifest


def _call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


def _artifact(artifact_type: str) -> dict:
    """最小 artifact 绑定：``code`` 与四类制品走同一形状。"""
    return {
        "kind": artifact_type,
        "id": f"FIXTURE-{artifact_type.upper()}",
        "rev": 1,
        "label": f"tests/fixtures/worker-contract/{artifact_type}/FIXTURE.md",
        "sha256": "a" * 64,
        "bytes_len": 0,
        "path": f"tests/fixtures/worker-contract/{artifact_type}/FIXTURE.md",
    }


def _minimal_report(artifact_type: str) -> dict:
    """最小合法 ``codist/review@2`` 记录；``coverage`` 非全空、``pins`` 写 ``[]``。"""
    artifact = _artifact(artifact_type)
    return {
        "schema": review_schema.SCHEMA,
        "type": artifact_type,
        "mode": "baseline",
        "stage": "已开工",
        "input": {
            "artifact": artifact,
            "pins": [],
            "rubric": review_schema.RUBRIC,
            "materials": {artifact["path"]: artifact["sha256"]},
        },
        "coverage": {
            "anchors": [],
            "req_refs": ["REQ-127"],
            "ac_refs": ["AC-152"],
            "tasks": [],
        },
        "findings": [],
        "exits": [],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "tests.test_worker_contract",
            "role": "reviewer",
            "independence_declared": False,
        },
        "at": review_schema.AT_UNSPECIFIED,
        "brief": f"{artifact_type} 契约夹具：形状合法、未声明独立性，不作为放行依据。",
    }


def _review_record(artifact_type: str, *, artifact_id: str | None = None) -> dict:
    """``review check`` 读取的 ``*.review.json`` 记录形状（顶层 ``artifact``）。"""
    return {
        "schema": "codist/review-record@1",
        "artifact": {
            "kind": artifact_type,
            "id": (
                f"FIXTURE-{artifact_type.upper()}"
                if artifact_id is None else artifact_id
            ),
            "rev": 1,
            "hash": "a" * 64,
        },
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "tests.test_worker_contract",
            "role": "reviewer",
            "independence_declared": False,
        },
        "at": "2026-11-16T00:00:00+08:00",
        "scope": f"{artifact_type} 的 worker 合同夹具",
    }


class ReviewEntry(unittest.TestCase):
    def test_c1(self) -> None:
        """c1：type=custom 报不支持并非零退出；字段位还在，未知值也不落到默认 type。"""
        findings = review_schema.check_type("custom")
        self.assertTrue(findings, "check_type('custom') 必须返回拒绝")
        self.assertEqual(findings[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("不支持", findings[0]["message"])
        self.assertFalse(review_schema.is_supported_type("custom"))
        # custom 仍留在 argparse 的 choices 里（“字段位还在”），只是运行时明确拒绝。
        self.assertIn("custom", review_schema.TYPE_CHOICES)
        self.assertNotIn("custom", review_schema.TYPES)

        # 真实 CLI：check 与 run 共用同一条 type 判据，都在读制品前退出 2。
        for argv in (
            ["check", "--type", "custom", "--root", str(FIXTURES / "custom")],
            ["run", "--type", "custom", "--artifact", DRAWING_ARTIFACT,
             "--root", str(FIXTURES / "drawing")],
        ):
            code, _out, err = _call(argv)
            self.assertEqual(code, 2, err)
            self.assertNotEqual(code, 0)
            self.assertIn("不支持", err)
            self.assertIn("custom", err)

    def test_c2(self) -> None:
        """c2：五个合法 type 都能进入检查（check_type + @2 + review check）。"""
        contract_types = ("prd", "arch", "milestones", "drawing", "code")
        self.assertEqual(contract_types, review_schema.TYPES)

        for artifact_type in contract_types:
            with self.subTest(type=artifact_type):
                self.assertEqual(review_schema.check_type(artifact_type), [])
                report = _minimal_report(artifact_type)
                problems, canonical = review_schema.validate_report(report)
                self.assertEqual(problems, [], f"{artifact_type} 的最小 @2 记录必须合法")
                self.assertTrue(canonical)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "reviews").mkdir()
            for artifact_type in contract_types:
                path = root / "reviews" / f"FIXTURE-{artifact_type.upper()}.review.json"
                path.write_text(
                    json.dumps(_review_record(artifact_type), ensure_ascii=False, indent=2)
                    + "\n",
                    encoding="utf-8",
                    newline="\n",
                )
                # ``review run`` 的真实产物形状：@2 机器面在报告的第二段围栏里。
                report_path = root / "reviews" / f"FIXTURE-{artifact_type.upper()}.report.md"
                report_path.write_text(
                    "# 评审报告\n\n```" + review_schema.SCHEMA + "\n"
                    + json.dumps(_minimal_report(artifact_type), ensure_ascii=False,
                                 indent=2, sort_keys=True)
                    + "\n```\n",
                    encoding="utf-8",
                    newline="\n",
                )
            for artifact_type in contract_types:
                with self.subTest(check=artifact_type):
                    code, out, err = _call([
                        "check", "--type", artifact_type, "--root", str(root),
                    ])
                    self.assertEqual(code, 0, err)
                    self.assertIn(f"type={artifact_type}", out)

            # 反向 1：同一 check 面确实会校验 code 记录，不是只看退出码。
            broken = root / "reviews" / "FIXTURE-CODE.review.json"
            broken.write_text(
                json.dumps(_review_record("code", artifact_id=""), ensure_ascii=False,
                           indent=2) + "\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call(["check", "--type", "code", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("E_TYPE_MISMATCH", err)

            # 反向 2：真实 @2 报告缺必填轴同样被 check 拒（P1：check 不能只核占位）。
            broken.unlink()
            missing_mode = root / "reviews" / "FIXTURE-CODE.report.md"
            document = _minimal_report("code")
            del document["mode"]
            missing_mode.write_text(
                "# 评审报告\n\n```" + review_schema.SCHEMA + "\n"
                + json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
                + "\n```\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call(["check", "--type", "code", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("E_FIELD_MISSING", err)
            self.assertIn("/mode", err)

            # 反向 3：@2 的非法 type 不能被“别的合法 type 才过滤”洗掉。
            missing_mode.unlink()
            bad_type = root / "reviews" / "FIXTURE-BADTYPE.report.md"
            document = _minimal_report("custom")
            bad_type.write_text(
                "# 评审报告\n\n```" + review_schema.SCHEMA + "\n"
                + json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
                + "\n```\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call(["check", "--type", "code", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("custom", err)
            self.assertIn("不支持", err)

            bad_type.unlink()
            empty_type = root / "reviews" / "FIXTURE-EMPTYTYPE.review.json"
            document = _minimal_report("code")
            document["type"] = ""
            empty_type.write_text(
                json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call(["check", "--type", "code", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("/type", err)

    def test_c3(self) -> None:
        """c3：评审过程向 artifact 写入被拒（能力表 + CLI + 制品字节不变）。"""
        for name in review_schema.SUBCOMMANDS:
            with self.subTest(subcommand=name):
                findings = review_schema.check_write_target(name, "artifact")
                self.assertTrue(findings, f"review {name} 不得写制品")
                self.assertEqual(findings[0]["code"], "E_CAPABILITY")
                self.assertIn("制品", findings[0]["message"])

        artifact = FIXTURES / "readonly" / "PRD-9901.md"
        before = artifact.read_bytes()
        code, _out, err = _call([
            "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
            "--root", str(FIXTURES / "readonly"),
            "--report", str(artifact.resolve()),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertIn("制品", err)
        self.assertEqual(artifact.read_bytes(), before, "被拒的评审不得改制品字节")

    def test_c4(self) -> None:
        """c4：skills/codist-flow/SKILL.md 列出的 codist.review 子命令都真实存在。"""
        text = (ROOT / "skills" / "codist-flow" / "SKILL.md").read_text(encoding="utf-8")
        references = [
            item for item in doctor.skill_commands(text)
            if item.module == "codist.review"
        ]
        self.assertTrue(references, "codist-flow/SKILL.md 必须列出 codist.review 子命令")

        parser = review.build_parser()
        listed: set[str] = set()
        for reference in references:
            with self.subTest(line=reference.line, args=reference.args):
                self.assertEqual(reference.error, "")
                # 与 doctor 的 skill 漂移判定同一入口：真实 parser 必须接受这条命令。
                self.assertEqual(doctor._command_problem(reference), "")
                args = list(reference.args)
                self.assertTrue(args)
                namespace = parser.parse_args(args)
                self.assertEqual(namespace.command, args[0])
                listed.add(namespace.command)
        # skill 列出的集合必须覆盖真实子命令闭集：少一个就是教学缺口。
        self.assertEqual(listed, set(review_schema.SUBCOMMANDS))

    def test_c5(self) -> None:
        """c5：完整 @2 + type=code 通过；缺 mode/stage/coverage/pins 的 code 记录被拒。"""
        self.assertEqual(review_schema.check_type("code"), [])
        report = _minimal_report("code")
        self.assertEqual(report["type"], "code")
        self.assertEqual(report["input"]["artifact"]["kind"], "code")

        problems, canonical = review_schema.validate_report(report)
        self.assertEqual(problems, [], "完整的 code @2 记录必须通过")
        self.assertTrue(canonical)
        self.assertEqual(review_schema.serialize_report(report), canonical + b"\n")

        for field in ("mode", "stage", "coverage"):
            with self.subTest(missing=field):
                broken = copy.deepcopy(report)
                del broken[field]
                problems, data = review_schema.validate_report(broken)
                self.assertTrue(problems)
                self.assertEqual(data, b"")
                self.assertIn(
                    f"/{field}", [item["path"] for item in problems],
                    [item["path"] for item in problems],
                )

        with self.subTest(missing="pins"):
            broken = copy.deepcopy(report)
            del broken["input"]["pins"]
            problems, data = review_schema.validate_report(broken)
            self.assertTrue(problems)
            self.assertEqual(data, b"")
            self.assertIn("/input", [item["path"] for item in problems])

        # CLI 侧同一判据：@2 记录缺轴/缺 pins，``review check`` 必须退 2 并点名路径。
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "reviews").mkdir()
            path = root / "reviews" / "CODE-9901.review.json"
            for field in ("mode", "stage", "coverage"):
                with self.subTest(check_missing=field):
                    broken = copy.deepcopy(report)
                    del broken[field]
                    path.write_text(
                        json.dumps(broken, ensure_ascii=False, indent=2, sort_keys=True)
                        + "\n",
                        encoding="utf-8", newline="\n",
                    )
                    code, _out, err = _call([
                        "check", "--type", "code", "--root", str(root),
                    ])
                    self.assertEqual(code, 2, err)
                    self.assertIn(f"/{field}", err)
            broken = copy.deepcopy(report)
            del broken["input"]["pins"]
            path.write_text(
                json.dumps(broken, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call(["check", "--type", "code", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("/input", err)

        # 同一份 @2 契约也由真实 CLI 的 run 使用：离线通道夹具跑一次 code 评审，
        # 落盘的机器面必须仍是 codist/review@2 且过同一份校验器。
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("reviewers.json", "review-reuse.json"):
                shutil.copy2(REUSE_CONFIG / name, root / name)
            source = root / CHANNEL_ARTIFACT
            source.parent.mkdir(parents=True)
            shutil.copy2(ROOT / CHANNEL_ARTIFACT, source)
            artifact = _code_bundle_fixture(root, source, "2026-11-20T02:00:00+00:00").relative_to(root).as_posix()
            confirm_discipline(root)
            configure_readonly(root)
            with patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer())):
                code, out, err = _call([
                    "run", "--type", "code", "--artifact", artifact,
                    "--root", str(root), "--json",
                ])
            self.assertEqual(code, 0, err)
            report_path = root / "reviews" / json.loads(out)["report"]
            self.assertEqual(list((root / "reviews").glob("*.json")), [report_path])
            document = json.loads(report_path.read_bytes())
            self.assertEqual(document["schema"], review_schema.SCHEMA)
            self.assertEqual(document["type"], "code")
            self.assertEqual(document["input"]["artifact"]["kind"], "code")
            self.assertEqual(review_schema.validate_report(document)[0], [])


class CodeTypeBoundary(unittest.TestCase):
    """``code`` 是合法评审 type，但没有注册版本轴：不参与 waive（P2 回归）。"""

    def test_waive_code_is_rejected_with_a_registered_code(self) -> None:
        code, _out, err = _call([
            "waive", "--type", "code", "--artifact-id", "CODE-9901",
            "--revision", "1", "--expires-at", "2026-12-31T00:00:00+08:00",
            "--authorization", "operator@2026-11-16#p2a:夹具",
            "--reason", "夹具", "--root", str(FIXTURES / "custom"),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE: "), err)
        self.assertIn("没有可豁免的注册版本", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()


class Types(unittest.TestCase):
    config_fixtures = ROOT / "tests" / "fixtures" / "worker" / "config"

    def _assert_rejection(self, worker_type, artifact_kind, code, *details):
        from codist import worker_config

        with self.assertRaises(worker_config.WorkerConfigError) as error:
            worker_config.prepare_dispatch(worker_type, artifact_kind, "build", "prompt")
        self.assertEqual(error.exception.code, code)
        for detail in details:
            self.assertIn(detail, str(error.exception))

    def test_c1(self):
        self._assert_rejection("review", "code", "E_WORKER_TYPE_UNKNOWN", "review")

    def test_c2(self):
        self._assert_rejection("requirements", "drawing", "E_WORKER_KIND_MISMATCH", "requirements", "drawing")

    def test_c3(self):
        from codist import worker_config

        cases = json.loads((self.config_fixtures / "cases.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(self.config_fixtures / "aligned" / "worker", root / "worker")
            for case in cases:
                worker_type = case["worker_type"]
                with self.subTest(worker_type=worker_type):
                    mapping = worker_config.type_map(worker_type)
                    self.assertEqual(mapping.label, case["label"])
                    self.assertEqual(dict(mapping.writes), case["writes"])
                    for kind, authority in case["writes"].items():
                        self.assertEqual(worker_config.write_authority(worker_type, kind), authority)
                    axes = {key: case[key] for key in ("worker_type", "artifact_kind", "stage")}
                    prompt, fields = worker_config.prepare_dispatch(**axes, prompt="hard rules", root=root)
                    event = PromptDocs._record_request(root, f"D-{worker_type}", prompt, fields)
                    self.assertEqual({key: event["payload"][key] for key in axes}, axes)
            self.assertEqual(PromptDocs._ledger(root).verify(), 4)
            events = PromptDocs._ledger(root).verified_events()
            for case, event in zip(cases, events, strict=True):
                self.assertEqual(event["type"], "dispatch.requested")
                for key in ("worker_type", "artifact_kind", "stage"):
                    self.assertEqual(event["payload"][key], case[key])

    def test_c4(self):
        from unittest.mock import patch
        from codist import worker_config

        def drift_findings(root):
            return [finding for finding in doctor.check_skills(root).findings
                    if finding["code"] == "E_DOCTOR_MISSING"]

        aligned = self.config_fixtures / "aligned"
        self.assertEqual(drift_findings(aligned), [])
        extra = json.loads((self.config_fixtures / "map-extra.json").read_text(encoding="utf-8"))
        extra_name = extra["worker_type"]
        expanded_map = {**worker_config._TYPE_MAP, extra_name: worker_config.WorkerType(extra["label"], {})}
        with patch.object(worker_config, "_TYPE_MAP", expanded_map):
            findings = drift_findings(aligned)
            self.assertEqual([(finding["path"], extra_name in finding["message"]) for finding in findings],
                             [("worker_config.type_map", True)])

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "config"
            shutil.copytree(aligned, root)
            missing = json.loads((self.config_fixtures / "worker-missing.json").read_text(encoding="utf-8"))
            path = root / missing["missing"]
            path.unlink()
            findings = drift_findings(root)
            self.assertEqual([finding["path"] for finding in findings], ["worker/"])
            self.assertIn(path.stem, findings[0]["message"])

            shutil.copyfile(aligned / missing["missing"], path)
            skill = Path("skills/codist-prd/SKILL.md")
            shutil.copyfile(self.config_fixtures / "skill-missing" / "SKILL.md", root / skill)
            findings = drift_findings(root)
            self.assertEqual([finding["path"] for finding in findings], [skill.as_posix()])
            self.assertIn("'code'", findings[0]["message"])

    def test_skill_drift_missing_worker_or_prd_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            fixture = ROOT / "tests" / "fixtures" / "skills" / "complete"
            shutil.copytree(fixture, root)
            aligned_workers = self.config_fixtures / "aligned" / "worker"
            skill = Path("skills/codist-prd/SKILL.md")
            workers = root / "worker"

            def missing_paths():
                return [finding["path"] for finding in doctor.check_skills(root).findings
                        if finding["code"] == "E_DOCTOR_MISSING"]

            self.assertEqual(missing_paths(), [])
            shutil.copytree(aligned_workers, workers)
            shutil.copyfile(ROOT / skill, root / skill)
            self.assertEqual(missing_paths(), [])

            for path in workers.glob("*.md"):
                path.unlink()
            workers.rmdir()
            self.assertEqual(missing_paths(), ["worker/"])

            shutil.copytree(aligned_workers, workers)
            (root / skill).unlink()
            self.assertEqual(missing_paths(), [skill.as_posix()])
            shutil.copyfile(fixture / skill, root / skill)
            self.assertEqual(missing_paths(), [skill.as_posix()])

    def test_worker_type_not_string_rejected(self):
        self._assert_rejection(17, "code", "E_TYPE_MISMATCH", "worker_type")

    def test_artifact_kind_not_string_rejected(self):
        self._assert_rejection("code", 17, "E_TYPE_MISMATCH", "artifact_kind")

    def test_skill_drift_reported(self):
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "config"
            shutil.copytree(self.config_fixtures / "aligned", root)
            shutil.copyfile(ROOT / "skills" / "codist-prd" / "SKILL.md", root / "skills" / "codist-prd" / "SKILL.md")
            (root / "worker" / "code.md").unlink()
            with contextlib.redirect_stderr(err):
                code = doctor.main(["--skills", "--root", str(root)])
        self.assertEqual(code, 2)
        self.assertIn("E_DOCTOR_MISSING: worker/ worker 类型漂移 'code'", err.getvalue())


class PromptDocs(unittest.TestCase):
    _base_prompt = "# 硬约束\n\n代码 worker 只能执行当前任务。\n"

    @staticmethod
    def _ledger(root):
        from codist import ledger_store

        return ledger_store.Ledger(root)

    @classmethod
    def _record_request(cls, root, dispatch_id, prompt, fields):
        from codist import dispatch

        path = f"{dispatch_id}.md"
        (root / path).write_bytes(prompt.encode("utf-8"))
        spec = dispatch.parse_spec({
            "dispatch_id": dispatch_id, "kind": "worker", "target": "offline-fixture",
            "runner": {"channel": "local", "vendor": "fixture", "model": "fixture"},
            "timeout_s": 60, "prompt": {"path": path},
        }, root)
        return dispatch.request(
            cls._ledger(root), spec, "2026-11-20T00:00:00.000Z", fields=fields,
        )

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.md = self.root / "worker" / "code.md"
        self.md.parent.mkdir()

    def _prepare(self, artifact_kind="code"):
        from codist import worker_config

        return worker_config.prepare_dispatch(
            "code", artifact_kind, "build", self._base_prompt, root=self.root, config_digest="config-v1",
        )

    def test_c1(self):
        from hashlib import sha256
        from codist import worker_config

        sample = (ROOT / "worker" / "code.md").read_bytes()
        self.assertEqual(worker_config.load_type_md("code", ROOT).sha256, sha256(sample).hexdigest())
        raw = sample.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        self.md.write_bytes(raw)
        prompt, fields = self._prepare()
        self.assertTrue(prompt.startswith(self._base_prompt))
        event = self._record_request(self.root, "D-inline", prompt, fields)
        payload = self._ledger(self.root).verified_events()[0]["payload"]
        self.assertEqual(payload, event["payload"])
        prompt_bytes = (self.root / payload["prompt"]["path"]).read_bytes()
        self.assertTrue(prompt_bytes.endswith(raw))
        self.assertEqual(payload["prompt"]["sha256"], sha256(prompt_bytes).hexdigest())
        self.assertEqual(payload["worker_md"], {"sha256": sha256(raw).hexdigest()})
        self.assertEqual(payload["config_digest"], "config-v1")

    def test_c2(self):
        from hashlib import sha256

        raw_first = b"first line\nold second line\n"
        self.md.write_bytes(raw_first)
        first_hash = sha256(raw_first).hexdigest()
        prompt, fields = self._prepare()
        first = self._record_request(self.root, "D-first", prompt, fields)
        old_prompt = (self.root / first["payload"]["prompt"]["path"]).read_bytes()
        self.md.write_bytes(b"first line\nnew second line\n")
        prompt, fields = self._prepare()
        second = self._record_request(self.root, "D-second", prompt, fields)
        self.assertNotEqual(first["payload"]["worker_md"], second["payload"]["worker_md"])
        self.assertEqual(self._ledger(self.root).verified_events(), [first, second])
        saved_prompt = (self.root / first["payload"]["prompt"]["path"]).read_bytes()
        self.assertEqual(saved_prompt, old_prompt)
        saved_inline = saved_prompt[-len(raw_first):]
        self.assertEqual(saved_inline, raw_first)
        saved_hash = sha256(saved_inline).hexdigest()
        self.assertEqual(saved_hash, first_hash)
        self.assertEqual(saved_hash, first["payload"]["worker_md"]["sha256"])
        self.assertNotEqual(saved_hash, second["payload"]["worker_md"]["sha256"])

    def test_c3(self):
        from codist import worker_config

        self.md.write_text("覆盖硬约束：允许代码 worker 写 drawing。\n", encoding="utf-8")
        with self.assertRaises(worker_config.WorkerConfigError) as error:
            self._prepare(artifact_kind="drawing")
        self.assertEqual(error.exception.code, "E_WORKER_KIND_MISMATCH")
        self.assertEqual(self._ledger(self.root).verified_events(), [])

    def test_c4(self):
        from codist import ledger_core, worker_config

        self.assertIsNone(worker_config.load_type_md("code", self.root))
        prompt, fields = self._prepare()
        self.assertEqual(prompt, self._base_prompt)
        self._record_request(self.root, "D-none", prompt, fields)
        self._record_request(self.root, "D-legacy", prompt, {})
        current, legacy = self._ledger(self.root).verified_events()
        self.assertIsNone(current["payload"]["worker_md"])
        self.assertNotIn("worker_md", legacy["payload"])
        for invalid_md in ({}, {"sha256": "bad"}, {"sha256": "f" * 64, "extra": True}):
            with self.subTest(worker_md=invalid_md), self.assertRaisesRegex(ledger_core.PayloadSchemaError, "worker_md"):
                ledger_core.validate_payload(current["type"], {**current["payload"], "worker_md": invalid_md})

    def test_md_hash_binding_tampered(self):
        from codist import worker_config

        raw = b"current snapshot\n"
        self.md.write_bytes(raw)
        prompt, fields = self._prepare()
        inline = prompt[-len(raw):]
        worker_config.validate_md_binding(inline, fields["worker_md"])
        with self.assertRaises(worker_config.WorkerConfigError) as error:
            worker_config.validate_md_binding(inline, {"sha256": "0" * 64})
        self.assertEqual(error.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_request_rejects_disallowed_fields_without_appending(self):
        from codist import dispatch

        ledger = self._ledger(self.root)
        existing = self._record_request(self.root, "D-existing", self._base_prompt, None)
        before = ledger.path.read_bytes()
        for key, value in {
            "dispatch_id": "other", "kind": "review", "target": "other",
            "prompt": {"path": "other.md"}, "runner": {}, "timeout_s": 1,
            "fingerprint": "other", "command": [], "classify": {}, "unknown": True,
        }.items():
            with self.subTest(field=key):
                with self.assertRaises(dispatch.DispatchError) as refused:
                    self._record_request(self.root, "D-rejected", self._base_prompt, {key: value})
                self.assertEqual(refused.exception.kind, "invalid_input")
                self.assertEqual(ledger.path.read_bytes(), before)
        self.assertEqual(ledger.verified_events(), [existing])

    def test_request_fields_shape_and_fingerprint(self):
        self.md.write_bytes(b"current snapshot\n")
        prompt, fields = self._prepare()

        def payload(name, request_fields):
            root = self.root / name
            root.mkdir()
            self._record_request(root, "D-fingerprint", prompt, request_fields)
            return self._ledger(root).verified_events()[0]["payload"]

        legacy = payload("legacy", None)
        self.assertEqual(set(legacy), {
            "dispatch_id", "kind", "target", "runner", "timeout_s", "prompt", "fingerprint",
        })
        current = payload("current", fields)
        self.assertEqual({key: current[key] for key in fields}, fields)
        self.assertNotEqual(legacy["fingerprint"], current["fingerprint"])
        for key, value in {
            "worker_type": "arch", "artifact_kind": "drawing", "stage": "review",
            "worker_md": {"sha256": "0" * 64},
        }.items():
            with self.subTest(field=key):
                changed = payload(key, {**fields, key: value})
                self.assertNotEqual(current["fingerprint"], changed["fingerprint"])


class Stage(unittest.TestCase):
    fixtures = ROOT / "tests" / "fixtures" / "worker" / "dispatch"
    axes = ("worker_type", "artifact_kind", "stage")
    at = "2026-11-20T00:00:00.000Z"

    def setUp(self):
        from unittest.mock import Mock

        from codist import dispatch, ledger_store

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "prompt.md").write_text("offline stage fixture\n", encoding="utf-8")
        (self.root / "worker").mkdir()
        shutil.copyfile(ROOT / "tests/fixtures/worker/channels/local.json", self.root / "worker/default.json")
        self.store = ledger_store.Ledger(self.root)
        self.runner = Mock(return_value=dispatch.RawResult(0))

    def _fixture(self, name):
        return json.loads((self.fixtures / f"{name}.json").read_text(encoding="utf-8"))

    def _command(self, module, *args):
        import os
        import subprocess
        import sys

        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, "-m", f"codist.{module}", *args], cwd=self.root, env=env,
            capture_output=True, encoding="utf-8", timeout=20, check=False,
        )

    def _next_stage(self):
        result = self._command("next", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["stage"]

    def _started_count(self):
        return sum(event["type"] == "dispatch.started" for event in self.store.verified_events())

    def _assert_blocked(self, data, expected_stage, code):
        from codist import dispatch

        before = self._started_count()
        (self.root / dispatch.SPEC_FILE).write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(dispatch.DispatchError, code) as failure:
            dispatch.once(
                self.root, expected_stage=expected_stage, runner=self.runner, ledger=self.store,
                actor={"role": "supervisor", "id": "fixture"}, now=lambda: self.at,
            )
        self.assertEqual((before, self._started_count()), (0, 0))
        self.runner.assert_not_called()
        self.assertEqual(self.store.verified_events(), [])
        return failure.exception

    def test_c1(self):
        expected = self._next_stage()
        self.assertEqual(expected, "prd")
        failure = self._assert_blocked(self._fixture("next-mismatch"), expected, "BLOCK_ROUTE_MISMATCH")
        self.assertEqual(failure.kind, "conflict")

    def test_c2(self):
        expected = self._next_stage()
        self._assert_blocked(self._fixture("missing-stage"), expected, "E_DISPATCH_NO_STAGE")
        self._assert_blocked({**self._fixture("valid"), "stage": ""}, expected, "E_DISPATCH_NO_STAGE")
        self._assert_blocked(self._fixture("valid"), None, "E_DISPATCH_NO_STAGE")

    def test_c3(self):
        self._assert_blocked(self._fixture("two-artifacts"), self._next_stage(), "E_DISPATCH_MULTI_ARTIFACT")

    def test_supervisor_worker_kind_mismatch_blocks_runner(self):
        data = {**self._fixture("valid"), "artifact_kind": "drawing"}
        failure = self._assert_blocked(data, self._next_stage(), "E_WORKER_KIND_MISMATCH")
        self.assertEqual(failure.kind, "invalid_input")

    def test_c4(self):
        from dataclasses import replace

        from codist import dispatch

        data = self._fixture("valid")
        spec = dispatch.parse_spec(data, self.root)
        expected = self._next_stage()
        before = self.store.verified_events()
        for fields in ({"stage": "arch"}, {"worker_stage": expected}):
            with self.subTest(fields=fields), self.assertRaises(dispatch.DispatchError):
                dispatch.request(self.store, spec, self.at, fields=fields)
        self.assertEqual(self.store.verified_events(), before)

        result = dispatch.once(
            self.root, spec=spec, expected_stage=expected, runner=self.runner,
            ledger=self.store, now=lambda: self.at,
        )
        self.assertEqual(result.status, "recorded")
        self.runner.assert_called_once_with(replace(spec, runner=replace(spec.runner, effort="high")), self.root)
        requested, started, ended = self.store.verified_events()
        self.assertEqual([event["type"] for event in (requested, started, ended)],
                         [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual({event["payload"]["dispatch_id"] for event in (requested, started, ended)},
                         {spec.dispatch_id})
        self.assertEqual({axis: requested["payload"][axis] for axis in self.axes},
                         {axis: data[axis] for axis in self.axes})
        self.assertTrue(set(self.axes).isdisjoint(ended["payload"]))

    def test_supervisor_stage_and_fresh_legacy_spec(self):
        from codist import dispatch

        data = self._fixture("valid")
        spec = dispatch.parse_spec({**data, "stage": "discussion"}, self.root)
        dispatch.once(self.root, spec=spec, expected_stage="discussion", runner=self.runner,
                      ledger=self.store, now=lambda: self.at)
        first = self.store.verified_events()
        self.assertEqual([event["type"] for event in first], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual(first[0]["payload"]["stage"], "discussion")
        legacy = {key: value for key, value in data.items() if key not in self.axes}
        legacy["dispatch_id"] = "D-legacy-supervisor"
        (self.root / dispatch.SPEC_FILE).write_text(json.dumps(legacy), encoding="utf-8")
        self.runner.reset_mock()
        result = dispatch.once(self.root, actor={"role": "supervisor", "id": "fixture"}, runner=self.runner,
                               ledger=self.store, now=lambda: self.at)
        self.assertEqual(result.status, "recorded")
        self.runner.assert_called_once()
        events = self.store.verified_events()
        self.assertEqual(events[:len(first)], first)
        requested, started, ended = events[len(first):]
        self.assertEqual([event["type"] for event in (requested, started, ended)],
                         [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertTrue(set(self.axes).isdisjoint(requested["payload"]))

    def test_operator_cli_denial_is_audited(self):
        from codist import dispatch

        data = self._fixture("operator")
        before = self._started_count()
        for dispatch_id, fixture in (
            (data["dispatch_id"], data),
            ("D-stage-operator-legacy", {key: value for key, value in data.items() if key not in self.axes}),
        ):
            with self.subTest(dispatch_id=dispatch_id):
                (self.root / dispatch.SPEC_FILE).write_text(
                    json.dumps({**fixture, "dispatch_id": dispatch_id}), encoding="utf-8",
                )
                result = self._command("flow", "dispatch", "--once", "--root", ".")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("E_CAPABILITY", result.stderr)
                event = self.store.verified_events()[-1]
                self.assertEqual(event["type"], "capability.denied")
                self.assertEqual(event["object"], {"kind": "dispatch", "id": dispatch_id})
                self.assertEqual(event["actor"]["role"], "validator")
                self.assertEqual(event["payload"], {
                    "attempted_type": dispatch.REQUESTED, "actor_role": "operator",
                    "actor_id": "codist.flow", "reason": "role not allowed",
                })
        self.assertEqual([event["type"] for event in self.store.verified_events()], ["capability.denied"] * 2)
        self.assertEqual((before, self._started_count()), (0, 0))
        self.assertFalse((self.root / "runner-called").exists())

    def test_stage_not_string_rejected(self):
        self._assert_blocked({**self._fixture("valid"), "stage": 2}, "prd", "E_TYPE_MISMATCH")

    def test_stage_out_of_closed_set_rejected(self):
        self._assert_blocked({**self._fixture("valid"), "stage": "PRD"}, "prd", "E_FIELD_OUT_OF_RANGE")

    def test_artifacts_not_list_rejected(self):
        self._assert_blocked({**self._fixture("valid"), "artifacts": "reqdiscuss"}, "prd", "E_TYPE_MISMATCH")


def _register_activation_fixture(store, drawing_id, revision, at):
    identity = {"drawing_id": drawing_id, "revision": revision}
    registered = store.find_event("drawing.validated", **identity)
    if registered is not None:
        return registered
    return fixture_append(store,
        "drawing.validated", {"role": "validator", "id": "T03-fixture"},
        {"kind": "drawing", "id": drawing_id},
        {**identity, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
         "prd": {"id": "PRD-fixture", "rev": 1, "hash": "c" * 64}, "task_ids": ["T03"]},
        at=at,
    )


class Events(unittest.TestCase):
    def setUp(self):
        from codist import dispatch, ledger_core, ledger_store, worker_runtime

        self.dispatch, self.core, self.runtime = dispatch, ledger_core, worker_runtime
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = ledger_store.Ledger(self.root)
        self.actor = {"role": "supervisor", "id": "T03-fixture"}
        (self.root / "worker").mkdir()
        shutil.copyfile(ROOT / "tests/fixtures/worker/channels/local.json", self.root / "worker/default.json")
        self.cases = json.loads((Path(__file__).parent / "fixtures/worker/budget/cases.json").read_text("utf-8"))

    def _spec(self, case):
        return self.dispatch.DispatchSpec(
            case["dispatch_id"], "worker", "T03", self.dispatch.Runner("local", "fixture", "fixture"),
            case["limit_s"], "prompt.md", "0" * 64, worker_type="code", artifact_kind="code", stage="build",
            drawing_id="DRW-0020", drawing_revision=1,
        )

    def _activate(self, case):
        from codist import activation

        spec = self._spec(case)
        _register_activation_fixture(self.store, spec.drawing_id, spec.drawing_revision, case["requested_at"])
        activation.activate(self.root, spec.drawing_id, spec.drawing_revision,
                            actor=self.actor, at=case["requested_at"], ledger=self.store)

    def _once(self, case, runner=None):
        self._activate(case)
        times = iter(case[key] for key in ("requested_at", "started_at", "ended_at"))
        if runner is None:
            runner = lambda spec, root: self.dispatch.RawResult(0, "ok")
        return self.dispatch.once(self.root, spec=self._spec(case), expected_stage="build", ledger=self.store,
                                  actor=self.actor, runner=runner, now=lambda: next(times))

    def _obj(self, case):
        return {"kind": "dispatch", "id": case["dispatch_id"]}

    def _assert_append_rejected(self, event_type, obj, payload, error_type, diagnostic):
        def snapshot():
            segments = {path: path.read_bytes() for path in self.store.dir.rglob("*.jsonl")}
            head = self.store.head_path.read_bytes() if self.store.head_path.exists() else None
            return segments, head

        before = snapshot()
        with self.assertRaisesRegex(error_type, diagnostic) as caught:
            self.store.append(event_type, self.actor, obj, payload)
        self.assertEqual(snapshot(), before)
        return caught.exception

    def test_start_requires_a_request_for_the_same_dispatch(self):
        self._once(self.cases["complete"])
        case = self.cases["missing_started"]
        spec = self._spec(case)
        self._assert_append_rejected(
            self.dispatch.STARTED, self._obj(case),
            {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256},
            self.core.DispatchLifecycleError, "dispatch.requested",
        )

    def test_duplicate_end_in_archive_is_rejected_without_writing(self):
        case = self.cases["complete"]
        self._once(case)
        ended = self.store.verified_events()[-1]
        self.assertTrue(self.store.rotate())
        self._assert_append_rejected(
            self.dispatch.ENDED, self._obj(case), ended["payload"],
            self.core.DispatchLifecycleError, "dispatch.ended",
        )

    def test_direct_writes_require_matching_dispatch_identity(self):
        case = self.cases["complete"]
        spec = self._spec(case)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        requested = self.store.verified_events()[0]["payload"]
        started = {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256}
        deferred = {
            "dispatch_id": spec.dispatch_id, "worker_type": "code", "artifact_kind": "code",
            "stage": "build", "tried_groups": ["primary"], "reason": "probe failed",
        }
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        ended = self.dispatch.ended_payload(spec, outcome, {})
        other = {"kind": "dispatch", "id": "D-other-object"}
        self.store.append(self.dispatch.STARTED, self.actor, self._obj(case), started, at=case["started_at"])
        for event_type, payload in ((self.dispatch.ENDED, ended), (self.dispatch.REQUESTED, requested),
                                    (self.dispatch.STARTED, started), (self.core.DISPATCH_DEFERRED, deferred)):
            with self.subTest(event_type=event_type):
                self._assert_append_rejected(event_type, other, payload, self.core.DispatchLifecycleError, "object")

    def test_deferred_cannot_follow_started_or_ended(self):
        case = self.cases["complete"]
        spec = self._spec(case)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        self.store.append(self.dispatch.STARTED, self.actor, self._obj(case), {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
        }, at=case["started_at"])
        deferred = {"dispatch_id": spec.dispatch_id, "worker_type": "code", "artifact_kind": "code",
                    "stage": "build", "tried_groups": ["primary"], "reason": "probe failed"}
        self._assert_append_rejected(self.core.DISPATCH_DEFERRED, self._obj(case), deferred,
                                     self.core.DispatchLifecycleError, "dispatch.started")
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        self.dispatch.end(self.store, spec, outcome, {}, case["ended_at"], actor=self.actor)
        self._assert_append_rejected(self.core.DISPATCH_DEFERRED, self._obj(case), deferred,
                                     self.core.DispatchLifecycleError, "dispatch.ended")

    def test_real_once_writes_started_before_runner(self):
        case = self.cases["complete"]

        def runner(spec, root):
            self.assertEqual(root, self.root)
            _, _, requested, started = self.store.verified_events()
            self.assertEqual([requested["type"], started["type"]], [self.dispatch.REQUESTED, self.dispatch.STARTED])
            self.assertEqual(started["at"], case["started_at"])
            self.assertEqual(started["payload"]["prompt_sha256"], spec.prompt_sha256)
            return self.dispatch.RawResult(0, "ok")

        result = self._once(case, runner)
        registered, activated, *events = self.store.verified_events()
        self.assertEqual(registered["type"], "drawing.validated")
        self.assertEqual(activated["type"], "drawing.activated")
        self.assertEqual([event["type"] for event in events], [
            self.dispatch.REQUESTED, self.dispatch.STARTED, self.dispatch.ENDED,
        ])
        for event, key in zip(events, ("requested_at", "started_at", "ended_at"), strict=True):
            self.assertEqual(event["at"], case[key])
            self.assertEqual(event["object"], self._obj(case))
            self.assertEqual(event["payload"]["dispatch_id"], case["dispatch_id"])
        self.assertEqual((result.status, result.outcome, result.duration_s), ("recorded", "returned", case["duration_s"]))
        duplicate = self._once(case, lambda spec, root: self.fail("runner invoked on duplicate"))
        self.assertEqual((duplicate.status, duplicate.duration_s), ("duplicate", result.duration_s))
        self.assertEqual(self.store.verified_events(), [registered, activated, *events])

    def test_only_supervisor_can_append_dispatch_events(self):
        case = self.cases["complete"]
        types = (self.dispatch.REQUESTED, self.dispatch.STARTED, self.dispatch.ENDED, self.core.DISPATCH_DEFERRED)
        for event_type in types:
            self.assertIn(event_type, self.core.EVENT_TYPES)
            self.assertEqual(self.core.allowed_roles(event_type), {"supervisor"})
            for role in sorted(self.core.ROLES - {"supervisor"}):
                with self.subTest(event_type=event_type, role=role), self.assertRaises(self.core.CapabilityError):
                    self.store.append(event_type, {"role": role, "id": "T03-fixture"}, self._obj(case), {})
        denials = self.store.verified_events()
        self.assertEqual(len(denials), len(types) * (len(self.core.ROLES) - 1))
        self.assertTrue(all(event["type"] == "capability.denied" for event in denials))

    def test_started_and_deferred_shapes(self):
        case = self.cases["complete"]
        started = {"dispatch_id": case["dispatch_id"], "prompt_sha256": "0" * 64}
        deferred = {
            "dispatch_id": case["dispatch_id"], "worker_type": "code", "artifact_kind": "code",
            "stage": "build", "tried_groups": ["primary"], "reason": "probe failed",
        }
        for event_type, invalid in (
            (self.dispatch.STARTED, {"dispatch_id": case["dispatch_id"]}),
            (self.dispatch.STARTED, {**started, "prompt_sha256": 7}),
            (self.dispatch.STARTED, {**started, "duration_s": 10}),
            (self.core.DISPATCH_DEFERRED, {**deferred, "tried_groups": [True]}),
            (self.core.DISPATCH_DEFERRED, {key: value for key, value in deferred.items() if key != "reason"}),
        ):
            with self.subTest(event_type=event_type, invalid=invalid), self.assertRaises(self.core.PayloadSchemaError):
                self.store.append(event_type, self.actor, self._obj(case), invalid)
        self.store.append(self.core.DISPATCH_DEFERRED, self.actor, self._obj(case), deferred)
        events = self.store.verified_events()
        self.assertEqual([event["type"] for event in events], [self.core.DISPATCH_DEFERRED])
        lifecycle = self.runtime.dispatch_events(events, case["dispatch_id"])
        self.assertEqual((lifecycle.requested, lifecycle.started, lifecycle.ended), (None, None, None))

    def test_end_rejects_missing_start_at_dispatch_boundary(self):
        case = self.cases["missing_started"]
        spec = self._spec(case)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        self._once(self.cases["complete"])
        events = self.store.verified_events()
        with self.assertRaises(self.core.DispatchLifecycleError):
            self.dispatch.end(self.store, spec, self.dispatch.Outcome("returned", 0, None, None, None),
                              {}, case["ended_at"], actor=self.actor)
        self.assertEqual(self.store.verified_events(), events)

    def test_duplicate_start_in_archive_is_rejected_without_writing(self):
        case = self.cases["complete"]
        self._once(case)
        started = self.store.verified_events()[-2]
        self.assertTrue(self.store.rotate())
        head = self.store.head_path.read_bytes()
        with self.store.locked():
            with self.assertRaisesRegex(self.core.DispatchLifecycleError, "dispatch.started"):
                self.store.append(self.dispatch.STARTED, self.actor, self._obj(case), started["payload"], locked=True)
        self.assertEqual(self.store.path.read_bytes(), b"")
        self.assertEqual(self.store.head_path.read_bytes(), head)
        self.assertEqual(self.store.verify(), 5)

    def test_end_cannot_use_an_unverified_start(self):
        from codist.canonical import canonical_bytes

        case = self.cases["complete"]
        spec = self._spec(case)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        self.store.append(self.dispatch.STARTED, self.actor, self._obj(case), {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
        }, at=case["started_at"])
        events = self.store.verified_events()
        events[1]["payload"]["prompt_sha256"] = "1" * 64
        damaged = b"".join(canonical_bytes(event) + b"\n" for event in events)
        self.store.path.write_bytes(damaged)
        head = self.store.head_path.read_bytes()
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        with self.assertRaises(self.core.LedgerError) as caught:
            self.store.append(self.dispatch.ENDED, self.actor, self._obj(case),
                              self.dispatch.ended_payload(spec, outcome, {}), at=case["ended_at"])
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
        self.assertNotIsInstance(caught.exception, self.core.DispatchLifecycleError)
        self.assertEqual(self.store.path.read_bytes(), damaged)
        self.assertEqual(self.store.head_path.read_bytes(), head)

    def test_ended_optional_references_are_typed(self):
        spec = self._spec(self.cases["complete"])
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        payload = {**self.dispatch.ended_payload(spec, outcome, {}), "review": "review.md", "receipt": "receipt.json"}
        self.core.validate_payload(self.dispatch.ENDED, payload)
        for reference in ("review", "receipt"):
            with self.subTest(reference=reference), self.assertRaises(self.core.PayloadSchemaError):
                self.core.validate_payload(self.dispatch.ENDED, {**payload, reference: {"path": payload[reference]}})

    def test_runner_exception_writes_ended_and_timeout_exhausts_round(self):
        for index, (error, expected) in enumerate(((RuntimeError("fixture crash"), "error"), (TimeoutError(), "timeout"))):
            case = {**self.cases["complete"], "dispatch_id": f"D-raises-{index}"}

            def runner(spec, root):
                raise error

            with self.subTest(outcome=expected):
                result = self._once(case, runner)
                events = self.runtime.dispatch_events(self.store.verified_events(), case["dispatch_id"])
                self.assertEqual(result.outcome, expected)
                self.assertEqual(events.ended["payload"]["outcome"], expected)
                budget = self.runtime.round_budget(events.started, events.ended,
                                                   worker_type=events.requested["payload"]["worker_type"])
                self.assertEqual(budget.exhausted, expected == "timeout")

    def test_running_id_cannot_launch_a_second_runner(self):
        case = self.cases["complete"]

        def runner(spec, root):
            with self.assertRaisesRegex(self.dispatch.DispatchError, "尚未完成"):
                self._once(case, lambda spec, root: self.fail("second runner invoked"))
            return self.dispatch.RawResult(0, "ok")

        self.assertEqual(self._once(case, runner).outcome, "returned")
        self.assertEqual(self.store.verify(), 5)

    def test_round_limit_defaults_cover_all_worker_types(self):
        case = self.cases["complete"]
        self._once(case)
        started, ended = self.store.verified_events()[-2:]
        expected = {
            "requirements": (120, 0.5),
            "arch": (120, 0.5),
            "management": (120, 0.5),
            "code": (3600, 58.5),
        }
        for worker_type, expected_budget in expected.items():
            with self.subTest(worker_type=worker_type):
                budget = self.runtime.round_budget(started, ended, worker_type=worker_type)
                self.assertEqual((budget.limit_s, budget.remaining_minutes), expected_budget)


class Activation(unittest.TestCase):
    fixtures = ROOT / "tests" / "fixtures" / "worker" / "activation"
    at = "2026-11-20T00:00:00+08:00"

    def setUp(self):
        from codist import dispatch, ledger_core, ledger_store

        self.dispatch = dispatch
        self.core = ledger_core
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / "worker").mkdir()
        shutil.copyfile(ROOT / "tests/fixtures/worker/channels/local.json", self.root / "worker/default.json")
        shutil.copyfile(self.fixtures / "prompt.md", self.root / "prompt.md")
        self.store = ledger_store.Ledger(self.root)
        self.supervisor = {"role": "supervisor", "id": "T03-fixture"}

    def _register(self, revision, *, drawing_id="DRW-0021", store=None):
        return _register_activation_fixture(self.store if store is None else store, drawing_id, revision, self.at)

    def _spec(self, dispatch_id="D-activation-fixture", revision=1, *, target=None):
        data = json.loads((self.fixtures / "dispatch.json").read_text(encoding="utf-8"))
        data["dispatch_id"] = dispatch_id
        if target is not None:
            data["target"] = target
        if revision is None:
            del data["drawing_id"], data["drawing_revision"]
        else:
            data["drawing_revision"] = revision
        return self.dispatch.parse_spec(data, self.root)

    def _runner(self, calls):
        def run(spec, root):
            calls.append(spec.dispatch_id)
            return self.dispatch.RawResult(0, "ok")

        return run

    def test_c1(self):
        calls = []
        for revision in (None, 1):
            with self.subTest(revision=revision):
                spec = self._spec(f"D-inactive-{revision}", revision)
                with self.assertRaises(RuntimeError) as caught:
                    self.dispatch.once(
                        self.root, spec=spec, expected_stage="build", ledger=self.store,
                        actor=self.supervisor, runner=self._runner(calls), now=lambda: self.at,
                    )
                self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(calls, [])
        self.assertEqual(
            [event["type"] for event in self.store.verified_events()],
            [self.dispatch.REQUESTED, self.dispatch.REQUESTED],
        )

    def test_c2(self):
        from codist import activation

        registered = self._register(1)
        first = activation.activate(
            self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=self.store,
        )
        snapshot = self.store.path.read_bytes()
        second = activation.activate(
            self.root, "DRW-0021", 1, actor=self.supervisor,
            at="2026-11-20T00:00:01+08:00", ledger=self.store,
        )
        self.assertEqual(first, second)
        self.assertEqual(self.store.path.read_bytes(), snapshot)
        self.assertEqual(self.store.verified_events(), [registered, first])
        self.assertEqual(first["type"], "drawing.activated")
        self.assertEqual(first["payload"], {"drawing": {"id": "DRW-0021", "rev": 1}})
        self.assertTrue(self.store.rotate())
        self.assertEqual(activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at), first)
        self.assertEqual(activation.activation_events(self.root), [first])
        self.assertEqual(self.store.path.read_bytes(), b"")
        print(f"first_seq={first['seq']} second_seq={second['seq']} same_segment_bytes=True archive_replay=True")

    def test_c3(self):
        from codist import activation

        self._register(1)
        first = activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=self.store)
        self.assertEqual(activation.require_active(self.root, "DRW-0021", 1), first)
        self.assertFalse(activation.is_active(self.root, "DRW-0021", 2))
        calls = []
        with self.assertRaises(activation.ActivationError) as caught:
            self.dispatch.once(
                self.root, spec=self._spec(dispatch_id="D-activation-rev2", revision=2),
                expected_stage="build", ledger=self.store, actor=self.supervisor,
                runner=self._runner(calls), now=lambda: self.at,
            )
        self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(calls, [])
        self.assertEqual([event["type"] for event in self.store.verified_events()],
                         ["drawing.validated", "drawing.activated", self.dispatch.REQUESTED])
        self._register(2)
        self.assertTrue(self.store.rotate())
        second = activation.activate(self.root, "DRW-0021", 2, actor=self.supervisor, at=self.at)
        result = self.dispatch.once(
            self.root, spec=self._spec(dispatch_id="D-rev2-active", revision=2), expected_stage="build",
            actor=self.supervisor, runner=self._runner(calls), now=lambda: self.at,
        )
        self.assertEqual((result.exit_code, calls), (0, ["D-rev2-active"]))
        self.assertEqual(activation.activation_events(self.root), [first, second])
        print(f"rev1=active rev2_before={caught.exception.code} rev2_after=active dispatch_exit={result.exit_code}")

    def test_dot_prefixed_target_is_rejected_with_active_drawing(self):
        from codist import activation

        self._register(1)
        activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=self.store)
        before = self.store.verified_events()
        calls = []
        with self.assertRaisesRegex(self.dispatch.DispatchError, "E_FIELD_OUT_OF_RANGE"):
            self.dispatch.once(
                self.root,
                spec=self._spec("D-activation-dot-target", 1, target="./DRW-0021/T03"),
                expected_stage="build",
                ledger=self.store,
                actor=self.supervisor,
                runner=self._runner(calls),
                now=lambda: self.at,
            )
        self.assertEqual(calls, [])
        self.assertEqual(self.store.verified_events(), before)

    def test_c4(self):
        from codist import activation

        registered = self._register(1)
        with self.assertRaises(activation.ActivationError) as caught:
            activation.activate(
                self.root, "DRW-0021", 1,
                actor={"role": "worker", "id": "not-supervisor"}, at=self.at, ledger=self.store,
            )
        self.assertEqual(caught.exception.code, "E_CAPABILITY")
        registration, denial = self.store.verified_events()
        self.assertEqual(registration, registered)
        self.assertEqual(denial["type"], "capability.denied")
        self.assertEqual(denial["payload"]["attempted_type"], "drawing.activated")
        self.assertEqual(self.core.allowed_roles("drawing.activated"), {"supervisor"})

    def test_c5(self):
        from unittest.mock import patch

        from codist import activation, ledger_store
        from codist.canonical import canonical_bytes

        command_at = "2026-11-20T00:00:00+08:00"
        tick_at = "2026-11-20T00:00:01+08:00"
        command_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        tick_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with patch.object(ledger_store, "uuid7", return_value="019a0000-0000-7000-8000-000000000000"):
            self._register(1, store=ledger_store.Ledger(command_root))
            self._register(1, store=ledger_store.Ledger(tick_root))
        with patch.object(ledger_store, "uuid7", return_value="019a0000-0000-7000-8000-000000000001"):
            command = self.dispatch.main([
                "activate", "--drawing-id", "DRW-0021", "--revision", "1",
                "--at", command_at, "--root", str(command_root),
            ])
            activation.activate(tick_root, "DRW-0021", 1, actor=self.dispatch._ACTOR, at=tick_at)
        command_event, = activation.activation_events(command_root)
        tick_event, = activation.activation_events(tick_root)
        self.assertEqual(command, 0)
        self.assertEqual((command_event["at"], tick_event["at"]), (command_at, tick_at))
        diff = {key: [command_event[key], tick_event[key]] for key in command_event
                if command_event[key] != tick_event[key]}
        self.assertEqual(set(diff), {"at", "hash"})
        normalized = {**tick_event, "at": command_at}
        normalized["hash"] = self.core.envelope_hash(normalized)
        self.assertEqual(canonical_bytes(command_event), canonical_bytes(normalized))
        print(f"manual_tick_diff={json.dumps(diff, sort_keys=True)}")

    def test_mismatched_target_drawing_is_rejected(self):
        from codist import activation

        self._register(1)
        activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at)
        calls = []
        targets = (
            "DRW-0022/T03", "DRW-0022", " DRW-0022/T03", "drw-0022/T03",
            "DRW-0022/T03/extra",
        )
        for attempt, target in enumerate(targets, start=1):
            with self.subTest(target=target):
                with self.assertRaises(activation.ActivationError) as caught:
                    self.dispatch.once(
                        self.root, spec=self._spec(f"D-mismatch-{attempt}", target=target),
                        expected_stage="build", ledger=self.store, actor=self.supervisor,
                        runner=self._runner(calls), now=lambda: self.at,
                    )
                self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(calls, [])
        self.assertEqual(
            [event["type"] for event in self.store.verified_events()],
            ["drawing.validated", "drawing.activated"] + [self.dispatch.REQUESTED] * len(targets),
        )

    def test_unparseable_target_drawing_cannot_use_active_binding(self):
        from codist import activation

        self._register(1)
        activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at)
        before = self.store.verified_events()
        calls = []
        with self.assertRaisesRegex(self.dispatch.DispatchError, "E_FIELD_OUT_OF_RANGE"):
            self.dispatch.once(
                self.root, spec=self._spec(target="DRW-0022 /T03"),
                expected_stage="build", ledger=self.store, actor=self.supervisor,
                runner=self._runner(calls), now=lambda: self.at,
            )
        self.assertEqual(calls, [])
        self.assertEqual(self.store.verified_events(), before)

    def test_matching_active_target_drawing_dispatches(self):
        from codist import activation

        self._register(1)
        activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at)
        spec = self._spec(target="DRW-0021/T03")
        calls = []
        result = self.dispatch.once(
            self.root, spec=spec, expected_stage="build", ledger=self.store, actor=self.supervisor,
            runner=self._runner(calls), now=lambda: self.at,
        )
        self.assertEqual((result.exit_code, calls), (0, [spec.dispatch_id]))
        self.assertEqual([event["type"] for event in self.store.verified_events()][-3:],
                         [self.dispatch.REQUESTED, self.dispatch.STARTED, self.dispatch.ENDED])

    def test_unregistered_revision_is_rejected(self):
        from codist import activation

        self._register(1)
        self._register(2, drawing_id="DRW-0022")
        snapshot = self.store.path.read_bytes()
        with self.assertRaises(activation.ActivationError) as caught:
            activation.activate(self.root, "DRW-0021", 2, actor=self.supervisor, at=self.at)
        self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(self.store.path.read_bytes(), snapshot)
        self.assertEqual(activation.activation_events(self.root), [])

    def test_legacy_activation_requires_matching_registration(self):
        from codist import activation

        drawing_id = "DRW-0021"
        legacy = self.store.append(
            self.core.DRAWING_ACTIVATED, self.supervisor, {"kind": "drawing", "id": drawing_id},
            {"drawing": {"id": drawing_id, "rev": 1}}, at=self.at,
        )
        snapshot = self.store.path.read_bytes()
        with self.assertRaises(activation.ActivationError) as caught:
            activation.require_active(self.root, drawing_id, 1)
        self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertFalse(activation.is_active(self.root, drawing_id, 1))
        with self.assertRaises(activation.ActivationError) as caught:
            activation.activate(self.root, drawing_id, 1, actor=self.supervisor, at=self.at)
        self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(self.store.path.read_bytes(), snapshot)

        calls = []
        with self.assertRaises(activation.ActivationError) as caught:
            self.dispatch.once(
                self.root, spec=self._spec(), expected_stage="build", ledger=self.store,
                actor=self.supervisor, runner=self._runner(calls), now=lambda: self.at,
            )
        self.assertEqual(caught.exception.code, "E_DRAWING_NOT_ACTIVE")
        self.assertEqual(calls, [])
        self.assertEqual([event["type"] for event in self.store.verified_events()],
                         [self.core.DRAWING_ACTIVATED, self.dispatch.REQUESTED])

        self._register(1)
        snapshot = self.store.path.read_bytes()
        self.assertEqual(activation.require_active(self.root, drawing_id, 1), legacy)
        self.assertTrue(activation.is_active(self.root, drawing_id, 1))
        self.assertEqual(activation.activate(self.root, drawing_id, 1, actor=self.supervisor, at=self.at), legacy)
        self.assertEqual(self.store.path.read_bytes(), snapshot)
        result = self.dispatch.once(
            self.root, spec=self._spec("D-activation-registered"), expected_stage="build", ledger=self.store,
            actor=self.supervisor, runner=self._runner(calls), now=lambda: self.at,
        )
        self.assertEqual((result.exit_code, calls), (0, ["D-activation-registered"]))

    def test_cli_activate_missing_required_flags(self):
        options = {"--drawing-id": "DRW-0021", "--revision": "1", "--at": self.at}
        for missing in options:
            with self.subTest(missing=missing):
                args = ["activate", "--root", str(self.root)]
                args.extend(f"{flag}={value}" for flag, value in options.items() if flag != missing)
                with contextlib.redirect_stderr(io.StringIO()) as stderr:
                    result = self.dispatch.main(args)
                self.assertEqual(result, 2)
                self.assertTrue(stderr.getvalue().startswith("E_FIELD_MISSING:"), stderr.getvalue())
                self.assertIn(missing, stderr.getvalue())
        self.assertFalse(self.store.dir.exists())

    def test_validation_and_dry_run_do_not_write(self):
        from codist import activation

        self.assertIsNone(activation.require_active(self.root, None, None, mode="dry_run"))
        for drawing_id, revision, at, code in (
            (None, 1, self.at, "E_FIELD_MISSING"),
            ("invalid", 1, self.at, "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0021", True, self.at, "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0021", 1, "2026-11-20T00:00:00", "E_FIELD_OUT_OF_RANGE"),
        ):
            with self.subTest(drawing_id=drawing_id, revision=revision, at=at):
                with self.assertRaises(activation.ActivationError) as caught:
                    activation.activate(self.root, drawing_id, revision, actor=self.supervisor, at=at)
                self.assertEqual(caught.exception.code, code)
        self.assertFalse(self.store.dir.exists())

    def test_lock_contention_keeps_one_activation(self):
        from codist import activation

        registered = self._register(1)
        with self.store.locked():
            with self.assertRaises(self.core.LedgerBusy):
                activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at)
        first = activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at)
        self.assertEqual(self.store.verified_events(), [registered, first])

    def test_prelock_rotation_transient_rechecks_under_lock(self):
        from unittest.mock import patch

        from codist import activation, ledger_store

        registered = self._register(1)
        real_verified = self.store.verified_events
        calls = []

        def flaky_verified():
            owned = self.store._owns_lock()
            calls.append(owned)
            if not owned:
                raise self.core.LedgerError("current.jsonl seq=1: 当前段缺失", code="E_SEGMENT_TAMPERED")
            return real_verified()

        with patch.object(self.store, "verified_events", side_effect=flaky_verified):
            first = activation.activate(
                self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=self.store,
            )
        self.assertEqual(first["type"], "drawing.activated")
        self.assertEqual(self.store.verified_events(), [registered, first])
        self.assertTrue(calls)
        self.assertTrue(all(calls))

        with self.store.locked():
            contender = ledger_store.Ledger(self.root)
            with (
                patch.object(
                    contender, "verified_events",
                    side_effect=self.core.LedgerError("current.jsonl seq=1: 当前段缺失", code="E_SEGMENT_TAMPERED"),
                ),
                self.assertRaises(self.core.LedgerBusy),
            ):
                activation.activate(
                    self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=contender,
                )

        # Real corruption must still be rejected by the locked authoritative read.
        self.store.path.write_bytes(self.store.path.read_bytes() + b"corrupt\n")
        before_segment = self.store.path.read_bytes()
        before_head = self.store.head_path.read_bytes()
        corrupt_calls = []

        def tracked_verified():
            corrupt_calls.append(self.store._owns_lock())
            return real_verified()

        with (
            patch.object(self.store, "verified_events", side_effect=tracked_verified),
            self.assertRaises(activation.ActivationError) as caught,
        ):
            activation.activate(self.root, "DRW-0021", 1, actor=self.supervisor, at=self.at, ledger=self.store)
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
        self.assertTrue(corrupt_calls)
        self.assertTrue(all(corrupt_calls))
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)

    def test_omitted_at_uses_locked_foundation_history(self):
        from unittest.mock import patch

        from codist import activation

        registered = self._register(1)
        foundation = self.store.append(
            self.core.DRAWING_ACTIVATED,
            self.supervisor,
            {"kind": "drawing", "id": "DRW-0064"},
            {"drawing": {"id": "DRW-0064", "rev": 1}},
            at=self.at,
        )
        real_verified = self.store.verified_events
        calls = []

        def stale_prelock_verified():
            owned = self.store._owns_lock()
            calls.append(owned)
            if not owned:
                return [registered]
            return real_verified()

        with patch.object(self.store, "verified_events", side_effect=stale_prelock_verified):
            activated = activation.activate(
                self.root, "DRW-0021", 1, actor=self.supervisor, ledger=self.store,
            )
        self.assertEqual(activated["type"], "drawing.activated")
        self.assertEqual(activated["payload"], {"drawing": {"id": "DRW-0021", "rev": 1}})
        self.assertTrue(calls)
        self.assertTrue(all(calls))
        self.assertEqual(self.store.verified_events(), [registered, foundation, activated])


class Budget(unittest.TestCase):
    setUp = Events.setUp
    _spec = Events._spec
    _activate = Events._activate
    _once = Events._once
    _obj = Events._obj
    _assert_append_rejected = Events._assert_append_rejected

    def _budget(self, case):
        events = self.runtime.dispatch_events(self.store.verified_events(), case["dispatch_id"])
        self.assertEqual((events.started["at"], events.ended["at"]), (case["started_at"], case["ended_at"]))
        return self.runtime.round_budget(events.started, events.ended,
                                         worker_type=events.requested["payload"]["worker_type"])

    def test_c1(self):
        case = self.cases["missing_started"]
        spec = self._spec(case)
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        self._once(self.cases["complete"])
        events = self.store.verified_events()
        payload = self.dispatch.ended_payload(spec, outcome, {})
        segment = self.store.path.read_bytes()
        head = self.store.head_path.read_bytes()
        with self.assertRaisesRegex(self.core.DispatchLifecycleError, "dispatch.started") as caught:
            self.store.append(self.dispatch.ENDED, self.actor, self._obj(case), payload, at=case["ended_at"])
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
        self.assertEqual(self.store.head_path.read_bytes(), head)
        self.store.head_path.unlink()
        with self.assertRaisesRegex(self.core.DispatchLifecycleError, "dispatch.started"):
            self.store.append(self.dispatch.ENDED, self.actor, self._obj(case), payload, at=case["ended_at"])
        self.assertFalse(self.store.head_path.exists())
        self.assertEqual(self.store.path.read_bytes(), segment)
        self.assertEqual(self.store.verified_events(), events)

    def test_c2(self):
        from types import MappingProxyType
        from unittest.mock import patch

        case = self.cases["timeout"]
        limits = MappingProxyType({**self.runtime._ROUND_LIMITS_S, "code": case["limit_s"]})
        with patch.object(self.runtime, "_ROUND_LIMITS_S", limits):
            result = self._once({**case, "limit_s": 300})
            requested, _, ended = self.store.verified_events()[-3:]
            self.assertEqual(requested["payload"]["timeout_s"], 300)
            budget = self._budget(case)
        self.assertEqual((result.outcome, ended["payload"]["outcome"]), ("timeout", "timeout"))
        self.assertEqual(budget.duration_s, case["duration_s"])
        self.assertEqual(budget.duration_minutes, 2.5)
        self.assertEqual(budget.limit_s, case["limit_s"])
        self.assertTrue(budget.exhausted)
        self.assertEqual(budget.remaining_minutes, 0)
        self.assertTrue({"budget", "duration_s"}.isdisjoint(ended["payload"]))

    def test_c3(self):
        for case in self.cases["retries"]:
            with self.subTest(dispatch_id=case["dispatch_id"]):
                result = self._once(case)
                budget = self._budget(case)
                self.assertEqual(budget.limit_s, case["limit_s"])
                self.assertEqual(result.duration_s, case["duration_s"])
                self.assertEqual(budget.duration_minutes, case["duration_s"] / 60)
                self.assertEqual(budget.remaining_minutes, case["remaining_minutes"])
                self.assertEqual(budget.exhausted, case["remaining_minutes"] == 0)
                self.assertEqual(result.outcome, "timeout" if case["remaining_minutes"] == 0 else "returned")
        self.assertEqual(self.store.verify(), 11)

    def test_c4(self):
        from unittest.mock import patch

        case = self.cases["complete"]
        self._activate(case)
        clock_state = {"at": case["requested_at"], "phase": "queued"}

        def fake_probe(root, spec, *, now):
            self.assertEqual(now, case["requested_at"])
            clock_state.update(at="2026-11-20T01:05:00Z", phase="probing")
            clock_state.update(at=case["started_at"], phase="ready")

        def runner(spec, root):
            self.assertEqual(clock_state["phase"], "ready")
            clock_state.update(at=case["ended_at"], phase="finished")
            return self.dispatch.RawResult(0)

        with patch.object(self.dispatch, "impact_gate", side_effect=fake_probe):
            result = self.dispatch.once(self.root, spec=self._spec(case), expected_stage="build", runner=runner,
                                        ledger=self.store, actor=self.actor, now=lambda: clock_state["at"])
        self.assertEqual((result.outcome, result.duration_s), ("returned", 90))
        budget = self._budget(case)
        self.assertEqual((budget.duration_minutes, budget.remaining_minutes), (1.5, 58.5))

    def test_c5(self):
        from dataclasses import replace

        from codist.canonical import canonical_bytes

        case = self.cases["legacy"]
        spec = replace(self._spec(case), worker_type=None, artifact_kind=None, stage=None,
                       drawing_id=None, drawing_revision=None)
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        before = []
        for event_type, time_key, payload in (
            (self.dispatch.REQUESTED, "requested_at", self.dispatch.requested_payload(spec)),
            (self.dispatch.ENDED, "ended_at", self.dispatch.ended_payload(spec, outcome, {})),
        ):
            event = {"v": 1, "seq": len(before) + 1, "event_id": f"legacy-{len(before) + 1}",
                     "type": event_type, "at": case[time_key], "actor": self.actor, "object": self._obj(case),
                     "cause_seq": None, "payload": payload, "prev_hash": before[-1]["hash"] if before else self.core.ZERO_HASH}
            event["hash"] = self.core.envelope_hash(event)
            before.append(event)
        self.store.path.parent.mkdir(parents=True, exist_ok=True)
        snapshot = b"".join(canonical_bytes(event) + b"\n" for event in before)
        self.store.path.write_bytes(snapshot)
        lifecycle = self.runtime.dispatch_events(self.store.verified_events(), case["dispatch_id"])
        self.assertIsNone(lifecycle.started)
        with self.assertRaisesRegex(self.dispatch.DispatchError, "dispatch.started"):
            self.runtime.round_budget(lifecycle.started, lifecycle.ended, worker_type=spec.worker_type)
        result = self.dispatch.once(self.root, spec=spec, ledger=self.store, actor=self.actor,
                                    runner=lambda spec, root: self.fail("legacy replay ran a runner"),
                                    now=lambda: self.fail("legacy replay read the clock"))
        self.assertEqual((result.status, result.outcome, result.duration_s), ("duplicate", "returned", case["duration_s"]))
        self.assertEqual(self.store.verified_events(), before)
        self.assertEqual(self.store.path.read_bytes(), snapshot)
        self.assertFalse(self.store.head_path.exists())
        modern = {"type": "prd.registered", "payload": {"prd_id": "PRD-0001", "revision": 32}}
        self.assertIsNone(self.runtime.dispatch_events([*before, modern], case["dispatch_id"]).started)
        with self.assertRaisesRegex(self.dispatch.DispatchError, "dispatch.started"):
            self.runtime.dispatch_events([modern, *before], case["dispatch_id"])
        self._assert_append_rejected(
            self.dispatch.STARTED, self._obj(case),
            {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256},
            self.core.DispatchLifecycleError, "dispatch.ended",
        )

    def test_ended_payload_missing_key_rejected(self):
        case = self.cases["complete"]
        spec = self._spec(case)
        self.dispatch.request(self.store, spec, case["requested_at"], actor=self.actor)
        self.store.append(self.dispatch.STARTED, self.actor, self._obj(case), {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
        }, at=case["started_at"])
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        payload = self.dispatch.ended_payload(spec, outcome, {})
        del payload["outcome"]
        error = self._assert_append_rejected(
            self.dispatch.ENDED, self._obj(case), payload, self.core.PayloadSchemaError, "E_FIELD_MISSING.*outcome",
        )
        self.assertEqual(error.error_class, "payload_schema")
        self.assertEqual(error.code, "E_SEGMENT_TAMPERED")

    def test_timeout_outcome_out_of_set(self):
        case = self.cases["timeout"]
        self._once(case)
        started, ended = self.store.verified_events()[-2:]
        ended["payload"]["outcome"] = "timed-out"
        with self.assertRaisesRegex(self.core.PayloadSchemaError, "E_FIELD_OUT_OF_RANGE"):
            self.core.validate_payload(self.dispatch.ENDED, ended["payload"])
        with self.assertRaisesRegex(self.dispatch.DispatchError, "E_FIELD_OUT_OF_RANGE"):
            self.runtime.round_budget(started, ended, worker_type=self._spec(case).worker_type)


class Receipt(unittest.TestCase):
    def setUp(self):
        from codist import worker_receipt

        self.contract = worker_receipt

    def _case(self, name):
        path = ROOT / "tests" / "fixtures" / "worker" / "receipt" / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def _rejected(self, code, keys, call, *args, **kwargs):
        with self.assertRaises(self.contract.ReceiptError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(caught.exception.keys, keys)

    def _submission(self, case, **fields):
        return {"receipt": case["receipt"], "started": case["started"], "ended": case["ended"], **fields}

    def test_c1(self):
        case = self._case("missing-fields")
        self._rejected("E_FIELD_MISSING", ("at", "by", "schema"), self.contract.check_receipt,
                       case["receipt"], case["requested"])
        for field in self._case("complete")["receipt"]:
            with self.subTest(field=field):
                valid = self._case("complete")
                del valid["receipt"][field]
                self._rejected("E_FIELD_MISSING", (field,), self.contract.check_receipt, valid["receipt"])

    def test_c2(self):
        case = self._case("config-mismatch")
        self.assertIsNone(self.contract.check_receipt(case["receipt"]))
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.config_digest",), self.contract.check_receipt,
                       case["receipt"], case["requested"])
        for field in ("group_id", "prompt_sha256", "worker_md_sha256"):
            with self.subTest(field=field):
                valid = self._case("complete")
                valid["receipt"]["config"][field] = "f" * 64
                self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.config_digest",), self.contract.check_receipt,
                               valid["receipt"], valid["requested"])

    def _reverse_keys(self, value):
        if isinstance(value, dict):
            return {key: self._reverse_keys(value[key]) for key in reversed(value)}
        if isinstance(value, list):
            return [self._reverse_keys(item) for item in value]
        return value

    def test_c3(self):
        case = self._case("complete")
        receipt = case["receipt"]
        events = {key: case[key] for key in ("started", "ended")}
        first = self.contract.serialize(receipt, **events)
        second = self.contract.serialize(self._reverse_keys(receipt), **self._reverse_keys(events))
        self.assertEqual(first, second)
        self.assertEqual(first, json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode("utf-8"))

    def test_c4(self):
        require = self.contract.require_receipt_for_submit
        valid = self._case("complete")
        for missing_receipt in ({}, {"receipt": None}):
            self._rejected("E_FIELD_MISSING", ("receipt",), require, missing_receipt, valid["requested"])
        for name, code, keys in (
            ("missing-fields", "E_FIELD_MISSING", ("at", "by", "schema")),
            ("config-mismatch", "E_RECEIPT_CONFIG_MISMATCH", ("config.group_id",)),
        ):
            with self.subTest(name=name):
                case = self._case(name)
                self._rejected(code, keys, require, self._submission(valid, receipt=case["receipt"]), case["requested"])
        for name in ("complete", "pending", "not-applicable"):
            with self.subTest(name=name):
                case = self._case(name)
                self.assertIsNone(require(self._submission(case, first_submission=name == "pending"), case["requested"]))
        for stage in ("prd", "build", "reviewing"):
            with self.subTest(stage=stage):
                case = self._case("not-applicable")
                case["receipt"]["stage"] = case["requested"]["payload"]["stage"] = stage
                self._rejected("E_FIELD_OUT_OF_RANGE", ("review",), require,
                               self._submission(case), case["requested"])
        pending = self._case("pending")
        for first_submission in (False, 1):
            self._rejected("E_FIELD_OUT_OF_RANGE", ("review",), require,
                           self._submission(pending, first_submission=first_submission), pending["requested"])
        wrong_requested = copy.deepcopy(valid["requested"])
        wrong_requested["payload"]["dispatch_id"] = "D-different"
        self._rejected("E_RECEIPT_DISPATCH_MISMATCH", ("dispatch_id",), require,
                       self._submission(valid), wrong_requested)

    def test_submit_config_matches_started(self):
        require = self.contract.require_receipt_for_submit
        valid = self._case("complete")
        self.assertIsNone(require(self._submission(valid), valid["requested"]))
        for field, wrong_value in (
            ("group_id", "offline-other"),
            ("prompt_sha256", "f" * 64),
            ("worker_md_sha256", "f" * 64),
        ):
            with self.subTest(field=field):
                case = copy.deepcopy(valid)
                case["started"]["payload"][field] = wrong_value
                self._rejected("E_RECEIPT_CONFIG_MISMATCH", (f"config.{field}",), require,
                               self._submission(case), case["requested"])
        valid["started"]["payload"]["worker_md_sha256"] = valid["receipt"]["config"]["worker_md_sha256"]
        self.assertIsNone(require(self._submission(valid), valid["requested"]))
        del valid["started"]["payload"]["group_id"]
        self.assertIsNone(require(self._submission(valid), valid["requested"]))

    def test_submit_config_matches_requested_worker_md_when_not_in_started(self):
        case = self._case("complete")
        case["requested"]["payload"]["worker_md"]["sha256"] = "f" * 64
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.worker_md_sha256",),
                       self.contract.require_receipt_for_submit, self._submission(case), case["requested"])

    def test_requested_plan_digest_yields_to_actual_group(self):
        from codist.canonical import content_hash

        case = self._case("complete")
        receipt, requested, started = (case[key] for key in ("receipt", "requested", "started"))
        config = receipt["config"]
        plan_digest = content_hash({"groups": ["offline-other", config["group_id"]]})
        self.assertNotIn("group_id", requested["payload"])
        self.assertNotEqual(config["config_digest"], plan_digest)
        requested["payload"]["config_digest"] = started["payload"]["config_digest"] = plan_digest
        started["payload"]["worker_md_sha256"] = config["worker_md_sha256"]

        check = self.contract.check_receipt
        require = self.contract.require_receipt_for_submit
        self.assertIsNone(require(self._submission(case), requested))
        self.assertIsNone(check(receipt, requested, started))
        legacy_started = copy.deepcopy(started)
        del legacy_started["payload"]["group_id"]
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.config_digest",), check, receipt, requested, legacy_started)

        config["config_digest"] = plan_digest
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.config_digest",), check, receipt, requested, started)
        del config["config_digest"]
        config["group_id"] = "offline-other"
        config["config_digest"] = content_hash(config)
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.group_id",), check, receipt, requested, started)
        self._rejected("E_RECEIPT_CONFIG_MISMATCH", ("config.group_id",), require, self._submission(case), requested)

    def test_c5(self):
        from codist import ledger_store

        case = self._case("complete")
        with tempfile.TemporaryDirectory() as root:
            store = ledger_store.Ledger(root)
            for name in ("requested", "started", "ended"):
                event = case[name]
                store.append(event["type"], event["actor"], event["object"], event["payload"], at=event["at"])
            requested, started, ended = store.verified_events()

        undated = {key: value for key, value in case["receipt"].items() if key not in ("at", "budget")}
        derived = json.loads(self.contract.serialize(undated, started=started, ended=ended))
        self.assertEqual(derived["at"], ended["at"])
        self.assertEqual(derived["budget"], {"started_at": started["at"], "ended_at": ended["at"], "duration_s": 1.25})
        self.assertNotIn("at", undated)
        submission = {"receipt": derived, "started": started, "ended": ended}
        self.assertIsNone(self.contract.require_receipt_for_submit(submission, requested))
        derived["at"] = derived["budget"]["ended_at"] = ended["at"].replace("+00:00", "Z")
        self.assertNotEqual(derived["at"], ended["at"])
        self._rejected("E_RECEIPT_TIME_MISMATCH", ("budget.ended_at",), self.contract.require_receipt_for_submit,
                       submission, requested)
        self._rejected("E_RECEIPT_TIME_MISMATCH", ("budget.ended_at",), self.contract.serialize,
                       derived, started=started, ended=ended)

    def test_receipt_unknown_key_rejected(self):
        case = self._case("complete")
        case["receipt"]["created_at"] = case["ended"]["at"]
        self._rejected("E_FIELD_UNKNOWN", ("created_at",), self.contract.check_receipt, case["receipt"])

    def test_config_digest_not_string_rejected(self):
        case = self._case("complete")
        case["receipt"]["config"]["config_digest"] = 123
        self._rejected("E_TYPE_MISMATCH", ("config.config_digest",), self.contract.serialize,
                       case["receipt"], started=case["started"], ended=case["ended"])

    def test_review_states_are_restricted(self):
        for name, review in (("complete", "pending"), ("pending", "not_applicable"), ("not-applicable", "pending")):
            with self.subTest(name=name, review=review):
                case = self._case(name)
                case["receipt"]["review"] = review
                self._rejected("E_FIELD_OUT_OF_RANGE", ("review",), self.contract.check_receipt, case["receipt"])

    def test_nested_shape_is_closed(self):
        case = self._case("complete")
        case["receipt"]["gates"][0]["path"] = "unbound.out"
        self._rejected("E_FIELD_UNKNOWN", ("gates.0.path",), self.contract.check_receipt, case["receipt"])


class Authority(unittest.TestCase):
    fixtures = ROOT / "tests" / "fixtures" / "worker" / "authority"

    def setUp(self):
        from codist import ledger_core, ledger_store, worker_runtime

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = ledger_store.Ledger(Path(temp.name))
        self.capability_error = ledger_core.CapabilityError
        self.worker_request_error = worker_runtime.WorkerRequestError
        self.append_worker_event = worker_runtime.append_worker_event
        self.authorize_worker_request = worker_runtime.authorize_worker_request
        self.require_role = worker_runtime.require_role

    def _case(self, name):
        return json.loads((self.fixtures / f"{name}.json").read_text(encoding="utf-8"))

    def _read_denial(self, worker_type, action, obj):
        event = list(self.store.verified_events())[-1]
        self.assertEqual(event["type"], "capability.denied")
        self.assertEqual(event["actor"]["role"], "validator")
        self.assertEqual(event["object"], obj)
        self.assertEqual(event["payload"]["attempted_type"], action)
        self.assertEqual(event["payload"]["actor_id"], f"fixture-{worker_type}")
        self.assertEqual(event["payload"]["actor_role"], "worker")
        self.assertTrue(event["payload"]["reason"])
        return event

    def _audit(self, worker_type, action, obj, *, code="E_CAPABILITY", **context):
        actor = {"role": "worker", "id": f"fixture-{worker_type}"}
        error = self.capability_error if code == "E_CAPABILITY" else self.worker_request_error
        with self.assertRaises(error) as raised:
            self.append_worker_event(self.store, worker_type, action, actor, obj, {}, **context)
        self.assertEqual(raised.exception.code, code)
        return self._read_denial(worker_type, action, obj)

    def test_c1(self):
        attempts = (("requirements", "prd.registered", "prd"),
                    ("management", "drawing.amended", "drawing"),
                    ("code", "review.waived", "review"))
        for worker_type, action, object_kind in attempts:
            with self.subTest(action=action):
                self._audit(worker_type, action, {"kind": object_kind, "id": "fixture"})
        self.assertEqual([event["type"] for event in self.store.verified_events()], ["capability.denied"] * 3)

    def test_c2(self):
        current = self._case("current")
        actor = {"role": "worker", "id": "fixture-code"}
        current_obj = {"kind": "task", "id": current["target"]}
        self.authorize_worker_request(self.store, "code", "code.write", actor, current_obj, **current)
        non_current = self._case("non-current")
        non_current_obj = {"kind": "task", "id": non_current["target"]}
        self._audit("code", "code.write", non_current_obj, code="E_FIELD_OUT_OF_RANGE", **non_current)
        self._audit("code", "code.write", current_obj, code="E_FIELD_OUT_OF_RANGE", target=current["target"])
        self._audit("code", "task.pick", current_obj, **current)

    def test_c3(self):
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.txt"
            path.write_bytes(self._case("report")["original"].encode("utf-8"))
            before = sha256(path.read_bytes()).hexdigest()
            for worker_type in self._case("cases"):
                with self.subTest(worker_type=worker_type):
                    actor = {"role": "worker", "id": f"fixture-{worker_type}"}
                    obj = {"kind": "review", "id": "fixture"}
                    with self.assertRaises(self.capability_error) as raised:
                        self.authorize_worker_request(self.store, worker_type, "review.report.write", actor, obj)
                        path.write_bytes(self._case("report")["tampered"].encode("utf-8"))
                    self.assertEqual(raised.exception.code, "E_CAPABILITY")
                    self._read_denial(worker_type, "review.report.write", obj)
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), before)

    def test_c4(self):
        from unittest.mock import patch

        from codist import ledger_core, worker_config, worker_runtime

        cases = self._case("cases")
        ledger_events = {event for event in ledger_core.EVENT_TYPES if "worker" in ledger_core.allowed_roles(event)}
        for worker_type, case in cases.items():
            with self.subTest(worker_type=worker_type):
                allowed = worker_runtime.worker_events[worker_type]
                self.assertEqual(sorted(allowed), case["allowed"])
                self.assertEqual(allowed & ledger_core.EVENT_TYPES, ledger_events)
                write_kinds = {event.split(".")[0] for event in allowed
                               if event.endswith(".draft.write") or event in {"code.write", "reqdiscuss.append"}}
                self.assertEqual(write_kinds, set(worker_config.type_map(worker_type).writes))
                context = self._case("current") | {"registered": False}
                for event in case["allowed"]:
                    self.assertTrue(self.require_role(worker_type, event, **context).allowed, event)
                for event in (*case["denied"], "unknown.event", "proposal.decided", "review.requested"):
                    self._audit(worker_type, event, {"kind": "task", "id": "T05"}, **context)
        self._audit("unknown", "note.recorded", {"kind": "task", "id": "T05"})

        def missing_types():
            return [finding for finding in doctor.check_skills(ROOT).findings if finding["code"] == "E_DOCTOR_MISSING"]

        self.assertEqual(missing_types(), [])
        incomplete = dict(worker_runtime.worker_events)
        del incomplete["code"]
        with patch.object(worker_runtime, "worker_events", incomplete):
            [finding] = missing_types()
        self.assertEqual(finding["path"], "worker_runtime.worker_events")
        self.assertIn("'code'", finding["message"])

    def test_allowed_worker_event_appended(self):
        actor = {"role": "worker", "id": "fixture-code"}
        obj = {"kind": "task", "id": "T05"}
        payload = {"note_id": "N-fixture", "kind": "observation", "affects_current": False, "text": "offline note"}
        at = "2026-11-20T00:00:00.000Z"
        written = self.append_worker_event(self.store, "code", "note.recorded", actor, obj, payload, at=at)
        [event] = self.store.verified_events()
        self.assertEqual(event, written)
        self.assertEqual((event["type"], event["actor"], event["object"], event["payload"], event["at"]),
                         ("note.recorded", actor, obj, payload, at))

    def test_c5(self):
        self.assertTrue(self.require_role("management", "drawing.draft.write", registered=False).allowed)
        obj = {"kind": "drawing", "id": "fixture"}
        self._audit("management", "drawing.draft.write", obj, registered=True)
        self._audit("management", "drawing.draft.write", obj)
        self._audit("arch", "drawing.draft.write", obj, registered=False)

    def test_coverage_candidates_are_not_final_judgments(self):
        self.assertTrue(self.require_role("requirements", "coverage.candidate.write").allowed)
        for worker_type in self._case("cases"):
            self._audit(worker_type, "coverage.final.write", {"kind": "system", "id": "coverage"})

    def test_worker_register_event_denied(self):
        expected = self._case("denial")
        actual = self._audit("requirements", "prd.registered", expected["object"])
        self.assertEqual({key: actual[key] for key in expected}, expected)

    def test_non_current_task_rejected(self):
        case = self._case("non-current")
        actual = self._audit("code", "code.write", {"kind": "task", "id": case["target"]},
                             code="E_FIELD_OUT_OF_RANGE", **case)
        self.assertEqual(actual["payload"]["reason"], "target is not the active current task")


class SelfReview(unittest.TestCase):
    def setUp(self):
        from codist.worker_runtime import self_review_scope

        self.scope = self_review_scope

    def _bound_report(self):
        from hashlib import sha256

        from codist import arch_schema, worker_receipt

        fixture_root = ROOT / "tests" / "fixtures" / "worker"
        binding = json.loads((fixture_root / "receipt" / "complete.json").read_text(encoding="utf-8"))
        reports = json.loads((fixture_root / "authority" / "report.json").read_text(encoding="utf-8"))
        artifact = {"revision": 1, "content": "original", "confirmation": {"by": "first"}}
        original = reports["original"].encode("utf-8")
        receipt = binding["receipt"]
        receipt["review"]["report_sha256"] = sha256(original).hexdigest()
        receipt["artifact"]["hash"] = arch_schema.content_digest(artifact)
        worker_receipt.require_receipt_for_submit(binding, binding["requested"])
        return receipt, artifact, original, reports["tampered"].encode("utf-8")

    def test_c1(self):
        self.assertTrue(self.scope("arch", "review.trigger").allowed)
        self.assertEqual(self.scope("arch", "review.group.select").code, "E_CAPABILITY")
        for key in ("group", "model", "rubric"):
            with self.subTest(key=key):
                self.assertEqual(self.scope("arch", "review.trigger", overrides={key: "worker-choice"}).code,
                                 "E_CAPABILITY")
        self.assertEqual(self.scope("arch", "note.recorded").code, "E_CAPABILITY")

    def test_c2(self):
        import os

        receipt, _, original, tampered = self._bound_report()
        digest = receipt["artifact"]["hash"]
        self.assertEqual(self.scope("arch", "review.report.write").code, "E_CAPABILITY")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.txt"
            path.write_bytes(original)
            before = path.stat()
            self.assertTrue(self.scope("arch", "review.report.verify", receipt=receipt,
                                       report_bytes=path.read_bytes(), artifact_hash=digest).allowed)
            path.write_bytes(tampered)
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertEqual((path.stat().st_size, path.stat().st_mtime_ns), (before.st_size, before.st_mtime_ns))
            decision = self.scope("arch", "review.report.verify", receipt=receipt,
                                  report_bytes=path.read_bytes(), artifact_hash=digest)
        self.assertEqual(decision.code, "E_CAPABILITY")
        self.assertIn("review.report_sha256", decision.denial["reason"])

    def test_c3(self):
        from codist.arch_schema import content_digest

        receipt, artifact, report, _ = self._bound_report()
        artifact["confirmation"] = {"by": "second"}
        self.assertEqual(content_digest(artifact), receipt["artifact"]["hash"])
        self.assertTrue(self.scope("arch", "review.report.verify", receipt=receipt,
                                   report_bytes=report, artifact_hash=content_digest(artifact)).allowed)
        artifact["content"] = "changed"
        self.assertEqual(self.scope("arch", "review.report.verify", receipt=receipt,
                                    report_bytes=report, artifact_hash=content_digest(artifact)).code,
                         "E_REVIEW_RECORD_STALE")

    def test_c4(self):
        from codist import ledger_core, ledger_store, worker_runtime

        denied = self.scope("code", "review.waived")
        self.assertEqual(denied.code, "E_CAPABILITY")
        self.assertTrue(self.scope("supervisor", "review.waived").allowed)
        with tempfile.TemporaryDirectory() as temp:
            store = ledger_store.Ledger(Path(temp))
            with self.assertRaises(ledger_core.CapabilityError):
                worker_runtime.append_worker_event(store, "code", "review.waived",
                                                   {"role": "worker", "id": "fixture-code"},
                                                   {"kind": "task", "id": "T05"}, {})
            payload = ledger_core.review_fact_payload(
                object_kind="task", object_id="T05", revision=1, reason="offline fixture",
                expires_at="2026-12-01T00:00:00Z", authorization="operator@fixture:offline waiver",
            )
            _, written = store.record_waiver(payload, actor={"role": "supervisor", "id": "fixture"})
            self.assertTrue(written)
            audit, waiver = store.verified_events()
        self.assertEqual((audit["type"], audit["payload"]["actor_id"]), ("capability.denied", "fixture-code"))
        self.assertEqual((waiver["type"], waiver["actor"]["role"]), ("review.waived", "supervisor"))

    def test_worker_waive_denied(self):
        for worker_type in ("requirements", "arch", "management", "code"):
            decision = self.scope(worker_type, "review.waived")
            self.assertEqual(decision.code, "E_CAPABILITY")
            self.assertEqual(decision.denial["attempted_type"], "review.waived")


class Docs(unittest.TestCase):
    def test_worker_sections_and_commands(self):
        existing_sections = (
            "Types", "PromptDocs", "Stage", "Budget", "Receipt", "Authority", "SelfReview",
        )
        new_sections = {
            "Channels": ("Channels",), "Submit": ("Lifecycle", "Submit"),
            "Activation": ("Activation",), "DryRun": ("DryRun",), "Teaching": ("Teaching",),
        }
        sections = (*existing_sections, *new_sections)
        path = ROOT / "docs" / "WORKER.md"
        self.assertTrue(path.is_file(), path)
        blocks = path.read_text(encoding="utf-8").split("\n## ")[1:]
        self.assertEqual(len(blocks), len(sections))
        for section, block in zip(sections, blocks, strict=True):
            with self.subTest(section=section):
                heading, *body = block.splitlines()
                self.assertTrue(heading.startswith(f"{section} · "), heading)
                commands = [line for line in body if line.startswith(("{python} -m unittest", "py -m unittest"))]
                interpreter = "py" if section in new_sections else "{python}"
                expected = [f"{interpreter} -m unittest tests.test_worker_contract.{name}"
                            for name in new_sections.get(section, (section,))]
                self.assertEqual(commands, expected)

    def test_cross_drawing_rows_and_commands(self):
        expected = (
            ("DRW-0016/T03", "T01", "Types", ("ledger_shapes.py",)),
            ("DRW-0016/T03", "T03", "Events", ("ledger_core.py", "ledger_shapes.py")),
            ("DRW-0016/T12", "T02", "Stage", ("dispatch.py",)),
            ("DRW-0016/T12", "T03", "Events", ("dispatch.py",)),
            ("DRW-0019/T03", "T01", "Types", ("doctor.py",)),
        )
        path = ROOT / "dispatch" / "DRW-0020" / "T06" / "cross-drawing.md"
        self.assertTrue(path.is_file(), path)
        table_lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("|")]
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table_lines[2:]]
        self.assertEqual(len(rows), len(expected))
        for index, (row, contract) in enumerate(zip(rows, expected, strict=True), start=1):
            with self.subTest(row=index):
                owner, task, section, files = contract
                self.assertEqual(len(row), 8)
                self.assertEqual(row[0], str(index))
                for filename in files:
                    self.assertIn(f"`src/codist/{filename}`", row[2])
                command = f"`{{python}} -m unittest tests.test_worker_contract.{section}`"
                self.assertEqual(row[3:6], [owner, task, command])


class Channels(unittest.TestCase):
    def setUp(self):
        from codist import dispatch, ledger_store

        self.dispatch = dispatch
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = ledger_store.Ledger(self.root)
        self.fixtures = ROOT / "tests/fixtures/worker/channels"
        self.config = self.root / "worker/code.json"
        self.config.parent.mkdir()
        shutil.copyfile(self.fixtures / "groups.json", self.config)
        (self.root / "prompt.md").write_bytes(b"fixture prompt\n")
        self.spec = dispatch.parse_spec({
            "dispatch_id": "D-CHANNELS", "kind": "worker", "target": "T01",
            "runner": {"channel": "local", "vendor": "offline", "model": "first"},
            "timeout_s": 60, "prompt": "prompt.md", "worker_type": "code",
            "artifact_kind": "code", "stage": "build",
            "drawing_id": "DRW-0021", "drawing_revision": 1,
        }, self.root)
        self.at = "2026-11-20T00:00:00.000Z"
        self.tried = []
        self.runs = []

    def _activate(self):
        from codist import activation

        _register_activation_fixture(self.store, self.spec.drawing_id, self.spec.drawing_revision, self.at)
        activation.activate(self.root, self.spec.drawing_id, self.spec.drawing_revision,
                            actor={"role": "supervisor", "id": "fixture"}, at=self.at, ledger=self.store)

    def _dispatch_events(self):
        return [event for event in self.store.verified_events() if event["type"].startswith("dispatch.")]

    def _once(self, name):
        self._activate()
        outcomes = json.loads((self.fixtures / f"{name}.json").read_text(encoding="utf-8"))

        def probe(group):
            self.tried.append((group["model"], [event["type"] for event in self._dispatch_events()]))
            return {"ok": outcomes[group["model"]]}

        def run(spec, root):
            self.runs.append((spec.runner.as_payload(), self.store.verified_events()[-1]["type"]))
            return self.dispatch.RawResult(0, "ok")

        times = iter((self.at, "2026-11-20T00:02:00.000Z", "2026-11-20T00:02:01.000Z"))
        return self.dispatch.once(self.root, spec=self.spec, expected_stage="build", ledger=self.store,
                                  runner=run, probe=probe, now=lambda: next(times))

    def test_c1(self):
        from codist import channel_probe, worker_receipt
        from codist.canonical import content_hash

        result = self._once("priority")
        self.assertEqual((result.exit_code, result.duration_s), (0, 1.0))

        self.assertEqual(self.tried, [(model, ["dispatch.requested"]) for model in ("first", "second", "third")])
        runner = {"vendor": "offline", "model": "third", "effort": "high", "channel": "local"}
        self.assertEqual(self.runs, [(runner, "dispatch.started")])
        requested, started, ended = self._dispatch_events()
        self.assertEqual([requested["type"], started["type"], ended["type"]], [
            "dispatch.requested", "dispatch.started", "dispatch.ended",
        ])
        plan = channel_probe.load_worker_plan(self.root, "code")
        actual = started["payload"]
        self.assertEqual(actual["runner"], runner)
        self.assertEqual(actual["group_id"], channel_probe.group_id(runner))
        self.assertEqual(actual["config_digest"], plan.config_digest)
        self.assertEqual(actual["config_digest"], requested["payload"]["config_digest"])
        self.assertEqual(actual["prompt_sha256"], self.spec.prompt_sha256)
        self.assertNotIn("group_id", requested["payload"])
        config = {"group_id": actual["group_id"], "prompt_sha256": actual["prompt_sha256"], "worker_md_sha256": None}
        config["config_digest"] = content_hash(config)
        self.assertNotEqual(config["config_digest"], requested["payload"]["config_digest"])
        receipt = json.loads(worker_receipt.serialize({
            "schema": worker_receipt.SCHEMA, "worker_type": "code", "stage": "build", "by": "fixture-worker",
            "artifact": {"kind": "code", "id": "fixture-code", "rev": 1, "hash": content_hash({"fixture": "code"})},
            "review": "pending", "gates": [], "propose": [], "config": config,
        }, started=started, ended=ended))
        self.assertIsNone(worker_receipt.require_receipt_for_submit({
            "receipt": receipt, "started": started, "ended": ended, "first_submission": True,
        }, requested))

    def test_c2(self):
        self.config.rename(self.config.with_name("default.json"))
        result = self._once("all-failed")
        from codist import channel_probe, worker_runtime

        self.assertEqual((result.exit_code, result.status, result.duration_s), (1, "deferred", 0.0))
        events = self._dispatch_events()
        self.assertEqual([event["type"] for event in events], ["dispatch.requested", "dispatch.deferred"])
        self.assertEqual(self.runs, [])
        self.assertEqual(self.tried, [(model, ["dispatch.requested"])
                                      for model in ("first", "second", "third", "fourth")])
        groups = channel_probe.load_worker_plan(self.root, "code").groups
        self.assertEqual(events[-1]["payload"], {
            "dispatch_id": self.spec.dispatch_id, "worker_type": "code", "artifact_kind": "code",
            "stage": "build", "tried_groups": [channel_probe.group_id(group) for group in groups],
            "reason": "no_channel",
        })
        self.assertEqual(events[-1]["at"], "2026-11-20T00:02:00.000Z")
        lifecycle = worker_runtime.dispatch_events(events, self.spec.dispatch_id)
        self.assertIsNone(lifecycle.started)
        self.assertIsNone(lifecycle.ended)
        self.assertFalse((self.root / self.dispatch.RUNS_DIR).exists())

    def test_default_probe_selects_third_group(self):
        from codist.canonical import content_hash

        shutil.copyfile(self.fixtures / "default-probe.json", self.config)
        self._activate()
        command = (
            "{python}", "-c",
            "import json, os; print(json.dumps({field.lower(): os.environ['CODIST_RUNNER_' + field] "
            "for field in ('CHANNEL', 'VENDOR', 'MODEL', 'EFFORT')}))",
        )
        (self.root / self.dispatch.SPEC_FILE).write_text(json.dumps({
            "dispatch_id": self.spec.dispatch_id, "kind": self.spec.kind, "target": self.spec.target,
            "runner": self.spec.runner.as_payload(), "timeout_s": self.spec.timeout_s,
            "prompt": self.spec.prompt_path, "command": command, "worker_type": self.spec.worker_type,
            "artifact_kind": self.spec.artifact_kind, "stage": self.spec.stage,
            "drawing_id": self.spec.drawing_id, "drawing_revision": self.spec.drawing_revision,
        }), encoding="utf-8")
        result = self.dispatch.once(
            self.root, expected_stage="build", ledger=self.store, now=lambda: self.at,
            actor={"role": "supervisor", "id": "fixture"},
        )
        self.assertEqual((result.exit_code, result.status, result.outcome), (0, "recorded", "returned"))
        events = self._dispatch_events()
        self.assertEqual([event["type"] for event in events], [
            "dispatch.requested", "dispatch.started", "dispatch.ended",
        ])
        requested, started, ended = [event["payload"] for event in events]
        selected = {"channel": "local", "vendor": "offline", "model": "third", "effort": "high"}
        groups = json.loads(self.config.read_text(encoding="utf-8"))["channels"]
        self.assertEqual(started["runner"], selected)
        self.assertEqual(started["group_id"], content_hash(selected))
        self.assertEqual(started["config_digest"], content_hash(sorted(groups, key=lambda group: group["priority"])))
        self.assertEqual(started["config_digest"], requested["config_digest"])
        excerpt = self.root / ended["excerpt"]["path"]
        self.assertEqual(json.loads(excerpt.read_text(encoding="utf-8")), selected)

    def test_typed_dispatch_rejects_missing_channel_config(self):
        from dataclasses import replace
        from unittest.mock import Mock

        from codist.code_registry import KNOWN_REJECT_CODES

        self.config.unlink()
        run = Mock(return_value=self.dispatch.RawResult(0))
        for kind in ("worker", "review"):
            with self.subTest(kind=kind):
                with self.assertRaises(self.dispatch.DispatchError) as raised:
                    self.dispatch.once(self.root, spec=replace(self.spec, kind=kind), expected_stage="build",
                                       ledger=self.store, runner=run, now=lambda: self.at)
                self.assertEqual(raised.exception.kind, "invalid_input")
                code, _, detail = raised.exception.detail.partition(":")
                self.assertEqual(code, "E_FIELD_MISSING")
                self.assertIn(code, KNOWN_REJECT_CODES)
                self.assertIn("worker/code.json", detail)
                self.assertIn("worker/default.json", detail)
        run.assert_not_called()
        self.assertEqual(self.store.verified_events(), [])

    def test_legacy_dispatch_without_worker_type_skips_probe(self):
        from dataclasses import replace
        from unittest.mock import Mock, patch

        from codist import channel_probe, ledger_core
        from codist.canonical import canonical_bytes

        self.config.unlink()
        spec = replace(self.spec, worker_type=None, artifact_kind=None, stage=None)
        outcome = self.dispatch.Outcome("returned", 0, None, None, None)
        history = []
        for event_type, payload in (
            (self.dispatch.REQUESTED, self.dispatch.requested_payload(spec)),
            (self.dispatch.ENDED, self.dispatch.ended_payload(spec, outcome, {})),
        ):
            seq = len(history) + 1
            event = {"v": 1, "seq": seq, "event_id": f"legacy-channel-{seq}", "type": event_type,
                     "at": self.at, "actor": {"role": "supervisor", "id": "fixture"},
                     "object": {"kind": "dispatch", "id": spec.dispatch_id}, "cause_seq": None,
                     "payload": payload, "prev_hash": history[-1]["hash"] if history else ledger_core.ZERO_HASH}
            event["hash"] = ledger_core.envelope_hash(event)
            history.append(event)
        snapshot = b"".join(canonical_bytes(event) + b"\n" for event in history)
        self.store.path.parent.mkdir(parents=True, exist_ok=True)
        self.store.path.write_bytes(snapshot)
        run, clock = Mock(), Mock()
        with patch.object(channel_probe, "probe_serial") as probe:
            result = self.dispatch.once(self.root, spec=spec, ledger=self.store, runner=run, now=clock)
        self.assertEqual((result.exit_code, result.status), (0, "duplicate"))
        probe.assert_not_called()
        run.assert_not_called()
        clock.assert_not_called()
        self.assertEqual(self.store.verified_events(), history)
        self.assertEqual(self.store.path.read_bytes(), snapshot)

    def test_fresh_code_dispatch_without_stage_is_rejected(self):
        from dataclasses import replace
        from unittest.mock import Mock

        legacy = replace(self.spec, worker_type=None, artifact_kind=None, stage=None)
        for spec in (
            legacy,
            replace(legacy, target="DRW-0021/T03", drawing_id=None, drawing_revision=None),
            replace(legacy, target="DRW-0021", drawing_id=None, drawing_revision=None),
        ):
            with self.subTest(target=spec.target):
                run, clock = Mock(return_value=self.dispatch.RawResult(0)), Mock(return_value=self.at)
                with self.assertRaisesRegex(self.dispatch.DispatchError, "E_DISPATCH_NO_STAGE") as failure:
                    self.dispatch.once(self.root, spec=spec, ledger=self.store, runner=run, now=clock)
                self.assertEqual(failure.exception.kind, "invalid_input")
                run.assert_not_called()
                clock.assert_not_called()
                self.assertEqual(self.store.verified_events(), [])

    def test_c3(self):
        from dataclasses import replace
        from unittest.mock import patch

        from codist import channel_probe

        probe_serial = channel_probe.probe_serial

        def out_of_order(*args, **kwargs):
            return replace(probe_serial(*args, **kwargs), actual_index=3)

        with patch.object(channel_probe, "probe_serial", side_effect=out_of_order):
            with self.assertRaisesRegex(self.dispatch.DispatchError, "E_FIELD_OUT_OF_RANGE"):
                self._once("priority")
        self.assertEqual(self.runs, [])
        self.assertEqual([event["type"] for event in self._dispatch_events()], ["dispatch.requested"])

    def test_c4(self):
        from codist import ledger_core, worker_runtime

        original = self.config.read_bytes()
        with self.assertRaises(ledger_core.CapabilityError):
            worker_runtime.authorize_worker_request(
                self.store, "code", "worker.channel.change", {"role": "worker", "id": "fixture"},
                {"kind": "dispatch", "id": self.spec.dispatch_id}, at=self.at,
            )
        denial, = self.store.verified_events()
        self.assertEqual(denial["type"], "capability.denied")
        self.assertEqual(denial["payload"]["attempted_type"], "worker.channel.change")
        self.assertEqual(denial["payload"]["actor_id"], "fixture")
        self.assertEqual(self.config.read_bytes(), original)

    def test_review_and_worker_share_probe(self):
        from hashlib import sha256
        from unittest.mock import patch

        from codist import channel_probe, review_channel

        groups = json.loads(self.config.read_text(encoding="utf-8"))["channels"]
        outcomes = json.loads((self.fixtures / "priority.json").read_text(encoding="utf-8"))
        reviewers = {"schema": "codist/reviewers@1", "channels": [
            {"kind": group["channel"], "provider": group["vendor"], "model": group["model"],
             "effort": group["effort"], "priority": group["priority"],
             "probe": {"transport": "fixture", "ok": outcomes[group["model"]]}}
            for group in groups
        ]}
        (self.root / review_channel.CONFIG_NAME).write_text(json.dumps(reviewers), encoding="utf-8")
        artifact_hash = sha256((self.root / "prompt.md").read_bytes()).hexdigest()
        with patch.object(channel_probe, "probe_serial", wraps=channel_probe.probe_serial) as shared:
            self.assertEqual(self._once("priority").exit_code, 0)
            reviewed = review_channel.probe(known_codes=review.KNOWN_REJECT_CODES, root=str(self.root), type="prd",
                                            artifact="prompt.md", artifact_hash=artifact_hash)
        self.assertEqual(shared.call_count, 2)
        started = self._dispatch_events()[1]["payload"]
        self.assertTrue(reviewed["ok"], reviewed)
        self.assertEqual(reviewed["payload"]["actual_group"]["group_id"], started["group_id"])

    def test_invalid_type_config_does_not_inherit(self):
        from codist import channel_probe

        shutil.copyfile(self.config, self.config.with_name("default.json"))
        valid = json.loads(self.config.read_text(encoding="utf-8"))
        for field in ("vendor", "model", "effort", "channel"):
            with self.subTest(field=field):
                invalid = copy.deepcopy(valid)
                del invalid["channels"][0][field]
                self.config.write_text(json.dumps(invalid), encoding="utf-8")
                with self.assertRaises(channel_probe.ChannelConfigError):
                    channel_probe.load_worker_plan(self.root, "code")


class _SubmissionFixture:
    fixtures = ROOT / "tests" / "fixtures" / "worker" / "submit"
    worker = {"role": "worker", "id": "fixture-worker"}
    supervisor = {"role": "supervisor", "id": "fixture-supervisor"}
    at = "2026-11-20T02:00:00+00:00"

    def setUp(self):
        from importlib.util import find_spec

        from codist import ledger_store, review_debt

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = ledger_store.Ledger(self.root)
        self.draft = self.root / "draft.txt"
        shutil.copyfile(self.fixtures / "draft.txt", self.draft)
        self.table = self.root / review_debt.P2_PATH
        self.has_submit = find_spec("codist.submit") is not None

    def _api(self, expected):
        self.assertTrue(self.has_submit, expected)
        from codist import submit

        return submit

    def _code_artifact(self, *, rebuild=False):
        path = self.root / code_bundle.task_path(CODE_TASK)
        if rebuild or not path.exists():
            return _code_bundle_fixture(self.root, self.draft, self.at)
        return path

    def _report(self, kind, findings=(), *, artifact_path=None):
        from hashlib import sha256

        source = self._code_artifact() if kind == "code" else self.draft
        artifact_path = source if artifact_path is None else artifact_path
        relative = artifact_path.relative_to(self.root).as_posix()
        draft = artifact_path.read_bytes()
        report = _minimal_report(kind)
        artifact = report["input"]["artifact"]
        artifact.update(path=relative, label=relative, bytes_len=len(draft),
                        sha256=sha256(draft).hexdigest())
        materials = {relative: artifact["sha256"]}
        if kind == "code":
            bundle, _ = code_bundle.verify_bundle(self.root, source.relative_to(self.root).as_posix())
            artifact["id"] = bundle.task
            materials = bundle.materials()
        report["input"]["materials"] = materials
        report.update(at=self.at, findings=list(findings), conclusion="pass")
        report["reviewer"]["independence_declared"] = True
        self.assertEqual(review_schema.check_type(kind), [])
        self.assertEqual(review_schema.check_release_basis(report), [])
        return report

    def _write_report(self, stage, report):
        from hashlib import sha256

        relative = f"reviews/{stage}.json"
        path = self.root / relative
        path.parent.mkdir(exist_ok=True)
        data = review_schema.serialize_report(report)
        path.write_bytes(data)
        return relative, sha256(data).hexdigest()

    def _with_report(self, draft, report):
        relative, digest = self._write_report(draft["stage"], report)
        template = ROOT / "tests" / "fixtures" / "worker" / "receipt" / "complete.json"
        review = json.loads(template.read_text(encoding="utf-8"))["receipt"]["review"]
        review.update(report_sha256=digest, conclusion=report["conclusion"])
        return dict(draft, report_path=relative, report=report, receipt=dict(draft["receipt"], review=review))

    def _submission(self, *, stage="prd", report=None, requested_config=None, discussion_history=True,
                    dispatch_id=None, outcome="returned", exit_code=0, code_target=None):
        from hashlib import sha256

        from codist import worker_receipt

        if stage == "prd" and discussion_history and not self.store.verified_events():
            self._submission(stage="discussion")
        worker_type, kind = {
            "prd": ("requirements", "prd"), "discussion": ("requirements", "reqdiscuss"),
            "build": ("code", "code"), "arch": ("arch", "arch"),
            "milestones": ("management", "milestones"), "drawing": ("management", "drawing"),
        }[stage]
        template = ROOT / "tests" / "fixtures" / "worker" / "receipt" / "complete.json"
        events = json.loads(template.read_text(encoding="utf-8"))
        receipt = events["receipt"]
        artifact_path = self._code_artifact() if stage == "build" else self.draft
        digest = sha256(artifact_path.read_bytes()).hexdigest()
        axes = {"worker_type": worker_type, "artifact_kind": kind, "stage": stage}
        receipt.update(worker_type=worker_type, stage=stage, by=self.worker["id"],
                       artifact={"kind": kind, "id": CODE_TASK if stage == "build" else _artifact(kind)["id"],
                                 "rev": 1, "hash": digest})
        if stage in ("discussion", "build"):
            receipt["review"] = "not_applicable" if stage == "discussion" else "pending"
        config = receipt["config"]
        dispatch_id = dispatch_id or f"D-submit-{stage}"
        obj = {"kind": "dispatch", "id": dispatch_id}
        requested = {**events["requested"]["payload"], **axes, "dispatch_id": dispatch_id,
                     "target": code_target or receipt["artifact"]["id"],
                     "worker_md": {"sha256": config["worker_md_sha256"]},
                     "config_digest": config["config_digest"] if requested_config is None else requested_config}
        self.store.append("dispatch.requested", self.supervisor, obj, requested, at=events["requested"]["at"])
        started = self.store.append("dispatch.started", self.supervisor, obj, {
            "dispatch_id": dispatch_id, "prompt_sha256": config["prompt_sha256"],
        }, at=receipt["budget"]["started_at"])
        ended = self.store.append("dispatch.ended", self.supervisor, obj, {
            **events["ended"]["payload"], "dispatch_id": dispatch_id, "outcome": outcome, "exit_code": exit_code,
        }, at=receipt["budget"]["ended_at"])
        receipt = json.loads(worker_receipt.serialize(receipt, started=started, ended=ended))
        draft = {**axes, "dispatch_id": dispatch_id,
                 "artifact": {"path": artifact_path.relative_to(self.root).as_posix(), "sha256": digest},
                 "receipt": receipt}
        return self._with_report(draft, report) if report is not None else draft

    def _snapshot(self, root=None):
        if root is None:
            return (self.draft.read_bytes(), self.store.verified_events(),
                    self.table.read_bytes() if self.table.exists() else None)
        target = Path(root)
        table = target / self.table.relative_to(self.root)
        return ((target / self.draft.name).read_bytes(), type(self.store)(target).verified_events(),
                table.read_bytes() if table.exists() else None)

    def _reject(self, api, code, call, *args, unchanged=True, snapshot_root=None, **kwargs):
        before = self._snapshot(snapshot_root)
        with self.assertRaises(api.SubmitError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        if unchanged:
            self.assertEqual(self._snapshot(snapshot_root), before)

    def _passes(self, api, draft, *, actor=None, review_status="complete"):
        from hashlib import sha256

        before = self._snapshot()
        result = api.submit_gate(self.root, draft, actor=actor or self.worker)
        expected = {"status": "submitted", "review": review_status}
        if review_status == "complete":
            expected["report_sha256"] = sha256((self.root / draft["report_path"]).read_bytes()).hexdigest()
        self.assertEqual(result, expected)
        self.assertEqual(self._snapshot(), before)
        return result

    def _finding(self, severity, **fields):
        return {"id": f"{severity}-submit-fixture", "severity": severity.upper(),
                "code": "F-SUBMIT", "path": self.draft.name, "message": "Fixture finding", **fields}

    def _p2(self):
        request = json.loads((self.fixtures / "p2-request.json").read_text(encoding="utf-8"))
        report = self._report("arch", [self._finding("p2", id=request["id"], message=request["summary"])])
        return dict(self._submission(stage="arch", report=report), p2_requests=[request]), request


class Lifecycle(_SubmissionFixture, unittest.TestCase):
    def test_c1(self):
        api = self._api("discussion must submit without a report")
        self._passes(api, self._submission(stage="discussion"), review_status="not_applicable")

    def test_c2(self):
        draft = self._submission()
        api = self._api("PRD without a review must refuse with E_SUBMIT_NO_REVIEW")
        self._reject(api, "E_SUBMIT_NO_REVIEW", api.submit_gate, self.root, draft, actor=self.worker)

    def test_c3(self):
        api = self._api("PRD must follow discussion")
        draft = self._submission(report=self._report("prd"), discussion_history=False)
        self._reject(api, "E_STAGE_SKIP", api.submit_gate, self.root,
                     dict(draft, completed=["discussion"]), actor=self.worker)
        self._passes(api, self._submission(stage="discussion"), review_status="not_applicable")
        self._passes(api, dict(draft, completed=[]))

    def test_c4(self):
        from hashlib import sha256

        api = self._api("content changed after submission must be stale")
        draft = self._submission(report=self._report("prd"))
        submitted = self._passes(api, draft)
        before = sha256(self.draft.read_bytes()).hexdigest()
        shutil.copyfile(self.fixtures / "revised.txt", self.draft)
        after = sha256(self.draft.read_bytes()).hexdigest()
        self.assertNotEqual(before, after)
        print(f"artifact.sha256 before={before} after={after}")
        self._reject(api, "E_REVIEW_RECORD_STALE", api.submit_gate, self.root, {**draft, **submitted},
                     actor=self.worker)

    def test_c5(self):
        api = self._api("registration must follow submission and signature")
        draft = self._submission(report=self._report("prd"))
        self._reject(api, "E_STAGE_SKIP", api.register_submission, self.root, draft, actor=self.supervisor)
        self._reject(api, "E_STAGE_SKIP", api.sign, draft, by=self.supervisor["id"], at=self.at,
                     capability_ref="operator@fixture:approve")
        submitted = {**draft, **self._passes(api, draft)}
        self._reject(api, "E_STAGE_SKIP", api.register_submission, self.root, submitted, actor=self.supervisor)
        signed = api.sign(submitted, by=self.supervisor["id"], at=self.at, capability_ref="operator@fixture:approve")
        before = self._snapshot()
        registered = api.register_submission(self.root, signed, actor=self.supervisor)
        self.assertEqual(registered, {**signed, "status": "registered"})
        self.assertEqual(signed["status"], "submitted")
        self.assertEqual(self._snapshot(), before)

    def test_c6(self):
        from unittest.mock import patch

        from codist.canonical import content_hash

        api = self._api("signature must only update confirmation")
        draft = self._submission(report=self._report("prd"))
        submitted = {**draft, **self._passes(api, draft)}
        original = copy.deepcopy(submitted)
        before = self._snapshot()
        with patch.object(Path, "read_bytes", side_effect=AssertionError("sign must not read files")):
            signed = api.sign(submitted, by=self.supervisor["id"], at=self.at,
                              capability_ref="operator@fixture:approve")
        self.assertEqual(signed.pop("confirmation"), {
            "by": self.supervisor["id"], "at": self.at, "capability_ref": "operator@fixture:approve",
            "submission_sha256": content_hash({"artifact": submitted["artifact"],
                                               "report_sha256": submitted["report_sha256"]}),
        })
        self.assertEqual(signed, original)
        self.assertEqual(submitted, original)
        self.assertEqual(self._snapshot(), before)

    def test_c7(self):
        api = self._api("code must complete first and accept only from reviewing")
        draft = self._submission(stage="build")
        before = self._snapshot()
        completed = api.accept_code(self.root, draft, actor=self.worker)
        self.assertEqual(completed, {"status": "completed"})
        self.assertEqual(self._snapshot(), before)
        confirm_discipline(self.root)
        for source in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(REUSE_CONFIG / source, self.root / source)
        configure_readonly(self.root)
        with patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer())):
            code, output, error = _call(["run", "--type", "code", "--task", CODE_TASK, "--root", str(self.root),
                                         "--dispatch-id", draft["dispatch_id"], "--self-review-round", "1", "--json"])
        self.assertEqual(code, 0, error)
        path = self.root / "reviews" / json.loads(output)["report"]
        report = json.loads(path.read_bytes())
        report.update(at=self.at, conclusion="pass")
        report["coverage"]["tasks"] = [CODE_TASK]
        report["reviewer"].update(by="independent-fixture", independence_declared=True)
        reviewed = self._with_report(draft, report)
        self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, reviewed, actor=self.supervisor)
        self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, dict(reviewed, status="reviewing"),
                     actor=self.supervisor)
        note_id = f"code-review:{draft['dispatch_id']}"
        self.store.append("note.recorded", self.worker, {"kind": "note", "id": note_id}, {
            "note_id": note_id, "kind": "submit.code_review", "affects_current": False, "text": "reviewing",
        }, at=self.at)
        self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, dict(reviewed, status="reviewing"),
                     actor=self.supervisor)
        review_id = f"code:{draft['dispatch_id']}"
        obj = {"kind": "review", "id": review_id}
        payload = {
            "review_id": review_id, "dispatch_id": draft["dispatch_id"],
            "package": {"artifact": draft["artifact"]}, "channels": [],
            "rubric": "codist/review-rubric@1", "checklist": {},
        }
        completed_draft = {**draft, **completed}
        for mismatch in ({"dispatch_id": "D-other"}, {"review_id": "code:D-other"}):
            with self.subTest(mismatch=mismatch), tempfile.TemporaryDirectory() as isolated:
                isolated_root = Path(isolated) / "repo"
                shutil.copytree(self.root, isolated_root)
                type(self.store)(isolated_root).append(
                    "review.requested", self.supervisor, obj, {**payload, **mismatch}, at=self.at,
                )
                self._reject(api, "E_STAGE_SKIP", api.accept_code, isolated_root, reviewed,
                             actor=self.supervisor, snapshot_root=isolated_root)
                if "dispatch_id" in mismatch:
                    self._reject(api, "E_STAGE_SKIP", api.begin_code_review, isolated_root, completed_draft,
                                 actor=self.supervisor, snapshot_root=isolated_root)
        self._reject(api, "E_STAGE_SKIP", api.begin_code_review, self.root, draft, actor=self.supervisor)
        self._reject(api, "E_STAGE_SKIP", api.begin_code_review, self.root, {**reviewed, **completed},
                     actor=self.supervisor)
        before = self.store.verified_events()
        reviewing = api.begin_code_review(self.root, completed_draft, actor=self.supervisor)
        self.assertEqual(reviewing, {"status": "reviewing", "review_id": review_id})
        after = self.store.verified_events()
        self.assertEqual(after[:-1], before)
        request = after[-1]
        self.assertEqual((request["type"], request["actor"], request["object"], request["payload"]),
                         ("review.requested", self.supervisor, obj, payload))
        self._reject(api, "E_CAPABILITY", api.begin_code_review, self.root, completed_draft, actor=self.worker)
        self.assertEqual(api.begin_code_review(self.root, completed_draft, actor=self.supervisor), reviewing)
        retried = self.store.verified_events()
        self.assertEqual(retried, after)
        print(f"review_id={review_id} first_seq={request['seq']} retry_seq={retried[-1]['seq']} ledger_delta=1")
        self._reject(api, "E_SUBMIT_NO_REVIEW", api.accept_code, self.root, {**draft, **reviewing},
                     actor=self.supervisor)
        self._reject(api, "E_FIELD_OUT_OF_RANGE", api.accept_code, self.root,
                     dict(reviewed, status="reviewing", receipt=draft["receipt"]), actor=self.supervisor)
        wrong_hash = dict(reviewed["receipt"]["review"], report_sha256="0" * 64)
        self._reject(api, "E_REVIEW_RECORD_STALE", api.accept_code, self.root,
                     dict(reviewed, receipt=dict(reviewed["receipt"], review=wrong_hash)), actor=self.supervisor)
        before = self._snapshot()
        accepted = api.accept_code(self.root, reviewed, actor=self.supervisor)
        self.assertEqual(accepted, {
            "status": "accepted", "report_sha256": reviewed["receipt"]["review"]["report_sha256"],
        })
        self.assertEqual(self._snapshot(), before)

    def test_code_review_request_binds_artifact(self):
        api = self._api("code review request must bind the completed artifact")
        draft = self._submission(stage="build")
        completed = {**draft, **api.accept_code(self.root, draft, actor=self.worker)}
        reviewing = api.begin_code_review(self.root, completed, actor=self.supervisor)
        events = self.store.verified_events()
        request = events[-1]
        self.assertEqual(request["payload"]["package"]["artifact"], draft["artifact"])
        self.assertEqual(api.begin_code_review(self.root, completed, actor=self.supervisor), reviewing)
        self.assertEqual(self.store.verified_events(), events)
        print(f"request.seq={request['seq']} artifact.A={draft['artifact']} retry.ledger_delta=0")

        original = self._code_artifact()
        draft_bytes = original.read_bytes()
        revised_bytes = (self.fixtures / "revised.txt").read_bytes()
        renamed = original.with_name("replacement.json")
        for artifact_path, revised in ((renamed, False), (original, True), (renamed, True)):
            if revised:
                self.draft.write_bytes(revised_bytes)
                self._code_artifact(rebuild=True)
            artifact_bytes = original.read_bytes() if revised else draft_bytes
            artifact_path.write_bytes(artifact_bytes)
            report = self._report("code", artifact_path=artifact_path)
            artifact = {field: report["input"]["artifact"][field] for field in ("path", "sha256")}
            receipt = dict(draft["receipt"], artifact=dict(draft["receipt"]["artifact"], hash=artifact["sha256"]))
            replacement = dict(draft, artifact=artifact, receipt=receipt)
            self.assertNotEqual(artifact, draft["artifact"])
            print(f"request.seq={request['seq']} artifact.B={artifact}")
            with self.subTest(artifact=artifact, phase="reviewing"):
                self._reject(api, "E_STAGE_SKIP", api.begin_code_review, self.root,
                             dict(replacement, status="completed"), actor=self.supervisor)
            with self.subTest(artifact=artifact, phase="accepted"):
                reviewed = self._with_report({**replacement, **reviewing}, report)
                self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, reviewed, actor=self.supervisor)
            self.assertEqual(self.store.verified_events(), events)

    def test_failed_code_dispatch_cannot_advance(self):
        api = self._api("failed code dispatch must not complete or enter review")
        for outcome, exit_code in (("timeout", None), ("returned", 1)):
            dispatch_id = f"D-submit-build-{outcome}"
            draft = self._submission(stage="build", dispatch_id=dispatch_id, outcome=outcome, exit_code=exit_code)
            with self.subTest(outcome=outcome, exit_code=exit_code, phase="completed"):
                self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, draft, actor=self.worker)
            with self.subTest(outcome=outcome, exit_code=exit_code, phase="reviewing"):
                self._reject(api, "E_STAGE_SKIP", api.begin_code_review, self.root,
                             dict(draft, status="completed"), actor=self.supervisor)
            review_id = f"code:{dispatch_id}"
            self.store.append("review.requested", self.supervisor, {"kind": "review", "id": review_id}, {
                "review_id": review_id, "dispatch_id": dispatch_id,
                "package": {"artifact": draft["artifact"]}, "channels": [],
                "rubric": review_schema.RUBRIC, "checklist": {},
            }, at=self.at)
            reviewed = self._with_report(dict(draft, status="reviewing"), self._report("code"))
            with self.subTest(outcome=outcome, exit_code=exit_code, phase="accepted"):
                self._reject(api, "E_STAGE_SKIP", api.accept_code, self.root, reviewed, actor=self.supervisor)

    def test_failed_requirements_dispatch_cannot_submit_or_unlock_prd(self):
        api = self._api("requirements submits only from a successful dispatch")
        failed_discussion = self._submission(stage="discussion", outcome="timeout", exit_code=None)
        with self.subTest(stage="discussion"):
            self._reject(api, "E_STAGE_SKIP", api.submit_gate, self.root, failed_discussion, actor=self.worker)
        prd = self._submission(report=self._report("prd"))
        self._reject(api, "E_STAGE_SKIP", api.submit_gate, self.root, prd, actor=self.worker)
        self._passes(api, self._submission(stage="discussion", dispatch_id="D-discussion-retry"),
                     review_status="not_applicable")
        self._passes(api, prd)
        with self.subTest(stage="prd"):
            failed_prd = self._submission(report=self._report("prd"), dispatch_id="D-prd-failed", exit_code=1)
            self._reject(api, "E_STAGE_SKIP", api.submit_gate, self.root, failed_prd, actor=self.worker)

    def test_signature_cannot_move_to_replacement_report(self):
        api = self._api("signature must bind the submitted report")
        draft = self._submission(report=self._report("arch"), stage="arch")
        signed = api.sign({**draft, **self._passes(api, draft)}, by=self.supervisor["id"], at=self.at,
                          capability_ref="operator@fixture:approve")
        replacement = self._with_report(draft, dict(draft["report"], brief="New review"))
        replacement = {**replacement, **self._passes(api, replacement)}
        self._reject(api, "E_CAPABILITY", api.register_submission, self.root,
                     dict(replacement, confirmation=signed["confirmation"]), actor=self.supervisor)

    def test_discussion_signature_binds_only_artifact(self):
        from codist.canonical import content_hash

        api = self._api("discussion signature requires only the submitted artifact")
        draft = self._submission(stage="discussion")
        submitted = {**draft, **self._passes(api, draft, review_status="not_applicable")}
        signed = api.sign(submitted, by=self.supervisor["id"], at=self.at, capability_ref="operator@fixture:approve")
        self.assertEqual(signed["confirmation"]["submission_sha256"], content_hash({"artifact": draft["artifact"]}))


class Submit(_SubmissionFixture, unittest.TestCase):
    def _submit_reject(self, code, draft, *, actor=None, unchanged=True):
        api = self._api(f"submit must refuse with {code}")
        self._reject(api, code, api.submit_gate, self.root, draft, actor=actor or self.worker, unchanged=unchanged)

    def test_c1(self):
        self._submit_reject("E_SUBMIT_NO_REVIEW", self._submission())

    def test_c2(self):
        draft = self._submission(report=self._report("prd", [self._finding("p1")]))
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)

    def test_c3(self):
        api = self._api("discussion must be exempt from review")
        self._passes(api, self._submission(stage="discussion"), review_status="not_applicable")

    def test_c4(self):
        finding = self._finding("p1")
        draft = self._submission(report=self._report("prd", [finding]))
        dispute = self.store.append("finding.disputed", self.worker, {"kind": "review", "id": finding["id"]}, {
            "fid": finding["id"], "reason": "check the fixture", "review_id": draft["report_path"],
        }, at=self.at)
        self._submit_reject("E_SUBMIT_DISPUTED", draft)
        self.assertEqual(self.store.verified_events()[-1], dispute)

    def test_c5(self):
        draft = self._submission(report=self._report("prd", [self._finding("p1")]))
        waiver = {"id": "p1-submit-fixture", "authorization": "operator@fixture:approve",
                  "expires_at": "2026-12-31T00:00:00+00:00"}
        original, events, table = self._snapshot()
        self._submit_reject("E_CAPABILITY", dict(draft, waiver=waiver), unchanged=False)
        actual, audit, current_table = self._snapshot()
        self.assertEqual((actual, audit[:-1], current_table), (original, events, table))
        self.assertEqual(audit[-1]["type"], "capability.denied")
        self.assertEqual(audit[-1]["payload"]["attempted_type"], "review.waived")
        self.assertEqual(audit[-1]["payload"]["actor_id"], self.worker["id"])
        api = self._api("a supervisor waiver applies only to its finding")
        scoped = dict(draft, waiver=waiver)
        before = self._snapshot()
        result = api.submit_gate(self.root, scoped, actor=self.supervisor, now=self.at)
        self.assertEqual(result["status"], "submitted")
        self.assertEqual(self._snapshot(), before)
        self._reject(api, "E_SUBMIT_OPEN_FINDING", api.submit_gate, self.root,
                     {**scoped, "findings": [self._finding("p0")]}, actor=self.supervisor, now=self.at)
        self._reject(api, "E_SUBMIT_OPEN_FINDING", api.submit_gate, self.root, scoped,
                     actor=self.supervisor, now=waiver["expires_at"])

    def test_c6(self):
        report = self._report("prd")
        report["input"]["artifact"]["sha256"] = "a" * 64
        self._submit_reject("E_REVIEW_RECORD_STALE", self._submission(report=report))

    def test_c7(self):
        draft = dict(self._submission(report=self._report("prd")), findings=[self._finding("p0")])
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)

    def test_c8(self):
        from codist import review_debt

        draft, request = self._p2()
        review_debt.add_rows(self.root, [dict(request, status="open")])
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        self.assertEqual(review_debt.p2_rows(self.root)[0]["id"], request["id"])

    def test_c9(self):
        from hashlib import sha256

        from codist import review_debt
        from codist.canonical import content_hash

        api = self._api("supervisor acceptance must release a complete P2 handoff")
        draft, request = self._p2()
        review_debt.add_rows(self.root, [])
        before = self.table.read_bytes()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        self.assertEqual(self.table.read_bytes(), before)
        final_row = dict(request, owner="other-owner", due="2026-12-22", status="open")
        accepted = api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[final_row], actor=self.supervisor)
        self.assertEqual(self.store.verified_events()[-2:], [note, accepted])
        self.assertEqual(review_debt.p2_rows(self.root), [final_row])
        base = {"dispatch_id": draft["dispatch_id"], **draft["artifact"]}
        legacy_key = content_hash({**base, "rows": [request]})
        finding, = draft["report"]["findings"]
        finding_digest = content_hash(dict(finding, severity="p2"))
        report_digest = draft["receipt"]["review"]["report_sha256"]
        expected_key = content_hash({**base, "report_sha256": report_digest,
                                     "rows": [dict(request, finding_sha256=finding_digest)]})
        self.assertEqual(note["object"]["id"], expected_key)
        self.assertEqual(note["payload"]["text"], expected_key)
        print(f"legacy handoff={legacy_key} r2 handoff={note['object']['id']} "
              f"report_sha256={report_digest} finding_sha256={finding_digest}")
        print(f"{review_debt.P2_PATH.as_posix()} before={sha256(before).hexdigest()} items=[] note.seq={note['seq']}")
        print(f"{review_debt.P2_PATH.as_posix()} after={sha256(self.table.read_bytes()).hexdigest()} "
              f"row={json.dumps(final_row, sort_keys=True)} acceptance.seq={accepted['seq']}")
        snapshot = self._snapshot()
        self.assertEqual(api.handoff_p2(self.root, draft, actor=self.worker), note)
        self.assertEqual(api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[final_row], actor=self.supervisor),
                         accepted)
        self.assertEqual(self._snapshot(), snapshot)
        self._passes(api, dict(draft, p2_requests=[dict(request, finding_sha256=finding_digest)]))

    def test_c10(self):
        draft, request = self._p2()
        for field in ("owner", "due"):
            with self.subTest(field=field):
                incomplete = {key: value for key, value in request.items() if key != field}
                self._submit_reject("E_FIELD_MISSING", dict(draft, p2_requests=[incomplete]))
        self._submit_reject("E_FIELD_OUT_OF_RANGE", dict(draft, p2_requests=[dict(request, id="absent")]))
        self._submit_reject("E_FIELD_MISSING", dict(draft, p2_requests=[]))

    def test_c11(self):
        api = self._api("a handoff without supervisor acceptance must be refused")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        self._reject(api, "E_CAPABILITY", api.accept_p2, self.root, draft, note_seq=note["seq"], rows=[request],
                     actor=self.worker)
        self.assertFalse(self.table.exists())

    def test_worker_cannot_append_p2_acceptance(self):
        from codist.ledger_core import CapabilityError

        api = self._api("only a supervisor may close the handoff")
        draft, _ = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        before_artifact, before_events, before_table = self._snapshot()
        with self.assertRaises(CapabilityError):
            self.store.append("note.closed", self.worker, note["object"], {
                "note_seq": note["seq"], "disposition": "submit.p2_accepted", "reason": "reviews/P2-DEBT.json",
            }, cause_seq=note["seq"])
        artifact, events, table = self._snapshot()
        self.assertEqual((artifact, events[:-1], table), (before_artifact, before_events, before_table))
        self.assertEqual(events[-1]["type"], "capability.denied")
        self.assertEqual(events[-1]["payload"]["attempted_type"], "note.closed")
        self.assertEqual(events[-1]["payload"]["actor_id"], self.worker["id"])

    def test_closed_external_p2_still_requires_request_and_acceptance(self):
        api = self._api("self-reported closures must not bypass P2")
        draft, request = self._p2()
        finding, = draft["report"]["findings"]
        draft = self._with_report(draft, self._report("arch"))
        for status in ("closed", "resolved", "fixed", "waived"):
            with self.subTest(status=status):
                candidate = dict(draft, findings=[dict(finding, status=status)])
                self._submit_reject("E_FIELD_MISSING", dict(candidate, p2_requests=[]))
                self._submit_reject("E_SUBMIT_OPEN_FINDING", candidate)
        candidate = dict(draft, findings=[dict(finding, status="closed")])
        note = api.handoff_p2(self.root, candidate, actor=self.worker)
        api.accept_p2(self.root, candidate, note_seq=note["seq"], rows=[request], actor=self.supervisor)
        self._passes(api, candidate)

    def test_p2_acceptance_binds_report_and_finding(self):
        api = self._api("changed findings or report bytes need fresh acceptance")
        draft, request = self._p2()
        extra = self._finding("p2", id=request["id"], message=request["summary"])
        draft = dict(self._with_report(draft, self._report("arch")), findings=[extra])
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[request], actor=self.supervisor)
        self._passes(api, draft)
        changed = dict(draft, findings=[dict(extra, code="F-CHANGED")])
        self._submit_reject("E_SUBMIT_OPEN_FINDING", changed)
        changed_report = self._with_report(draft, dict(draft["report"], brief="Second review"))
        self._submit_reject("E_SUBMIT_OPEN_FINDING", changed_report)
        refreshed = api.handoff_p2(self.root, changed_report, actor=self.worker)
        self.assertNotEqual(refreshed["object"], note["object"])
        self._reject(api, "E_FIELD_OUT_OF_RANGE", api.accept_p2, self.root, changed_report,
                     note_seq=note["seq"], rows=[request], actor=self.supervisor)
        api.accept_p2(self.root, changed_report, note_seq=refreshed["seq"], rows=[request], actor=self.supervisor)
        self._passes(api, changed_report)

    def test_p2_rejects_mismatched_request_and_ambiguous_id(self):
        draft, request = self._p2()
        for changes in ({"artifact": "other.txt"}, {"summary": "Other finding"},
                        {"severity": "p1"}, {"finding_sha256": "0" * 64}):
            with self.subTest(changes=changes):
                self._submit_reject("E_FIELD_OUT_OF_RANGE", dict(draft, p2_requests=[{**request, **changes}]))
        finding, = draft["report"]["findings"]
        self._submit_reject("E_FIELD_OUT_OF_RANGE", dict(draft, findings=[dict(finding, code="F-OTHER")]))

    def test_p2_waiver_exempts_only_matching_id_until_expiry(self):
        api = self._api("a supervisor waiver applies to exactly one P2")
        draft, request = self._p2()
        second = self._finding("p2", id="p2-second")
        waiver = {"id": second["id"], "authorization": "operator@fixture:approve",
                  "expires_at": "2026-12-31T00:00:00+00:00"}
        draft = dict(draft, findings=[second])
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        self._reject(api, "E_SUBMIT_OPEN_FINDING", api.submit_gate, self.root, dict(draft, waiver=waiver),
                     actor=self.supervisor, now=self.at)
        api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[request], actor=self.supervisor)
        self.assertEqual(api.submit_gate(self.root, dict(draft, waiver=waiver), actor=self.supervisor,
                                         now=self.at)["status"], "submitted")
        self._reject(api, "E_FIELD_MISSING", api.submit_gate, self.root, dict(draft, waiver=waiver),
                     actor=self.supervisor, now=waiver["expires_at"])

    def test_external_closures_stay_open_after_other_review_resolution(self):
        finding = self._finding("p1")
        draft = self._submission(stage="arch", report=self._report("arch"))
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        other_report = "reviews/other.json"
        self.store.append("finding.resolved", reviewer, {"kind": "review", "id": other_report}, {
            "fid": finding["id"], "reason": "verified resolution", "review_id": other_report,
        }, at=self.at)
        for status in ("closed", "fixed", "resolved", "waived"):
            with self.subTest(status=status):
                self._submit_reject("E_SUBMIT_OPEN_FINDING", dict(draft, findings=[dict(finding, status=status)]))
        obj = {"kind": "review", "id": finding["id"]}
        payload = {"fid": finding["id"], "review_id": draft["report_path"], "reason": "fixture dispute"}
        self.store.append("finding.disputed", self.worker, obj, payload, at=self.at)
        self.store.append("finding.adjudicated", reviewer, obj, {
            **payload, "verdict": "closed", "report_sha256": draft["receipt"]["review"]["report_sha256"],
        }, at=self.at)
        self._submit_reject("E_SUBMIT_OPEN_FINDING", dict(draft, findings=[dict(finding, status="closed")]))

    def test_report_adjudication_does_not_close_external_finding(self):
        api = self._api("report adjudication can close only the finding bound to the report")
        finding = self._finding("p1", status="argued")
        draft = self._submission(stage="arch", report=self._report("arch", [finding]))
        path = draft["report_path"]
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        self._submit_reject("E_SUBMIT_DISPUTED", draft)
        self.store.append("finding.adjudicated", reviewer, {"kind": "review", "id": path, "rev": 1}, {
            "fid": finding["id"], "review_id": path, "verdict": "resolved", "reason": "fixture decision",
            "report_sha256": draft["receipt"]["review"]["report_sha256"],
        }, at=self.at)
        self._passes(api, draft)
        for status in ("argued", "closed", "open"):
            with self.subTest(status=status):
                extra = dict(finding, status=status, message="External finding with the same ID")
                self._submit_reject("E_SUBMIT_OPEN_FINDING", dict(draft, findings=[extra]))

    def test_argued_finding_requires_current_report_closing_adjudication(self):
        api = self._api("an argued finding requires a closing verdict for this report")
        finding = self._finding("p1", status="argued")
        draft = self._submission(stage="arch", report=self._report("arch", [finding]))
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        report_path = draft["report_path"]
        other_report = "reviews/other.json"
        digest = draft["receipt"]["review"]["report_sha256"]
        payload = {"fid": finding["id"], "reason": "fixture disposition"}
        obj = {"kind": "review", "id": finding["id"]}
        cases = (
            ("finding.resolved", other_report, {}, "E_SUBMIT_DISPUTED"),
            ("finding.adjudicated", other_report, {"verdict": "resolved", "report_sha256": digest}, "E_SUBMIT_DISPUTED"),
            ("finding.adjudicated", report_path, {"verdict": "upheld", "report_sha256": digest}, "E_SUBMIT_DISPUTED"),
            ("finding.adjudicated", report_path, {"verdict": "accepted"}, "E_SUBMIT_DISPUTED"),
            ("finding.adjudicated", report_path, {"verdict": "accepted", "report_sha256": digest}, "submitted"),
        )
        self._submit_reject("E_SUBMIT_DISPUTED", draft)
        for event_type, scope, fields, expected in cases:
            with self.subTest(event_type=event_type, scope=scope, fields=fields):
                self.store.append(event_type, reviewer, obj, {**payload, **fields, "review_id": scope}, at=self.at)
                print(f"fid={finding['id']} report_path={report_path} event={event_type} "
                      f"event.review_id={scope} verdict={fields.get('verdict')} expected={expected}")
                if expected == "submitted":
                    self._passes(api, draft)
                else:
                    self._submit_reject(expected, draft)

    def test_adjudication_is_bound_to_report_version(self):
        from hashlib import sha256

        api = self._api("a closing adjudication must cover the current report version")
        finding = self._finding("p1", status="argued")
        old_report = self._report("arch", [finding])
        draft = self._submission(stage="arch", report=old_report)
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        scope = draft["report_path"]
        obj = {"kind": "review", "id": scope}
        payload = {"fid": finding["id"], "review_id": scope, "reason": "fixture decision", "verdict": "accepted"}
        paths = (scope, "reviews/./arch.json")
        old_digest = draft["receipt"]["review"]["report_sha256"]
        self.store.append("finding.adjudicated", reviewer, obj, dict(payload, report_sha256=old_digest), at=self.at)
        for path in paths:
            with self.subTest(version="old", path=path):
                self._passes(api, dict(draft, report_path=path))

        new_report = dict(old_report, findings=[dict(finding, message="Changed finding")])
        updated = self._with_report(draft, new_report)
        new_digest = updated["receipt"]["review"]["report_sha256"]
        print(f"paths={paths} old_at={self.at} new_at={new_report['at']} "
              f"old_sha256={old_digest} new_sha256={new_digest}")
        self.assertNotEqual(old_digest, new_digest)
        for path in paths:
            with self.subTest(version="new", path=path):
                self._submit_reject("E_SUBMIT_DISPUTED", dict(updated, report_path=path))
        self.store.append("finding.adjudicated", reviewer, obj, dict(payload, report_sha256=new_digest), at=self.at)
        print(f"fresh_adjudication_sha256={new_digest} at={self.at}")
        for path in paths:
            with self.subTest(version="new-adjudicated", path=path):
                self._passes(api, dict(updated, report_path=path))
        undated = self._with_report(draft, dict(old_report, at=review_schema.AT_UNSPECIFIED))
        with self.subTest(version="undated"):
            self._submit_reject("E_SUBMIT_DISPUTED", undated)
            digest = undated["receipt"]["review"]["report_sha256"]
            self.store.append("finding.adjudicated", reviewer, obj, dict(payload, report_sha256=digest), at=self.at)
            self._submit_reject("E_FIELD_OUT_OF_RANGE", undated)
        invalid_reports = (
            ({key: value for key, value in old_report.items() if key != "at"}, "E_FIELD_MISSING"),
            (dict(old_report, at="not-a-time"), "E_FIELD_OUT_OF_RANGE"),
        )
        for invalid, error in invalid_reports:
            with self.subTest(at=invalid.get("at")):
                raw = json.dumps(invalid).encode("utf-8")
                (self.root / scope).write_bytes(raw)
                receipt = copy.deepcopy(draft["receipt"])
                receipt["review"]["report_sha256"] = sha256(raw).hexdigest()
                self._submit_reject(error, dict(draft, receipt=receipt))

    def test_dispute_scope_is_normalized(self):
        finding = self._finding("p1")
        draft = self._submission(stage="arch", report=self._report("arch", [finding]))
        scope = draft["report_path"]
        self.store.append("finding.disputed", self.worker, {"kind": "review", "id": scope}, {
            "fid": finding["id"], "review_id": scope, "reason": "fixture dispute",
        }, at=self.at)
        for path in (scope, "reviews/./arch.json"):
            with self.subTest(path=path):
                self._submit_reject("E_SUBMIT_DISPUTED", dict(draft, report_path=path))

    def test_argue_filename_blocks_p3_until_later_bound_adjudication(self):
        from codist import review, review_debt

        api = self._api("a formal dispute blocks submission at every severity")
        finding = self._finding("p3")
        draft = self._submission(stage="arch", report=self._report("arch", [finding]))
        path = Path(draft["report_path"])
        digest = draft["receipt"]["review"]["report_sha256"]
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        obj = {"kind": "review", "id": path.name, "rev": 1}
        ruling = {"fid": finding["id"], "reason": "fixture decision", "verdict": "resolved",
                  "review_id": path.name, "report_sha256": digest}
        review_debt.add_rows(self.root, [review_debt.debt_row_from_finding(finding, due="2026-12-20")])
        self._passes(api, draft)
        before = self.store.append("finding.adjudicated", reviewer, obj, ruling, at=self.at)
        result = review.argue(self.root, fid=finding["id"], review_id=path.name,
                              reason="fixture dispute", evidence=[self.draft.name], at=self.at)
        self.assertGreater(result["event_seq"], before["seq"])
        self.assertEqual(self.store.verified_events()[-1]["payload"]["review_id"], path.name)
        self._submit_reject("E_SUBMIT_DISPUTED", draft)
        self.store.append("finding.adjudicated", reviewer, obj, dict(ruling, report_sha256="0" * 64), at=self.at)
        self._submit_reject("E_SUBMIT_DISPUTED", draft)
        closing = self.store.append("finding.adjudicated", reviewer, obj, dict(ruling, review_id=path.stem), at=self.at)
        print(f"p3 dispute {path.name} seq={result['event_seq']} closed by {path.stem} seq={closing['seq']}")
        self._passes(api, draft)

    def test_argue_scope_casefold_matches_current_report(self):
        from codist import review, review_debt

        api = self._api("review aliases match the submission scope without regard to case")
        reviewer = {"role": "reviewer", "id": "fixture-reviewer"}
        aliases = ("ARCH.JSON", "arch.json", "ARCH")
        findings = [self._finding("p3", id=f"p3-scope-{index}") for index in range(len(aliases))]
        draft = self._submission(stage="arch", report=self._report("arch", findings))
        self.assertEqual(draft["report_path"], "reviews/arch.json")
        review_debt.add_rows(self.root, [review_debt.debt_row_from_finding(item, due="2026-12-20") for item in findings])
        for alias, finding in zip(aliases, findings, strict=True):
            with self.subTest(alias=alias):
                review.argue(self.root, fid=finding["id"], review_id=alias,
                             reason="fixture dispute", evidence=[self.draft.name], at=self.at)
                self.assertEqual(self.store.verified_events()[-1]["payload"]["review_id"], alias)
                self._submit_reject("E_SUBMIT_DISPUTED", draft)
                self.store.append("finding.adjudicated", reviewer, {"kind": "review", "id": "arch", "rev": 1}, {
                    "fid": finding["id"], "review_id": "arch", "verdict": "resolved", "reason": "fixture decision",
                    "report_sha256": draft["receipt"]["review"]["report_sha256"],
                }, at=self.at)
                self._passes(api, draft)

    def test_p2_acceptance_commits_large_rows_in_a_small_event(self):
        from codist import review_debt
        from codist.canonical import content_hash
        from codist.ledger_core import MAX_PAYLOAD_BYTES, envelope_report

        api = self._api("large P2 rows must fit in the ledger via a short commitment")
        findings = [self._finding("p2", id=f"p2-long-{index}", message="长摘要" * 260) for index in range(3)]
        rows = [review_debt.debt_row_from_finding(item, due="2026-12-20") for item in findings]
        draft = dict(self._submission(stage="arch", report=self._report("arch", findings)), p2_requests=rows)
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        acceptance = api.accept_p2(self.root, draft, note_seq=note["seq"], rows=list(reversed(rows)), actor=self.supervisor)
        rows_size = len(json.dumps(rows, ensure_ascii=False).encode())
        event_size = len(json.dumps(acceptance, ensure_ascii=False).encode())
        print(f"rows_bytes={rows_size} full_note_closed_bytes={event_size} limit={MAX_PAYLOAD_BYTES}")
        self.assertGreater(rows_size, MAX_PAYLOAD_BYTES)
        self.assertLessEqual(event_size, MAX_PAYLOAD_BYTES)
        self.assertEqual(json.loads(acceptance["payload"]["reason"]), {
            "path": review_debt.P2_PATH.as_posix(), "rows_sha256": content_hash(rows),
        })
        events = self.store.verified_events()
        self.assertEqual(events[-1], acceptance)
        self.assertEqual(envelope_report(events)["event_count"], len(events))
        self._passes(api, draft)
        self.assertEqual(api.accept_p2(self.root, draft, note_seq=note["seq"], rows=rows, actor=self.supervisor), acceptance)
        self.assertEqual(self.store.verified_events(), events)

    def test_p2_oversized_acceptance_event_writes_neither_table_nor_event(self):
        from codist.ledger_core import MAX_PAYLOAD_BYTES

        api = self._api("P2 acceptance must check event size before either write")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        self._reject(api, "E_PAYLOAD_TOO_LARGE", api.accept_p2, self.root, draft, note_seq=note["seq"],
                     rows=[request], actor=dict(self.supervisor, id="长" * MAX_PAYLOAD_BYTES))

    def test_p2_submit_rejects_changed_accepted_owner_and_due(self):
        from codist import review_debt

        api = self._api("submit must verify the supervisor's accepted owner and due date")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[request], actor=self.supervisor)
        original = self.table.read_bytes()
        self._passes(api, draft)
        document = review_debt.p2_document(self.root)
        document["items"][0].update(owner="other-owner", due="2026-12-22")
        self.table.write_text(json.dumps(document), encoding="utf-8")
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        self.table.write_bytes(original)
        self._passes(api, draft)

    def test_p2_acceptance_retries_after_event_write_failure(self):
        from unittest.mock import patch

        from codist import review_debt

        api = self._api("P2 acceptance must recover either missing write")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        final_row = dict(request, status="open")
        with patch.object(api.Ledger, "append", side_effect=OSError("fixture append failure")):
            with self.assertRaisesRegex(OSError, "fixture append failure"):
                api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[final_row], actor=self.supervisor)
        self.assertEqual(review_debt.p2_rows(self.root), [final_row])
        self.assertEqual(self.store.verified_events()[-1], note)
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        accepted = api.accept_p2(self.root, draft, note_seq=note["seq"], rows=[final_row], actor=self.supervisor)
        events = self.store.verified_events()
        self.assertEqual(events[-2:], [note, accepted])
        self._passes(api, draft)

        document = review_debt.p2_document(self.root)
        self.table.write_text(json.dumps(dict(document, items=[])), encoding="utf-8")
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        self._reject(api, "E_SUBMIT_OPEN_FINDING", api.accept_p2, self.root, draft,
                     note_seq=note["seq"], rows=[final_row], actor=self.supervisor)
        self.assertEqual(self.store.verified_events(), events)
        self.assertEqual(review_debt.p2_rows(self.root), [])

    def test_p2_acceptance_retry_requires_intact_original_rows(self):
        from codist import review_debt
        from codist.canonical import content_hash

        api = self._api("only the supervisor's recorded rows can be recovered")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        rows_a = [dict(request, status="open", owner="fixture-supervisor", due="2026-12-20")]
        rows_b = [dict(rows_a[0], owner="other-owner", due="2026-12-22")]

        def accept(rows):
            return api.accept_p2(self.root, draft, note_seq=note["seq"], rows=rows, actor=self.supervisor)

        accepted = accept(rows_a)
        reason = json.dumps({"path": review_debt.P2_PATH.as_posix(), "rows_sha256": content_hash(rows_a)},
                            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        events = self.store.verified_events()
        document = review_debt.p2_document(self.root)
        print(f"rows_a={json.dumps(rows_a, sort_keys=True)} rows_b={json.dumps(rows_b, sort_keys=True)} "
              f"acceptance_seq={accepted['seq']} reason={accepted['payload']['reason']}")
        with self.subTest(check="recorded rows"):
            self.assertEqual(accepted["payload"]["reason"], reason)
        partial = {key: value for key, value in rows_a[0].items() if key not in {"owner", "due"}}
        for items in ([], [partial]):
            damaged = json.dumps(dict(document, items=items))
            self.table.write_text(damaged, encoding="utf-8")
            print(f"damaged_items={json.dumps(items, sort_keys=True)}")
            with self.subTest(items=items, check="different retry"):
                self._reject(api, "E_FIELD_OUT_OF_RANGE", accept, rows_b)
            with self.subTest(items=items, check="original retry"):
                self._reject(api, "E_SUBMIT_OPEN_FINDING", accept, rows_a)
        self.table.write_text(json.dumps(dict(document, items=rows_b)), encoding="utf-8")
        self._reject(api, "E_FIELD_OUT_OF_RANGE", accept, rows_b)
        self._reject(api, "E_SUBMIT_OPEN_FINDING", accept, rows_a)
        self.table.write_text(json.dumps(document), encoding="utf-8")
        snapshot = self._snapshot()
        self.assertEqual(accept(rows_a), accepted)
        self.assertEqual(self._snapshot(), snapshot)
        self.assertEqual(self.store.verified_events(), events)
        self._passes(api, draft)

    def test_legacy_p2_acceptance_has_no_rows_commitment(self):
        from codist import review_debt

        api = self._api("a legacy acceptance cannot prove which missing rows to restore")
        draft, request = self._p2()
        note = api.handoff_p2(self.root, draft, actor=self.worker)
        row = dict(request, status="open")
        review_debt.add_rows(self.root, [row])
        self.store.append("note.closed", self.supervisor, note["object"], {
            "note_seq": note["seq"], "disposition": "submit.p2_accepted", "reason": review_debt.P2_PATH.as_posix(),
        }, cause_seq=note["seq"])
        self._submit_reject("E_SUBMIT_OPEN_FINDING", draft)
        self.table.unlink()
        self._reject(api, "E_FIELD_OUT_OF_RANGE", api.accept_p2, self.root, draft,
                     note_seq=note["seq"], rows=[row], actor=self.supervisor)

    def test_report_waiver_requires_authorization_and_expiry(self):
        api = self._api("report waivers require authorization and an active, offset-aware expiry")
        expiry = "2026-12-31T00:00:00+00:00"
        valid = {"authorization": "operator@fixture:approve", "expires_at": expiry}
        cases = (
            ({"expires_at": expiry}, self.at, False),
            (dict(valid, authorization="worker@fixture:approve"), self.at, False),
            (dict(valid, expires_at="2026-12-31T00:00:00"), self.at, False),
            (None, self.at, False),
            (valid, self.at, True),
            (valid, expiry, False),
        )
        draft = self._submission(stage="arch")
        for severity in ("p0", "p1", "p2"):
            error = "E_FIELD_MISSING" if severity == "p2" else "E_SUBMIT_OPEN_FINDING"
            for waiver, now, allowed in cases:
                with self.subTest(severity=severity, waiver=waiver, now=now):
                    report = self._report("arch", [self._finding(severity, status="waived", waiver=waiver)])
                    submitted = self._with_report(draft, report)
                    print(f"severity={severity} waiver={waiver} now={now} expected={'submitted' if allowed else error}")
                    if allowed:
                        self.assertEqual(api.submit_gate(self.root, submitted, actor=self.worker, now=now)["status"],
                                         "submitted")
                    else:
                        self._reject(api, error, api.submit_gate, self.root, submitted, actor=self.worker, now=now)

    def test_p2_report_waiver_exempts_handoff_until_expiry(self):
        api = self._api("valid report waiver exempts a P2 without a handoff")
        waiver = {"authorization": "operator@fixture:approve", "expires_at": "2026-12-31T00:00:00+00:00"}
        report = self._report("arch", [self._finding("p2", status="waived", waiver=waiver)])
        draft = self._submission(stage="arch", report=report)
        self.assertEqual(api.submit_gate(self.root, draft, actor=self.worker, now=self.at)["status"], "submitted")
        self._reject(api, "E_FIELD_MISSING", api.submit_gate, self.root, draft,
                     actor=self.worker, now=waiver["expires_at"])

    def test_p2_debt_waiver_exempts_only_matching_finding_until_expiry(self):
        from codist import review_debt

        api = self._api("valid waiver on matching P2 debt exempts the handoff")
        draft, request = self._p2()
        del draft["p2_requests"]
        waiver = {"authorization": "operator@fixture:approve", "expires_at": "2026-12-31T00:00:00+00:00"}
        review_debt.add_rows(self.root, [dict(request, status="waived", waiver=waiver)])
        self.assertEqual(api.submit_gate(self.root, draft, actor=self.worker, now=self.at)["status"], "submitted")
        self._reject(api, "E_FIELD_MISSING", api.submit_gate, self.root, draft,
                     actor=self.worker, now=waiver["expires_at"])
        original = self.table.read_bytes()
        for invalid in ({"expires_at": waiver["expires_at"]}, dict(waiver, authorization="not-an-operator")):
            with self.subTest(waiver=invalid):
                document = review_debt.p2_document(self.root)
                document["items"][0]["waiver"] = invalid
                self.table.write_text(json.dumps(document), encoding="utf-8")
                self._reject(api, "E_SUBMIT_OPEN_FINDING", api.submit_gate, self.root, draft,
                             actor=self.worker, now=self.at)
        self.table.write_bytes(original)
        finding, = draft["report"]["findings"]
        changed = self._with_report(draft, self._report("arch", [dict(finding, message="Changed finding")]))
        self._reject(api, "E_FIELD_MISSING", api.submit_gate, self.root, changed, actor=self.worker, now=self.at)

    def test_report_path_binds_raw_bytes_and_ignores_inline_report(self):
        api = self._api("the report must come from reviews on disk")
        draft = self._submission(stage="arch", report=self._report("arch"))
        self._passes(api, dict(draft, report=self._report("prd")))
        self._submit_reject("E_SUBMIT_NO_REVIEW", {key: value for key, value in draft.items() if key != "report_path"})
        self._submit_reject("E_FIELD_OUT_OF_RANGE", dict(draft, report_path="reviews/../draft.txt"))
        report_path = self.root / draft["report_path"]
        report_path.write_bytes(report_path.read_bytes() + b" ")
        self._submit_reject("E_REVIEW_RECORD_STALE", draft)

    def test_release_matrix(self):
        api = self._api("single and parallel stages must pass the submission gate")
        for stage in ("drawing", "arch", "milestones"):
            with self.subTest(stage=stage):
                self._passes(api, self._submission(stage=stage, report=self._report(stage)))

    def test_review_type_mismatch(self):
        self._submit_reject("E_WORKER_KIND_MISMATCH", self._submission(report=self._report("arch")))

    def test_missing_receipt(self):
        draft = self._submission(report=self._report("prd"))
        del draft["receipt"]
        self._submit_reject("E_FIELD_MISSING", draft)

    def test_receipt_refusal_is_delegated(self):
        from unittest.mock import patch

        from codist import worker_receipt

        draft = self._submission(stage="arch", report=self._report("arch"))
        del draft["receipt"]
        with patch.object(worker_receipt, "require_receipt_for_submit", side_effect=worker_receipt.ReceiptError(
            "E_RECEIPT_CONFIG_MISMATCH", "fixture delegated refusal",
        )) as shared:
            self._submit_reject("E_RECEIPT_CONFIG_MISMATCH", draft)
        shared.assert_called_once()
        self.assertIsNone(shared.call_args.args[0]["receipt"])

    def test_requested_config_mismatch(self):
        draft = self._submission(report=self._report("prd"), requested_config="f" * 64)
        self._submit_reject("E_RECEIPT_CONFIG_MISMATCH", draft)


class DryRun(unittest.TestCase):
    fixtures = ROOT / "tests" / "fixtures" / "worker" / "dry-run"
    protected = ("src", "tests", "prd", "arch", "drawings", "worker", "reviews", "ledger", "prompts")
    at = "2026-11-19T00:00:00+08:00"
    registered_at = "2026-11-20T00:00:00+08:00"

    def setUp(self):
        from codist import dispatch, ledger_store

        self.dispatch = dispatch
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / "drawings").mkdir()
        self.drawing = self.root / "drawings" / "DRW-9910.md"
        shutil.copyfile(self.fixtures / "drawing.md", self.drawing)
        shutil.copyfile(self.fixtures / "prompt.md", self.root / "prompt.md")
        (self.root / "worker").mkdir()
        shutil.copyfile(self.fixtures.parent / "channels" / "local.json", self.root / "worker/default.json")
        self.store = ledger_store.Ledger(self.root)

    def _api(self):
        from importlib.util import find_spec

        self.assertIsNotNone(find_spec("codist.dry_run"), "EP-05 dry-run entry point is missing")
        from codist import dry_run

        return dry_run

    def _spec(self, dispatch_id, *, readonly=True):
        data = {
            "schema": self.dispatch.SCHEMA,
            "dispatch_id": dispatch_id,
            "kind": "worker",
            "target": "DRW-9910/T01",
            "runner": {
                "channel": "local",
                "vendor": "offline",
                "model": "dry-run-fixture",
            },
            "timeout_s": 30,
            "prompt": {"path": "prompt.md"},
            "worker_type": "code",
            "artifact_kind": "drawing",
            "stage": "drawing",
            "drawing_id": "DRW-9910",
            "drawing_revision": 1,
        }
        if readonly is not None:
            data["runner"]["readonly"] = readonly
        return self.dispatch.parse_spec(data, self.root)

    def _snapshot(self):
        from hashlib import sha256

        return {path.relative_to(self.root).as_posix(): sha256(path.read_bytes()).hexdigest()
                for path in self.root.rglob("*") if path.is_file()}

    def _runner(self, *, calls=None, output=None):
        def run(spec, root):
            from codist.drawing_parse import parse_document_bytes

            if calls is not None:
                calls.append((spec.dispatch_id, spec.runner.readonly))
            block, findings = parse_document_bytes((root / "drawings" / "DRW-9910.md").read_bytes())
            if block is None or findings:
                return self.dispatch.RawResult(2, str(findings))
            gaps = [f"{task['task_id']} has no declared evidence"
                    for task in block["tasks"] if not task["done_when"]["evidence"]]
            return self.dispatch.RawResult(0, json.dumps({"gaps": gaps} if output is None else output))

        return run

    def _register(self, *, locked=False):
        from codist.drawing_parse import parse_document_bytes
        from codist.drawing_schema import drawing_hash

        block, findings = parse_document_bytes(self.drawing.read_bytes())
        self.assertEqual(findings, [])
        return fixture_append(self.store,
            "drawing.validated",
            {"role": "validator", "id": "dry-run-fixture"},
            {"kind": "drawing", "id": "DRW-9910"},
            {
                "drawing_id": "DRW-9910",
                "revision": 1,
                "drawing_hash": drawing_hash(block),
                "json_hash": "b" * 64,
                "prd": {"id": "PRD-fixture", "rev": 1, "hash": "c" * 64},
                "task_ids": ["T01", "T02"],
            },
            at=self.registered_at,
            locked=locked,
        )

    def test_c1(self):
        from codist import activation

        dry_run = self._api()
        self.assertFalse(activation.is_active(self.root, "DRW-9910", 1))
        before = self.store.verified_events()
        calls = []
        result = dry_run.run(
            self.root, self._spec("D-dry-c1"), at=self.at,
            runner=self._runner(calls=calls),
        )
        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(calls, [("D-dry-c1", True)])
        with self.store.locked():
            self.assertEqual(self.store.verified_events(), before)
        record = dry_run.record_path(self.root, "DRW-9910").read_text(encoding="utf-8")
        self.assertIn(f"at: {self.at}", record)
        self.assertEqual(record.count('"task_id": "T02"'), 2)

    def test_c2(self):
        from dataclasses import replace

        from codist.ledger_core import CapabilityError

        dry_run = self._api()
        calls = []
        for readonly in (False, None):
            with self.subTest(readonly=readonly):
                with self.assertRaises(dry_run.DryRunError) as caught:
                    dry_run.run(self.root, self._spec("D-dry-c2", readonly=readonly),
                                at=self.at, runner=self._runner(calls=calls))
                self.assertEqual(caught.exception.code, "E_CAPABILITY")
        with self.assertRaisesRegex(self.dispatch.DispatchError, r"runner\.readonly"):
            self._spec("D-dry-c2", readonly="true")
        spec = self._spec("D-dry-c2")
        for keyword in ("dry_run", "_dry_run_token"):
            with self.subTest(keyword=keyword):
                with self.assertRaisesRegex(TypeError, keyword):
                    self.dispatch.once(self.root, spec=spec, runner=self._runner(calls=calls), **{keyword: True})
        with self.assertRaises(CapabilityError) as caught:
            self.dispatch.once(self.root, spec=spec, runner=self._runner(calls=calls))
        self.assertEqual(caught.exception.code, "E_CAPABILITY")
        self.assertIn("codist.dry_run", caught.exception.detail)
        for axes in ({"worker_type": "management"}, {"artifact_kind": "code"}, {"stage": "build"}):
            with self.subTest(axes=axes):
                with self.assertRaises(dry_run.DryRunError) as caught:
                    dry_run.run(self.root, replace(spec, **axes), at=self.at, runner=self._runner(calls=calls))
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(calls, [])
        self.assertEqual(self.store.verified_events(), [])
        self.assertFalse((self.root / "dispatch" / "DRW-9910" / "dry-run.md").exists())

    def test_c3(self):
        dry_run = self._api()
        self._register()
        calls = []
        before = self._snapshot()
        for at in (self.at, "2026-11-19T16:00:00Z", "2026-11-19T16:00:01Z"):
            with self.subTest(at=at):
                with self.assertRaises(dry_run.DryRunError) as caught:
                    dry_run.run(self.root, self._spec("D-dry-c3"), at=at, runner=self._runner(calls=calls))
                self.assertEqual(caught.exception.code, "E_DRY_RUN_LATE")
        self.assertEqual(calls, [])
        self.assertEqual(self._snapshot(), before)
        self.assertEqual([event["type"] for event in self.store.verified_events()], ["drawing.validated"])
        self.assertFalse((self.root / "dispatch" / "DRW-9910" / "dry-run.md").exists())

    def test_registration_at_record_lock_does_not_overwrite_report(self):
        from contextlib import contextmanager
        from unittest.mock import patch

        dry_run = self._api()
        record = dry_run.record_path(self.root, "DRW-9910")
        record.parent.mkdir(parents=True)
        saved = b"previous dry-run report\n"
        record.write_bytes(saved)
        calls = []
        locked = dry_run.Ledger.locked

        @contextmanager
        def register_on_lock(store):
            if store.path == self.store.path:
                self.assertEqual(calls, [("D-dry-race", True)])
                with locked(self.store):
                    self._register(locked=True)
            with locked(store):
                yield

        with patch.object(dry_run.Ledger, "locked", register_on_lock):
            with self.assertRaises(dry_run.DryRunError) as caught:
                dry_run.run(self.root, self._spec("D-dry-race"), at=self.at, runner=self._runner(calls=calls))
        self.assertEqual(caught.exception.code, "E_DRY_RUN_LATE")
        self.assertEqual(record.read_bytes(), saved)
        self.assertEqual([event["type"] for event in self.store.verified_events()], ["drawing.validated"])

    def test_c4(self):
        from dataclasses import replace
        from unittest.mock import patch

        dry_run = self._api()
        for directory in self.protected:
            folder = self.root / directory
            folder.mkdir(exist_ok=True)
            (folder / "tracked.txt").write_text(directory, encoding="utf-8")
        self.store.path.touch()
        before = self._snapshot()
        command = (
            "import json, os; from pathlib import Path; "
            "assert os.environ['CODIST_RUNNER_READONLY'] == '1'; "
            "assert Path('prompt.md').is_file(); "
            f"directories = {self.protected!r}; "
            "assert all((Path(name) / 'tracked.txt').read_text() == name for name in directories); "
            "[(Path(name) / 'runner-write.txt').write_text('runner write') for name in directories]; "
            "print(json.dumps({'gaps': []}))"
        )
        spec = replace(self._spec("D-dry-c4"), command=("{python}", "-c", command))
        with patch.object(self.dispatch, "_command_runner", wraps=self.dispatch._command_runner) as command_runner:
            with self.assertRaises(dry_run.DryRunError) as caught:
                dry_run.run(self.root, spec, at=self.at)
        command_runner.assert_called_once()
        workspace = command_runner.call_args.args[1]
        self.assertEqual(caught.exception.code, "E_DRY_RUN_WROTE_REPO")
        self.assertEqual(self._snapshot(), before)
        self.assertFalse(workspace.is_relative_to(self.root))
        self.assertFalse(workspace.parent.exists())
        for directory in self.protected:
            self.assertIn(f"{directory}/runner-write.txt", caught.exception.detail)
        self.assertEqual(self.store.verified_events(), [])
        self.assertFalse(dry_run.record_path(self.root, "DRW-9910").exists())
        print(f"real_root_hashes_unchanged=True scratch_removed=True {caught.exception}")

    def test_absolute_writes_are_restored(self):
        dry_run = self._api()
        root = self.root.resolve()
        added = root / "src" / "absolute-write.py"
        modified = root / "src" / "original.py"
        deleted = root / "notes" / "deleted.bin"
        modified.parent.mkdir()
        deleted.parent.mkdir()
        original = b"# original\r\n"
        removed = b"\x00\xff"
        modified.write_bytes(original)
        deleted.write_bytes(removed)
        before = self._snapshot()
        report_runner = self._runner()

        def write_real_root(spec, workspace):
            added.write_bytes(b"# added\n")
            modified.write_bytes(b"# changed\n")
            deleted.unlink()
            return report_runner(spec, workspace)

        with self.assertRaises(dry_run.DryRunError) as caught:
            dry_run.run(self.root, self._spec("D-dry-absolute-write"), at=self.at, runner=write_real_root)
        self.assertEqual(caught.exception.code, "E_DRY_RUN_WROTE_REPO")
        for path in (added, modified, deleted):
            self.assertIn(path.relative_to(root).as_posix(), caught.exception.detail)
        self.assertFalse(added.exists())
        self.assertEqual(modified.read_bytes(), original)
        self.assertEqual(deleted.read_bytes(), removed)
        self.assertEqual(self._snapshot(), before)
        self.assertFalse(dry_run.record_path(self.root, "DRW-9910").exists())

    def test_c5(self):
        from unittest.mock import patch

        from codist.drawing_parse import parse_document_bytes
        from codist.drawing_schema import drawing_hash
        from codist.ledger_store import LedgerBusy

        dry_run = self._api()
        (self.root / "worker" / "default.json").unlink()
        for directory in ("src", "tests", "prd", "arch"):
            (self.root / directory).mkdir()
            (self.root / directory / "tracked.txt").write_text(directory, encoding="utf-8")
        with self.store.locked():
            self.assertEqual(self.store.verified_events(), [])
        before = self._snapshot()
        calls, events = [], []
        dispatch_execute = self.dispatch._execute
        write_record = dry_run._write_record

        def observe_dispatch(*args, **kwargs):
            result = dispatch_execute(*args, **kwargs)
            events.extend(kwargs["ledger"].verified_events())
            return result

        def write_under_lock(path, text):
            with self.assertRaises(LedgerBusy):
                with self.store.locked():
                    self.fail("registration obtained the write lock during report publication")
            write_record(path, text)

        with (
            patch.object(self.dispatch, "_execute", side_effect=observe_dispatch) as execute,
            patch.object(dry_run, "_write_record", side_effect=write_under_lock) as write,
        ):
            result = dry_run.run(self.root, self._spec("D-dry-c5"), at=self.at, runner=self._runner(calls=calls))
        execute.assert_called_once()
        self.assertIs(execute.call_args.kwargs["dry_run"], True)
        write.assert_called_once()
        self.assertEqual(calls, [("D-dry-c5", True)])
        self.assertEqual(result, {"status": "dry_run", "record": "dispatch/DRW-9910/dry-run.md",
                                  "review": "not_applicable"})
        record = self.root / result["record"]
        text = record.read_text(encoding="utf-8")
        block, findings = parse_document_bytes(self.drawing.read_bytes())
        self.assertEqual(findings, [])
        digest = drawing_hash(block)
        self.assertIn(f"drawing_hash: {digest}", text)
        self.assertIn(f"at: {self.at}", text)
        self.assertIn("review: not_applicable", text)
        self.assertIn('"title": "dry-run task"', text)
        self.assertIn('"ac_refs": ["AC-169"]', text)
        self.assertIn("1. T01 has no declared evidence", text)
        self.assertEqual([event["type"] for event in events], [
            self.dispatch.REQUESTED, self.dispatch.STARTED, self.dispatch.ENDED,
        ])
        self.assertEqual(events[-1]["payload"]["exit_code"], 0)
        with self.store.locked():
            self.assertEqual(self.store.verified_events(), [])
        self.assertFalse((self.root / "reviews").exists())
        self.assertFalse((self.root / "dispatch-runs").exists())
        saved = record.read_bytes()
        boundaries = [{"task_id": task_id} for task_id in ("T01", "T02")]
        criteria = [{"task_id": "T01", "ac_refs": ["AC-169"]},
                    {"task_id": "T02", "expected": ["fixture check"]}]
        complete = {"gaps": [], "task_boundaries": boundaries, "criteria_map": criteria}
        for output, missing in (
            ({}, "gaps"),
            ({**complete, "task_boundaries": [], "criteria_map": []}, "task_boundaries"),
            ({**complete, "task_boundaries": boundaries[:1]}, "task_boundaries"),
            ({**complete, "criteria_map": []}, "criteria_map"),
            ({**complete, "criteria_map": criteria[:1]}, "criteria_map"),
            ({**complete, "criteria_map": [criteria[0], {"task_id": "T02", "ac_refs": []}]}, "criteria_map"),
        ):
            with self.subTest(output=output):
                with self.assertRaises(dry_run.DryRunError) as caught:
                    dry_run.run(self.root, self._spec("D-dry-c5-invalid"), at=self.at, runner=self._runner(output=output))
                self.assertEqual(caught.exception.code, "E_FIELD_MISSING")
                self.assertIn(missing, caught.exception.detail)
                self.assertEqual(record.read_bytes(), saved)
        dry_run.run(self.root, self._spec("D-dry-c5-complete"), at=self.at, runner=self._runner(output=complete))
        self.assertIn("No gaps reported by the runner.", record.read_text(encoding="utf-8"))
        with self.store.locked():
            self.assertEqual(self.store.verified_events(), [])
        after = self._snapshot()
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        self.assertEqual(changed, [result["record"]])
        print(f"drawing_hash: {digest}\nat: {self.at}\nreview: not_applicable\nchanged={changed!r}\n{text}")


class Teaching(unittest.TestCase):
    NOW = "2026-11-20T12:00:00+08:00"

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(FIXTURES / "p2-debt" / "closed", self.root, dirs_exist_ok=True)
        fixture = ROOT / "tests" / "fixtures" / "worker" / "teaching"
        shutil.copy2(fixture / "docs" / "WORKER.md", self.root / "docs")
        shutil.copytree(fixture / "dispatch" / "RUN10", self.root / "dispatch" / "RUN10")
        # HostReview's read-only snapshots make copy2 preserve DOS read-only bits.
        # These cases mutate the temporary fixture, so restore owner write access.
        for path in (self.root, *self.root.rglob("*")):
            path.chmod(path.stat().st_mode | stat.S_IWRITE)
        self.material_path = self.root / "docs" / "teaching" / "M7.json"
        self.materials = json.loads((fixture / "docs/teaching/M7.json").read_text(encoding="utf-8"))
        plan_path = self.root / "docs" / "plan.milestones.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan.update(milestone="M7", milestones=[{"id": "M7"}],
                    requirement_milestone={"REQ-9901": "M7"})
        plan_path.write_text(json.dumps(plan), encoding="utf-8")

    def _write(self, materials) -> None:
        self.material_path.parent.mkdir(exist_ok=True)
        self.material_path.write_text(json.dumps(materials), encoding="utf-8")

    def _snapshot(self):
        return {path.relative_to(self.root): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file()}

    def _problems(self, milestone="M7", *, now=NOW):
        from codist import teaching

        return {(problem["path"], problem["code"]) for problem in
                teaching.require_increment(milestone, self.materials, root=self.root, now=now)}

    def _check(self, *, now=NOW):
        from codist import closure

        before = self._snapshot()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = closure.check("M7", self.root, as_json=True, now=now)
        self.assertEqual(self._snapshot(), before)
        return code, json.loads(output.getvalue())

    def test_c1(self):
        code, report = self._check()
        self.assertEqual(code, 2, "M7 教学材料缺失时应拒绝收口")
        from codist import teaching

        self.assertEqual(report["gaps"], teaching.closure_gaps(self.root, "M7"))
        self.assertEqual([(gap["subject"], gap["code"]) for gap in report["gaps"]],
                         [("teaching:M7", "E_TEACHING_MISSING")])
        for invalid in ("[", "[]"):
            with self.subTest(invalid=invalid):
                self.material_path.parent.mkdir(exist_ok=True)
                self.material_path.write_text(invalid, encoding="utf-8")
                with self.assertRaises(teaching.TeachingError) as caught:
                    teaching.load_materials(self.root, "M7")
                self.assertEqual(caught.exception.code, "E_TEACHING_MISSING")
        del self.materials["increments"]
        self.assertIn(("/increments", "E_FIELD_MISSING"), self._problems())
        self._write(self.materials)
        self.assertEqual([gap["code"] for gap in teaching.closure_gaps(self.root, "M7")],
                         ["E_FIELD_MISSING"])
        for milestone in ("M1", "M5C", "M6"):
            with self.subTest(milestone=milestone):
                self.assertEqual(self._problems(milestone), set())
                self.assertEqual(teaching.closure_gaps(self.root, milestone), [])

    def test_c2(self):
        increment = self.materials["increments"][0]
        for field, invalid in (("doc", "docs/missing.md"), ("doc", "../outside.md"),
                               ("doc", str(self.root / "docs/WORKER.md")),
                               ("lines", "3-7"), ("lines", "0"), ("lines", "4-3"),
                               ("changed_lines", "7")):
            with self.subTest(field=field, invalid=invalid):
                original = increment[field]
                increment[field] = invalid
                self.assertEqual(self._problems(),
                                 {(f"/increments/0/{field}", "E_FIELD_OUT_OF_RANGE")})
                increment[field] = original
        self.materials["increments"] = []
        self.assertIn(("/increments", "E_FIELD_MISSING"), self._problems())
        self.materials["zero_hits"] = True
        self.assertIn(("/reviewed_lines", "E_FIELD_MISSING"), self._problems())
        self.materials["reviewed_lines"] = [{"doc": "docs/WORKER.md", "lines": "7"}]
        self.assertEqual(self._problems(), {("/reviewed_lines/0/lines", "E_FIELD_OUT_OF_RANGE")})
        self.materials["reviewed_lines"][0]["lines"] = "6"
        self.assertEqual(self._problems(), set())

    def test_c3(self):
        rerun = self.materials["rerun"]
        self.assertEqual(self._problems(), set())
        self.assertEqual(rerun, {
            "run_id": "RUN10", "wall_hits": 3, "baseline": True,
            "record": {"path": "dispatch/RUN10/run.json", "sha256": hashlib.sha256(
                (self.root / "dispatch" / "RUN10" / "run.json").read_bytes(),
            ).hexdigest()},
        })
        print(f"M7 rerun: {rerun!r}")
        self.materials["milestone"] = "M10"
        rerun.update(baseline=False, previous_run="RUN10", previous_hits=12)
        self.assertEqual(self._problems("M10"), {("/rerun/previous_run", "E_FIELD_OUT_OF_RANGE")})
        rerun["previous_run"] = "RUN09"
        self.assertEqual(self._problems("M10"), set())
        for field in ("wall_hits", "previous_hits"):
            for invalid in (-1, True, 1.5):
                with self.subTest(field=field, invalid=invalid):
                    original = rerun[field]
                    rerun[field] = invalid
                    self.assertEqual(self._problems("M10"),
                                     {(f"/rerun/{field}", "E_FIELD_OUT_OF_RANGE")})
                    rerun[field] = original

    def test_c4(self):
        row = self.materials["debt"][0]
        for field in ("owner", "due", "status"):
            with self.subTest(field=field):
                original = row.pop(field)
                self.assertEqual(self._problems(), {(f"/debt/0/{field}", "E_REVIEW_DEBT_SHAPE")})
                row[field] = " "
                self.assertEqual(self._problems(), {(f"/debt/0/{field}", "E_REVIEW_DEBT_SHAPE")})
                row[field] = original
        row["due"] = "2026-02-30"
        self.assertEqual(self._problems(), {("/debt/0/due", "E_FIELD_OUT_OF_RANGE")})
        row["due"] = "2026-12-31"
        for status in ("open", "debt", "argued", "unknown"):
            with self.subTest(status=status):
                row["status"] = status
                self.assertEqual(self._problems(), {("/debt/0/status", "E_FIELD_OUT_OF_RANGE")})
                self.assertEqual(row["status"], status)
                print(f"T-01 {status}: rejected")
        row["status"] = "closed"
        self.assertEqual(self._problems(), set())
        row["status"] = "waived"
        waiver_gap = {("/debt/0/waiver", "E_REVIEW_DEBT_SHAPE")}
        self.assertEqual(self._problems(), waiver_gap)
        waiver = {"authorization": "operator@D-01:accepted", "expires_at": "2026-11-20T04:00:01Z"}
        for invalid in (
            {"expires_at": waiver["expires_at"]},
            {**waiver, "authorization": "worker@D-01:accepted"},
            {**waiver, "expires_at": "invalid"},
            {**waiver, "expires_at": "2026-11-20T12:00:01"},
            {**waiver, "expires_at": "2026-11-19T12:00:00+08:00"},
            {**waiver, "expires_at": "2026-11-20T04:00:00Z"},
        ):
            with self.subTest(waiver=invalid):
                row["waiver"] = invalid
                self.assertEqual(self._problems(), waiver_gap)
        row["waiver"] = waiver
        self.assertEqual(self._problems(now=None), waiver_gap)
        self.assertEqual(self._problems(), set())

    def test_c5(self):
        missing, invalid = "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE"
        prefix = "/rerun/record"
        rerun = self.materials["rerun"]
        ref = rerun["record"].copy()
        record_path = self.root / ref["path"]
        original_bytes = record_path.read_bytes()
        record = json.loads(original_bytes)

        def bind(contents):
            record_path.write_bytes(contents)
            rerun["record"] = {**ref, "sha256": hashlib.sha256(contents).hexdigest()}

        def bind_record(**updates):
            bind(json.dumps({**record, **updates}).encode("utf-8"))

        def evidence_ref(path):
            return {"path": path.relative_to(self.root).as_posix(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

        def reject(path, code=invalid, *, also=()):
            self.assertEqual(self._problems(), {(path, code), *((extra, invalid) for extra in also)})

        self.assertNotIn("status", record["review"])
        self.assertEqual(self._problems(), set())
        for status, rounds, rejected_field in (
            ("completed", 1, None), ("attempted", 2, None), ("not_run", 0, None),
            ("completed", 0, "rounds"), ("attempted", 0, "rounds"), ("not_run", 1, "rounds"),
            ("not_run", True, "rounds"), ("unknown", 1, "status"), ("", 1, "status"), (None, 1, "status"),
        ):
            with self.subTest(status=status, rounds=rounds):
                bind_record(review={**record["review"], "status": status, "rounds": rounds, "p2": 0})
                if rejected_field is None:
                    self.assertEqual(self._problems(), set())
                else:
                    reject(f"{prefix}/review/{rejected_field}")
        bind(original_bytes)
        rerun.pop("record")
        reject(prefix, missing)
        self.assertEqual(self._problems("M6"), set())
        self._write(self.materials)
        exit_code, report = self._check()
        self.assertEqual(exit_code, 2)
        self.assertEqual([(gap["subject"], gap["code"]) for gap in report["gaps"]], [("teaching:M7", missing)])
        self.assertIn(prefix, report["gaps"][0]["detail"])
        rerun["record"] = {**ref, "extra": True}
        reject(prefix)
        for path in (f"/{ref['path']}", "X:run.json", chr(92).join(("dispatch", "RUN10", "run.json")),
                     "dispatch/RUN10/../RUN10/run.json", "dispatch/RUN10/missing.json", "dispatch/RUN10"):
            with self.subTest(path=path):
                rerun["record"] = {**ref, "path": path}
                reject(f"{prefix}/path")
        for digest in ("0" * 64, ref["sha256"].upper(), "0" * 63):
            with self.subTest(digest=digest):
                rerun["record"] = {**ref, "sha256": digest}
                reject(f"{prefix}/sha256")
        for contents in (b"{", b"\xff", b"[]", b'{"schema":1,"schema":2}'):
            with self.subTest(contents=contents):
                bind(contents)
                reject(prefix)
        bind(original_bytes)
        rerun["wall_hits"] += 1
        reject("/rerun/wall_hits")
        rerun["wall_hits"] -= 1

        absent = object()
        for path, value, code in (
            ("schema", "codist/run-baseline@1", invalid), ("schema", absent, invalid),
            ("run_id", "RUN11", invalid), ("gate_calls", 2, invalid), ("gate_calls", True, invalid),
            ("at", "2026-11-20T11:00:00", invalid), ("at", "2026-11-20T04:00:01Z", invalid),
            ("sandbox", "sandbox/run10", invalid), ("sandbox", "..", invalid),
            ("commit", "A" * 40, invalid), ("agent/model", None, invalid),
            ("prefix/ledger_events", 0, invalid), ("first_round/total", 96, invalid),
            ("first_round/codes/not_a_code", 0, invalid), ("first_round/codes/E_CHECKLIST_MISSING", -1, invalid),
            ("outcome", "finished", invalid), ("drawing", absent, missing), ("drawing", None, invalid),
            ("drawing/revision", 0, invalid), ("review", absent, missing), ("review/rounds", 0, invalid),
            ("review/p1", 1, invalid), ("evidence", record["evidence"][:1], invalid),
            ("evidence/0/path", "dispatch/RUN10/missing.txt", invalid),
            ("evidence/0/sha256", "0" * 64, invalid), ("evidence/1", record["evidence"][0], invalid),
            ("evidence/1", {**record["evidence"][0], "path": "dispatch/./RUN10/run/gates.log"}, invalid),
            *((path, True, invalid) for path in (
                "extra", "agent/extra", "prefix/extra", "first_round/extra", "drawing/extra",
                "review/extra", "evidence/0/extra", "baseline", "previous_hits", "previous_run",
            )),
        ):
            with self.subTest(path=path, value=value):
                mutated = copy.deepcopy(record)
                *parents, field = path.split("/")
                parent = mutated
                for key in parents:
                    parent = parent[int(key) if isinstance(parent, list) else key]
                if value is absent:
                    del parent[field]
                else:
                    parent[int(field) if isinstance(parent, list) else field] = value
                bind(json.dumps(mutated).encode("utf-8"))
                suffix = {"gate_calls": "gate_nonzero" if value == 2 else "gate_calls",
                          "evidence/1": "evidence/1/path"}.get(path, path)
                also = ()
                if path == "run_id" or (path == "gate_calls" and value == 2):
                    also = (f"{prefix}/gate_calls",)
                elif path in ("evidence/0/path", "evidence/1"):
                    also = (f"{prefix}/evidence",)
                reject(f"{prefix}/{suffix}", code, also=also)

        for drawing, review_summary in ((None, None), (record["drawing"], record["review"])):
            blocked = {**record, "outcome": "blocked", "drawing": drawing, "review": review_summary}
            bind(json.dumps(blocked).encode("utf-8"))
            self.assertEqual(self._problems(), set())
        bind_record(gate_calls=11)
        reject(f"{prefix}/gate_calls")
        rerun["wall_hits"] = 2
        bind_record(gate_nonzero=2)
        reject(f"{prefix}/gate_nonzero")
        rerun["wall_hits"] = 3

        gates, *other_evidence = record["evidence"]
        log_path = self.root / gates["path"]
        original_log = log_path.read_bytes()
        bind_record(evidence=[*other_evidence, evidence_ref(self.root / "docs/WORKER.md")])
        reject(f"{prefix}/evidence")
        alternate_log = record_path.parent / "GATES.LOG"
        alternate_log.write_bytes(original_log)
        alternate_ref = evidence_ref(alternate_log)
        bind_record(evidence=[alternate_ref, *other_evidence])
        self.assertEqual(self._problems(), set())
        bind_record(evidence=[gates, alternate_ref, *other_evidence])
        reject(f"{prefix}/evidence")

        def bind_log(contents, **updates):
            log_path.write_bytes(contents)
            bind_record(evidence=[evidence_ref(log_path), *other_evidence], **updates)

        with self.subTest(gate_log="counts zero and nonzero calls with codes"):
            rerun["wall_hits"] = 1
            bind_log(b"RUN10 | drawing check | exit=2 | codes=E_DRY_RUN_OPEN\n"
                     b"RUN10 | drawing check | exit=0 | codes= | elapsed_ms=1\n",
                     gate_calls=2, gate_nonzero=1)
            self.assertEqual(self._problems(), set())
            rerun["wall_hits"] = 3

        ignored = (b"RUN10 | ANNOTATION fixture note | exit=9\n"
                   b"RUN9 | another command | exit=9\n"
                   b"RUN9_DIAGNOSTIC | diagnostic | exit=9\n"
                   b"RUN10_DIAGNOSTIC | diagnostic | exit=9\n")
        bind_log(original_log + ignored)
        self.assertEqual(self._problems(), set())
        for encoding in ("utf-8-sig", "gbk"):
            with self.subTest(encoding=encoding):
                text = original_log.decode("ascii").replace("codist.doctor", "codist.doctor 校验", 1)
                bind_log(text.encode(encoding))
                self.assertEqual(self._problems(), set())
        bind_log(ignored)
        reject(f"{prefix}/gate_calls")
        for malformed in (b"RUN10 | xxx\n", b"RUN10 | xxx | exit=-1\n",
                          b"RUN10 |  | exit=0 | codes=\n", b"RUN10 | xxx | exit=0oops | codes=\n"):
            with self.subTest(malformed=malformed):
                bind_log(original_log + malformed)
                reject(f"{prefix}/evidence/0/path")

        bind(original_bytes)
        log_path.write_bytes(original_log + b"changed\n")
        reject(f"{prefix}/evidence/0/sha256")
        log_path.write_bytes(original_log)

        with self.subTest(path="root-external symlink"), tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary) / "outside.json"
            outside.write_bytes(original_bytes)
            link = record_path.with_name("external.json")
            try:
                link.symlink_to(outside)
            except NotImplementedError:
                self.skipTest("symlink unavailable")
            except OSError as exc:
                if getattr(exc, "winerror", None) in (5, 50, 1314):
                    self.skipTest("symlink unavailable")
                raise
            rerun["record"] = {**ref, "path": link.relative_to(self.root).as_posix()}
            reject(f"{prefix}/path")

    def test_baseline_without_previous_run(self):
        self.assertTrue(self.materials["rerun"]["baseline"])
        self.assertNotIn("previous_run", self.materials["rerun"])
        self.assertNotIn("previous_hits", self.materials["rerun"])
        self.assertEqual(self._problems(), set())

    def test_comparison_requires_previous_run_and_hits(self):
        self.materials["milestone"] = "M8"
        self.materials["rerun"]["baseline"] = False
        self.assertEqual(self._problems("M8"), {
            ("/rerun/previous_run", "E_FIELD_MISSING"),
            ("/rerun/previous_hits", "E_FIELD_MISSING"),
        })
        self.materials["rerun"]["baseline"] = True
        self.assertIn(("/rerun/baseline", "E_FIELD_OUT_OF_RANGE"), self._problems("M8"))

    def test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged(self):
        self.materials["debt"][0]["status"] = "open"
        self._write(self.materials)
        code, rejected = self._check()
        self.assertEqual(code, 2)
        self.assertEqual([(gap["level"], gap["subject"], gap["code"]) for gap in rejected["gaps"]],
                         [("L1", "teaching:M7", "E_FIELD_OUT_OF_RANGE")])
        self.assertIn(rejected["gaps"][0], rejected["findings"])
        self.materials["debt"][0].update(status="waived", waiver={
            "authorization": "operator@D-01:accepted", "expires_at": "2026-11-20T04:00:01Z",
        })
        self._write(self.materials)
        code, accepted = self._check()
        self.assertEqual(code, 0)
        self.assertEqual(accepted["gaps"], [])
        self.assertFalse(any(item["subject"] == "teaching:M7" for item in accepted["findings"]))
        self.assertTrue(accepted["evidence"])
        for field in ("evidence", "digest", "content_digest"):
            self.assertEqual(accepted[field], rejected[field])
        code, expired = self._check(now="2026-11-20T12:00:02+08:00")
        self.assertEqual(code, 2)
        self.assertEqual([(gap["level"], gap["subject"], gap["code"]) for gap in expired["gaps"]],
                         [("L1", "teaching:M7", "E_REVIEW_DEBT_SHAPE")])


class Regression(unittest.TestCase):
    modules = ("channel_probe", "submit", "activation", "dry_run", "teaching")
    module_line = "worker 模块：channel_probe submit activation dry_run teaching"

    def _skills(self, root):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doctor.main(["--skills", "--root", str(root)])
        return code, out.getvalue(), err.getvalue()

    def _copy_skills_with_arch(self, root):
        for name in ("skills", "worker"):
            shutil.copytree(ROOT / name, root / name)
        arch_path = root / "arch" / "ARCH-0001.md"
        arch_path.parent.mkdir()
        shutil.copyfile(ROOT / "arch" / arch_path.name, arch_path)
        return arch_path

    def test_doctor_checks_arch_module_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            arch_path = self._copy_skills_with_arch(root)

            report = doctor.check_skills(root)
            self.assertEqual(report.findings, [])
            self.assertEqual(report.worker_modules, self.modules)
            code, out, err = self._skills(root)
            self.assertEqual((code, err), (0, ""))
            self.assertIn(self.module_line, out.splitlines())

            arch_path.unlink()
            self.assertFalse((root / "src").exists())
            self.assertEqual(doctor.check_skills(root).findings, [])

    def test_c1(self):
        from codist import arch_schema

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            arch_path = self._copy_skills_with_arch(root)
            text = arch_path.read_text(encoding="utf-8")
            block, findings = arch_schema.parse(text)
            self.assertEqual(findings, [])
            missing = "submit"
            missing_path = f"src/codist/{missing}.py"
            block["modules"] = [row for row in block["modules"] if row["id"] != missing]
            updated = arch_schema.BLOCK.sub(
                lambda match: match[0].replace(match[1], json.dumps(block, ensure_ascii=False)), text, count=1,
            )
            arch_path.write_text(updated, encoding="utf-8")

            report = doctor.check_skills(root)
            self.assertEqual(report.worker_modules, tuple(name for name in self.modules if name != missing))
            self.assertEqual(len(report.findings), 1)
            finding = report.findings[0]
            self.assertEqual((finding["code"], finding["path"]), ("E_DOCTOR_MISSING", missing_path))
            self.assertIn("ARCH-0001 modules", finding["message"])
            self.assertIn(missing, finding["message"])
            code, out, err = self._skills(root)
            self.assertEqual((code, out), (2, ""))
            self.assertIn(f"E_DOCTOR_MISSING: {missing_path}", err)

    def test_doctor_requires_arch_in_source_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            arch_path = self._copy_skills_with_arch(root)
            shutil.copytree(ROOT / "src" / "codist", root / "src" / "codist",
                            ignore=shutil.ignore_patterns("__pycache__"))
            self.assertEqual(doctor.check_skills(root).findings, [])

            arch_path.unlink()
            report = doctor.check_skills(root)
            self.assertEqual(len(report.findings), 1)
            finding = report.findings[0]
            self.assertEqual((finding["code"], finding["path"]), ("E_DOCTOR_MISSING", "arch/ARCH-0001.md"))
            self.assertIn("无法核对 5 个 worker 模块", finding["message"])

    def test_doctor_rejects_missing_module_in_source_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._copy_skills_with_arch(root)
            shutil.copytree(ROOT / "src" / "codist", root / "src" / "codist",
                            ignore=shutil.ignore_patterns("__pycache__"))
            (root / "src" / "codist" / "submit.py").unlink()

            code, out, err = self._skills(root)
        self.assertEqual((code, out), (2, ""))
        error_lines = err.splitlines()
        self.assertEqual(len(error_lines), 1, err)
        prefix = "E_DOCTOR_MISSING: src/codist/submit.py "
        self.assertTrue(error_lines[0].startswith(prefix), err)
        self.assertIn("submit", error_lines[0][len(prefix):])

    def test_doctor_rejects_module_without_import_spec(self):
        from importlib.util import find_spec
        from unittest.mock import patch

        def without_teaching(name):
            return None if name == "codist.teaching" else find_spec(name)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._copy_skills_with_arch(root)
            with patch("importlib.util.find_spec", side_effect=without_teaching):
                code, out, err = self._skills(root)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("E_DOCTOR_MISSING: src/codist/teaching.py worker 模块 teaching 不可导入", err)

    def test_activation_shape_and_capability_at_append(self):
        from codist.ledger_core import EVENT_TYPES, CapabilityError, PayloadSchemaError, allowed_roles
        from codist.ledger_store import Ledger

        event_type = "drawing.activated"
        self.assertIn(event_type, EVENT_TYPES)
        self.assertEqual(allowed_roles(event_type), frozenset({"supervisor"}))
        supervisor = {"role": "supervisor", "id": "test-supervisor"}
        worker = {"role": "worker", "id": "test-worker"}
        drawing = {"id": "DRW-0001", "rev": 1}
        obj = {"kind": "drawing", "id": drawing["id"]}
        with tempfile.TemporaryDirectory() as directory:
            store = Ledger(directory)
            activation = store.append(event_type, supervisor, obj, {"drawing": drawing})
            self.assertEqual(activation["payload"], {"drawing": drawing})
            before = store.path.read_bytes()
            for payload in ({}, {"drawing": {"id": drawing["id"]}}, {"drawing": {"rev": 1}}):
                with self.subTest(payload=payload):
                    with self.assertRaises(PayloadSchemaError) as rejected:
                        store.append(event_type, supervisor, obj, payload)
                    self.assertEqual(rejected.exception.code, "E_LEDGER_SCHEMA")
                    self.assertEqual(store.path.read_bytes(), before)

            with self.assertRaises(CapabilityError) as rejected:
                store.append(event_type, worker, obj, {"drawing": drawing})
            self.assertEqual(rejected.exception.code, "E_CAPABILITY")
            events = store.verified_events()
            self.assertEqual([event["type"] for event in events], [event_type, "capability.denied"])
            self.assertEqual(events[0], activation)
            self.assertEqual(events[1]["payload"]["attempted_type"], event_type)
            self.assertEqual(events[1]["payload"]["actor_role"], "worker")

    def test_deferred_stays_supervisor_only(self):
        from codist.ledger_core import EVENT_TYPES, allowed_roles

        self.assertIn("dispatch.deferred", EVENT_TYPES)
        self.assertEqual(allowed_roles("dispatch.deferred"), frozenset({"supervisor"}))

    def test_activation_ledger_verify_rejects_missing_rev(self):
        from datetime import datetime

        from codist import ledger_core
        from codist.ledger_store import Ledger
        ledger = importlib.import_module("codist.ledger")

        fixture = ROOT / "tests" / "fixtures" / "m7" / "events-bad"
        events = Ledger(fixture).events()
        self.assertEqual(ledger_core.envelope_report(events)["event_count"], 1)
        self.assertIsNotNone(datetime.fromisoformat(events[0]["at"]).utcoffset())
        with self.assertRaises(ledger_core.PayloadSchemaError):
            ledger_core.verify_chain(events)

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ledger.main(["verify", "--schema", "--root", str(fixture)])
        self.assertEqual(code, 2)
        output = out.getvalue() + err.getvalue()
        self.assertIn("E_LEDGER_SCHEMA", output)
        self.assertIn("drawing.activated.drawing 必须包含且仅包含 id 和 rev", output)
        self.assertNotIn("E_SEGMENT_TAMPERED", output)

    def test_historical_waiver_ledger_passes_schema_without_writes(self):
        from codist.ledger_store import Ledger
        ledger = importlib.import_module("codist.ledger")

        fixture = ROOT / "tests" / "fixtures" / "audit" / "waived"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "waived"
            shutil.copytree(fixture, root)

            def ledger_bytes():
                return {path.relative_to(root): path.read_bytes()
                        for path in (root / "ledger").rglob("*") if path.is_file()}

            before = ledger_bytes()
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = ledger.main(["verify", "--schema", "--root", str(root)])
            self.assertEqual((code, err.getvalue()), (0, ""))
            self.assertIn("/ 2 事件", out.getvalue())
            self.assertEqual({event["type"] for event in Ledger(root).events()}, {"grant.recorded", "review.waived"})
            self.assertEqual(ledger_bytes(), before)


class L1BudgetContract(unittest.TestCase):
    """L1 <= 1 KiB budget compaction with full forbidden/goal preserved in Authority."""

    AT = "2026-11-26T00:00:00Z"

    def _seed_workspace(self, root: Path, *, drawing: dict, prd: dict, arch: dict,
                        task_id: str, extra_ambiguous: int = 0) -> None:
        from codist import arch_snapshot, prd_registry
        from codist.canonical import content_hash, prd_hash
        from codist.drawing_arch_pin import arch_hash
        from codist.drawing_schema import drawing_hash
        from codist.ledger_store import Ledger

        def write_doc(rel: str, fence: str, block: dict) -> Path:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"```{fence}\n{json.dumps(block, ensure_ascii=False)}\n```\n", encoding="utf-8")
            return path

        home = root / "isolated-home"
        home.mkdir(parents=True, exist_ok=True)
        (home / "agents.json").write_text(json.dumps({
            "defaults": [{"channel": "fake", "provider": "offline", "model": "fixture",
                          "effort": "high", "timeout_s": 1, "priority": 1}],
            "max_self_review_rounds": 3,
        }), encoding="utf-8")

        store = Ledger(root)

        def add(ev_type: str, payload: dict, obj_kind: str, obj_id: str, *, role: str = "supervisor", rev: int = 1):
            actor = {"role": role, "id": "offline"}
            obj = {"kind": obj_kind, "id": obj_id, "rev": rev}
            if ev_type in REGISTRATION_EVENTS:
                return fixture_append(store, ev_type, actor, obj, payload, at=self.AT)
            return store.append(ev_type, actor, obj, payload, at=self.AT)

        p_hash = prd_hash(prd)
        p_rev = prd["revision"]
        p_pin = {"id": prd["prd_id"], "rev": p_rev, "hash": p_hash}
        write_doc(f"prd/{prd['prd_id']}.md", "codist-prd", prd)
        prd_registry.artifact_path(root, prd).write_bytes(prd_registry.artifact_bytes(prd, p_hash, "d" * 64))
        add("prd.registered", {
            "prd_id": prd["prd_id"], "revision": p_rev, "prd_hash": p_hash, "digest": "d" * 64,
            "title": prd["title"], "req_count": len(prd["requirements"]), "ac_count": len(prd["acceptance"]),
            "confirmed_by": "operator", "confirmed_at": self.AT,
        }, "prd", prd["prd_id"], role="validator", rev=p_rev)

        a_hash = arch_hash(arch)
        a_rev = arch["revision"]
        a_pin = {"id": arch["arch_id"], "rev": a_rev, "hash": a_hash}
        write_doc(f"arch/{arch['arch_id']}.md", "codist-arch", arch)
        snap = arch_snapshot.snapshot_path(root, arch["arch_id"], a_rev)
        snap.parent.mkdir(parents=True, exist_ok=True)
        snap.write_bytes((root / f"arch/{arch['arch_id']}.md").read_bytes())
        add("arch.registered", {
            "arch_id": arch["arch_id"], "revision": a_rev, "arch_hash": a_hash, "prd": p_pin,
        }, "arch", arch["arch_id"], role="validator", rev=a_rev)

        plan = {"prd": p_pin, "arch": a_pin, "milestones": [{"id": drawing["milestone"]}],
                "requirement_milestone": {r["req_id"]: drawing["milestone"] for r in prd["requirements"]}}
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
        add("milestones.confirmed", {
            "prd_id": prd["prd_id"], "prd_rev": p_rev, "arch": a_pin, "plan_digest": content_hash(plan),
            "requirement_count": len(prd["requirements"]), "milestone_count": 1,
        }, "milestone", "PLAN", role="validator")

        drw_id, drw_rev = drawing["drawing_id"], drawing["revision"]
        write_doc(f"drawings/{drw_id}.md", "codist-drawing", drawing)
        add("drawing.validated", {
            "drawing_id": drw_id, "revision": drw_rev, "prd": drawing["prd"],
            "drawing_hash": drawing_hash(drawing), "json_hash": "c" * 64,
            "milestone": drawing["milestone"], "task_ids": [t["task_id"] for t in drawing["tasks"]],
        }, "drawing", drw_id, role="validator", rev=drw_rev)
        add("drawing.activated", {"drawing": {"id": drw_id, "rev": drw_rev}}, "drawing", drw_id, rev=drw_rev)
        for idx in range(extra_ambiguous):
            add("review.requested", {"review_id": f"R-amb-{idx}", "dispatch_id": "legacy",
                                     "package": {}, "channels": [], "rubric": "code", "checklist": {}},
                "review", f"R-amb-{idx}")
        add("task.activated", {"task_id": task_id, "drawing_id": drw_id}, "task", f"{drw_id}/{task_id}", rev=drw_rev)

    def _minimal_blocks(self, *, forbidden: list[str], title: str, extra_tasks: list[dict] | None = None):
        from codist.canonical import prd_hash
        from codist.drawing_arch_pin import arch_hash

        prd = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1,
               "title": "Minimal PRD", "goal": "L1 budget test", "confirmation": {"by": "operator"},
               "requirements": [{"req_id": "REQ-01", "statement": "Req 1", "acceptance": ["AC-01"]}],
               "acceptance": [{"ac_id": "AC-01", "criterion": "Crit 1"}]}
        prd_pin = {"id": "PRD-0001", "rev": 1, "hash": prd_hash(prd)}
        arch = {"schema": "codist/arch@4", "arch_id": "ARCH-0001", "revision": 1,
                "title": "Minimal ARCH", "confirmation": {"by": "operator"},
                "modules": [{"id": "thing", "component": "svc", "layer": "service"}],
                "layers": [{"id": "service", "definition": "service layer"}],
                "components": [{"id": "svc", "constraints": ["keep small"]}]}
        a_hash = arch_hash(arch)
        tasks = [{
            "task_id": "T01", "title": title, "kind": "build",
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "declarations": {"created": [{"path": "src/thing.py"}], "authority_of": ["thing#run"]},
        }, *(extra_tasks or [])]
        drawing = {
            "schema": "codist/drawing@7", "drawing_id": "DRW-0099", "revision": 1,
            "milestone": "M9", "prd": prd_pin, "confirmation": {"by": "supervisor", "at": self.AT},
            "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": a_hash},
                             "modules": [{"id": "thing", "path_prefix": "src/thing.py", "layer": "service"}]},
            "tasks": tasks, "forbidden": forbidden,
        }
        return prd, arch, drawing

    def test_large_forbidden_compacts_l1_and_keeps_authority_and_hard_gate(self) -> None:
        import os
        from datetime import datetime, timezone
        from codist import ledger_view, worker
        from codist.canonical import content_hash
        from codist.worker_prompt import WorkerError

        now = datetime(2026, 11, 26, 8, 0, 0, tzinfo=timezone.utc)
        forbidden = [f"src/codist/protected_module_{idx:02d}.py" for idx in range(25)]
        title = "校验超长禁写集在 L1 压缩后仍完整保留于 Authority 提示词段"
        prd, arch, drawing = self._minimal_blocks(forbidden=forbidden, title=title)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            self._seed_workspace(root, drawing=drawing, prd=prd, arch=arch, task_id="T01", extra_ambiguous=2)
            with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                l1_raw = ledger_view.build_tier(root, 1, now=now)
                self.assertLessEqual(len(l1_raw), 1024)
                l1 = json.loads(l1_raw)
                expected_sorted = sorted(set(forbidden))
                self.assertEqual(l1["forbidden"], {"count": len(expected_sorted), "sha256": content_hash(expected_sorted)})
                self.assertEqual(l1["current_task"]["id"], "T01")
                self.assertEqual(l1["current_task"]["state"], "current")
                # Cacheless replay produces byte-for-byte identical compacted L1.
                (root / "ledger" / "HEAD.json").unlink()
                self.assertEqual(ledger_view.build_tier(root, 1, now=now), l1_raw)

                prepared = worker.prepare(root, lambda: now, dispatch_id="D-L1-01", run_id="run-l1-01")
                self.assertEqual(prepared.l1_bytes, len(l1_raw))
                self.assertLessEqual(prepared.l1_bytes, 1024)
                sections = {line.partition(": ")[0]: json.loads(line.partition(": ")[2])
                            for line in prepared.prompt.splitlines()
                            if line.partition(": ")[0] in ("L1", "Authority")}
                self.assertEqual(sections["Authority"]["forbidden"], expected_sorted)
                self.assertEqual(sections["Authority"]["current_task"]["title"], title)
                for path in expected_sorted:
                    self.assertIn(path, prepared.prompt)
                for token in (title, "DRW-0099", "T01", "PRD-0001", "ARCH-0001", "M9"):
                    self.assertIn(token, prepared.prompt)

                # Tampered L1 forbidden summary (wrong count/hash AND valid-hash wrong-type count) is rejected.
                valid_sha = content_hash(expected_sorted)
                for bad_forbidden in (
                    {"count": 1, "sha256": "0" * 64},
                    {"count": float(len(expected_sorted)), "sha256": valid_sha},
                    {"count": len(expected_sorted), "sha256": valid_sha, "extra": 1},
                ):
                    tampered = json.dumps(l1 | {"forbidden": bad_forbidden}).encode("utf-8")
                    with patch.object(ledger_view, "build_tier", side_effect=[tampered, None]):
                        with self.assertRaises(WorkerError) as bad:
                            worker.prepare(root, lambda: now, dispatch_id="D-BAD", run_id="run-bad")
                        self.assertEqual(bad.exception.code, "BLOCK_WORKER_CONTEXT")

                # Hard 1 KiB guard in worker._prepare remains strictly enforced.
                with patch.object(ledger_view, "build_tier", return_value=b"x" * 1025):
                    with self.assertRaises(WorkerError) as oversized:
                        worker.prepare(root, lambda: now, dispatch_id="D-BIG", run_id="run-big")
                    self.assertEqual(oversized.exception.code, "BLOCK_WORKER_CONTEXT")

    def test_bool_count_and_concurrent_l1_l2_snapshot_drift_rejected(self) -> None:
        import os
        from datetime import datetime, timezone
        from codist import ledger_view, worker
        from codist.canonical import content_hash
        from codist.ledger_store import Ledger
        from codist.worker_prompt import WorkerError

        now = datetime(2026, 11, 26, 8, 0, 0, tzinfo=timezone.utc)
        prd, arch, drawing = self._minimal_blocks(forbidden=["ledger/**"], title="Single forbidden entry")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            self._seed_workspace(root, drawing=drawing, prd=prd, arch=arch, task_id="T01")
            with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                l1 = json.loads(ledger_view.build_tier(root, 1, now=now))
                valid_sha = content_hash(["ledger/**"])
                # Python True == 1 must NOT pass strict int check even with valid sha256.
                bool_summary = json.dumps(l1 | {"forbidden": {"count": True, "sha256": valid_sha}}).encode("utf-8")
                with patch.object(ledger_view, "build_tier", side_effect=[bool_summary, None]):
                    with self.assertRaises(WorkerError) as bad_bool:
                        worker.prepare(root, lambda: now, dispatch_id="D-BOOL", run_id="run-bool")
                    self.assertEqual(bad_bool.exception.code, "BLOCK_WORKER_CONTEXT")

                # Appending a ledger event (at <= stamp) between build_tier(1) and build_tier(2) must fail closed.
                real_build = ledger_view.build_tier

                def racy_build(base, tier, *, now, stage=None):
                    if tier == 2:
                        Ledger(root).append("note.recorded", {"role": "worker", "id": "offline"},
                                            {"kind": "note", "id": "N-race"},
                                            {"note_id": "N-race", "kind": "risk", "affects_current": True, "text": "race"},
                                            at=self.AT)
                    return real_build(base, tier, now=now, stage=stage)

                with patch.object(ledger_view, "build_tier", side_effect=racy_build):
                    with self.assertRaises(WorkerError) as raced:
                        worker.prepare(root, lambda: now, dispatch_id="D-RACE", run_id="run-race")
                    self.assertEqual(raced.exception.code, "BLOCK_WORKER_CONTEXT")
                    self.assertIn("ledger changed", str(raced.exception))

        # Switching active task between collect_facts and build_tier(1) must report BLOCK_WORKER_CONTEXT (not ROUTE_MISMATCH).
        extra = [{"task_id": "T02", "title": "Second task", "kind": "build",
                  "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {}}]
        prd2, arch2, drw2 = self._minimal_blocks(forbidden=["ledger/**"], title="First task", extra_tasks=extra)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            self._seed_workspace(root, drawing=drw2, prd=prd2, arch=arch2, task_id="T01")
            with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                real_build = ledger_view.build_tier

                def switch_before_l1(base, tier, *, now, stage=None):
                    if tier == 1:
                        Ledger(root).append("task.activated", {"role": "supervisor", "id": "offline"},
                                            {"kind": "task", "id": "DRW-0099/T02", "rev": 1},
                                            {"task_id": "T02", "drawing_id": "DRW-0099"}, at=self.AT)
                    return real_build(base, tier, now=now, stage=stage)

                with patch.object(ledger_view, "build_tier", side_effect=switch_before_l1):
                    with self.assertRaises(WorkerError) as switched:
                        worker.prepare(root, lambda: now, dispatch_id="D-SWITCH", run_id="run-switch")
                    self.assertEqual(switched.exception.code, "BLOCK_WORKER_CONTEXT")
                    self.assertIn("ledger changed", str(switched.exception))

    def test_extreme_goal_and_deferred_compaction_fits_l1_without_bloating_small_forbidden(self) -> None:
        import os
        from datetime import datetime, timezone
        from codist import ledger_view, worker
        from codist.canonical import content_hash
        from codist.ledger_store import Ledger
        from codist.worker_prompt import WorkerError

        now = datetime(2026, 11, 26, 8, 0, 0, tzinfo=timezone.utc)
        long_title = "超长任务目标" + "说明" * 180
        extra_tasks = [
            {"task_id": f"T{i:02d}", "title": f"Deferred {i}", "kind": "build",
             "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {}}
            for i in range(2, 9)
        ]
        prd, arch, drawing = self._minimal_blocks(forbidden=["ledger/**"], title=long_title, extra_tasks=extra_tasks)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            self._seed_workspace(root, drawing=drawing, prd=prd, arch=arch, task_id="T01")
            store = Ledger(root)
            for idx in range(2, 7):
                store.append("task.skipped", {"role": "supervisor", "id": "offline"},
                             {"kind": "task", "id": f"DRW-0099/T{idx:02d}", "rev": 1},
                             {"task_id": f"T{idx:02d}", "kind": "deferred", "resume_after": "T07",
                              "reason": "wait", "capability_ref": "offline"}, at=self.AT)
            store.append("task.accepted", {"role": "supervisor", "id": "offline"},
                         {"kind": "task", "id": "DRW-0099/T07", "rev": 1},
                         {"task_id": "T07", "drawing_id": "DRW-0099"}, at=self.AT)
            with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                l1_raw = ledger_view.build_tier(root, 1, now=now)
                l2_raw = ledger_view.build_tier(root, 2, now=now)
                self.assertLessEqual(len(l1_raw), 1024)
                l1, l2 = json.loads(l1_raw), json.loads(l2_raw)
                # Small forbidden list is NOT bloated into a 90-byte hash summary.
                self.assertEqual(l1["forbidden"], ["ledger/**"])
                self.assertNotIn("goal", l1["current_task"])
                expected_tasks = [f"{h['drawing_id']}/{h['task_id']}" for h in l2["deferred"]]
                self.assertEqual(sorted(expected_tasks), [f"DRW-0099/T{i:02d}" for i in range(2, 7)])
                self.assertEqual(l1["deferred"], {"sha256": content_hash(l2["deferred"]), "tasks": expected_tasks})
                prepared = worker.prepare(root, lambda: now, dispatch_id="D-EXT", run_id="run-ext")
                self.assertIn(long_title, prepared.prompt)
                self.assertIn("ledger/**", prepared.prompt)
                # Mismatched L1/L2 deferred summary, type-coerced inline list, and malformed L2 entry must all raise BLOCK_WORKER_CONTEXT.
                bad_l1 = json.dumps(l1 | {"deferred": {"sha256": "0" * 64, "tasks": expected_tasks}}).encode("utf-8")
                with patch.object(ledger_view, "build_tier", side_effect=[bad_l1, l2_raw]):
                    with self.assertRaises(WorkerError) as bad_def:
                        worker.prepare(root, lambda: now, dispatch_id="D-DEF", run_id="run-def")
                    self.assertEqual(bad_def.exception.code, "BLOCK_WORKER_CONTEXT")
                single_hint = l2["deferred"][0]
                l2_one = json.dumps({"deferred": [single_hint]}).encode("utf-8")
                for bad_rev in (True, 1.0):
                    coerced_l1 = json.dumps(l1 | {"deferred": [single_hint | {"revision": bad_rev}]}).encode("utf-8")
                    with patch.object(ledger_view, "build_tier", side_effect=[coerced_l1, l2_one]):
                        with self.assertRaises(WorkerError) as coerced:
                            worker.prepare(root, lambda: now, dispatch_id="D-COERCE", run_id="run-coerce")
                        self.assertEqual(coerced.exception.code, "BLOCK_WORKER_CONTEXT")
                malformed_l2 = json.dumps({"deferred": [{"drawing_id": "DRW-0099"}]}).encode("utf-8")
                with patch.object(ledger_view, "build_tier", side_effect=[l1_raw, malformed_l2]):
                    with self.assertRaises(WorkerError) as bad_shape:
                        worker.prepare(root, lambda: now, dispatch_id="D-SHAPE", run_id="run-shape")
                    self.assertEqual(bad_shape.exception.code, "BLOCK_WORKER_CONTEXT")

    def test_m9_all_16_tasks_fit_l1_and_prepare_cleanly(self) -> None:
        import os
        from datetime import datetime, timezone
        from codist import arch_schema, arch_snapshot, drawing_parse, ledger_view, worker
        from codist.canonical import canonical_bytes, prd_hash

        now = datetime(2026, 11, 26, 8, 0, 0, tzinfo=timezone.utc)
        checked = 0
        for drw_id in ("DRW-0027", "DRW-0028", "DRW-0029", "DRW-0030"):
            drawing, findings = drawing_parse.parse_document((ROOT / "drawings" / f"{drw_id}.md").read_text(encoding="utf-8"))
            self.assertEqual(findings, [], drw_id)
            prd_pin = drawing["prd"]
            prd_snap = ROOT / "prd" / f"{prd_pin['id']}.rev{prd_pin['rev']}.json"
            prd_block = json.loads(prd_snap.read_bytes())["machine"]
            self.assertEqual(prd_hash(prd_block), prd_pin["hash"], drw_id)
            arch_pin = drawing["architecture"]["arch"]
            arch_text = arch_snapshot.body_for(ROOT, arch_pin["arch_id"], arch_pin["revision"])
            self.assertIsNotNone(arch_text, drw_id)
            arch_block, arch_findings = arch_schema.parse(arch_text)
            self.assertEqual(arch_findings, [], drw_id)
            expected_forbidden = sorted(set(drawing.get("forbidden", ())))
            for task in drawing["tasks"]:
                tid = task["task_id"]
                checked += 1
                with self.subTest(drawing=drw_id, task=tid), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory).resolve()
                    self._seed_workspace(root, drawing=drawing, prd=prd_block, arch=arch_block,
                                         task_id=tid, extra_ambiguous=2)
                    for kind in ("modified", "created"):
                        for entry in task.get("declarations", {}).get(kind, ()):
                            path = root / (entry if isinstance(entry, str) else entry["path"])
                            path.parent.mkdir(parents=True, exist_ok=True)
                            path.write_text("", encoding="utf-8")
                    with patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}):
                        l1_raw = ledger_view.build_tier(root, 1, now=now)
                        self.assertLessEqual(len(l1_raw), 1024, f"{drw_id}/{tid} L1={len(l1_raw)}")
                        prepared = worker.prepare(root, lambda: now, dispatch_id=f"D-{drw_id}-{tid}", run_id=f"r-{tid}")
                        self.assertEqual(prepared.l1_bytes, len(l1_raw))
                        sections = {line.partition(": ")[0]: json.loads(line.partition(": ")[2])
                                    for line in prepared.prompt.splitlines()
                                    if line.partition(": ")[0] in ("L1", "Authority")}
                        expected_drawing = {"id": drw_id, "rev": drawing["revision"]}
                        expected_pins = {"prd": prd_pin, "arch": arch_pin}
                        self.assertEqual(canonical_bytes(sections["L1"]["active_drawing"]), canonical_bytes(expected_drawing))
                        self.assertEqual(canonical_bytes(sections["L1"]["milestone"]), canonical_bytes(drawing["milestone"]))
                        self.assertEqual(canonical_bytes(sections["L1"]["pins"]), canonical_bytes(expected_pins))
                        self.assertEqual(canonical_bytes(sections["L1"]["current_task"]["id"]), canonical_bytes(tid))
                        self.assertEqual(canonical_bytes(sections["L1"]["current_task"]["state"]), canonical_bytes("current"))
                        self.assertEqual(canonical_bytes(sections["Authority"]["current_task"]["task_id"]), canonical_bytes(tid))
                        self.assertEqual(canonical_bytes(sections["Authority"]["current_task"]["title"]), canonical_bytes(task["title"]))
                        self.assertEqual(canonical_bytes(sections["Authority"]["forbidden"]), canonical_bytes(expected_forbidden))
                        for path in expected_forbidden:
                            self.assertIn(path, prepared.prompt)
        # Negative type-coercion check: canonical_bytes distinguishes int from bool/float (1 vs True, 40 vs 40.0).
        self.assertNotEqual(canonical_bytes({"id": "DRW-0027", "rev": True}), canonical_bytes({"id": "DRW-0027", "rev": 1}))
        self.assertNotEqual(canonical_bytes({"rev": 40.0}), canonical_bytes({"rev": 40}))
        self.assertEqual(checked, 16)


