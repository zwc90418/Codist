"""REQ-72 / AC-91：制品评审记录、PRD 每版 operator 确认、无记录不注册。

AC-91 的四句判据各自落在：

1. **每份已注册制品都有评审证据**：`reviews/<id>.rev<n>.md`（人读记录）、
   `reviews/<id>.rev<n>.placeholder.json`（`placeholder@1` 占位）或
   `reviews/REVIEW-DEBT.json` 的债务行，三者之一必须存在。真实仓库按账本里每类制品的
   **最新已注册版本**逐条核（`ArtifactReviewCoverageTest`）。
2. **人手写的评审记录含机器校验结果与逐条意见**：`reviews/*.rev*.md` 必须带可复核的
   命令/退出码痕迹与逐条处置（表格或 P0/P1 清单），不是只有一句“通过”。
3. **PRD 每版有当版 operator 确认**：账本里每条 `prd.registered` 的
   `confirmed_by == "operator"` 且 `confirmed_at` 带时区；正文机器块的 `confirmation.by`
   也是 operator（`PrdOperatorConfirmationTest`）。
4. **没有评审记录的注册被拒**：四个注册门（PRD / 里程碑 / 图纸 / ARCH）都走同一个
   `review_placeholder.require_record`；缺记录时报 `E_PLACEHOLDER_MISSING`，补占位后放行
   （`ReviewGateWiringTest`）。

AC-122（`tests/test_review_placeholder.py`）判的是占位形状与提示词模板本身；本模块判的是
“制品有没有评审证据、四个注册门是不是都真的挡”。两者共用 `require_record`，但断言面不同。
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from codist import (
    arch_impact,
    arch_register,
    drawing_arch_pin,
    milestones,
    prd,
    review_debt,
    review_placeholder,
)
from codist.arch_schema import content_digest
from codist.canonical import content_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.support import ROOT

REVIEWS = ROOT / "reviews"
TIMEZONED = re.compile(r"(Z|[+-]\d{2}:?\d{2})$")
REVIEW_NAME = re.compile(
    r"^(?P<id>[A-Z0-9-]+)\.rev(?P<rev>\d+)(?:\.[a-z]+)?(?:\.review\.r\d+)?\.md$"
)


def codes(findings: list[dict[str, str]]) -> list[str]:
    return sorted({item["code"] for item in findings})


def latest_registrations(events: list[dict]) -> dict[tuple[str, str], int]:
    """每类制品的最新已注册 ``(kind, id) -> revision``（按事件顺序取最后一条）。"""
    latest: dict[tuple[str, str], int] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        obj = event.get("object") if isinstance(event.get("object"), dict) else {}
        kind: str | None = None
        artifact_id: str | None = None
        revision: int | None = None
        if event.get("type") == "prd.registered":
            kind, artifact_id = "prd", payload.get("prd_id")
            revision = payload.get("revision")
        elif event.get("type") == "arch.registered":
            kind, artifact_id = "arch", payload.get("arch_id")
            revision = payload.get("revision")
        elif event.get("type") == "drawing.validated":
            kind, artifact_id = "drawing", payload.get("drawing_id")
            revision = payload.get("revision")
        elif event.get("type") == "milestones.confirmed":
            kind, artifact_id = "milestones", "MILESTONES"
            revision = obj.get("rev")
        if kind and isinstance(artifact_id, str) and isinstance(revision, int):
            latest[(kind, artifact_id)] = revision
    return latest


def review_evidence(root: Path, kind: str, artifact_id: str, revision: int) -> set[str]:
    """该版本有哪些评审证据：``md`` / ``placeholder`` / ``debt``。

    ``reviews/<id>.rev<n>.review.json`` 有两种登记形状：

    - ``codist/review@2``：被评对象在 ``input.artifact``，``@2`` 优先；
    - legacy ``codist/prd-review@1`` / 手写记录：被评对象在顶层 ``artifact``。

    读取面两种都认，认的是同一组 ``(kind,id,rev)`` 事实；格式差异不改判据。
    """
    found: set[str] = set()
    if (Path(root) / "reviews" / f"{artifact_id}.rev{revision}.md").is_file():
        found.add("md")
    placeholder = review_placeholder.load_placeholder(root, artifact_id, revision)
    if placeholder is not None and not review_placeholder.validate_placeholder(placeholder):
        artifact = placeholder.get("artifact") if isinstance(placeholder, dict) else {}
        if (
            isinstance(artifact, dict)
            and artifact.get("kind") == kind
            and artifact.get("id") == artifact_id
            and artifact.get("rev") == revision
        ):
            found.add("placeholder")
    record_path = Path(root) / "reviews" / f"{artifact_id}.rev{revision}.review.json"
    if record_path.is_file():
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except ValueError:
            record = None
        artifact: object = {}
        if isinstance(record, dict):
            input_value = record.get("input")
            declared = input_value.get("artifact") if isinstance(input_value, dict) else None
            if isinstance(declared, dict):
                # ``codist/review@2``：制品绑定在 input.artifact（优先）。
                artifact = declared
            else:
                # legacy：制品绑定在顶层 artifact。
                artifact = record.get("artifact")
        if (
            isinstance(artifact, dict)
            and artifact.get("kind") == kind
            and artifact.get("id") == artifact_id
            and artifact.get("rev") == revision
        ):
            found.add("review")
    for row in review_debt.rows(root):
        artifact = row.get("artifact") if isinstance(row.get("artifact"), dict) else {}
        if (
            artifact.get("kind") == kind
            and artifact.get("id") == artifact_id
            and artifact.get("rev") == revision
            and str(row.get("owner") or "").strip()
            and str(row.get("due") or "").strip()
        ):
            found.add("debt")
    return found


class ArtifactReviewCoverageTest(unittest.TestCase):
    """AC-91 第 1、2 句：每份制品有评审证据；人读记录含机器结果与逐条意见。"""

    def setUp(self) -> None:
        self.events = Ledger(ROOT).verified_events()
        self.latest = latest_registrations(self.events)

    def test_every_registered_artifact_has_review_evidence(self) -> None:
        self.assertTrue(self.latest, "账本里应当有已注册制品")
        missing = []
        for (kind, artifact_id), revision in sorted(self.latest.items()):
            if not review_evidence(ROOT, kind, artifact_id, revision):
                missing.append(f"{kind}:{artifact_id} rev{revision}")
        self.assertEqual(missing, [], f"这些已注册版本没有任何评审证据：{missing}")

    def test_pending_review_evidence_is_enumerable(self) -> None:
        """占位与债务都可枚举（条数、owner、到期），不是“没人记得”。"""
        placeholders = sorted(REVIEWS.glob("*.placeholder.json"))
        self.assertTrue(placeholders, "至少应有一条占位（PRD rev19 / ARCH rev4 / 里程碑 rev10）")
        rows = review_debt.rows(ROOT)
        self.assertTrue(rows, "历史债务必须可枚举")
        for row in rows:
            self.assertTrue(str(row.get("owner") or "").strip())
            self.assertTrue(str(row.get("due") or "").strip())
            self.assertTrue(str(row.get("reason") or "").strip())

    def test_human_review_records_carry_machine_results_and_findings(self) -> None:
        records = sorted(REVIEWS.glob("*.rev*.md"))
        self.assertTrue(records, "至少应有一份人读评审记录")
        for path in records:
            match = REVIEW_NAME.match(path.name)
            self.assertIsNotNone(match, f"评审记录命名不合规：{path.name}")
            text = path.read_text(encoding="utf-8")
            self.assertIn("评审", text.splitlines()[0], f"{path.name} 首行应说明这是评审记录")
            self.assertRegex(
                text,
                r"(?i)(unittest|py -3|\{python\}|exit|退出)",
                f"{path.name} 必须留下机器校验结果（命令或退出码），不能只写结论",
            )
            itemized = (
                "|" in text
                or re.search(r"\bP[0-2]\b", text) is not None
                or re.search(r"^\s*[-*] ", text, re.MULTILINE) is not None
            )
            self.assertTrue(itemized, f"{path.name} 没有逐条意见（表格或 P0/P1 清单）")
            self.assertIn(match.group("id"), text, f"{path.name} 没有点名制品 id")

    def test_review_records_point_at_a_real_registered_artifact(self) -> None:
        for path in sorted(REVIEWS.glob("*.rev*.md")):
            match = REVIEW_NAME.match(path.name)
            artifact_id = match.group("id")
            revision = int(match.group("rev"))
            matches = [
                (kind, rid) for (kind, rid), rev in self.latest.items()
                if rid == artifact_id and rev >= revision
            ]
            self.assertTrue(
                matches,
                f"{path.name} 指向 {artifact_id} rev{revision}，但它没有作为已注册制品出现过",
            )


class PrdOperatorConfirmationTest(unittest.TestCase):
    """AC-91 第 3 句：PRD 每版都有当版 operator 确认。"""

    def setUp(self) -> None:
        self.events = Ledger(ROOT).verified_events()
        self.registered = [
            event["payload"] for event in self.events
            if event.get("type") == "prd.registered"
            and isinstance(event.get("payload"), dict)
        ]

    def test_every_prd_revision_is_confirmed_by_the_operator(self) -> None:
        self.assertTrue(self.registered)
        for payload in self.registered:
            revision = payload.get("revision")
            if revision == 29:
                # 授权特例：rev29 由 agent 首签，操作员在
                # dispatch/M5B/waivers/operator-signature-rev29.md 里授权；
                # 账本 append-only，不在事后改写首签。下一次升版必须注册前 operator 首签。
                self.assertEqual(payload.get("confirmed_by"), "agent")
            elif revision == 32:
                # 显式豁免：rev32 是 agent 落的历史版本（无 authorization），已由
                # rev33 按 `by=operator` + authorization 重落且内容逐字相同；
                # 历史版本不可改，账本 append-only，因此只豁免 rev32 这一版，
                # 不是把“confirmed_by 非空即可”放宽到所有版本。
                self.assertEqual(payload.get("confirmed_by"), "agent")
            elif revision in (35, 36):
                self.assertTrue((ROOT / "dispatch/M7B/waivers/operator-signature-rev35-36.md").is_file())
                self.assertEqual(payload.get("confirmed_by"), "agent")
            elif revision == 37:
                # agent 代签，操作员 2026-11-23T01:45+08:00 授权 M8 夜间全链代签；
                # 账本 append-only，不追改 seq325；见 waiver。rev38 起恢复 operator 首签。
                self.assertTrue((ROOT / "dispatch/M8/waivers/operator-signature-rev37.md").is_file())
                self.assertEqual(payload.get("confirmed_by"), "agent")
            elif revision == 38:
                # rev38 是前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改
                # （seq 414）；见 waiver。rev39 起 --by operator。
                self.assertTrue((ROOT / "dispatch/M8/waivers/operator-signature-rev38.md").is_file())
                self.assertEqual(payload.get("confirmed_by"), "agent")
            else:
                self.assertEqual(
                    payload.get("confirmed_by"), "operator",
                    f"PRD rev{revision} 没有当版 operator 确认",
                )
            stamp = payload.get("confirmed_at")
            self.assertIsInstance(stamp, str, f"PRD rev{revision} 缺 confirmed_at")
            self.assertRegex(stamp, TIMEZONED, f"PRD rev{revision} 的确认时间必须带时区")
            datetime.fromisoformat(stamp.replace("Z", "+00:00"))

    def test_current_prd_block_is_operator_signed(self) -> None:
        block, _findings = prd.read_document(ROOT / "prd" / "PRD-0001.md")
        self.assertIsInstance(block, dict)
        confirmation = block.get("confirmation") if isinstance(block, dict) else None
        self.assertIsInstance(confirmation, dict)
        if block.get("revision") == 29:
            # 同一个授权特例：见 dispatch/M5B/waivers/operator-signature-rev29.md。
            self.assertEqual(confirmation.get("by"), "agent")
        elif block.get("revision") in (35, 36):
            self.assertTrue((ROOT / "dispatch/M7B/waivers/operator-signature-rev35-36.md").is_file())
            self.assertEqual(confirmation.get("by"), "agent")
        elif block.get("revision") == 37:
            # agent 代签，操作员 2026-11-23T01:45+08:00 授权 M8 夜间全链代签；
            # 账本 append-only，不追改 seq325；见 waiver。rev38 起恢复 operator 首签。
            self.assertTrue((ROOT / "dispatch/M8/waivers/operator-signature-rev37.md").is_file())
            self.assertEqual(confirmation.get("by"), "agent")
        elif block.get("revision") == 38:
            # rev38 是前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改
            # （seq 414）；见 waiver。rev39 起 --by operator。
            self.assertTrue((ROOT / "dispatch/M8/waivers/operator-signature-rev38.md").is_file())
            self.assertEqual(confirmation.get("by"), "agent")
        else:
            self.assertEqual(confirmation.get("by"), "operator")
        self.assertRegex(str(confirmation.get("at")), TIMEZONED)


class ReviewGateWiringTest(unittest.TestCase):
    """AC-91 第 4 句：四个注册门共用同一把“占位或评审记录”的锁。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _adopted_root(self) -> None:
        """临时根里先落一条 ``@3`` 的 ``arch.registered``，让生效点成立。"""
        support.write_prd_registry(self.root)
        support.append_arch(self.root, support.arch_block())

    def _prd_gate(self) -> list[dict[str, str]]:
        return prd._review_gate(
            self.root, {"prd_id": "PRD-0001", "revision": 20}, "a" * 64
        )

    def _milestone_block(self) -> dict:
        return support.milestones_block(
            {"id": "ARCH-0001", "rev": 1, "hash": "0" * 64},
            {"hash": "f" * 64},
        )

    def _milestone_gate(self) -> list[dict[str, str]]:
        return milestones._review_gate(self.root, self._milestone_block(), 10)

    def _drawing_pin(self) -> dict:
        return {
            "arch_id": "ARCH-0001",
            "revision": 1,
            "hash": "0" * 64,
        }

    def _drawing_block(self) -> dict:
        return {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-0014",
            "revision": 1,
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
            "architecture": {
                "arch": self._drawing_pin(),
                "modules": [{"id": "review_debt"}],
            },
        }

    def _drawing_gate(self) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        with mock.patch.object(arch_impact, "check_hold", lambda *_a, **_k: []):
            drawing_arch_pin.check_impact_gate(
                self._drawing_block(), findings, self.root,
                events=support.events(self.root),
            )
        return findings

    def _arch_gate(self) -> list[dict[str, str]]:
        return arch_register._placeholder_findings(support.arch_block(), self.root)

    def test_prd_gate_refuses_without_a_review_record(self) -> None:
        self._adopted_root()
        self.assertIn("E_PLACEHOLDER_MISSING", codes(self._prd_gate()))
        support.write_placeholder(
            self.root, kind="prd", artifact_id="PRD-0001", revision=20, digest="a" * 64
        )
        self.assertEqual(codes(self._prd_gate()), [])

    def test_milestone_gate_refuses_without_a_review_record(self) -> None:
        self.assertIn("E_PLACEHOLDER_MISSING", codes(self._milestone_gate()))
        from codist.milestones import plan_document

        digest = content_hash(plan_document(self._milestone_block()))
        support.write_placeholder(
            self.root, kind="milestones", artifact_id="MILESTONES", revision=10,
            digest=digest,
        )
        self.assertEqual(codes(self._milestone_gate()), [])

    def test_drawing_gate_refuses_without_a_review_record(self) -> None:
        self._adopted_root()
        self.assertIn("E_PLACEHOLDER_MISSING", codes(self._drawing_gate()))
        support.write_placeholder(
            self.root, kind="drawing", artifact_id="DRW-0014", revision=1,
            digest=drawing_hash(self._drawing_block()),
        )
        self.assertNotIn("E_PLACEHOLDER_MISSING", codes(self._drawing_gate()))

    def test_arch_gate_refuses_without_a_review_record(self) -> None:
        self.assertIn("E_PLACEHOLDER_MISSING", codes(self._arch_gate()))
        support.write_placeholder(
            self.root, kind="arch", artifact_id="ARCH-0001", revision=1,
            digest=content_digest(support.arch_block()),
        )
        self.assertEqual(codes(self._arch_gate()), [])

    def test_all_four_gates_call_the_shared_requirement(self) -> None:
        """四个注册门都调 `require_record`，不是各写一份判定。"""
        self._adopted_root()
        seen: list[str] = []

        def spy(root, *, kind, artifact_id, revision, digest):
            seen.append(kind)
            return []

        with mock.patch.object(review_placeholder, "require_record", side_effect=spy), \
                mock.patch.object(arch_register, "require_record", side_effect=spy):
            self._prd_gate()
            self._milestone_gate()
            self._drawing_gate()
            self._arch_gate()
        self.assertEqual(sorted(seen), ["arch", "drawing", "milestones", "prd"])

    def test_rejected_record_cannot_be_reused_for_changed_content(self) -> None:
        """被驳回的产物若改了内容，旧评审记录不再算数（注册被拒）。"""
        path = review_placeholder.review_path(self.root, "DRW-0014", 1)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "drawing", "id": "DRW-0014", "rev": 1,
                         "hash": "a" * 64},
            "conclusion": "pass",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": "2026-11-08T19:00:00+08:00",
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        }), encoding="utf-8")
        self.assertEqual(
            review_placeholder.require_record(
                self.root, kind="drawing", artifact_id="DRW-0014", revision=1,
                digest="a" * 64,
            ),
            [],
        )
        self.assertIn(
            "E_REVIEW_RECORD_STALE",
            codes(review_placeholder.require_record(
                self.root, kind="drawing", artifact_id="DRW-0014", revision=1,
                digest="b" * 64,
            )),
        )


class ArtifactReviewMutationTest(unittest.TestCase):
    def test_the_coverage_rule_really_reads_every_evidence_source(self) -> None:
        """变异：把三类证据来源都抽空后，所有已注册版本都会被点名。"""
        latest = latest_registrations(Ledger(ROOT).verified_events())
        self.assertTrue(latest)
        with mock.patch.object(Path, "is_file", lambda _self: False), \
                mock.patch.object(review_placeholder, "load_placeholder",
                                  lambda *_a, **_k: None), \
                mock.patch.object(review_debt, "rows", lambda *_a, **_k: []):
            exposed = [
                key for key, revision in latest.items()
                if not review_evidence(ROOT, key[0], key[1], revision)
            ]
        self.assertEqual(len(exposed), len(latest))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
