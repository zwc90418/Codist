"""T07：M3 临时评审记录的形状与校验（DRW-0013 T07 D-02/D-03）。

- ``reviews/PRD-0001.rev17.review.json`` 覆盖 PRD-0001 rev17 的**全部** 90 条 REQ 与
  86 条机器原子性候选；artifact.hash 等于 PRD 机器块重算值；
- reviewer 两个独立声明都是 false；差异处置取闭集且与两次抽取复算一致；
- 能力清单的 ``id`` 从**真实已注册图纸**的 produces[]/infrastructure 派生，不再拿记录
  自身当生产者；
- 真实根 + 真实记录跑 ``run_chain``：0 finding、机器 8/8、pending 为空；
- 注册门对“PRD 已注册但还没有任何已注册图钉它”的首图场景仍会要求记录（可达反例）。
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.canonical import prd_hash
from codist.checklist import (
    review_record_arch_fit,
    review_record_atomicity,
    review_record_blind_extraction,
    review_record_capabilities,
)
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.evaluate import _produced, run_chain
from codist.prd_consistency import EXTRACTION_DISPOSITIONS
from codist.prd_duplicates import (
    atomicity_candidates,
    extraction_diff,
    statement_obligations,
)
from codist.prd_parse import parse_document as parse_prd

from tests.support import ROOT

REVIEW_JSON = ROOT / "reviews" / "PRD-0001.rev17.review.json"
REVIEW_MD = ROOT / "reviews" / "PRD-0001.rev17.review.md"
CANDIDATE = ROOT / "dispatch" / "M3" / "B1c" / "DRW-0013.candidate.md"
HIDDEN = ROOT / "tests" / "fixtures" / "hidden-review"


def _prd() -> dict:
    """M3 记录绑定 rev17：形状与覆盖只对 rev17 快照，不对当前 PRD。

    记录是“某一版 PRD 的评审事实”，PRD 升版后需要新记录（M4 的评审占位/机器化）；
    拿它去对当前 PRD 会把两件事混在一起。
    """
    data = json.loads((ROOT / "prd" / "PRD-0001.rev17.json").read_text(encoding="utf-8"))
    return data["machine"]


def _record() -> dict:
    return json.loads(REVIEW_JSON.read_text(encoding="utf-8"))


def _req_ids() -> list[str]:
    return [row["req_id"] for row in _prd()["requirements"]]


def _registered_production() -> set[str]:
    """真实图纸的 produces[]/infrastructure 索引（与 evaluate 同一函数）。"""
    drawings = []
    for path in sorted((ROOT / "drawings").glob("DRW-*.md")):
        block, findings = parse_document(path.read_text(encoding="utf-8"))
        assert block is not None and not findings, (path, findings)
        drawings.append(block)
    return _produced(drawings)


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _ignore_drawings_after_rev17(directory: str, names: list[str]) -> set[str]:
    """临时根只放 rev17 当时存在的图：钉住更高 PRD 版本的图属于之后的世界。

    记录绑定 rev17，``prd/PRD-0001.md`` 也换回 rev17 快照；之后新增的图即使仍能
    解析，也会因为认领 rev17 里不存在的 REQ/AC 而被判悬空。按图自己的 pin 过滤是
    事实判据，不随“又出了一张新图”继续往文件名列表里追加。
    """
    ignored: set[str] = set()
    for name in names:
        if not (name.startswith("DRW-") and name.endswith(".md")):
            continue
        path = Path(directory) / name
        if not path.is_file():
            continue
        block, findings = parse_document(path.read_text(encoding="utf-8"))
        pin = block.get("prd") if block is not None and not findings else None
        rev = pin.get("rev") if isinstance(pin, dict) else None
        if isinstance(rev, int) and rev > 17:
            ignored.add(name)
    return ignored


class ReviewRecordShapeTest(unittest.TestCase):
    def test_artifact_matches_rev17(self) -> None:
        prd = _prd()
        record = _record()
        self.assertEqual(record["schema"], "codist/prd-review@1")
        self.assertEqual(record["artifact"]["id"], "PRD-0001")
        self.assertEqual(record["artifact"]["rev"], 17)
        self.assertEqual(record["artifact"]["hash"], prd_hash(prd))
        self.assertEqual(
            record["artifact"]["hash"],
            "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
        )

    def test_reviewer_declares_independence(self) -> None:
        reviewer = _record()["reviewer"]
        self.assertEqual(reviewer["by"], "codex")
        self.assertIs(reviewer["read_prd"], False)
        self.assertIs(reviewer["read_first_extraction"], False)

    def test_atomicity_covers_every_machine_candidate(self) -> None:
        prd = _prd()
        candidates = atomicity_candidates(prd["requirements"])
        self.assertGreater(len(candidates), 8)
        self.assertEqual(
            {row["req_id"] for row in candidates},
            {row["req_id"] for row in _record()["atomicity"]["candidates"]},
        )
        self.assertEqual(review_record_atomicity(_record(), candidates), [])
        rows = _record()["atomicity"]["candidates"]
        acs = {row["ac_id"]: row for row in prd["acceptance"]}
        by_req = {row["req_id"]: row for row in prd["requirements"]}

        def signature(ac_id: str) -> str:
            verify = acs.get(ac_id, {}).get("verify", {})
            body = verify.get("cmd")
            if not isinstance(body, str):
                body = " / ".join(str(x) for x in (verify.get("steps") or []))
            return f"{verify.get('kind', '?')}:{body}"

        def criterion(ac_id: str) -> str:
            text = " ".join(str(acs.get(ac_id, {}).get("criterion", "")).split())
            return text[:24]

        expected_split: set[str] = {candidate["req_id"] for candidate in candidates}
        # 86 条机器候选全部逐条复核为 split：每条都有多个可独立失败的义务或不可合并的验收面。
        # 不再保留任何“单一验收面”的 keep 结论；理由必须点名 AC 判据与完整签名。
        for candidate in candidates:
            req = by_req[candidate["req_id"]]
            refs = [ref for ref in req.get("acceptance") or [] if isinstance(ref, str)]
            criterion_text = " ".join(
                str(acs.get(ref, {}).get("criterion", "")) for ref in refs
            )
            self.assertTrue(
                criterion_text or refs,
                candidate["req_id"],
            )
        self.assertEqual({row["req_id"] for row in rows if row["conclusion"] == "split"},
                         expected_split)
        self.assertEqual({row["req_id"] for row in rows if row["conclusion"] == "keep"},
                         set())
        for row in rows:
            self.assertTrue(row["reason"].strip(), row["req_id"])
            self.assertIn(row["req_id"], row["reason"])
            self.assertIn(row["conclusion"], {"split", "merge", "keep"})
            req = by_req[row["req_id"]]
            refs = [ref for ref in req.get("acceptance") or [] if isinstance(ref, str)]
            # 理由必须引用该 REQ 自己的 AC 判据与**完整验证签名**；伪造的
            # `command:FAKE` 或“REQ 编号 + 同一句话”都会在这里失败。
            for ref in refs:
                self.assertIn(ref, row["reason"], row["req_id"])
                self.assertIn(signature(ref), row["reason"], row["req_id"])
                self.assertIn(criterion(ref), row["reason"], row["req_id"])
            # 正文义务必须逐条出现在理由里：只保留引用、把业务解释换成模板会红。
            obligations = statement_obligations(req.get("statement"))
            self.assertEqual(row.get("obligations"), obligations, row["req_id"])
            self.assertGreaterEqual(len(obligations), 1, row["req_id"])
            for obligation in obligations:
                self.assertIn(obligation[:24], row["reason"], row["req_id"])
            if row["conclusion"] != "keep":
                self.assertTrue(row.get("owner", "").strip(), row["req_id"])
                self.assertTrue(row.get("due", "").strip(), row["req_id"])
                split_into = re.search(r"拆成 (\d+) 条", row["reason"])
                self.assertIsNotNone(split_into, row["req_id"])
                self.assertEqual(
                    int(split_into.group(1)),
                    max(len(refs), len(obligations), 2),
                    row["req_id"],
                )
        self.assertEqual(len({row["reason"] for row in rows}), len(rows))
        by_id = {row["req_id"]: row for row in rows}
        self.assertEqual(by_id["REQ-69"]["conclusion"], "split")
        self.assertIn("六条", by_id["REQ-69"]["reason"])
        # REQ-05 的两条 AC 分别验收 doctor 与 portability，必须判 split 并点名两者。
        self.assertEqual(by_id["REQ-05"]["conclusion"], "split")
        self.assertIn("AC-08", by_id["REQ-05"]["reason"])
        self.assertIn("AC-09", by_id["REQ-05"]["reason"])
        # REQ-89 的问答形状与 minimal 门槛各有独立拒绝测试，必须判 split。
        self.assertEqual(by_id["REQ-89"]["conclusion"], "split")
        self.assertIn("AC-108", by_id["REQ-89"]["reason"])
        self.assertIn("MinimalModeTest", by_id["REQ-89"]["reason"])
        # 86 条全部 split，且每条都带 owner/due；没有 keep 结论需要解释。
        for row in rows:
            self.assertTrue(row.get("owner", "").strip(), row["req_id"])
            self.assertTrue(row.get("due", "").strip(), row["req_id"])

    def test_architecture_verdicts_cover_every_req_with_rules(self) -> None:
        req_ids = _req_ids()
        self.assertEqual(len(req_ids), 90)
        findings = review_record_arch_fit(_record(), req_ids)
        self.assertEqual(findings, [], findings)
        verdicts = _record()["architecture"]["verdicts"]
        self.assertEqual({row["req_id"] for row in verdicts}, set(req_ids))
        for verdict in verdicts:
            self.assertTrue(verdict["rules"])
            self.assertIn(verdict["conclusion"], {"fit", "rejected"})

    def test_capabilities_are_produced_by_real_drawings(self) -> None:
        record = _record()
        produced = _registered_production()
        self.assertEqual(review_record_capabilities(record, produced), [])
        ids = {row["id"] for row in record["capabilities"]}
        self.assertLessEqual(ids, produced)  # 清单必须是已注册图纸的产物，不是记录自证
        for row in record["capabilities"]:
            self.assertIn(row["disposition"],
                          {"new_req", "merge", "infrastructure"})
            self.assertTrue(row["producer"].startswith("DRW-"))

    def test_blind_extraction_is_early_and_dispositioned(self) -> None:
        from codist.prd_revision import prd_registration_at

        record = _record()
        registration_at = prd_registration_at(ROOT, "PRD-0001", 17)
        self.assertIsNotNone(registration_at)
        self.assertEqual(
            review_record_blind_extraction(
                record, registered=True, registration_at=registration_at
            ),
            [],
        )
        for item in record["blind_extraction"]["diff"]:
            self.assertIn(item["disposition"], EXTRACTION_DISPOSITIONS)
            self.assertNotIn("at", item)
        self.assertIn("extractions", record["blind_extraction"])

    def test_blind_extraction_direction_matches_the_two_runs(self) -> None:
        record = _record()
        segment = record["blind_extraction"]
        first = segment["extractions"]["first"]
        second = segment["extractions"]["second"]
        computed = extraction_diff(first, second)["items"]
        declared = [(row["anchor"], row["kind"]) for row in segment["diff"]]
        self.assertEqual(sorted(declared), sorted(
            (row["anchor"], row["kind"]) for row in computed
        ))
        first_anchors = {row["anchor"] for row in first["requirements"]}
        second_anchors = {row["anchor"] for row in second["requirements"]}
        for row in computed:
            if row["kind"] == "missed":
                self.assertIn(row["anchor"], first_anchors)
                self.assertNotIn(row["anchor"], second_anchors)

    def test_novice_choice_is_complete(self) -> None:
        from codist.arch_review import minimal_mode, novice_choice

        self.assertEqual(novice_choice(_record()["architecture_novice"]), [])
        self.assertEqual(minimal_mode(_record()["architecture_novice"]), [])

    def test_real_root_with_real_record_has_zero_findings(self) -> None:
        """真实记录 + 它绑定的那一版 PRD（rev17）跑全链：0 finding、机器 8/8、pending 为空。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            shutil.copytree(ROOT / "prd", root / "prd")
            # 记录绑定 rev17；只保留 pin 的 prd.rev <= 17 的图（DRW-0014 起都是之后的世界）。
            shutil.copytree(ROOT / "drawings", root / "drawings",
                            ignore=_ignore_drawings_after_rev17)
            archived = ROOT / "drawings" / "archive" / "DRW-0011.rev1.md"
            if archived.is_file():
                # A① 把 DRW-0011 升到 rev2 钉 rev33 后，rev17 的世界要用 rev1 快照复原，
                # 否则 REQ-80 的中间能力 codist.dispatch/flow_model/note 在那个世界里没有生产者。
                shutil.copyfile(archived, root / "drawings" / "DRW-0011.md")
            (root / "docs").mkdir()
            machine = _prd()
            (root / "prd" / "PRD-0001.md").write_text(
                "# PRD\n\n```codist-prd\n"
                + json.dumps(machine, ensure_ascii=False, indent=2)
                + "\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            for name in ("plan.milestones.json", "anchors.baseline.json",
                         "capability-baseline.json"):
                shutil.copy2(ROOT / "docs" / name, root / "docs" / name)
            report = run_chain(root, REVIEW_JSON)
        self.assertEqual(report["machine"]["failed"], 0)
        self.assertEqual(report["machine"]["passed"], 8)
        self.assertEqual(report["review"]["pending"], [])
        self.assertEqual(report["review"]["architecture_warnings"], [])
        self.assertEqual(
            [row["id"] for row in report["review"]["capabilities"]],
            ["codist.dispatch", "codist.flow_model", "codist.note"],
        )

    def test_markdown_projection_exists_and_mentions_every_req(self) -> None:
        text = REVIEW_MD.read_text(encoding="utf-8")
        for req_id in _req_ids():
            self.assertIn(req_id, text)
        self.assertIn("PRD-0001 rev17", text)
        self.assertIn("review.jsonl", text)


class RegistrationGateReachabilityTest(unittest.TestCase):
    """REQ-78/79/80/81 的阻断门在“PRD 已注册、首张图”场景下真的会拒。"""

    def _root(self, tmp: str, *, with_record: bool, registered_drawing: bool = False):
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "docs", "drawings"):
            shutil.copytree(HIDDEN / name, root / name)
        prd_block, findings = parse_prd(
            (root / "prd" / "PRD-9301.md").read_text(encoding="utf-8")
        )
        assert prd_block is not None and not findings, findings
        (root / "prd" / "REGISTRY.json").write_text(json.dumps({
            "schema": "codist/prd-registry@1",
            "entries": [{
                "at": "2026-11-01T00:00:00Z",
                "prd_id": "PRD-9301",
                "revision": 1,
                "prd_hash": prd_hash(prd_block),
            }],
        }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        block, errors = parse_document(
            (root / "drawings" / "DRW-9301.md").read_text(encoding="utf-8")
        )
        assert block is not None and not errors, errors
        if registered_drawing:
            (root / "drawings" / "REGISTRY.json").write_text(json.dumps({
                "schema": "codist/drawing-registry@1",
                "entries": [{
                    "drawing_id": "DRW-9301",
                    "revision": 1,
                    "drawing_hash": drawing_hash(block),
                }],
            }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        (root / "reviews").mkdir()
        if with_record:
            shutil.copy2(HIDDEN / "record.json",
                         root / "reviews" / "PRD-9301.rev1.review.json")
        return root, block

    def test_registered_prd_without_any_registered_drawing_requires_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, block = self._root(tmp, with_record=False)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(block, findings, root)
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("没有独立评审记录", findings[0]["message"])

    def test_same_root_passes_once_record_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, block = self._root(tmp, with_record=True)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(block, findings, root)
        self.assertEqual(findings, [])

    def test_registered_drawing_pin_skips_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, block = self._root(tmp, with_record=False, registered_drawing=True)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(block, findings, root)
        self.assertEqual(findings, [])

    def test_registered_rev17_candidate_is_not_retroactive(self) -> None:
        block, findings = parse_document(CANDIDATE.read_text(encoding="utf-8"))
        assert block is not None and not findings, findings
        gate_findings: list[dict[str, str]] = []
        prd_revision.review_gate(block, gate_findings, ROOT)
        self.assertEqual(gate_findings, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
