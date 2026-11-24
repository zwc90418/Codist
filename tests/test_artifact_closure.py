"""产物闭包收据（AC-90 / REQ-71，L1.5）。

覆盖 ``drawing_artifact`` 的七条判定：无人生产、依赖闭包、同任务步骤顺序、
产物无人消费、显式豁免（warning）、traces 无产物、depends_on 只靠声明（warning）。
单元用例直接跑 ``drawing_checks.run_checks``（不 mock 严判层）；另有两组用
**全阶段 CLI** 在临时根里重放 ``01-missing-producer`` / ``03-unused-deliverable``，
断言 exit 2 且 findings 的 code 列表精确等于夹具的 ``expected_codes``。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist.code_registry import KNOWN_REJECT_CODES
from codist import drawing, prd
from codist.canonical import prd_digest, prd_hash
from codist.drawing_checks import run_checks
from codist.drawing_schema import check_structure, drawing_hash

from tests.drawing_support import strict_drawing, two_task_drawing, upgrade_to_v7
from tests import arch_support
from tests.support import write_review_record

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "executability"
PRD = json.loads((FIXTURES / "prd.json").read_text(encoding="utf-8"))

#: 产物闭包层会发出的全部码；断言只在下面这组里比对，别的层由别的收据负责。
ARTIFACT_CODES = frozenset({
    "E_ARTIFACT_UNPRODUCED",
    "E_CONSUME_OUTSIDE_DEPENDENCY",
    "E_STEP_CONSUMES_BEFORE_PRODUCE",
    "E_ARTIFACT_UNUSED",
    "W_ARTIFACT_UNUSED_EXEMPT",
    "E_TRACE_WITHOUT_ARTIFACT",
    "W_ORDER_DECLARED_ONLY",
})


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def findings_of(block: dict) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    run_checks(block, PRD, findings, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
    return findings


def codes_of(block: dict) -> list[str]:
    return [item["code"] for item in findings_of(block)]


def artifact_codes(block: dict) -> list[str]:
    return [code for code in codes_of(block) if code in ARTIFACT_CODES]


def deliverable(**fields) -> dict:
    item = {
        "id": "D-02",
        "kind": "artifact",
        "name": "产物夹具",
        "shape": "测试用交付物",
        "req_refs": ["REQ-01"],
    }
    item.update(fields)
    return item


def append_step(block: dict, task_index: int, *, run_id: str, cmd: str) -> int:
    task = block["tasks"][task_index]
    number = len(task["steps"]) + 1
    task["steps"].append({
        "n": number,
        "action": "追加步骤",
        "run": {"id": run_id, "cmd": cmd, "expect_exit": 0},
    })
    task["done_when"]["evidence"].append(run_id)
    return number


class ArtifactClosureTest(unittest.TestCase):
    def test_closed_graph_has_no_findings(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0]["produces"] = [{
            "kind": "module", "ref": "codist.demo", "step": "C-01",
        }]
        self.assertEqual(codes_of(block), [])

    def test_closed_cross_task_graph_has_no_findings(self) -> None:
        block = two_task_drawing()
        block["tasks"][0]["deliverables"][0]["produces"] = [{
            "kind": "symbol", "ref": "demo.domain#run", "step": "C-01",
        }]
        block["tasks"][1]["deliverables"][0]["consumes"] = [{
            "kind": "symbol", "ref": "demo.domain#run",
        }]
        self.assertEqual(codes_of(block), [])

    def test_explicit_consume_without_producer(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            consumes=[{"kind": "symbol", "ref": "demo.nobody#run"}],
        ))
        self.assertEqual(artifact_codes(block), ["E_ARTIFACT_UNPRODUCED"])

    def test_entrypoint_consume_without_producer(self) -> None:
        block = strict_drawing()
        block["architecture"]["entrypoints"][0]["consumes"] = [{
            "kind": "error_code", "ref": "E_MISSING",
        }]
        self.assertEqual(artifact_codes(block), ["E_ARTIFACT_UNPRODUCED"])

    def test_derived_consumption_without_producer_is_silent(self) -> None:
        """步骤跑了一个普通测试：图里没有同名产物时，不能报“无人生产”。"""
        block = strict_drawing()
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        self.assertEqual(artifact_codes(block), [])

    def test_consume_outside_dependency_names_the_later_task(self) -> None:
        block = two_task_drawing()
        block["tasks"][1]["deliverables"][0]["produces"] = [
            {"kind": "test", "ref": "tests.test_late", "step": "C-01"},
        ]
        # T02 的 depends_on 边由一条真实消费背书，避免 W_ORDER 混进本用例。
        block["tasks"][1]["deliverables"][0]["consumes"] = [
            {"kind": "symbol", "ref": "demo.domain#run"},
        ]
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        findings = findings_of(block)
        codes = [item["code"] for item in findings if item["code"] in ARTIFACT_CODES]
        self.assertEqual(codes, ["E_CONSUME_OUTSIDE_DEPENDENCY"])
        message = next(
            item["message"] for item in findings
            if item["code"] == "E_CONSUME_OUTSIDE_DEPENDENCY"
        )
        self.assertIn("后置任务", message)
        self.assertIn("T02", message)

    def test_step_consumes_before_produce(self) -> None:
        block = strict_drawing()
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        append_step(block, 0, run_id="C-04", cmd="{python} -m codist.demo run")
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "test", "ref": "tests.test_late", "step": "C-04"}],
        ))
        self.assertEqual(artifact_codes(block), ["E_STEP_CONSUMES_BEFORE_PRODUCE"])

    def test_produce_before_consume_in_same_task_passes(self) -> None:
        block = strict_drawing()
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "test", "ref": "tests.test_late", "step": "C-01"}],
        ))
        self.assertEqual(artifact_codes(block), [])

    def test_same_step_production_and_consumption_is_not_evidence(self) -> None:
        """同一步既生产又消费不算“先产后用”。"""
        block = strict_drawing()
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "test", "ref": "tests.test_late", "step": "C-03"}],
        ))
        self.assertEqual(artifact_codes(block), ["E_STEP_CONSUMES_BEFORE_PRODUCE"])

    def test_same_task_without_step_evidence_is_self_proof(self) -> None:
        block = strict_drawing()
        append_step(block, 0, run_id="C-03", cmd="{python} -m unittest tests.test_late")
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "test", "ref": "tests.test_late"}],
        ))
        codes = artifact_codes(block)
        self.assertEqual(codes, ["E_STEP_CONSUMES_BEFORE_PRODUCE"])

    def test_explicit_consume_of_own_artifact_needs_step_evidence(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            consumes=[{"kind": "error_code", "ref": "E_DEMO"}],
            produces=[{"kind": "error_code", "ref": "E_DEMO"}],
        ))
        findings = findings_of(block)
        codes = [item["code"] for item in findings if item["code"] in ARTIFACT_CODES]
        self.assertEqual(codes, ["E_STEP_CONSUMES_BEFORE_PRODUCE"])
        message = next(
            item["message"] for item in findings
            if item["code"] == "E_STEP_CONSUMES_BEFORE_PRODUCE"
        )
        self.assertIn("同一任务自证", message)
        self.assertNotIn("E_ARTIFACT_UNUSED", codes)

    def test_explicit_consume_of_own_artifact_with_step_evidence_passes(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            consumes=[{"kind": "error_code", "ref": "E_DEMO"}],
            produces=[{"kind": "error_code", "ref": "E_DEMO", "step": "C-01"}],
        ))
        self.assertEqual(artifact_codes(block), [])

    def test_unused_artifact_is_blocked(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
        ))
        self.assertEqual(artifact_codes(block), ["E_ARTIFACT_UNUSED"])

    def test_exemption_only_emits_one_warning(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
            not_consumed={"owner": "T01", "reason": "诊断码由下一张图消费"},
        ))
        findings = findings_of(block)
        codes = [item["code"] for item in findings if item["code"] in ARTIFACT_CODES]
        self.assertEqual(codes, ["W_ARTIFACT_UNUSED_EXEMPT"])
        warning = next(
            item for item in findings
            if item["code"] == "W_ARTIFACT_UNUSED_EXEMPT"
        )
        self.assertEqual(warning["severity"], "warn")
        self.assertIn("T01", warning["message"])
        self.assertIn("诊断码由下一张图消费", warning["message"])

    def test_exemption_missing_owner_still_reported_as_unused(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
            not_consumed={"reason": "没有 owner"},
        ))
        codes = codes_of(block)
        self.assertIn("E_FIELD_MISSING", codes)
        self.assertIn("E_ARTIFACT_UNUSED", codes)
        self.assertNotIn("W_ARTIFACT_UNUSED_EXEMPT", codes)

    def test_exemption_missing_reason_still_reported_as_unused(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
            not_consumed={"owner": "T01"},
        ))
        codes = codes_of(block)
        self.assertIn("E_FIELD_MISSING", codes)
        self.assertIn("E_ARTIFACT_UNUSED", codes)
        self.assertNotIn("W_ARTIFACT_UNUSED_EXEMPT", codes)

    def test_exemption_must_be_an_object(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
            not_consumed="T01 说不用",
        ))
        codes = codes_of(block)
        self.assertIn("E_TYPE_MISMATCH", codes)
        self.assertIn("E_ARTIFACT_UNUSED", codes)

    def test_trace_without_artifact(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0]["produces"] = [{
            "kind": "module", "ref": "codist.demo", "step": "C-01",
        }]
        block["tasks"][0]["deliverables"].append(deliverable(
            id="D-03", req_refs=["REQ-02"], name="第二个交付物",
        ))
        task = block["tasks"][0]
        task["traces"]["req_refs"] = ["REQ-01", "REQ-02"]
        block["scope"]["req_refs"] = ["REQ-01", "REQ-02"]
        self.assertEqual(artifact_codes(block), ["E_TRACE_WITHOUT_ARTIFACT"])

    def test_trace_without_artifact_is_not_judged_without_produces(self) -> None:
        block = strict_drawing()
        task = block["tasks"][0]
        task["traces"]["req_refs"] = ["REQ-01", "REQ-02"]
        block["scope"]["req_refs"] = ["REQ-01", "REQ-02"]
        task["deliverables"].append(deliverable(id="D-03", req_refs=["REQ-02"]))
        self.assertEqual(artifact_codes(block), [])

    def test_order_declared_only_is_a_warning(self) -> None:
        block = two_task_drawing()
        append_step(block, 1, run_id="C-04", cmd="{python} -m unittest tests.test_late")
        block["tasks"][1]["deliverables"][0]["produces"] = [
            {"kind": "test", "ref": "tests.test_late", "step": "C-01"},
        ]
        findings = findings_of(block)
        codes = [item["code"] for item in findings if item["code"] in ARTIFACT_CODES]
        self.assertEqual(codes, ["W_ORDER_DECLARED_ONLY"])
        warning = next(item for item in findings if item["code"] == "W_ORDER_DECLARED_ONLY")
        self.assertEqual(warning["severity"], "warn")
        self.assertIn("T01", warning["message"])

    def test_order_with_consumption_edge_is_silent(self) -> None:
        block = two_task_drawing()
        append_step(block, 1, run_id="C-04", cmd="{python} -m unittest tests.test_late")
        block["tasks"][1]["deliverables"][0]["produces"] = [
            {"kind": "test", "ref": "tests.test_late", "step": "C-01"},
        ]
        block["tasks"][1]["deliverables"][0]["consumes"] = [
            {"kind": "symbol", "ref": "demo.domain#run"},
        ]
        self.assertEqual(artifact_codes(block), [])

    def test_tasks_without_artifact_fields_are_not_judged_for_order(self) -> None:
        self.assertEqual(artifact_codes(two_task_drawing()), [])

    def _missing_producer_with_own_producer(self) -> dict:
        block = fixture("01-missing-producer")["block"]
        block["tasks"][0]["deliverables"][0]["produces"] = [
            {"kind": "test", "ref": "tests.test_late"},
        ]
        return block

    def test_multi_producer_without_step_still_reports_outside(self) -> None:
        """本任务 + 闭包外任务同时生产、本任务无 step：外部依赖不得被自证掩盖。"""
        block = self._missing_producer_with_own_producer()
        findings = findings_of(block)
        codes = [item["code"] for item in findings if item["code"] in ARTIFACT_CODES]
        self.assertEqual(codes, ["E_CONSUME_OUTSIDE_DEPENDENCY"])
        message = next(
            item["message"] for item in findings
            if item["code"] == "E_CONSUME_OUTSIDE_DEPENDENCY"
        )
        self.assertIn("后置任务", message)
        self.assertIn("T02", message)
        self.assertNotIn("E_STEP_CONSUMES_BEFORE_PRODUCE", codes)

    def test_multi_producer_same_step_still_reports_outside(self) -> None:
        """同一步生产+消费不算证据，外部依赖仍要报。"""
        block = self._missing_producer_with_own_producer()
        block["tasks"][0]["deliverables"][0]["produces"][0]["step"] = "C-03"
        self.assertEqual(artifact_codes(block), ["E_CONSUME_OUTSIDE_DEPENDENCY"])

    def test_multi_producer_later_step_still_reports_outside(self) -> None:
        """本任务 step 晚于消费步骤：自证不成立，外部依赖仍要报。"""
        block = self._missing_producer_with_own_producer()
        append_step(block, 0, run_id="C-04", cmd="{python} -m codist.demo run")
        block["tasks"][0]["deliverables"][0]["produces"][0]["step"] = "C-04"
        self.assertEqual(artifact_codes(block), ["E_CONSUME_OUTSIDE_DEPENDENCY"])

    def test_deleting_producer_declaration_silences_derived_consumption(self) -> None:
        """已知边界：删掉 T02 的 produces 后，T01 的派生消费不再被本层判定。

        这是“只判已声明产物”的声明完整性欠账（设计 §3.8.5 / docs/TODO.md），
        用回归用例把边界钉住，避免下一轮把“静默”误当成修复。
        """
        block = fixture("01-missing-producer")["block"]
        del block["tasks"][1]["deliverables"][0]["produces"]
        self.assertEqual(artifact_codes(block), [])

    def test_at2_does_not_judge_the_artifact_layer(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
        ))
        block["schema"] = "codist/drawing@2"
        self.assertEqual(artifact_codes(block), [])

    def test_at2_still_rejects_artifact_fields_in_structure(self) -> None:
        """@3 的字段不许悄悄扩到 @2：旧版本出现就按未定义字段拒。"""
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_UNUSED_DEMO"}],
        ))
        block["schema"] = "codist/drawing@2"
        deliverable_findings: list[dict[str, str]] = []
        check_structure(block, "list", deliverable_findings)
        self.assertIn(
            "E_FIELD_UNKNOWN", [item["code"] for item in deliverable_findings]
        )
        self.assertTrue(any("/produces" in item["path"] for item in deliverable_findings))
        self.assertIn("E_FIELD_UNKNOWN", codes_of(block))

        entry = strict_drawing()
        entry["schema"] = "codist/drawing@2"
        entry["architecture"]["entrypoints"][0]["consumes"] = [
            {"kind": "symbol", "ref": "demo.domain#run"},
        ]
        entry_findings: list[dict[str, str]] = []
        check_structure(entry, "list", entry_findings)
        self.assertIn("E_FIELD_UNKNOWN", [item["code"] for item in entry_findings])
        self.assertTrue(any("/consumes" in item["path"] for item in entry_findings))

    def test_at3_accepts_artifact_fields_in_structure(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[{"kind": "error_code", "ref": "E_DEMO"}],
        ))
        block["architecture"]["entrypoints"][0]["consumes"] = [
            {"kind": "symbol", "ref": "demo.domain#run"},
        ]
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertNotIn("E_FIELD_UNKNOWN", [item["code"] for item in findings])

    def test_null_produces_is_a_type_mismatch(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(produces=None))
        self.assertIn("E_TYPE_MISMATCH", codes_of(block))

    def test_null_consumes_is_a_type_mismatch(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(consumes=None))
        self.assertIn("E_TYPE_MISMATCH", codes_of(block))

    def test_null_not_consumed_is_a_type_mismatch(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(not_consumed=None))
        self.assertIn("E_TYPE_MISMATCH", codes_of(block))

    def test_null_entrypoint_consumes_is_a_type_mismatch(self) -> None:
        block = strict_drawing()
        block["architecture"]["entrypoints"][0]["consumes"] = None
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertIn("E_TYPE_MISMATCH", [item["code"] for item in findings])

    def test_produces_entry_shapes_are_structural(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(
            produces=[
                {"kind": "nonsense", "ref": "x"},
                {"kind": "test", "ref": ""},
                {"kind": "test", "ref": "tests.test_late", "step": "C-99"},
            ],
        ))
        codes = codes_of(block)
        self.assertIn("E_TYPE_MISMATCH", codes)
        self.assertIn("E_FIELD_MISSING", codes)
        self.assertIn("E_EVIDENCE_UNKNOWN", codes)

    def test_produces_must_be_non_empty(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append(deliverable(produces=[]))
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(block))


class FullStageCliTest(unittest.TestCase):
    """01/03 用真实 CLI 重放：临时根里注册 PRD、写图、干跑记录，再跑全阶段。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.prd_block = copy.deepcopy(PRD)
        cls.prd_block["confirmation"]["digest"] = prd_digest(
            cls.prd_block["requirements"], cls.prd_block["acceptance"]
        )
        # REQ-109：operator 签名必须带显式授权来源；夹具补上，测的仍是闭包而不是身份。
        cls.prd_block["confirmation"]["authorization"] = (
            "operator@2026-10-19T13:52:00Z:夹具操作员确认（DRW-0001 闭包测试）"
        )

    def materialize_ac_target(self, root: Path) -> None:
        """REQ-112：AC-01 的 ``tests.test_demo`` 必须在根里真的解析得到。

        旧实现靠 ``root/src`` 不存在整段短路；现在缺目录不再等于通过，所以夹具根
        要么有解析目标、要么按声明判——这两条收据要证明的是产物闭包，不是 AC 门，
        因此把 AC 的测试目标建出来。
        """
        (root / "tests").mkdir(exist_ok=True)
        (root / "tests" / "test_demo.py").write_text("# 夹具\n", encoding="utf-8")

    def make_root(self, directory: str) -> Path:
        root = Path(directory) / "repo"
        for relative in ("prd", "drawings", "docs", "dispatch/DRW-0001", "ledger"):
            (root / relative).mkdir(parents=True)
        return root

    def register_prd(self, root: Path) -> None:
        body = json.dumps(self.prd_block, ensure_ascii=False, indent=2)
        (root / "prd" / "PRD-0001.md").write_text(
            f"# PRD-0001\n\n正文只解释，不是契约。\n\n```codist-prd\n{body}\n```\n",
            encoding="utf-8",
        )
        (root / "docs" / "plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": "M1", "after": []}]}, ensure_ascii=False),
            encoding="utf-8",
        )
        result = prd.register_file(root / "prd" / "PRD-0001.md", root=root, today=date(2026, 11, 19))
        self.assertTrue(result["ok"], result.get("findings"))
        write_review_record(root, self.prd_block)
        arch_support.install(root)

    def run_block(
        self, root: Path, block: dict, *, as_json: bool = True
    ) -> tuple[int, object]:
        block = copy.deepcopy(block)
        # PRD 夹具补了 manual 的 why/judge/due（REQ-115/AC-141），旧 pin 的 hash
        # 必然过期；按当前 PRD 内容重算，判的仍是产物闭包而不是一个过期 pin。
        block["prd"] = {
            "id": self.prd_block["prd_id"],
            "rev": self.prd_block["revision"],
            "hash": prd_hash(self.prd_block),
        }
        for task in block.get("tasks") or []:
            traces = task.get("traces") if isinstance(task, dict) else None
            if isinstance(traces, dict) and "prd" in traces:
                traces["prd"] = copy.deepcopy(block["prd"])
        block["confirmation"] = {
            "by": "operator",
            "at": "2026-11-03T00:00:00.000Z",
            "drawing_hash": drawing_hash(block),
        }
        body = json.dumps(block, ensure_ascii=False, indent=2)
        drawing_path = root / "drawings" / "DRW-0001.md"
        drawing_path.write_text(
            f"# DRW-0001\n\n正文只解释，不是契约。\n\n```codist-drawing\n{body}\n```\n",
            encoding="utf-8",
        )
        (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text(
            f"drawing_hash: {drawing_hash(block)}\n"
            "at: 2026-11-24T20:00:00+08:00\n"
            "# 干跑记录\n\n本稿 rev1 没有缺口。\n", encoding="utf-8"
        )
        argv = [
            "check", str(drawing_path), "--root", str(root),
            "--stage", "full", "--require-checks",
        ]
        if as_json:
            argv.append("--json")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = drawing.main(argv)
        return (code, json.loads(output.getvalue()) if as_json else output.getvalue())

    def run_fixture(self, root: Path, name: str) -> tuple[int, object]:
        return self.run_block(root, fixture(name)["block"])

    def test_01_missing_producer_full_stage(self) -> None:
        item = fixture("01-missing-producer")
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            self.materialize_ac_target(root)
            self.register_prd(root)
            code, findings = self.run_fixture(root, "01-missing-producer")
        self.assertEqual(code, 2, findings)
        self.assertEqual(
            sorted(item["code"] for item in findings),
            sorted(item["expected_codes"]),
        )

    def test_03_unused_deliverable_full_stage(self) -> None:
        item = fixture("03-unused-deliverable")
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            self.materialize_ac_target(root)
            self.register_prd(root)
            code, findings = self.run_fixture(root, "03-unused-deliverable")
        self.assertEqual(code, 2, findings)
        self.assertEqual(
            sorted(item["code"] for item in findings),
            sorted(item["expected_codes"]),
        )

    def test_exemption_is_a_warning_and_still_registers(self) -> None:
        """豁免生效：只有 W_ 警告，图仍然注册/落盘，CLI 退 0。"""
        block = strict_drawing()
        arch_support.pin(block)
        upgrade_to_v7(block)
        block["tasks"][0]["deliverables"].append(deliverable(
            # @7 起 produces 的 error_code 必须是已登记码：用真码，产物仍无人消费。
            produces=[{"kind": "error_code", "ref": "E_TECH_SUBSET"}],
            not_consumed={"owner": "T01", "reason": "诊断码由下一张图消费"},
        ))
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            self.materialize_ac_target(root)
            self.register_prd(root)
            code, findings = self.run_block(root, block)
            artifact = root / "drawings" / "DRW-0001.rev1.json"
            created = artifact.is_file()
        self.assertEqual(code, 0, findings)
        self.assertEqual(
            [item["code"] for item in findings], ["W_ARTIFACT_UNUSED_EXEMPT"]
        )
        self.assertTrue(created, "只有 warning 时也必须完成注册落盘")

    def test_unreachable_ac_is_still_a_block(self) -> None:
        """REQ-64 严格门：不可达 AC 仍然是 block，不能因 warning 口径被放行。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            (root / "src").mkdir()
            self.register_prd(root)
            code, findings = self.run_block(root, strict_drawing())
        self.assertEqual(code, 2, findings)
        unreachable = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertTrue(unreachable, findings)
        self.assertTrue(all(item["severity"] == "block" for item in unreachable))

    def test_unreachable_ac_non_json_is_coded(self) -> None:
        """非 --json 出口也要打得开：每个码都必须能在终态码表里取到 fix。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            (root / "src").mkdir()
            self.register_prd(root)
            code, output = self.run_block(root, strict_drawing(), as_json=False)
        self.assertEqual(code, 2, output)
        self.assertTrue(output.startswith("E_AC_UNREACHABLE "), output)
        self.assertIn("fix:", output)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
