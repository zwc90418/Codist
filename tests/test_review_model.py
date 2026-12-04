"""``review_model#target_revision`` 按图内声明定位目标版本（RUN9-P2-04）。

三类判据（与 ``dispatch/RUN9/codex-r1.md`` 的维护者最小修法逐条对应）：

1. rev1 工作稿声明 ``revision: 1`` → 目标 1 / baseline（不再被推成 rev2/delta）；
2. 最新注册 rev1、工作稿声明 ``revision: 2`` → 目标 2 / delta；
3. 已注册 rev1 被改内容后仍声明 rev1 → 拒绝（不许静默当成下一版）。

所有夹具都在 ``tempfile`` 里生成，不读写真实仓库的注册表/账本。
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from codist import doctor, review_model
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger

from tests.support import ROOT
from tests.registration_support import fixture_append

_HEX = "a" * 64


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _write_json(path: Path, data: object) -> None:
    _write_text(path, json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def _drawing_doc(block: dict) -> str:
    return (
        "# 夹具图纸\n\n正文只解释。\n\n```codist-drawing\n"
        + json.dumps(block, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n```\n"
    )


def _temp_root(case: unittest.TestCase) -> Path:
    temporary = tempfile.TemporaryDirectory()
    case.addCleanup(temporary.cleanup)
    root = Path(temporary.name) / "repo"
    root.mkdir()
    return root


class TargetRevisionFromDeclaration(unittest.TestCase):
    """目标版本先看工作稿声明；读不到才回落，冲突必须拒。"""

    def test_c1_rev1_work_draft_targets_rev1_baseline(self) -> None:
        """c1：rev1 工作稿 → target 1 / baseline（不是最新已注册 + 1）。"""
        root = _temp_root(self)
        _write_text(
            root / "drawings" / "DRW-0001.md",
            _drawing_doc({
                "schema": "codist/drawing@7",
                "drawing_id": "DRW-0001",
                "revision": 1,
            }),
        )
        artifact = "drawings/DRW-0001.md"
        self.assertEqual(review_model.target_revision(root, "drawing", artifact), 1)
        self.assertEqual(review_model.previous_revisions(root, "drawing", artifact), [])
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["revision"], 1)
        self.assertEqual(machine["revision_source"], "declared")
        self.assertEqual(machine["declared_revision"], 1)
        self.assertEqual(machine["mode"], "baseline")
        self.assertEqual(machine["previous_revisions"], [])
        self.assertEqual(machine["evidence"]["revision_source"], "declared")

    def test_c2_rev2_candidate_targets_rev2_delta(self) -> None:
        """c2：最新注册 rev1、工作稿声明 rev2 → target 2 / delta（上一版=[1]）。"""
        root = _temp_root(self)
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": _HEX,
            }],
        })
        _write_text(
            root / "drawings" / "DRW-0001.md",
            _drawing_doc({
                "schema": "codist/drawing@7",
                "drawing_id": "DRW-0001",
                "revision": 2,
            }),
        )
        artifact = "drawings/DRW-0001.md"
        self.assertEqual(review_model.target_revision(root, "drawing", artifact), 2)
        self.assertEqual(review_model.previous_revisions(root, "drawing", artifact), [1])
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["revision"], 2)
        self.assertEqual(machine["revision_source"], "declared")
        self.assertEqual(machine["mode"], "delta")
        self.assertEqual(machine["previous_revisions"], [1])

    def test_c3_registered_rev1_rewritten_is_rejected(self) -> None:
        """c3：已注册 rev1 内容被改、仍声明 rev1 → 拒（不许静默当 rev2）。"""
        root = _temp_root(self)
        snapshot = (
            json.dumps({"drawing_hash": _HEX}, sort_keys=True) + "\n"
        ).encode("utf-8")
        _write_text(root / "drawings" / "DRW-0001.rev1.json", snapshot.decode("utf-8"))
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": _HEX,
            }],
        })
        fixture_append(Ledger(root),
            "drawing.validated",
            {"role": "validator", "id": "tests"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {
                "drawing_id": "DRW-0001",
                "revision": 1,
                "drawing_hash": _HEX,
                "json_hash": hashlib.sha256(snapshot).hexdigest(),
                "prd": {"id": "PRD-0001", "rev": 1, "hash": "b" * 64},
                "task_ids": ["T01"],
                "milestone": "M1",
            },
            at="2026-11-16T10:00:00+08:00",
        )
        # 声明 rev1，但内容是已注册版本的改动副本（哈希必然不同于 _HEX）。
        _write_text(
            root / "drawings" / "DRW-0001.md",
            _drawing_doc({
                "schema": "codist/drawing@7",
                "drawing_id": "DRW-0001",
                "revision": 1,
                "title": "改过内容但仍声明 rev1",
            }),
        )
        artifact = "drawings/DRW-0001.md"
        for call in (
            lambda: review_model.target_revision(root, "drawing", artifact),
            lambda: review_model.previous_revisions(root, "drawing", artifact),
            lambda: review_model.axes(root, "drawing", artifact),
        ):
            with self.subTest(call=call):
                with self.assertRaises(review_model.AxisError) as caught:
                    call()
                self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")
                self.assertIn("改动副本", caught.exception.detail)
                self.assertIn("升 revision", caught.exception.detail)
        problems = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": "baseline", "stage": "无架构",
        })
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_REVIEW_RECORD_STALE")

    def test_c4_fallback_marks_its_source(self) -> None:
        """c4：读不到声明才回落「最新已注册 + 1」，并在 axes 里标出来源。"""
        root = _temp_root(self)
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": _HEX,
            }],
        })
        artifact = "drawings/DRW-0001.md"  # 工作稿不存在：声明不可读
        self.assertEqual(review_model.target_revision(root, "drawing", artifact), 2)
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["revision"], 2)
        self.assertEqual(machine["revision_source"], "fallback-next")
        self.assertIsNone(machine["declared_revision"])
        self.assertEqual(machine["previous_revisions"], [1])
        self.assertEqual(machine["mode"], "delta")


    def test_c5_registered_rev1_unchanged_stays_baseline(self) -> None:
        """c5：已注册 rev1 与工作稿同内容 → target 1 / baseline，报告 rev=1。

        该分支能区分旧算法（旧算法会把已注册 rev1 推到 rev2），并防止修复变成
        “已注册工作稿一律拒绝”。
        """
        root = _temp_root(self)
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-0001",
            "revision": 1,
        }
        _write_text(root / "drawings" / "DRW-0001.md", _drawing_doc(block))
        digest = drawing_hash(block)
        snapshot = (
            json.dumps({
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": digest,
            }, sort_keys=True) + "\n"
        )
        snapshot_bytes = snapshot.encode("utf-8")
        _write_text(root / "drawings" / "DRW-0001.rev1.json", snapshot)
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": digest,
            }],
        })
        fixture_append(Ledger(root),
            "drawing.validated",
            {"role": "validator", "id": "tests"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {
                "drawing_id": "DRW-0001",
                "revision": 1,
                "drawing_hash": digest,
                "json_hash": hashlib.sha256(snapshot_bytes).hexdigest(),
                "prd": {"id": "PRD-0001", "rev": 1, "hash": "b" * 64},
                "task_ids": ["T01"],
                "milestone": "M1",
            },
            at="2026-11-16T10:00:00+08:00",
        )
        artifact = "drawings/DRW-0001.md"
        self.assertEqual(review_model.target_revision(root, "drawing", artifact), 1)
        self.assertEqual(review_model.previous_revisions(root, "drawing", artifact), [])
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["revision"], 1)
        self.assertEqual(machine["revision_source"], "declared")
        self.assertEqual(machine["mode"], "baseline")

        from codist import drawing_parse
        block, problems = drawing_parse.parse_document((root / artifact).read_text(encoding="utf-8"))
        self.assertFalse(problems)
        candidate = review_model.candidate_axes(root, "drawing", artifact, block=block)
        # 已注册且字节未变的 rev1 仍是首版，没有更早的版本可作 delta 前驱，故保持 baseline。
        self.assertEqual(candidate["revision"], 1)
        self.assertEqual(candidate["revision_source"], "declared")
        self.assertEqual(candidate["mode"], "baseline")


class DeclarationPerKind(unittest.TestCase):
    """PRD / ARCH 也按各自机器块的 id + revision 定位（不只 drawing）。"""

    def test_prd_and_arch_declarations(self) -> None:
        with self.subTest(kind="prd"):
            root = _temp_root(self)
            _write_json(root / "prd" / "REGISTRY.json", {
                "schema": "codist/prd-registry@1",
                "entries": [{
                    "prd_id": "PRD-0001", "revision": 1, "prd_hash": _HEX,
                }],
            })
            _write_text(
                root / "prd" / "PRD-0001.md",
                "# 夹具 PRD\n\n```codist-prd\n"
                + json.dumps({
                    "prd_id": "PRD-0001", "revision": 2,
                }, ensure_ascii=False)
                + "\n```\n",
            )
            artifact = "prd/PRD-0001.md"
            self.assertEqual(review_model.target_revision(root, "prd", artifact), 2)
            self.assertEqual(review_model.previous_revisions(root, "prd", artifact), [1])
            self.assertEqual(review_model.axes(root, "prd", artifact)["revision_source"],
                             "declared")

        with self.subTest(kind="arch"):
            root = _temp_root(self)
            _write_json(root / "arch" / "REGISTRY.json", {
                "schema": "codist/arch-registry@1",
                "archs": [{
                    "arch_id": "ARCH-0001", "revision": 1, "arch_hash": _HEX,
                }],
            })
            _write_text(
                root / "arch" / "ARCH-0001.md",
                "# 夹具 ARCH\n\n```codist-arch\n"
                + json.dumps({
                    "arch_id": "ARCH-0001", "revision": 2,
                }, ensure_ascii=False)
                + "\n```\n",
            )
            artifact = "arch/ARCH-0001.md"
            self.assertEqual(review_model.target_revision(root, "arch", artifact), 2)
            self.assertEqual(review_model.previous_revisions(root, "arch", artifact), [1])
            self.assertEqual(review_model.axes(root, "arch", artifact)["revision_source"],
                             "declared")


class FlowSkillContract(unittest.TestCase):
    """`codist-flow` 是遗留的全链教程，不在 REQ-30 的五片 slice 清单里。

    五片的行数/契约-body 判据由 ``doctor.check_skills`` 对 ``SKILL_SLICES`` 判；本类
    单独锁 flow 自己的两条要求：出现“一次只加载一片”、每条 ``{python} -m codist.*``
    命令都能被真实 parser 接受。这样它不再靠“doctor 不扫描”而漏检。
    """

    def _text(self) -> str:
        return (ROOT / "skills" / "codist-flow" / "SKILL.md").read_text(encoding="utf-8")

    def test_c1_flow_is_legacy_not_a_slice(self) -> None:
        self.assertNotIn("codist-flow", {name for name, _ in doctor.SKILL_SLICES})

    def test_c2_flow_says_one_slice_at_a_time(self) -> None:
        self.assertIn(doctor.ONE_SLICE_PHRASE, self._text())

    def test_c3_every_flow_command_is_a_real_entry(self) -> None:
        references = doctor.skill_commands(self._text())
        self.assertGreaterEqual(len(references), 5)
        for reference in references:
            with self.subTest(line=reference.line):
                self.assertEqual(doctor._command_problem(reference), "")

    def test_c4_flow_does_not_copy_contract_bodies(self) -> None:
        self.assertEqual(doctor._contract_offenders(self._text()), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
