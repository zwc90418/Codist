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
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import doctor, review, review_schema

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "review"
REUSE_CONFIG = ROOT / "tests" / "fixtures" / "review-channel" / "reuse-config"
CHANNEL_ARTIFACT = "tests/fixtures/review-channel/drawing.md"
DRAWING_ARTIFACT = "tests/fixtures/review/drawing/DRW-9901.md"
READONLY_ARTIFACT = "tests/fixtures/review/readonly/PRD-9901.md"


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
            code, _out, err = _call([
                "run", "--type", "code", "--artifact", CHANNEL_ARTIFACT,
                "--root", str(root),
            ])
            self.assertEqual(code, 0, err)
            reports = sorted((root / "reviews").glob("*.report.md"))
            self.assertEqual(len(reports), 1, reports)
            text = reports[0].read_text(encoding="utf-8")
            self.assertIn("```" + review_schema.SCHEMA, text)
            machine = text.split("```" + review_schema.SCHEMA, 1)[1]
            machine = machine.split("```", 1)[0]
            document = json.loads(machine)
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
