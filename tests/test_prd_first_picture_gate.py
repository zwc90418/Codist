"""PRD 首图评审门（``prd_revision.review_gate``）认 ``codist/review@2``。

缺陷现场（2026-11-16 复现）：新 PRD 版本已注册、还没有任何已注册图钉它时，
``review_gate`` 只认 legacy 形状（顶层 ``artifact`` + ``/atomicity`` 等段），
于是把 ``reviews/<PRD>.rev<n>.review.json`` 里的 ``@2`` 报告报成
``E_DECISION_INCOMPLETE /review/artifact`` + 7 条 ``E_DECISION_MISSING``。

修复后的口径（本模块锁死）：

- ``@2``：结论 / 字节绑定 / P0–P3 走 ``review_checks.gates`` 这一处判定；
  ``coverage.req_refs`` / ``coverage.ac_refs`` 逐项覆盖**已注册** PRD 机器块的
  全部 REQ/AC（legacy ``/blind_extraction`` 的机器等价物）；``input.artifact``
  的 ``sha256`` / ``bytes_len`` 按当前 ``prd/<id>.md`` 字节核。
- legacy 形状：保持原路径原判定，历史记录不因新分支判红。
- 任一项缺项都保持 block，且拒绝码来自既有码表。

所有夹具都在临时根里现造：不碰真实仓库的 ``ledger/``、``prd/``、``reviews/``、
``drawings/``。``review_checks.gates`` 在 ``@2`` 路径恰好调用一次，legacy 路径
一次都不调用。
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import prd_revision, review_checks, review_schema, review_store
from codist.canonical import content_hash, prd_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

from tests.support import write_review_record
from tests.registration_support import fixture_append

PRD_ID = "PRD-9001"
REVISION = 3
AT = "2026-11-16T08:00:00+08:00"


def machine_block() -> dict:
    """一份最小 PRD 机器块：2 REQ / 2 AC，足以逐项核 coverage。"""
    return {
        "prd_id": PRD_ID,
        "revision": REVISION,
        "title": "首图评审门夹具",
        "requirements": [
            {"req_id": "REQ-01", "statement": "第一条需求"},
            {"req_id": "REQ-02", "statement": "第二条需求"},
        ],
        "acceptance": [
            {"ac_id": "AC-01", "criterion": "第一条验收"},
            {"ac_id": "AC-02", "criterion": "第二条验收"},
        ],
    }


def req_ids(block: dict) -> list[str]:
    return [row["req_id"] for row in block.get("requirements") or []]


def ac_ids(block: dict) -> list[str]:
    return [row["ac_id"] for row in block.get("acceptance") or []]


def machine_with_extra_req() -> dict:
    """多一条 REQ 的已注册机器块：用于证明范围来自快照、不是工作稿。"""
    block = machine_block()
    block["requirements"].append({"req_id": "REQ-03", "statement": "第三条需求"})
    return block


def prd_markdown(block: dict) -> str:
    return (
        "# 首图评审门夹具\n\n正文只解释，不是契约。\n\n```codist-prd\n"
        + json.dumps(block, ensure_ascii=False, indent=2)
        + "\n```\n"
    )


def codes_of(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


class FirstPictureRoot:
    """临时根：PRD 正文 + 已注册快照 + 假 registry/ledger + 报告。"""

    def __init__(self, root: Path) -> None:
        self.root = root

    def write_prd(self, machine: dict | None = None) -> tuple[Path, dict]:
        """写 ``prd/<id>.md`` 与 ``prd/<id>.rev<n>.json``，并登记 PRD。"""
        machine = machine_block() if machine is None else machine
        body = self.root / "prd" / f"{PRD_ID}.md"
        body.parent.mkdir(parents=True, exist_ok=True)
        body.write_text(prd_markdown(machine), encoding="utf-8", newline="\n")
        digest = prd_hash(machine)
        snapshot = self.root / "prd" / f"{PRD_ID}.rev{REVISION}.json"
        snapshot.write_text(
            json.dumps({
                "schema": "codist/prd-artifact@1",
                "prd_id": PRD_ID,
                "revision": REVISION,
                "prd_hash": digest,
                "digest": digest,
                "machine": machine,
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        self.write_registry(digest)
        self.write_event(machine, digest)
        return body, machine

    def write_registry(self, digest: str) -> None:
        path = self.root / "prd" / "REGISTRY.json"
        path.write_text(
            json.dumps({
                "schema": "codist/prd-registry@1",
                "entries": [{
                    "at": AT,
                    "prd_id": PRD_ID,
                    "revision": REVISION,
                    "prd_hash": digest,
                }],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )

    def write_event(self, machine: dict, digest: str) -> None:
        """落一条 ``prd.registered``：让“已注册 PRD 版本”是可核事实。"""
        fixture_append(Ledger(self.root),
            "prd.registered",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": PRD_ID, "rev": REVISION},
            {
                "prd_id": PRD_ID,
                "revision": REVISION,
                "prd_hash": digest,
                "digest": content_hash({
                    "requirements": machine["requirements"],
                    "acceptance": machine["acceptance"],
                }),
                "title": machine["title"],
                "req_count": len(machine["requirements"]),
                "ac_count": len(machine["acceptance"]),
                "confirmed_by": "operator",
                "confirmed_at": AT,
            },
        )

    def report(
        self,
        body: Path,
        machine: dict,
        *,
        conclusion: str = "pass",
        coverage: dict | None = None,
        sha256: str | None = None,
        bytes_len: int | None = None,
        artifact_id: str = PRD_ID,
        artifact_rev: int = REVISION,
    ) -> dict:
        """一份形状合法的 ``@2`` 报告，默认绑定当前 PRD 字节与全部 REQ/AC。"""
        raw = body.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        return {
            "schema": review_schema.SCHEMA,
            "type": "prd",
            "mode": "baseline",
            "stage": "已出图未开工",
            "input": {
                "artifact": {
                    "kind": "prd",
                    "id": artifact_id,
                    "rev": artifact_rev,
                    "label": f"{artifact_id} rev{artifact_rev}",
                    "sha256": sha256 or actual,
                    "bytes_len": len(raw) if bytes_len is None else bytes_len,
                    "path": f"prd/{PRD_ID}.md",
                },
                "pins": [],
                "rubric": review_schema.RUBRIC,
                "materials": {f"prd/{PRD_ID}.md": actual},
            },
            "coverage": coverage if coverage is not None else {
                "anchors": [],
                "req_refs": req_ids(machine),
                "ac_refs": ac_ids(machine),
                "tasks": [],
            },
            "findings": [],
            "exits": [],
            "conclusion": conclusion,
            "reviewer": {
                "by": "codex",
                "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": AT,
            "brief": "夹具：@2 报告绑定本版 PRD 字节与全部 REQ/AC。",
        }

    def write_report(self, report: dict) -> Path:
        path = self.root / "reviews" / f"{PRD_ID}.rev{REVISION}.review.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        return path

    def write_registered_drawing(self, machine: dict) -> None:
        """一张**已注册**的图钉住本 PRD 版本（t6 的“整段跳过”前置）。"""
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-9001",
            "revision": 1,
            "prd": {
                "id": PRD_ID,
                "rev": REVISION,
                "hash": prd_hash(machine),
            },
        }
        directory = self.root / "drawings"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "DRW-9001.md").write_text(
            "```codist-drawing\n"
            + json.dumps(block, ensure_ascii=False, indent=2)
            + "\n```\n",
            encoding="utf-8", newline="\n",
        )
        (directory / "REGISTRY.json").write_text(
            json.dumps({
                "schema": "codist/drawing-registry@1",
                "entries": [{
                    "drawing_id": "DRW-9001",
                    "revision": 1,
                    "drawing_hash": drawing_hash(block),
                    "at": AT,
                }],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )


class FirstPictureGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.fixture = FirstPictureRoot(self.root)
        self.candidate = {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-9002",
            "revision": 1,
            "prd": {"id": PRD_ID, "rev": REVISION},
        }

    def gate(self) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        prd_revision.review_gate(self.candidate, findings, self.root)
        return findings

    def test_t1_review2_pass_with_full_coverage_opens_the_gate(self) -> None:
        """t1：``@2`` pass 且 coverage 覆盖全部 REQ/AC → 放行，gate 只判一次。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))

        with mock.patch.object(
            review_checks, "gates", wraps=review_checks.gates,
        ) as spy:
            findings = self.gate()

        self.assertEqual(findings, [])
        self.assertEqual(spy.call_count, 1, spy.call_args_list)

    def test_t2_missing_one_req_in_coverage_is_refused(self) -> None:
        """t2：coverage 少一条 REQ → 拒；码仍是决策族，不新造码。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body,
            machine,
            coverage={
                "anchors": [],
                "req_refs": req_ids(machine)[:-1],
                "ac_refs": ac_ids(machine),
                "tasks": [],
            },
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertLessEqual(
            set(codes_of(findings)),
            {"E_DECISION_INCOMPLETE", "E_DECISION_MISSING"},
            findings,
        )
        self.assertTrue(
            any(item["path"] == "/review/coverage/req_refs" for item in findings),
            findings,
        )
        self.assertTrue(
            any("REQ-02" in item["message"] for item in findings), findings
        )

    def test_t3_review2_fail_conclusion_is_refused(self) -> None:
        """t3：``@2`` 的 ``conclusion=fail`` → 拒，不是放行依据。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body, machine, conclusion="fail",
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertTrue(
            any(item["path"] == "/conclusion" for item in findings), findings
        )

    def test_t4_review2_wrong_sha256_is_refused(self) -> None:
        """t4：``input.artifact.sha256`` 与 PRD 当前字节不符 → 拒。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body, machine, sha256="0" * 64,
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_REVIEW_RECORD_STALE", codes_of(findings))

    def test_t5a_legacy_record_still_passes_unchanged(self) -> None:
        """t5a：legacy 记录 → 原判定放行；legacy 路径不调用 ``gates``。"""
        _body, machine = self.fixture.write_prd()
        write_review_record(self.root, machine)

        with mock.patch.object(
            review_checks, "gates",
            side_effect=AssertionError("legacy 记录不得走 @2 的 gates 判定"),
        ):
            findings = self.gate()

        self.assertEqual(findings, [])

    def test_t5b_legacy_record_missing_a_segment_is_still_refused(self) -> None:
        """t5b：legacy 缺 ``blind_extraction`` 段 → 与现在一样拒绝。"""
        _body, machine = self.fixture.write_prd()
        path = write_review_record(self.root, machine)
        record = json.loads(path.read_text(encoding="utf-8"))
        del record["blind_extraction"]
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )

        findings = self.gate()

        self.assertTrue(findings)
        self.assertTrue(
            any(item["path"] == "/blind_extraction" for item in findings),
            findings,
        )

    def test_t1b_coverage_range_comes_from_registered_snapshot_not_work_draft(self) -> None:
        """t1b：工作稿被改小，coverage 仍须覆盖**已注册快照**的全部 REQ。"""
        registered = machine_with_extra_req()
        body, _machine = self.fixture.write_prd(registered)
        draft = machine_block()  # 工作稿少了 REQ-03，不再等于注册内容
        body.write_text(prd_markdown(draft), encoding="utf-8", newline="\n")
        self.fixture.write_report(self.fixture.report(body, draft))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertLessEqual(
            set(codes_of(findings)),
            {"E_DECISION_INCOMPLETE", "E_DECISION_MISSING"},
            findings,
        )
        self.assertTrue(
            any(
                item["path"] == "/review/coverage/req_refs"
                and "REQ-03" in item["message"]
                for item in findings
            ),
            findings,
        )

    def test_t2b_missing_one_ac_in_coverage_is_refused(self) -> None:
        """t2b：coverage 少一条 AC → 同样拒绝，且指到 AC 面。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body,
            machine,
            coverage={
                "anchors": [],
                "req_refs": req_ids(machine),
                "ac_refs": ac_ids(machine)[:-1],
                "tasks": [],
            },
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertTrue(
            any(
                item["path"] == "/review/coverage/ac_refs"
                and "AC-02" in item["message"]
                for item in findings
            ),
            findings,
        )
        self.assertTrue(
            any("legacy" in item["message"] for item in findings), findings
        )

    def test_t2c_wrong_artifact_id_or_rev_is_refused(self) -> None:
        """t2c：报告绑的不是本 PRD revision → 拒绝。"""
        for name, overrides in {
            "id": {"artifact_id": "PRD-9999"},
            "rev": {"artifact_rev": REVISION + 1},
        }.items():
            with self.subTest(name=name):
                body, machine = self.fixture.write_prd()
                self.fixture.write_report(self.fixture.report(
                    body, machine, **overrides,
                ))
                findings = self.gate()
                self.assertTrue(findings)
                self.assertIn(
                    "E_REVIEW_RECORD_STALE", codes_of(findings), findings
                )
                self.assertTrue(
                    any(item["path"] == "/input/artifact" for item in findings),
                    findings,
                )

    def test_t2d_wrong_bytes_len_is_refused(self) -> None:
        """t2d：``bytes_len`` 与当前 PRD 字节不符 → 拒绝。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body, machine, bytes_len=body.stat().st_size + 1,
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_REVIEW_RECORD_STALE", codes_of(findings))
        self.assertTrue(
            any(item["path"] == "/input/artifact/bytes_len" for item in findings),
            findings,
        )

    def test_t2e_bad_coverage_item_type_is_refused(self) -> None:
        """t2e：coverage 数组里混入坏类型 → 拒绝，且类型错误不被去重掉。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(
            body,
            machine,
            coverage={
                "anchors": [],
                "req_refs": req_ids(machine) + [3],
                "ac_refs": ac_ids(machine),
                "tasks": [],
            },
        ))

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_TYPE_MISMATCH", codes_of(findings), findings)
        self.assertTrue(
            any(item["path"] == "/coverage/req_refs" for item in findings),
            findings,
        )

    def test_t2f_gate_exception_is_a_block_not_a_crash(self) -> None:
        """t2f：``gates`` 抛异常 → 非空 block，不把拒绝变成空列表。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))

        with mock.patch.object(
            review_checks, "gates", side_effect=RuntimeError("夹具：门内部坏了"),
        ):
            findings = self.gate()

        self.assertTrue(findings)
        self.assertLessEqual(
            set(codes_of(findings)),
            {"E_DECISION_INCOMPLETE", "E_DECISION_MISSING"},
            findings,
        )
        self.assertTrue(
            any("判定失败" in item["message"] for item in findings), findings
        )

    def test_t2g_gate_bad_return_shape_is_a_block_not_a_crash(self) -> None:
        """t2g：``gates`` 返回坏形状 → 非空 block，不抛 TypeError。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))

        for name, result in {
            "bad-verdict": {"registration": {"verdict": [], "findings": []}},
            "bad-findings": {"registration": {"verdict": "fail", "findings": 1}},
        }.items():
            with self.subTest(name=name):
                with mock.patch.object(
                    review_checks, "gates", return_value=result,
                ):
                    findings = self.gate()
                self.assertTrue(findings)
                self.assertLessEqual(
                    set(codes_of(findings)),
                    {"E_DECISION_INCOMPLETE", "E_DECISION_MISSING"},
                    findings,
                )

    def test_t2h_all_gate_findings_filtered_still_blocks(self) -> None:
        """t2h：gate 的失败项全被 coverage 归并时，仍返回非空 block。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))
        result = {
            "registration": {
                "verdict": "fail",
                "findings": [{
                    "code": "E_FIELD_MISSING",
                    "path": "/coverage/req_refs",
                    "message": "scope 的 REQ-01 没有被 coverage 覆盖：必须逐项覆盖",
                }],
            },
        }

        with mock.patch.object(review_checks, "gates", return_value=result):
            findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings))

    def test_t2i_snapshot_damage_is_not_mistaken_for_an_unregistered_prd(self) -> None:
        """t2i：快照自洽但与注册哈希不同 → ``E_DECISION_INCOMPLETE``，不是缺记录。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))
        snapshot = self.root / "prd" / f"{PRD_ID}.rev{REVISION}.json"
        data = json.loads(snapshot.read_text(encoding="utf-8"))
        data["machine"]["requirements"] = data["machine"]["requirements"][:-1]
        data["prd_hash"] = prd_hash(data["machine"])
        snapshot.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings), findings)
        self.assertNotIn("E_DECISION_MISSING", codes_of(findings), findings)
        self.assertTrue(
            any(
                f"prd/{PRD_ID}.rev{REVISION}.json" in item["message"]
                for item in findings
            ),
            findings,
        )
        self.assertTrue(
            any("恢复" in item["message"] for item in findings), findings
        )

    def test_t2j_unregistered_prd_is_still_decision_missing(self) -> None:
        """t2j：PRD 版本没有注册事实 → 仍是 ``E_DECISION_MISSING``。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))
        (self.root / "prd" / "REGISTRY.json").unlink()
        ledger = self.root / "ledger"
        if ledger.exists():
            for child in ledger.iterdir():
                child.unlink()
            ledger.rmdir()

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_MISSING", codes_of(findings), findings)
        self.assertTrue(
            any("prd register" in item["message"] for item in findings), findings
        )

    def test_t2k_malformed_registry_is_a_read_failure_not_an_unregistered_prd(self) -> None:
        """t2k：注册表读不了 → ``E_DECISION_INCOMPLETE``，不伪装成“未注册”。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))
        (self.root / "prd" / "REGISTRY.json").write_text(
            "{not json\n", encoding="utf-8", newline="\n",
        )

        findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings), findings)
        self.assertNotIn("E_DECISION_MISSING", codes_of(findings), findings)

    def test_t2l_coverage_non_array_is_refused_without_crash(self) -> None:
        """t2l：``coverage.req_refs`` / ``ac_refs`` 不是数组 → 拒绝且不抛异常。"""
        for field in ("req_refs", "ac_refs"):
            with self.subTest(field=field):
                body, machine = self.fixture.write_prd()
                coverage = {
                    "anchors": [],
                    "req_refs": req_ids(machine),
                    "ac_refs": ac_ids(machine),
                    "tasks": [],
                }
                coverage[field] = 1
                self.fixture.write_report(self.fixture.report(
                    body, machine, coverage=coverage,
                ))

                findings = self.gate()

                self.assertTrue(findings)
                self.assertIn(
                    "E_DECISION_INCOMPLETE", codes_of(findings), findings
                )
                self.assertTrue(
                    any(
                        item["path"] == f"/review/coverage/{field}"
                        for item in findings
                    ),
                    findings,
                )

    def test_t2m_registered_content_hash_read_failure_is_a_block(self) -> None:
        """t2m：注册事实二次读取失败（OSError）→ block，不逃成异常。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))

        with mock.patch.object(
            review_store,
            "registered_content_hash",
            side_effect=OSError("夹具：注册快照二次读取失败"),
        ):
            findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings), findings)
        self.assertTrue(
            any("注册事实不可核" in item["message"] for item in findings),
            findings,
        )

    def test_t2n_registered_revisions_read_failure_is_a_block(self) -> None:
        """t2n：注册版本集合读取失败（RuntimeError）→ block，不逃成异常。"""
        body, machine = self.fixture.write_prd()
        self.fixture.write_report(self.fixture.report(body, machine))

        with mock.patch.object(
            review_store,
            "registered_revisions",
            side_effect=RuntimeError("夹具：注册表读取失败"),
        ):
            findings = self.gate()

        self.assertTrue(findings)
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings), findings)

    def test_t6_registered_drawing_pin_skips_the_whole_gate(self) -> None:
        """t6：已有已注册图钉住该 PRD 版本 → 整段跳过（既有行为不回归）。"""
        _body, machine = self.fixture.write_prd()
        self.fixture.write_registered_drawing(machine)
        record = self.root / "reviews" / f"{PRD_ID}.rev{REVISION}.review.json"
        self.assertFalse(record.exists())

        findings = self.gate()

        self.assertEqual(findings, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
