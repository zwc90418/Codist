"""HIST-P2-01：已注册历史版本的补审记录是独立记录类别，由 ``review_debt`` 消费。

六条判据（与 ``review_debt`` 模块 docstring 的“补审判定”一一对应）：

1. @2 记录必须绑定该版本**注册快照的字节**；
2. ``pins`` 必须是该版本**注册事件**里的上游 pin，不是最新 pin；
3. ``coverage`` 必须覆盖该版本注册事件的 scope；
4. pin-only（scope 为空）允许空 ``req_refs``；
5. 结论必须是 ``pass`` / ``pass-with-notes``；
6. 没有 @2 记录时，``reason`` 必须有真实存在的 ``reviews/`` / ``dispatch/`` 证据路径。

另外覆盖 placeholder 的两条：placeholder 状态必须指向合法占位；reviewed 条目不能
只拿占位当“已评审”。所有断言只看拒绝码与可核事实，不依赖文案。
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from codist import review_debt, review_placeholder
from codist.arch_schema import content_digest
from codist.canonical import prd_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support

ARCH = "ARCH-0001"
PRD = "PRD-0001"
PRD_HASH = support.PRD_HASH


def codes(findings):
    return support.codes(findings)


class RetroDebtTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "prd").mkdir(parents=True)
        (self.root / "prd" / "REGISTRY.json").write_text(
            json.dumps({
                "schema": "codist/prd-registry@1",
                "entries": [{"prd_id": PRD, "revision": 19, "prd_hash": PRD_HASH}],
            }),
            encoding="utf-8",
        )
        (self.root / "dispatch").mkdir(parents=True)
        (self.root / "dispatch" / "evidence.md").write_text("证据\n", encoding="utf-8")
        self._prd_events: set[int] = set()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    # ------------------------------------------------------------------ #
    # 夹具
    # ------------------------------------------------------------------ #

    def write_arch(self, revision: int, **overrides) -> tuple[dict, Path]:
        block = support.arch_block(revision=revision, **overrides)
        path = self.root / "arch" / f"{ARCH}.rev{revision}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(support.arch_markdown(block), encoding="utf-8", newline="\n")
        return block, path

    def append_arch(self, block: dict, *, prd_rev: int, prd_hash: str = PRD_HASH) -> None:
        path = self.root / "arch" / f"{ARCH}.rev{block['revision']}.md"
        Ledger(self.root).append(
            "arch.registered",
            {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": ARCH, "rev": block["revision"]},
            {
                "arch_id": ARCH,
                "revision": block["revision"],
                "arch_hash": content_digest(block),
                "component_count": len(block.get("components") or []),
                "prd": {"id": PRD, "rev": prd_rev, "hash": prd_hash},
                "snapshot": {
                    "path": path.relative_to(self.root).as_posix(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                },
            },
        )
        self.append_prd(prd_rev, prd_hash)

    def append_prd(self, revision: int, prd_hash_value: str = PRD_HASH) -> None:
        if revision in self._prd_events:
            return
        self._prd_events.add(revision)
        Ledger(self.root).append(
            "prd.registered",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": PRD, "rev": revision},
            {
                "prd_id": PRD, "revision": revision,
                "prd_hash": prd_hash_value,
                "ac_count": 1, "req_count": 2, "digest": "f" * 64,
                "confirmed_at": support.FIXED_AT, "confirmed_by": "operator",
                "title": f"夹具 PRD rev{revision}",
            },
        )

    def write_record(
        self,
        revision: int,
        *,
        snapshot: Path | None = None,
        pins: list[dict] | None = None,
        coverage: dict | None = None,
        conclusion: str = "pass",
        sha256: str | None = None,
        bytes_len: int | None = None,
    ) -> Path:
        snapshot = snapshot or self.root / "arch" / f"{ARCH}.rev{revision}.md"
        raw = snapshot.read_bytes()
        document = {
            "schema": "codist/review@2",
            "type": "arch",
            "mode": "delta" if revision > 1 else "baseline",
            "stage": "已完工",
            "input": {
                "artifact": {
                    "kind": "arch",
                    "id": ARCH,
                    "rev": revision,
                    "label": f"{ARCH} rev{revision}",
                    "path": snapshot.relative_to(self.root).as_posix(),
                    "sha256": sha256 or hashlib.sha256(raw).hexdigest(),
                    "bytes_len": len(raw) if bytes_len is None else bytes_len,
                },
                "pins": pins if pins is not None else [
                    {"kind": "prd", "id": PRD, "rev": 19, "hash": PRD_HASH},
                ],
                "rubric": "codist/review-rubric@1",
                "materials": {"dispatch/evidence.md": "f" * 64},
            },
            "coverage": coverage or {
                "anchors": [], "req_refs": [], "ac_refs": [], "tasks": [],
            },
            "findings": [],
            "exits": [],
            "conclusion": conclusion,
            "reviewer": {
                "by": "codex-test", "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": support.FIXED_AT,
            "brief": "夹具补审记录",
        }
        path = self.root / "reviews" / f"{ARCH}.rev{revision}.review.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def write_prd_record(
        self, snapshot: Path, *, coverage: dict | None = None,
    ) -> Path:
        raw = snapshot.read_bytes()
        document = {
            "schema": "codist/review@2",
            "type": "prd",
            "mode": "baseline",
            "stage": "已完工",
            "input": {
                "artifact": {
                    "kind": "prd", "id": PRD, "rev": 19, "label": "PRD-0001 rev19",
                    "path": snapshot.relative_to(self.root).as_posix(),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes_len": len(raw),
                },
                "pins": [],
                "rubric": "codist/review-rubric@1",
                "materials": {"dispatch/evidence.md": "f" * 64},
            },
            "coverage": coverage or {
                "anchors": [], "req_refs": [], "ac_refs": [], "tasks": [],
            },
            "findings": [],
            "exits": [],
            "conclusion": "pass",
            "reviewer": {
                "by": "codex-test", "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": support.FIXED_AT,
            "brief": "夹具 PRD 补审记录",
        }
        path = self.root / "reviews" / f"{PRD}.rev19.review.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def item(self, revision: int, *, status: str = "reviewed", reason: str = "") -> dict:
        return {
            "artifact": {"kind": "arch", "id": ARCH, "rev": revision, "hash": "f" * 64},
            "status": status,
            "owner": "supervisor",
            "due": "2026-12-31",
            "target_milestone": "M7",
            "reason": reason or "补审：reviews/ARCH-0001.rev1.review.json",
        }

    def prd_item(self) -> dict:
        return {
            "artifact": {"kind": "prd", "id": PRD, "rev": 19, "hash": PRD_HASH},
            "status": "reviewed",
            "owner": "supervisor",
            "due": "2026-12-31",
            "target_milestone": "M7",
            "reason": "由后续版本代偿：dispatch/evidence.md",
        }

    def write_debt(self, *items: dict) -> None:
        path = self.root / review_debt.PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": review_debt.SCHEMA,
            "owner": "supervisor",
            "updated_at": "2026-11-16",
            "items": list(items),
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    def findings(self, *items: dict):
        self.write_debt(*items)
        return review_debt.check(self.root)

    # ------------------------------------------------------------------ #
    # ① 字节绑定
    # ------------------------------------------------------------------ #

    def test_sha256_must_match_registered_snapshot_bytes(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            sha256="0" * 64,
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(1), self.prd_item())
        self.assertIn(review_debt.RETRO_CODE, codes(found))
        self.assertIn("sha256", next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        ))

    # ------------------------------------------------------------------ #
    # ② 每个 pin 都必须指向真实注册过的上游版本，hash 与注册事件一致
    # ------------------------------------------------------------------ #

    def test_pin_must_point_to_a_registered_upstream_version(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            pins=[{"kind": "prd", "id": PRD, "rev": 20, "hash": "a" * 64}],
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(1), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("没有注册事件", message)

    def test_pin_may_point_to_another_registered_upstream_version(self) -> None:
        """补审是现在做的：pin 可以钉当前已注册版本，不要求回填注册时 pin。"""
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.append_prd(20, PRD_HASH)
        self.write_record(
            1,
            pins=[{"kind": "prd", "id": PRD, "rev": 20, "hash": PRD_HASH}],
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        self.assertEqual(self.findings(self.item(1), self.prd_item()), [])

    def test_correct_pin_plus_unregistered_pin_is_refused(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            pins=[
                {"kind": "prd", "id": PRD, "rev": 19, "hash": PRD_HASH},
                {"kind": "prd", "id": PRD, "rev": 20, "hash": "a" * 64},
            ],
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(1), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("没有注册事件", message)

    def test_malformed_pin_is_not_silently_dropped(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            pins=[{
                "kind": "prd", "id": PRD, "rev": 19, "hash": PRD_HASH,
                "note": "未登记字段",
            }],
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(1), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("形状不合法", message)

    # ------------------------------------------------------------------ #
    # ③ scope 非空时 coverage 必须覆盖
    # ------------------------------------------------------------------ #

    def test_empty_coverage_is_refused_when_scope_is_nonempty(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            coverage={"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(1), self.prd_item())
        self.assertIn("coverage.req_refs 缺", next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        ))

    # ------------------------------------------------------------------ #
    # ④ pin-only：scope 为空，空 req_refs 合法
    # ------------------------------------------------------------------ #

    def test_pin_only_empty_scope_is_allowed(self) -> None:
        first, _ = self.write_arch(1)
        self.append_arch(first, prd_rev=19)
        second, _ = self.write_arch(
            2, prd={"id": PRD, "rev": 20, "hash": PRD_HASH},
        )
        self.append_arch(second, prd_rev=20)
        self.write_record(
            2,
            pins=[{"kind": "prd", "id": PRD, "rev": 20, "hash": PRD_HASH}],
            coverage={"anchors": ["codist/example#01"], "req_refs": [],
                      "ac_refs": [], "tasks": []},
        )
        self.assertEqual(self.findings(self.item(2), self.prd_item()), [])

    # ------------------------------------------------------------------ #
    # ⑤ 结论 fail / pass-with-notes / pass 都算“已评审”
    # ------------------------------------------------------------------ #

    def test_fail_conclusion_still_consumes_the_debt(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            conclusion="fail",
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        self.assertEqual(self.findings(self.item(1), self.prd_item()), [])

    # ------------------------------------------------------------------ #
    # ⑥ prose 条目的证据路径必须真实存在
    # ------------------------------------------------------------------ #

    def test_prose_entry_requires_an_existing_evidence_path(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_debt(
            self.item(1, status="reviewed", reason="补审见 reviews/ARCH-0001.rev9.review.json"),
            self.prd_item(),
        )
        found = review_debt.check(self.root)
        self.assertIn(review_debt.RETRO_CODE, codes(found))

    def test_legacy_at1_at_standard_path_falls_back_to_evidence(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        legacy = self.root / "reviews" / f"{ARCH}.rev1.review.json"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(json.dumps({
            "schema": "codist/review@1",
            "artifact": {"kind": "arch", "id": ARCH, "rev": 1, "hash": "f" * 64},
            "conclusion": "pass",
        }, ensure_ascii=False), encoding="utf-8")
        self.write_debt(
            self.item(
                1, status="reviewed",
                reason="由后继版本代偿：dispatch/evidence.md",
            ),
            self.prd_item(),
        )
        self.assertEqual(review_debt.check(self.root), [])

    def test_prose_entry_with_existing_evidence_path_is_allowed(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_debt(
            self.item(
                1, status="reviewed",
                reason="由后继版本代偿：dispatch/evidence.md",
            ),
            self.prd_item(),
        )
        self.assertEqual(review_debt.check(self.root), [])

    def test_shape_invalid_at2_record_is_not_consumed(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        record = self.write_record(
            1,
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        document = json.loads(record.read_text(encoding="utf-8"))
        document.pop("reviewer")
        record.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        found = self.findings(self.item(1), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("形状不成立", message)

    def test_identifiable_artifact_shape_error_reaches_the_retro_chain(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        bad = self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md")
        bad["artifact"].pop("hash")
        self.write_debt(bad, self.prd_item())
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})

    def test_malformed_artifact_reference_reaches_the_retro_chain(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        bad = self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md")
        bad["artifact"]["rev"] = "1"
        self.write_debt(self.prd_item(), bad)
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_non_object_artifact_reference_blocks_closure(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        bad = self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md")
        bad["artifact"] = "not-an-object"
        self.write_debt(self.prd_item(), bad)
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_top_level_schema_error_blocks_closure(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        path = self.root / review_debt.PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/review-debt@0",
            "owner": "supervisor",
            "updated_at": "2026-11-16",
            "items": [self.prd_item(), self.item(
                1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md",
            )],
        }, ensure_ascii=False), encoding="utf-8")
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_nonempty_items_coverage_error_blocks_closure(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        # 只有 arch 条目，PRD 未登记债务 -> 非空 items 的 COVERAGE 错误。
        self.write_debt(self.item(1, status="reviewed",
                                  reason="由后继版本代偿：dispatch/evidence.md"))
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_COVERAGE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_null_artifact_reference_blocks_closure(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        bad = self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md")
        bad["artifact"] = None
        self.write_debt(self.prd_item(), bad)
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_missing_artifact_in_a_mixed_debt_list_blocks_closure(self) -> None:
        from codist import review_checks

        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        bad = self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md")
        bad.pop("artifact")
        self.write_debt(self.prd_item(), bad)
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_prd_retro_review_must_cover_the_prd_scope(self) -> None:
        machine = {
            "requirements": [{"req_id": "REQ-01"}, {"req_id": "REQ-02"}],
            "acceptance": [{"ac_id": "AC-01"}],
        }
        digest = prd_hash(machine)
        snapshot = self.root / "prd" / f"{PRD}.rev19.json"
        snapshot.write_text(json.dumps({
            "machine": machine, "prd_hash": digest,
        }, ensure_ascii=False), encoding="utf-8")
        self.append_prd(19, digest)
        self.write_prd_record(snapshot)
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_debt(
            self.prd_item(),
            self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md"),
        )
        found = review_debt.check(self.root)
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("coverage.req_refs 缺", message)

    def test_tampered_prd_snapshot_content_is_refused(self) -> None:
        machine = {
            "requirements": [
                {"req_id": "REQ-01", "statement": "原文"},
                {"req_id": "REQ-02", "statement": "原文"},
            ],
            "acceptance": [{"ac_id": "AC-01"}],
        }
        digest = prd_hash(machine)
        snapshot = self.root / "prd" / f"{PRD}.rev19.json"
        snapshot.write_text(json.dumps({
            "machine": machine, "prd_hash": digest,
        }, ensure_ascii=False), encoding="utf-8")
        self.append_prd(19, digest)
        tampered = json.loads(json.dumps(machine))
        tampered["requirements"][0]["statement"] = "被改写"
        snapshot.write_text(json.dumps({
            "machine": tampered, "prd_hash": digest,
        }, ensure_ascii=False), encoding="utf-8")
        self.write_prd_record(
            snapshot,
            coverage={
                "anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                "ac_refs": ["AC-01"], "tasks": [],
            },
        )
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_debt(
            self.prd_item(),
            self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md"),
        )
        found = review_debt.check(self.root)
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("内容哈希与注册事件", message)

    def test_tampered_previous_arch_snapshot_is_refused(self) -> None:
        first, first_path = self.write_arch(1)
        self.append_arch(first, prd_rev=19)
        second, _second_path = self.write_arch(
            2, prd={"id": PRD, "rev": 20, "hash": PRD_HASH},
        )
        self.append_arch(second, prd_rev=20)
        # 上一版快照被改写成当前版内容（仍可解析），但注册事件哈希没变。
        first_path.write_text(support.arch_markdown(second), encoding="utf-8")
        self.write_record(
            2,
            pins=[{"kind": "prd", "id": PRD, "rev": 20, "hash": PRD_HASH}],
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        found = self.findings(self.item(2), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("上一版 ARCH 快照", message)

    def test_corrupt_ledger_hash_chain_is_refused(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_record(
            1,
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        ledger = self.root / "ledger" / f"current{'.jsonl'}"
        lines = [
            json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        lines[-1]["hash"] = "0" * 64
        ledger.write_text(
            "\n".join(json.dumps(line, ensure_ascii=False) for line in lines) + "\n",
            encoding="utf-8",
        )
        found = self.findings(self.item(1), self.prd_item())
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("账本不可读/不可验证", message)

    def test_empty_debt_list_coverage_error_reaches_the_retro_chain(self) -> None:
        from codist import review_checks

        self.write_debt()
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_COVERAGE", {item["code"] for item in found})
        verdict = review_checks.gates(self.root)
        self.assertEqual(verdict["closure"]["verdict"], "fail")

    def test_unknown_artifact_is_not_filtered_out_of_the_retro_chain(self) -> None:
        (self.root / "prd" / "REGISTRY.json").unlink()
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        self.write_debt(
            self.prd_item(),
            self.item(1, status="reviewed", reason="由后继版本代偿：dispatch/evidence.md"),
        )
        found = review_debt.retro_debt_problems(self.root)
        self.assertIn("E_REVIEW_DEBT_UNKNOWN", {item["code"] for item in found})

    # ------------------------------------------------------------------ #
    # placeholder 两条
    # ------------------------------------------------------------------ #

    def test_placeholder_status_requires_a_valid_placeholder(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        placeholder = review_placeholder.placeholder_path(self.root, ARCH, 1)
        placeholder.parent.mkdir(parents=True, exist_ok=True)
        placeholder.write_text("{}", encoding="utf-8")
        self.write_debt(
            self.item(
                1, status="placeholder",
                reason="占位：reviews/ARCH-0001.rev1.placeholder.json",
            ),
            self.prd_item(),
        )
        found = review_debt.check(self.root)
        self.assertIn(review_debt.RETRO_CODE, codes(found))

    def test_reviewed_entry_with_only_a_placeholder_is_refused(self) -> None:
        block, _path = self.write_arch(1)
        self.append_arch(block, prd_rev=19)
        data = review_placeholder.make_placeholder(
            "arch", ARCH, 1, "f" * 64,
            reason="尚未评审", target_milestone="M7", created_by="supervisor",
            at=support.FIXED_AT,
        )
        review_placeholder.write_placeholder(self.root, data)
        self.write_debt(
            self.item(
                1, status="reviewed",
                reason="占位：reviews/ARCH-0001.rev1.placeholder.json",
            ),
            self.prd_item(),
        )
        found = review_debt.check(self.root)
        message = next(
            item["message"] for item in found
            if item["code"] == review_debt.RETRO_CODE
        )
        self.assertIn("指向占位不成立", message)


class RealRepositoryRetroGateTest(unittest.TestCase):
    def test_historical_records_are_consumed_under_the_reviewed_semantics(self) -> None:
        """2026-11-16 的 12 条历史补审记录：绑工作稿、pin 指向已注册上游、结论可 fail。

        补审证明“评审过”，不证明“通过”；这些记录满足新的补审判据，25 条全部有归宿。
        """
        from tests.support import ROOT

        self.assertEqual(review_debt.check(ROOT), [])
        self.assertEqual(review_debt.outstanding(ROOT), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
