"""DRW-0016/T05 / REQ-114 后半句 / AC-138 c4（B4）：PRD 新版本注册核锚点单调基线。

判据来自图纸 T05 的 D-01：``prd register`` 走的是**注册门**，所以锚点单调基线必须接在
这条链上——历史锚点不得消失、判定不得降级、判不了即拒。每条反例只改一个事实：

1. 绿路径：基线 = 当前判定 → 注册成功并落事件与产物；
2. 删锚点（基线里有、正文与账本里没了）→ 拒；
3. 判定降级（``prd`` → ``out_of_scope``）→ 拒并写明降级；
4. 基线缺失 / 不可读 → 拒（fail-closed，不静默跳过）；
5. 已注册版本的**重放**不受后来的基线变化影响（ratchet）；
6. 没有 ``reqdiscuss/`` 的项目不受影响（未采用不是问题）。

拒绝必须无副作用：不写事件、不写 ``REGISTRY.json``、不写注册产物。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd
from codist.canonical import prd_digest
from codist.ledger_store import Ledger
from codist.sources import check_baseline

from tests.support import sample_markdown, signed_sample

ANCHOR = "demo/sample#01"
SECOND = "demo/sample#02"
COVERAGE_SCHEMA = "codist/source-coverage@1"
BASELINE_SCHEMA = "codist/anchors-baseline@1"
ONE_ANCHOR_COVERAGE = {ANCHOR: {"title": "背景", "verdict": "prd", "target": "REQ-01"}}
ONE_ANCHOR_BASELINE = {ANCHOR: {"verdict": "prd", "target": "REQ-01"}}


def prd_block(*, revision: int = 1, refs: tuple[str, ...] = (ANCHOR,)) -> dict:
    """只留 REQ-01 / AC-01 的最小可注册 PRD：``refs`` 决定它回指哪些锚点。"""
    block = signed_sample()
    block["revision"] = revision
    block["requirements"] = [
        item for item in block["requirements"] if item["req_id"] == "REQ-01"
    ]
    block["requirements"][0]["source_refs"] = list(refs)
    block["requirements"][0]["acceptance"] = ["AC-01"]
    block["acceptance"] = [
        item for item in block["acceptance"] if item["ac_id"] == "AC-01"
    ]
    block["confirmation"]["digest"] = prd_digest(
        block["requirements"], block["acceptance"]
    )
    block["confirmation"]["projection"] = {
        "requirements": block["requirements"],
        "acceptance": block["acceptance"],
    }
    return block


def codes(findings: list[dict[str, str]]) -> list[str]:
    return sorted({item["code"] for item in findings})


class RegistrationRoot:
    """临时根：PRD 正文 + ``reqdiscuss/demo`` + 可选锚点基线。"""

    def __init__(self, root: Path) -> None:
        self.root = root

    def write_prd(self, block: dict) -> Path:
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        return path

    def write_discussion(self, *, titles: list[str], coverage: dict) -> None:
        directory = self.root / "reqdiscuss" / "demo"
        directory.mkdir(parents=True, exist_ok=True)
        text = "# 样例需求记录\n\n" + "".join(
            f"## {title}\n\n该章节的正文。\n\n" for title in titles
        )
        (directory / "sample.md").write_text(text, encoding="utf-8", newline="\n")
        (directory / "coverage.json").write_text(
            json.dumps(
                {"schema": COVERAGE_SCHEMA, "anchors": coverage},
                ensure_ascii=False, indent=2,
            )
            + "\n",
            encoding="utf-8", newline="\n",
        )

    def write_baseline(self, anchors: dict) -> Path:
        path = self.root / "docs" / "anchors.baseline.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"schema": BASELINE_SCHEMA, "anchors": anchors},
                       ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8", newline="\n",
        )
        return path

    def register(self, path: Path) -> dict:
        return prd.register_file(path, root=self.root, today=date(2026, 11, 19))

    def events(self, event_type: str = "prd.registered") -> list[dict]:
        ledger = Ledger(self.root)
        if not ledger.path.is_file():
            return []
        return [event for event in ledger.events() if event.get("type") == event_type]

    def side_effects(self) -> list[str]:
        """拒绝时不许留下的文件（标签只用于断言失败时的可读性）。"""
        targets = {
            "prd/REGISTRY.json": self.root / "prd" / "REGISTRY.json",
            "ledger 当前段": Ledger(self.root).path,
        }
        return [label for label, path in sorted(targets.items()) if path.exists()]


class RegistrationBaselineTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = RegistrationRoot(Path(self._tmp.name))

    def test_green_registration_passes(self) -> None:
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        self.repo.write_baseline(ONE_ANCHOR_BASELINE)
        path = self.repo.write_prd(prd_block())
        result = self.repo.register(path)
        self.assertTrue(result["ok"], result.get("findings"))
        self.assertEqual(result["revision"], 1)
        self.assertEqual(len(self.repo.events()), 1)
        self.assertTrue((self.repo.root / "prd" / "PRD-0001.rev1.json").is_file())
        self.assertTrue((self.repo.root / "prd" / "REGISTRY.json").is_file())

    def test_second_revision_with_an_unchanged_baseline_passes(self) -> None:
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        self.repo.write_baseline(ONE_ANCHOR_BASELINE)
        self.assertTrue(self.repo.register(self.repo.write_prd(prd_block()))["ok"])
        second = prd_block(revision=2)
        second["goal"] = "第二版换一句目标，锚点不动"
        path = self.repo.write_prd(second)
        result = self.repo.register(path)
        self.assertTrue(result["ok"], result.get("findings"))
        self.assertEqual([event["payload"]["revision"] for event in self.repo.events()],
                         [1, 2])

    def test_dropped_anchor_is_refused(self) -> None:
        # 基线里有 SECOND，正文与账本里已经没有了：不写 retired[] 就是删锚点。
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        self.repo.write_baseline({
            ANCHOR: {"verdict": "prd", "target": "REQ-01"},
            SECOND: {"verdict": "prd", "target": "REQ-01"},
        })
        path = self.repo.write_prd(prd_block())
        result = self.repo.register(path)
        self.assertFalse(result["ok"])
        self.assertEqual(codes(result["findings"]), ["E_ANCHOR_MISSING"])
        message = result["findings"][0]["message"]
        self.assertIn(SECOND, message)
        self.assertIn("基线", message)
        self.assertEqual(self.repo.side_effects(), [], "拒绝不得留下事件或产物")

    def test_verdict_downgrade_is_refused(self) -> None:
        # ANCHOR 的判定从 prd 降级为 out_of_scope（正文还在、理由也写了）：仍然拒。
        self.repo.write_discussion(
            titles=["背景", "讨论结论"],
            coverage={
                ANCHOR: {"title": "背景", "verdict": "out_of_scope", "reason": "改主意了"},
                SECOND: {"title": "讨论结论", "verdict": "prd", "target": "REQ-01"},
            },
        )
        self.repo.write_baseline({
            ANCHOR: {"verdict": "prd", "target": "REQ-01"},
            SECOND: {"verdict": "prd", "target": "REQ-01"},
        })
        path = self.repo.write_prd(prd_block(refs=(SECOND,)))
        result = self.repo.register(path)
        self.assertFalse(result["ok"])
        self.assertEqual(codes(result["findings"]), ["E_ANCHOR_MISSING"])
        message = result["findings"][0]["message"]
        self.assertIn("降级", message)
        self.assertIn(ANCHOR, message)
        self.assertIn("out_of_scope", message)
        self.assertEqual(self.repo.side_effects(), [])

    def test_missing_baseline_is_refused(self) -> None:
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        path = self.repo.write_prd(prd_block())
        result = self.repo.register(path)
        self.assertFalse(result["ok"])
        self.assertEqual(codes(result["findings"]), ["E_ANCHOR_MISSING"])
        self.assertIn("判不了", result["findings"][0]["message"])
        self.assertIn("baseline --write", result["findings"][0]["message"])
        self.assertEqual(self.repo.side_effects(), [])

    def test_unreadable_baseline_is_refused(self) -> None:
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        path = self.repo.root / "docs" / "anchors.baseline.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{oops", encoding="utf-8")
        result = self.repo.register(self.repo.write_prd(prd_block()))
        self.assertFalse(result["ok"])
        self.assertEqual(codes(result["findings"]), ["E_ANCHOR_MISSING"])
        self.assertIn("不可读", result["findings"][0]["message"])
        self.assertEqual(self.repo.side_effects(), [])

    def test_wrong_baseline_schema_is_refused(self) -> None:
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        path = self.repo.write_baseline(ONE_ANCHOR_BASELINE)
        path.write_text(
            json.dumps({"schema": "codist/anchors-baseline@0",
                        "anchors": ONE_ANCHOR_BASELINE}),
            encoding="utf-8",
        )
        result = self.repo.register(self.repo.write_prd(prd_block()))
        self.assertFalse(result["ok"])
        self.assertEqual(codes(result["findings"]), ["E_ANCHOR_MISSING"])
        self.assertIn("不可读", result["findings"][0]["message"])

    def test_registered_replay_is_not_blocked_by_a_later_baseline(self) -> None:
        """已注册的同一版重放不受账本后改影响：否则补索引就永远补不回来。"""
        self.repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
        self.repo.write_baseline(ONE_ANCHOR_BASELINE)
        path = self.repo.write_prd(prd_block())
        self.assertTrue(self.repo.register(path)["ok"])
        # 基线事后多了一条锚点（当前正文里没有）：新版本会被拒，重放不会。
        self.repo.write_baseline({
            ANCHOR: {"verdict": "prd", "target": "REQ-01"},
            SECOND: {"verdict": "prd", "target": "REQ-01"},
        })
        again = self.repo.register(path)
        self.assertTrue(again["ok"], again.get("findings"))
        self.assertTrue(again["already"])
        self.assertEqual(len(self.repo.events()), 1)

    def test_project_without_reqdiscuss_is_not_gated(self) -> None:
        path = self.repo.write_prd(prd_block())
        result = self.repo.register(path)
        self.assertTrue(result["ok"], result.get("findings"))
        self.assertFalse((self.repo.root / "reqdiscuss").exists())


class BaselineAuthorityTest(unittest.TestCase):
    """注册门与 ``sources check --prd`` 读同一个 ``check_baseline``，结论不许分叉。"""

    def test_same_judgement_as_the_sources_gate(self) -> None:
        anchors = [{"id": ANCHOR}]
        self.assertEqual(
            check_baseline(ONE_ANCHOR_BASELINE, anchors, ONE_ANCHOR_COVERAGE), [])
        downgraded = {ANCHOR: {"title": "背景", "verdict": "out_of_scope",
                               "reason": "改主意了"}}
        findings = check_baseline(ONE_ANCHOR_BASELINE, anchors, downgraded)
        self.assertEqual(codes(findings), ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
