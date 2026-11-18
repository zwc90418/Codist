"""M5B R2 / DRW-0017 T01：七条新静态规则的验收夹具（AC-142…148 + C-08）。

AC-142…148 的 case 类方法名与 PRD 逐字一致；``TechSubset`` 按 REQ-124
（AC-149）迁到显式 ``tech`` 声明口径，四条件在 ``tests/test_m5c_rules.py``；
``Legacy`` 把“@7 之前的已注册图不回扫”变成可复跑断言。所有拒/过都真的走检查函数、
``drawing.validate_machine`` 或**不替换检查器**的 ``drawing.check_file``
（RV-05/RV-11 的真实全链），不断言整句中文文案。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from codist import arch_schema, declarations, drawing
from codist import arch, arch_register, prd
from codist.canonical import prd_hash
from codist.closure_model import case_and_manual_policy
from codist.drawing_schema import drawing_hash
from codist.drawing_checks import (
    check_created_coverage,
    check_deliverable_index,
    check_steps,
    check_tech_subset,
    check_triggers,
    check_wiring_reachable,
)
from codist.drawing_parse import parse_document
from codist.ledger_store import Ledger

from tests import arch_support
from tests.change_support import write_dry_run
from tests.drawing_support import (
    DEMO_AUTHORITY,
    drawing_markdown,
    minimal_drawing,
    signed_compliant,
)
from tests.support import (
    ROOT,
    codes_of,
    sample_block,
    sample_markdown,
    signed_sample,
    write_review_record,
)
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry

NEW_CODES = frozenset(
    {
        "E_STEP_INTENT",
        "E_DELIVERABLE_INDEX",
        "E_CREATED_COVERAGE",
        "E_TECH_SUBSET",
        "E_WIRING_UNREACHABLE",
        "E_TRIGGER_UNKNOWN",
    }
)


def _paths(findings: list[dict[str, str]], code: str) -> list[str]:
    return [item["path"] for item in findings if item["code"] == code]


def _run(check, block: dict, **kwargs) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check(block, findings, **kwargs)
    return findings


def _at7(block: dict) -> dict:
    block["schema"] = "codist/drawing@7"
    return block


def _full_at7() -> dict:
    """能过结构门的 @7 图纸：钉测试 ARCH，一步 green，交付物有基础设施索引。"""
    block = _at7(minimal_drawing(sample_block(), schema="codist/drawing@7"))
    arch_support.pin(block)
    block["schema"] = "codist/drawing@7"
    task = block["tasks"][0]
    step = task["steps"][0]
    step["do"] = "写测试并实现"
    step["intent"] = "green"
    step["expect"] = "tests.test_demo 通过，退出 0"
    task["declarations"]["created"] = [
        {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
    ]
    deliverable = task["deliverables"][0]
    deliverable["req_refs"] = ["REQ-01"]
    deliverable["infrastructure"] = {
        "owner": "demo.domain",
        "reason": "装配 demo 入口需要的基础设施",
    }
    return block


def _validate_at7(block: dict) -> list[dict[str, str]]:
    """走 ``drawing.validate_machine``，证明规则真的接进了 drawing check。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        arch_support.install(root)
        events = Ledger(root).verified_events()
        return drawing.validate_machine(
            block,
            stage="list",
            prd_block=sample_block(),
            ledger_events=events,
            root=root,
        )


def _clean_at7_block() -> dict:
    """真正能过完整 ``drawing.check_file`` 的 @7 正例（RV-11 c4 的入口正例）。"""
    block = signed_compliant(sample_block())
    arch_support.pin(block)
    block["schema"] = "codist/drawing@7"
    task = block["tasks"][0]
    steps = task["steps"]
    steps[0].update(
        {
            "do": "写测试并实现 demo 入口",
            "intent": "green",
            "expect": "tests.test_demo 退出 0",
        }
    )
    steps[1].update(
        {
            "do": "跑 demo 入口并核对退出码",
            "intent": "green",
            "expect": "entrypoint:EP-01 退出 0",
        }
    )
    task["declarations"]["created"] = [
        {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
    ]
    task["declarations"]["authority_of"] = [DEMO_AUTHORITY, "demo.cli#run"]
    task["deliverables"][0]["infrastructure"] = {
        "owner": "demo.domain",
        "reason": "demo 入口装配所需基础设施",
    }
    architecture = block["architecture"]
    architecture["wiring"][0]["to"] = "demo.cli#run"
    architecture["wiring"].append(
        {
            "id": "W-02",
            "from": "demo.cli#run",
            "to": DEMO_AUTHORITY,
            "negative_case": "只打到 domain 的坏输入返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {
                "cmd": "{python} -m codist.demo run --value bad",
                "expect_exit": 2,
                "error_code": "E_CMD_NOT_PORTABLE",
            },
        }
    )
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    return block


@contextlib.contextmanager
def _clean_at7_root():
    """临时 root：注册 PRD 与测试 ARCH，写出干净 @7 图纸，**不替换任何检查器**。

    调用方在 ``with`` 里改图后直接 ``drawing.check_file(..., stage="full")``；
    这是 RV-05/RV-11 要求的“真实全链”。

    除新规则本身要求的件（``confirmation``/pin/``declarations``/``deliverables``）
    外，真实注册还会判两件与规则无关的必要件，故一并补齐：``docs/plan.milestones.json``
    （``milestone_confirmed`` 的前提）与 ``dispatch/<id>/dry-run.md``（首稿干跑记录）。
    新增/改写图纸必须连同 ``confirmation.drawing_hash`` 一起重签，否则会先被签字门拒。
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "prd").mkdir()
        prd_path = root / "prd" / "PRD-0001.md"
        prd_path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
        assert prd.register_file(prd_path, root=root)["ok"]
        write_review_record(root, signed_sample())
        arch_support.install(root)
        (root / "docs").mkdir()
        block = _clean_at7_block()
        (root / "docs" / "plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": block["milestone"], "after": []}]}),
            encoding="utf-8",
        )
        (root / "dispatch" / block["drawing_id"]).mkdir(parents=True)
        (root / "drawings").mkdir()
        path = root / "drawings" / "DRW-0001.md"
        path.write_text(drawing_markdown(block), encoding="utf-8")
        write_dry_run(root, block)
        yield root, path


def _rewrite_at7(root: Path, path: Path, block: dict) -> None:
    """改图后重签并重写干跑记录（两者都绑定本块 drawing_hash）。"""
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    path.write_text(drawing_markdown(block), encoding="utf-8")
    write_dry_run(root, block)


def _full_at7_with_test_ref(ref: str) -> list[dict[str, str]]:
    """真实完整入口探针：把交付物改成 ``produces=[{kind:test,ref}]`` 后跑 full。

    与 RV-15 的评审场景一致：``src/codist/demo.py`` 真实存在，``created`` 只覆盖
    ``tests/test_demo.py``；不替换任何检查器。
    """
    with _clean_at7_root() as (root, path):
        (root / "src" / "codist").mkdir(parents=True)
        (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
        block = _at7_block_of(path)
        deliverable = block["tasks"][0]["deliverables"][0]
        deliverable.pop("infrastructure", None)
        deliverable["produces"] = [{"kind": "test", "ref": ref}]
        block["tasks"][0]["declarations"]["created"] = [
            {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
        ]
        _rewrite_at7(root, path, block)
        return drawing.check_file(path, stage="full", root=root)


def _at7_block_of(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    body = text.split("```codist-drawing\n", 1)[1].split("\n```", 1)[0]
    return json.loads(body)


# --------------------------------------------------------------------------- #
# AC-142：步骤红绿意图
# --------------------------------------------------------------------------- #


class StepIntent(unittest.TestCase):
    def test_missing_intent_rejected(self) -> None:
        block = _full_at7()
        block["tasks"][0]["steps"][0].pop("intent")
        findings = _validate_at7(block)
        self.assertIn("E_STEP_INTENT", codes_of(findings))
        self.assertIn("/tasks/0/steps/0/intent", _paths(findings, "E_STEP_INTENT"))

    def test_invalid_intent_rejected(self) -> None:
        block = _full_at7()
        block["tasks"][0]["steps"][0]["intent"] = "yellow"
        findings = _validate_at7(block)
        self.assertIn("/tasks/0/steps/0/intent", _paths(findings, "E_STEP_INTENT"))

    def test_run_only_step_rejected(self) -> None:
        block = _full_at7()
        task = block["tasks"][0]
        task["steps"][0] = {"n": 1, "run": task["steps"][0]["run"]}
        findings = _validate_at7(block)
        paths = _paths(findings, "E_STEP_INTENT")
        self.assertIn("/tasks/0/steps/0/do", paths)
        self.assertIn("/tasks/0/steps/0/intent", paths)
        self.assertIn("/tasks/0/steps/0/expect", paths)

    def test_green_complete_step_accepted(self) -> None:
        """RV-11 c4：不走 ``fake_checkers``，真实 ``check_file(stage='full')`` 0 block。

        ``_clean_at7_block`` 带真实 ``confirmation``（含重算的 ``drawing_hash``）、
        钉住注册 PRD/ARCH 的 pin、任务 ``declarations``/``steps``/``deliverables``；
        临时 root 真实注册 PRD 与 ARCH。断言 **0 block**；warning 逐条列出。
        """
        with _clean_at7_root() as (root, path):
            findings = drawing.check_file(path, stage="full", root=root)
        blocks = [item for item in findings if item["severity"] == "block"]
        self.assertEqual(blocks, [], blocks)
        warns = [item for item in findings if item["severity"] != "block"]
        self.assertEqual(
            [item["code"] for item in warns if item["code"].startswith(("E_STEP", "E_CREATED",
                                                                       "E_DELIVERABLE",
                                                                       "E_TECH", "E_WIRING",
                                                                       "E_TRIGGER"))],
            [],
            warns,
        )

    def test_green_backtick_word_rejected(self) -> None:
        """RV-05 r3：反引号里的单词（``ok``）不是可观察 token。

        直接 ``check_steps(version=7)`` 与真实 ``drawing.check_file(stage='full')``
        必须同结论：都报 ``E_STEP_INTENT /tasks/0/steps/0/expect``。
        """
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            block["tasks"][0]["steps"][0]["expect"] = "`ok`"
            _rewrite_at7(root, path, block)
            direct: list[dict[str, str]] = []
            check_steps(block, direct, version=7)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertIn("/tasks/0/steps/0/expect", _paths(direct, "E_STEP_INTENT"))
        self.assertIn("/tasks/0/steps/0/expect", _paths(findings, "E_STEP_INTENT"))
        # 反引号里含可观察 token（路径/退出码）时同一位置通过。
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            block["tasks"][0]["steps"][0]["expect"] = "`tests/test_demo.py` 退出 0"
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertNotIn("E_STEP_INTENT", codes_of(findings))

    def test_red_zero_exit_reports_step_intent(self) -> None:
        """RV-05 r3：``intent=red`` 的 ``expect_exit=0`` 必须报 ``E_STEP_INTENT``。

        ``E_RED_EXPECT_ZERO``（REQ-42）只能作为附加码；直接调用与真实完整入口都要
        在 ``/tasks/0/steps/1/run/expect_exit`` 给出 ``E_STEP_INTENT``。
        """
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            step = block["tasks"][0]["steps"][1]
            step["intent"] = "red"
            step["expect"] = "entrypoint:EP-01 对坏参数返回 2"
            step["run"]["cmd"] = "{python} -m codist.demo run --bad"
            step["run"]["expect_exit"] = 0
            _rewrite_at7(root, path, block)
            direct: list[dict[str, str]] = []
            check_steps(block, direct, version=7)
            findings = drawing.check_file(path, stage="full", root=root)
        for label, group in (("direct", direct), ("full", findings)):
            with self.subTest(entry=label):
                self.assertIn(
                    "/tasks/0/steps/1/run/expect_exit",
                    _paths(group, "E_STEP_INTENT"),
                )
        self.assertIn("E_RED_EXPECT_ZERO", codes_of(direct))

    def test_vague_observable_rejected_at_real_entry(self) -> None:
        """RV-05 r2：``expect='maybe'`` 必须在真实 ``check_file(stage='full')`` 也拒。"""
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            block["tasks"][0]["steps"][0]["expect"] = "maybe"
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertIn("/tasks/0/steps/0/expect", _paths(findings, "E_STEP_INTENT"))
        self.assertTrue(
            any(item["severity"] == "block" for item in findings),
            [item for item in findings if item["severity"] == "block"],
        )

    def test_red_edge_forged_by_command_comment_rejected(self) -> None:
        """RV-05 r2：``run.cmd`` 注释里的入口名不算“走到了这条边”。

        真实 entrypoint 命令是 ``{python} -m codist.demo run``；red 用
        ``python -c "raise SystemExit(2)" # codist.demo run`` 冒充调用，注释不执行，
        必须在真实 ``check_file(stage='full')`` 上报 E_STEP_INTENT。
        """
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            step = block["tasks"][0]["steps"][1]
            step["intent"] = "red"
            step["expect"] = "entrypoint:EP-01 对坏参数返回 2"
            step["run"]["cmd"] = (
                '{python} -c "raise SystemExit(2)" # codist.demo run'
            )
            step["run"]["expect_exit"] = 2
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
            self.assertIn("/tasks/0/steps/1/expect", _paths(findings, "E_STEP_INTENT"))
            self.assertTrue(
                any(item["severity"] == "block" for item in findings),
                [item for item in findings if item["severity"] == "block"],
            )
            # 同一块改成真的走到入口的命令后，同一条边不再被拒。
            step["run"]["cmd"] = "{python} -m codist.demo run --bad"
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertNotIn("E_STEP_INTENT", codes_of(findings))

    def test_red_without_real_edge_rejected(self) -> None:
        block = _clean_at7_block()
        step = block["tasks"][0]["steps"][1]
        step["intent"] = "red"
        step["expect"] = "坏参数退出 2"
        step["run"]["cmd"] = "{python} -m codist.demo run --bad"
        step["run"]["expect_exit"] = 2
        findings: list[dict[str, str]] = []
        check_steps(block, findings, version=7)
        self.assertIn("/tasks/0/steps/1/expect", _paths(findings, "E_STEP_INTENT"))

    def test_red_with_real_edge_accepted(self) -> None:
        block = _clean_at7_block()
        step = block["tasks"][0]["steps"][1]
        step["intent"] = "red"
        step["expect"] = "entrypoint:EP-01 对坏参数返回 2"
        step["run"]["cmd"] = "{python} -m codist.demo run --bad"
        step["run"]["expect_exit"] = 2
        findings: list[dict[str, str]] = []
        check_steps(block, findings, version=7)
        self.assertNotIn("E_STEP_INTENT", codes_of(findings))


# --------------------------------------------------------------------------- #
# AC-143：组件需求覆盖
# --------------------------------------------------------------------------- #


def _components_block(*components: dict) -> dict:
    return {"schema": "codist/arch@3", "components": list(components)}


def _prd_with(*req_ids: str) -> dict:
    return {"requirements": [{"req_id": req_id} for req_id in req_ids]}


class ComponentReqRefs(unittest.TestCase):
    def test_missing_req_refs_rejected(self) -> None:
        block = _components_block({"id": "component-a"})
        findings = arch_schema.check_component_reqs(
            block, _prd_with("REQ-01"), registered=False
        )
        self.assertIn("E_ARCH_FIELD_MISSING", codes_of(findings))
        self.assertIn("/components/0/req_refs", _paths(findings, "E_ARCH_FIELD_MISSING"))
        # 也走 validate 的装配点（arch_register 未来传入 registered/PRD 时同一条规则）。
        validated = arch_schema.validate(
            block, prd_block=_prd_with("REQ-01"), registered=False
        )
        self.assertIn(
            "/components/0/req_refs", _paths(validated, "E_ARCH_FIELD_MISSING")
        )
        # 已注册的历史版本不回扫：同一块按 registered=True 不报。
        self.assertEqual(
            arch_schema.check_component_reqs(
                block, _prd_with("REQ-01"), registered=True
            ),
            [],
        )

    def test_unknown_req_rejected(self) -> None:
        block = _components_block({"id": "component-a", "req_refs": ["REQ-99"]})
        findings = arch_schema.check_component_reqs(
            block, _prd_with("REQ-01"), registered=False
        )
        self.assertIn("E_ARCH_REF_UNKNOWN", codes_of(findings))
        self.assertIn(
            "/components/0/req_refs/0", _paths(findings, "E_ARCH_REF_UNKNOWN")
        )

    def test_uncovered_req_warned(self) -> None:
        block = _components_block({"id": "component-a", "req_refs": ["REQ-01"]})
        findings = arch_schema.check_component_reqs(
            block, _prd_with("REQ-01", "REQ-02"), registered=False
        )
        warnings = [item for item in findings if item["code"] == "W_ARCH_REQ_UNCOVERED"]
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["severity"], "warn")
        self.assertEqual(warnings[0]["path"], "/components")
        self.assertIn("REQ-02", warnings[0]["message"])

    def test_complete_coverage_accepted(self) -> None:
        block = _components_block(
            {"id": "component-a", "req_refs": ["REQ-01"]},
            {"id": "component-b", "req_refs": ["REQ-02"]},
        )
        self.assertEqual(
            arch_schema.check_component_reqs(
                block, _prd_with("REQ-01", "REQ-02"), registered=False
            ),
            [],
        )


# --------------------------------------------------------------------------- #
# AC-144：交付物文件级生产索引
# --------------------------------------------------------------------------- #


def _deliverable_block(deliverable: dict) -> dict:
    return {
        "schema": "codist/drawing@7",
        "architecture": {
            "modules": [{"id": "demo.domain", "path_prefix": "src/codist/demo.py"}],
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": [
            {
                "task_id": "T01",
                "steps": [
                    {
                        "n": 1,
                        "run": {
                            "id": "C-01",
                            "cmd": "{python} -m unittest tests.test_demo",
                            "expect_exit": 0,
                        },
                    }
                ],
                "declarations": {"authority_of": ["demo.domain#run"]},
                "deliverables": [deliverable],
            }
        ],
    }


class DeliverableIndex(unittest.TestCase):
    def test_missing_both_rejected(self) -> None:
        block = _deliverable_block(
            {"id": "D-01", "kind": "artifact", "name": "demo", "shape": "x"}
        )
        findings = _run(check_deliverable_index, block, version=7)
        self.assertIn("E_DELIVERABLE_INDEX", codes_of(findings))
        self.assertIn(
            "/tasks/0/deliverables/0", _paths(findings, "E_DELIVERABLE_INDEX")
        )

    def test_unknown_symbol_rejected(self) -> None:
        block = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "produces": [{"kind": "symbol", "ref": "demo.domain#ghost"}],
            }
        )
        findings = _run(check_deliverable_index, block, version=7)
        self.assertIn(
            "/tasks/0/deliverables/0/produces/0/ref",
            _paths(findings, "E_DELIVERABLE_INDEX"),
        )
        # error_code 也必须真的在本图 drawing_codes 码表里。
        fake = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "produces": [{"kind": "error_code", "ref": "FAKE_CODE"}],
            }
        )
        self.assertIn(
            "/tasks/0/deliverables/0/produces/0/ref",
            _paths(
                _run(check_deliverable_index, fake, version=7),
                "E_DELIVERABLE_INDEX",
            ),
        )

    def test_infrastructure_without_owner_rejected(self) -> None:
        block = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "infrastructure": {"reason": "外部基础设施"},
            }
        )
        findings = _run(check_deliverable_index, block, version=7)
        self.assertIn(
            "/tasks/0/deliverables/0/infrastructure/owner",
            _paths(findings, "E_DELIVERABLE_INDEX"),
        )
        # owner 必须是本图任务或声明模块；reason 也不能空。
        wrong_owner = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "infrastructure": {"owner": "no_such_module", "reason": "x"},
            }
        )
        self.assertIn(
            "/tasks/0/deliverables/0/infrastructure/owner",
            _paths(
                _run(check_deliverable_index, wrong_owner, version=7),
                "E_DELIVERABLE_INDEX",
            ),
        )
        no_reason = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "infrastructure": {"owner": "demo.domain"},
            }
        )
        self.assertIn(
            "/tasks/0/deliverables/0/infrastructure/reason",
            _paths(
                _run(check_deliverable_index, no_reason, version=7),
                "E_DELIVERABLE_INDEX",
            ),
        )

    def test_complete_index_accepted(self) -> None:
        block = _deliverable_block(
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "demo",
                "shape": "x",
                "produces": [{"kind": "symbol", "ref": "demo.domain#run"}],
            }
        )
        self.assertNotIn(
            "E_DELIVERABLE_INDEX",
            codes_of(_run(check_deliverable_index, block, version=7)),
        )
        block["tasks"][0]["deliverables"][0].pop("produces")
        block["tasks"][0]["deliverables"][0]["infrastructure"] = {
            "owner": "demo.domain",
            "reason": "外部基础设施",
        }
        self.assertNotIn(
            "E_DELIVERABLE_INDEX",
            codes_of(_run(check_deliverable_index, block, version=7)),
        )

    def test_test_created_covering_future_file_accepted(self) -> None:
        """RV-06 裁决 a：``kind=test`` 由本图 created 覆盖、文件尚不存在 → 通过。

        REQ-120 最后一句只要求“引用不到任务**且**文件不存在”才拒：created 声明了
        该路径，测试还没创建也允许注册（否则新图的测试永远写不出来）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test", "ref": "tests/test_future.py"}],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": "tests/test_future.py", "reason": "本任务创建"}
            ]
            self.assertFalse((root / "tests" / "test_future.py").exists())
            self.assertNotIn(
                "E_DELIVERABLE_INDEX",
                codes_of(_run(check_deliverable_index, block, version=7, root=root)),
            )
            # 既无 created 又无文件：同一 ref 必须拒。
            block["tasks"][0]["declarations"]["created"] = []
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )

    def test_test_existing_file_without_method_rejected(self) -> None:
        """RV-06 裁决 b：文件已在工作树里存在时，引用的方法必须按 AST 存在。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "test_present.py").write_text(
                "class DemoTest:\n"
                "    def test_present(self):\n"
                "        pass\n",
                encoding="utf-8",
            )
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [
                        {"kind": "test", "ref": "tests/test_present.py::DemoTest.test_gone"}
                    ],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": "tests/test_present.py", "reason": "本任务创建"}
            ]
            findings = _run(check_deliverable_index, block, version=7, root=root)
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(findings, "E_DELIVERABLE_INDEX"),
            )
            # 文件存在且方法存在 → 同一形状通过。
            block["tasks"][0]["deliverables"][0]["produces"][0]["ref"] = (
                "tests/test_present.py::DemoTest.test_present"
            )
            self.assertNotIn(
                "E_DELIVERABLE_INDEX",
                codes_of(_run(check_deliverable_index, block, version=7, root=root)),
            )

    def test_test_ref_outside_tests_rejected(self) -> None:
        """RV-06 r3：``kind=test`` 只认 tests/ 归宿，``src/`` 路径一律拒。

        反例按评审场景构造：``src/codist/demo.py`` 真实存在，但本图 ``created``
        只覆盖 ``tests/test_demo.py``——既不是存在的 tests/ 文件，也没有被 created
        覆盖，必须 ``E_DELIVERABLE_INDEX``。dotted 的 ``tests.test_demo`` 在 created
        覆盖下通过（第三种归宿）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "codist").mkdir(parents=True)
            (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test", "ref": "src/codist/demo.py"}],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
            ]
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )
            # dotted 目标解析到被 created 覆盖的 tests 文件 → 通过。
            block["tasks"][0]["deliverables"][0]["produces"][0]["ref"] = "tests.test_demo"
            self.assertNotIn(
                "E_DELIVERABLE_INDEX",
                codes_of(_run(check_deliverable_index, block, version=7, root=root)),
            )

    def test_test_ref_malformed_rejected(self) -> None:
        """RV-18：非字符串 / 缺失 ref 必须结构化拒绝，不能抛 AttributeError。

        ``None``、数字、对象与缺 ``ref`` 键四种畸形输入，直接调用都要返回
        ``E_DELIVERABLE_INDEX /tasks/0/deliverables/0/produces/0/ref``；真实完整入口
        对 ``None`` 同样返回该码（不再 traceback / exit 1）。
        """
        for ref in (None, 123, {}):
            with self.subTest(ref=ref), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                block = _deliverable_block(
                    {
                        "id": "D-01",
                        "kind": "artifact",
                        "name": "demo",
                        "shape": "x",
                        "produces": [{"kind": "test", "ref": ref}],
                    }
                )
                self.assertIn(
                    "/tasks/0/deliverables/0/produces/0/ref",
                    _paths(
                        _run(check_deliverable_index, block, version=7, root=root),
                        "E_DELIVERABLE_INDEX",
                    ),
                )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test"}],
                }
            )
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            deliverable = block["tasks"][0]["deliverables"][0]
            deliverable.pop("infrastructure", None)
            deliverable["produces"] = [{"kind": "test", "ref": None}]
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertIn("E_DELIVERABLE_INDEX", codes_of(findings))

    def test_test_ref_through_directory_link_rejected(self) -> None:
        """RV-16：``tests/alias`` 目录链接指向 ``src/``，目标文件尚不存在也不能放行。

        真实归宿必须无条件解析：``tests/alias/test_future.py`` 的解析结果是
        ``src/codist/test_future.py``，不在 ``tests/`` 下，即使 created 覆盖了
        这个 ref、文件还没创建，也必须 ``E_DELIVERABLE_INDEX``；直接调用与真实
        ``drawing.check_file(stage='full')`` 同结论。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "src" / "codist"
            source.mkdir(parents=True)
            link = root / "tests" / "alias"
            link.parent.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                done = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(source)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            else:
                link.symlink_to(source, target_is_directory=True)
            ref = "tests/alias/test_future.py"
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test", "ref": ref}],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": ref, "reason": "声明创建（链接指向 src/）"}
            ]
            self.assertFalse((source / "test_future.py").exists())
            findings = _run(check_deliverable_index, block, version=7, root=root)
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(findings, "E_DELIVERABLE_INDEX"),
            )
            # RV-17 强化：路径链上的 reparse point 在解析前就被点名拒绝。
            self.assertIn(
                "链接",
                next(
                    item["message"]
                    for item in findings
                    if item["code"] == "E_DELIVERABLE_INDEX"
                ),
            )
        with _clean_at7_root() as (root, path):
            source = root / "src" / "codist"
            source.mkdir(parents=True)
            link = root / "tests" / "alias"
            link.parent.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                done = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(source)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            else:
                link.symlink_to(source, target_is_directory=True)
            block = _at7_block_of(path)
            deliverable = block["tasks"][0]["deliverables"][0]
            deliverable.pop("infrastructure", None)
            deliverable["produces"] = [{"kind": "test", "ref": ref}]
            block["tasks"][0]["declarations"]["created"] = [
                {"path": ref, "reason": "声明创建（链接指向 src/）"}
            ]
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertIn("E_DELIVERABLE_INDEX", codes_of(findings))

    def test_test_ref_with_tests_root_link_rejected(self) -> None:
        """RV-17：``tests`` 根目录自身是指向 ``src/codist`` 的链接时也必须拒。

        允许的物理边界锚定在项目根之下，不能被 ``tests`` 这一层的链接改写成
        ``src/``；目标不存在（created 覆盖）与目标已存在两种情况都要在直接调用与
        真实 ``drawing.check_file(stage='full')`` 下拒。
        """
        ref = "tests/test_future.py"

        def make_root_link(root: Path) -> Path:
            source = root / "src" / "codist"
            source.mkdir(parents=True)
            link = root / "tests"
            if os.name == "nt":
                done = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(source)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            else:
                link.symlink_to(source, target_is_directory=True)
            return source

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = make_root_link(root)
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test", "ref": ref}],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": ref, "reason": "声明创建（tests 根链接指向 src/）"}
            ]
            self.assertFalse((source / "test_future.py").exists())
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )
            # 目标真实存在时同样拒（解析后就是 src/ 下的文件）。
            (source / "test_future.py").write_text("VALUE = 1\n", encoding="utf-8")
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )

        with _clean_at7_root() as (root, path):
            source = make_root_link(root)
            block = _at7_block_of(path)
            deliverable = block["tasks"][0]["deliverables"][0]
            deliverable.pop("infrastructure", None)
            deliverable["produces"] = [{"kind": "test", "ref": ref}]
            block["tasks"][0]["declarations"]["created"] = [
                {"path": ref, "reason": "声明创建（tests 根链接指向 src/）"}
            ]
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
            self.assertIn("E_DELIVERABLE_INDEX", codes_of(findings))
            (source / "test_future.py").write_text("VALUE = 1\n", encoding="utf-8")
            findings = drawing.check_file(path, stage="full", root=root)
        self.assertIn("E_DELIVERABLE_INDEX", codes_of(findings))

    def test_test_ref_with_parent_segment_rejected(self) -> None:
        """RV-15：``tests/../src/...`` 字符串前缀是 tests/，解析后却在 src/。

        直接调用与真实 ``drawing.check_file(stage='full')`` 都必须
        ``E_DELIVERABLE_INDEX /tasks/0/deliverables/0/produces/0/ref``。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "codist").mkdir(parents=True)
            (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [{"kind": "test", "ref": "tests/../src/codist/demo.py"}],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
            ]
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )
        self.assertIn(
            "E_DELIVERABLE_INDEX",
            codes_of(_full_at7_with_test_ref("tests/../src/codist/demo.py")),
        )

    def test_test_ref_with_dot_parent_segment_rejected(self) -> None:
        """RV-15：``tests/./../src/...`` 折叠 ``.`` 后仍带 ``..``，同样必须拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "codist").mkdir(parents=True)
            (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
            block = _deliverable_block(
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "demo",
                    "shape": "x",
                    "produces": [
                        {"kind": "test", "ref": "tests/./../src/codist/demo.py"}
                    ],
                }
            )
            block["tasks"][0]["declarations"]["created"] = [
                {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
            ]
            self.assertIn(
                "/tasks/0/deliverables/0/produces/0/ref",
                _paths(
                    _run(check_deliverable_index, block, version=7, root=root),
                    "E_DELIVERABLE_INDEX",
                ),
            )
        self.assertIn(
            "E_DELIVERABLE_INDEX",
            codes_of(_full_at7_with_test_ref("tests/./../src/codist/demo.py")),
        )



# --------------------------------------------------------------------------- #
# AC-145：创建覆盖
# --------------------------------------------------------------------------- #


def _coverage_task(
    task_id: str,
    cmd: str,
    *,
    do: str | None = None,
    created: list[dict] | None = None,
    authority: list[str] | None = None,
) -> dict:
    return {
        "task_id": task_id,
        "steps": [
            {
                "n": 1,
                "do": do if do is not None else f"{task_id} 的步骤",
                "run": {"id": f"C-{task_id[1:]}", "cmd": cmd, "expect_exit": 0},
            }
        ],
        "declarations": {
            "created": created or [],
            "authority_of": authority or [],
        },
    }


def _coverage_block(*tasks: dict, modules: list[dict] | None = None) -> dict:
    return {
        "schema": "codist/drawing@7",
        "architecture": {
            "modules": modules or [{"id": "demo", "path_prefix": "src/codist/demo.py"}],
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": list(tasks),
    }


class CreatedCoverage(unittest.TestCase):
    """REQ-120 的创建覆盖；方法级判据按 REQ-125 只对已存在的测试文件生效。

    AC-145 的七条 case 保持原方法名与语义（文件级判据两向都查）；新增
    ``test_created_future_test_method_accepted`` 锁定 REQ-125 的修正：
    本图 ``created`` 覆盖、尚未创建的文件只判路径与创建顺序，不补方法级拒绝。
    """

    def _check(self, block: dict, root: Path) -> list[dict[str, str]]:
        return _run(check_created_coverage, block, version=7, root=root)

    def test_later_created_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task("T01", "{python} -m unittest tests.test_late"),
                _coverage_task(
                    "T02",
                    "{python} -m codist.demo run",
                    created=[{"path": "tests/test_late.py", "reason": "T02 创建"}],
                ),
            )
            findings = self._check(block, root)
            self.assertIn(
                "/tasks/0/steps/0/run/cmd",
                _paths(findings, "E_CREATED_COVERAGE"),
            )

    def test_no_creator_rejected(self) -> None:
        for exists in (False, True):
            with self.subTest(exists=exists), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                if exists:
                    (root / "tests").mkdir()
                    (root / "tests" / "test_undeclared.py").write_text("", encoding="utf-8")
                block = _coverage_block(
                    _coverage_task("T01", "{python} -m unittest tests.test_undeclared")
                )
                findings = self._check(block, root)
                self.assertIn(
                    {
                        "code": "E_CREATED_COVERAGE",
                        "severity": "block",
                        "path": "/tasks/0/steps/0/run/cmd",
                        "message": "tests/test_undeclared.py 既没有本图 created 覆盖，"
                        "也未满足既有路径的复用条件：由本图声明且在工作树中存在（仅存在不算覆盖）",
                    },
                    findings,
                )

    def test_earlier_created_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m codist.demo run",
                    created=[{"path": "tests/test_early.py", "reason": "T01 创建"}],
                ),
                _coverage_task("T02", "{python} -m unittest tests.test_early"),
            )
            findings = self._check(block, root)
            self.assertNotIn("E_CREATED_COVERAGE", codes_of(findings))

    def test_same_task_created_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_same",
                    created=[{"path": "tests/test_same.py", "reason": "同任务创建"}],
                )
            )
            findings = self._check(block, root)
            self.assertNotIn("E_CREATED_COVERAGE", codes_of(findings))

    def test_created_future_test_method_accepted(self) -> None:
        # REQ-125：created 覆盖但尚未创建的文件，引用方法只判路径与创建顺序。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m codist.demo run",
                    created=[{"path": "tests/test_future.py", "reason": "T01 创建"}],
                ),
                _coverage_task(
                    "T02",
                    "{python} -m unittest tests.test_future.FutureCase.test_new",
                ),
            )
            self.assertFalse((root / "tests" / "test_future.py").exists())
            self.assertNotIn("E_CREATED_COVERAGE", codes_of(self._check(block, root)))

    def test_authority_only_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m codist.ghost run",
                    do="实现 src/codist/ghost.py",
                    authority=["ghost#run"],
                ),
                modules=[{"id": "ghost", "path_prefix": "src/codist/ghost.py"}],
            )
            findings = self._check(block, root)
            self.assertIn(
                "/tasks/0/steps/0/do",
                _paths(findings, "E_CREATED_COVERAGE"),
            )

    def test_missing_test_method_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "test_demo.py").write_text(
                "import unittest\n\n"
                "class SomeClass(unittest.TestCase):\n"
                "    def test_present(self):\n"
                "        pass\n",
                encoding="utf-8",
            )
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest "
                    "tests.test_demo.SomeClass.test_missing",
                    created=[{"path": "tests/test_demo.py", "reason": "测试文件"}],
                )
            )
            findings = self._check(block, root)
            self.assertIn(
                "/tasks/0/steps/0/run/cmd",
                _paths(findings, "E_CREATED_COVERAGE"),
            )
        # RV-09：module.Class.method 只在该类体找；module.func 只在模块顶层找。
        wrong_scope = _coverage_block(
            _coverage_task(
                "T01",
                "{python} -m unittest tests.test_m5b_checks.test_no_creator_rejected",
                created=[{"path": "tests/test_m5b_checks.py", "reason": "测试文件"}],
            )
        )
        self.assertIn(
            "/tasks/0/steps/0/run/cmd",
            _paths(self._check(wrong_scope, ROOT), "E_CREATED_COVERAGE"),
        )
        right_scope = _coverage_block(
            _coverage_task(
                "T01",
                "{python} -m unittest "
                "tests.test_m5b_checks.CreatedCoverage.test_no_creator_rejected",
                created=[{"path": "tests/test_m5b_checks.py", "reason": "测试文件"}],
            )
        )
        self.assertNotIn(
            "E_CREATED_COVERAGE", codes_of(self._check(right_scope, ROOT))
        )

    def test_existing_declared_file_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "codist").mkdir(parents=True)
            (root / "src" / "codist" / "existing.py").write_text(
                "VALUE = 1\n", encoding="utf-8"
            )
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m codist.existing run",
                    do="复用 src/codist/existing.py",
                ),
                modules=[
                    {"id": "existing", "path_prefix": "src/codist/existing.py"}
                ],
            )
            findings = self._check(block, root)
            self.assertNotIn("E_CREATED_COVERAGE", codes_of(findings))


# --------------------------------------------------------------------------- #
# AC-149：技术选型只认显式声明（REQ-124；原 AC-146 文本抽词口径已废）
# --------------------------------------------------------------------------- #


def _tech_arch(
    *,
    decisions: list[dict] | None = None,
    rows: list[dict] | None = None,
) -> dict:
    return {
        "technology": [
            {
                "point": "language_runtime",
                "decision": "Python 3.12",
                "reason": "本仓只用标准库",
            }
        ]
        + list(decisions or []),
        "build_buy": list(rows or []),
    }


def _tech_block(
    do: str = "按图纸实现",
    *,
    tech: list[str] | None = None,
    task_tech: list[str] | None = None,
) -> dict:
    task = {
        "task_id": "T01",
        "steps": [
            {
                "n": 1,
                "do": do,
                "run": {
                    "id": "C-01",
                    "cmd": "{python} -m unittest tests.test_demo",
                    "expect_exit": 0,
                },
            }
        ],
    }
    if task_tech is not None:
        task["tech"] = list(task_tech)
    block = {"schema": "codist/drawing@7", "tasks": [task]}
    if tech is not None:
        block["tech"] = list(tech)
    return block


class TechSubset(unittest.TestCase):
    """REQ-124：只判显式 ``tech`` 声明，不再从 ``do`` / ``run.cmd`` 抽词。"""

    def test_unregistered_library_rejected(self) -> None:
        # 任务层声明未登记库：path 指向声明处，不是散文里的 do。
        block = _tech_block("这里只有散文", task_tech=["requests"])
        findings = _run(
            check_tech_subset, block, version=7, arch_block=_tech_arch()
        )
        self.assertIn("E_TECH_SUBSET", codes_of(findings))
        self.assertIn("/tasks/0/tech/0", _paths(findings, "E_TECH_SUBSET"))

        # 图纸层声明同样点名 /tech/N。
        top_level = _tech_block(tech=["orjson"])
        self.assertEqual(
            _paths(
                _run(
                    check_tech_subset,
                    top_level,
                    version=7,
                    arch_block=_tech_arch(),
                ),
                "E_TECH_SUBSET",
            ),
            ["/tech/0"],
        )

    def test_registered_decision_accepted(self) -> None:
        block = _tech_block(task_tech=["Python"])
        findings = _run(
            check_tech_subset, block, version=7, arch_block=_tech_arch()
        )
        self.assertNotIn("E_TECH_SUBSET", codes_of(findings))
        # REQ-124 的核心回归：do / run.cmd 里的普通英文词不再进判据面。
        for prose in (
            "run `{python} -m unittest tests.test_m5b_checks`",
            "import concurrent.futures",
            "current / index / seq / payload / e2e",
            "use requests for HTTP",
            "pip install requests",
        ):
            with self.subTest(prose=prose):
                self.assertNotIn(
                    "E_TECH_SUBSET",
                    codes_of(
                        _run(
                            check_tech_subset,
                            _tech_block(prose),
                            version=7,
                            arch_block=_tech_arch(),
                        )
                    ),
                )

    def test_two_implementations_rejected(self) -> None:
        block = _tech_block(task_tech=["flock"])
        arch = _tech_arch(
            rows=[
                {
                    "need": "跨平台文件锁",
                    "options": ["portalocker", "flock"],
                    "chosen": "portalocker",
                    "license": "BSD",
                    "maintenance": "active",
                    "exit_cost": "adapter",
                    "rejected_reason": "flock 不跨平台",
                }
            ]
        )
        findings = _run(check_tech_subset, block, version=7, arch_block=arch)
        self.assertIn(
            "/tasks/0/tech/0", _paths(findings, "E_TECH_SUBSET")
        )
        self.assertIn(
            "两种实现",
            next(
                item["message"]
                for item in findings
                if item["code"] == "E_TECH_SUBSET"
            ),
        )

    def test_arch_updated_with_decision_accepted(self) -> None:
        """RV-11 c4：真的注册一份带 decision 的 ARCH，再按钉住 revision 读取。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            arch = json.loads(json.dumps(SAMPLE))
            arch["technology"][0] = {
                "point": arch_schema.TECH_POINT_IDS[0],
                "decision": "requests 3.x",
                "reason": "架构决定引入 HTTP 客户端",
            }
            result = arch_register.register_file(
                write_arch(root, arch), root, require_review_record=False
            )
            self.assertTrue(result["ok"], result)
            block = _tech_block(task_tech=["requests"])
            block["architecture"] = {
                "arch": {
                    "arch_id": "ARCH-0001",
                    "revision": 1,
                    "hash": result["arch_hash"],
                }
            }
            findings = _run(check_tech_subset, block, version=7, root=root)
        self.assertNotIn("E_TECH_SUBSET", codes_of(findings))

    def test_chosen_object_id_accepted(self) -> None:
        block = _tech_block(task_tech=["portalocker"])
        arch = _tech_arch(
            rows=[
                {
                    "need": "跨平台文件锁",
                    "options": ["portalocker", "flock"],
                    "chosen": {"id": "portalocker", "why": "跨平台"},
                    "license": "BSD",
                    "maintenance": "active",
                    "exit_cost": "adapter",
                    "rejected_reason": "flock 不跨平台",
                }
            ]
        )
        findings = _run(check_tech_subset, block, version=7, arch_block=arch)
        self.assertNotIn("E_TECH_SUBSET", codes_of(findings))


# --------------------------------------------------------------------------- #
# AC-147：接线可达性
# --------------------------------------------------------------------------- #


def _wire_block(
    wiring: list[dict],
    *,
    entrypoints: list[str] | None = None,
    modules: list[str] | None = None,
) -> dict:
    return {
        "schema": "codist/drawing@7",
        "architecture": {
            "modules": [
                {"id": module, "path_prefix": f"src/codist/{module}.py"}
                for module in (modules or ["m1", "m2"])
            ],
            "entrypoints": [
                {"id": entrypoint} for entrypoint in (entrypoints or ["EP-01"])
            ],
            "wiring": wiring,
        },
        "tasks": [],
    }


def _edge(index: int, source: str, target: str) -> dict:
    return {"id": f"W-{index:02d}", "from": source, "to": target}


class WiringReachability(unittest.TestCase):
    def test_missing_path_rejected(self) -> None:
        block = _wire_block(
            [
                _edge(1, "entrypoint:EP-01", "m1#a"),
                _edge(2, "m1#a", "m2#b"),
                _edge(3, "m3#x", "m2#c"),
            ],
            modules=["m1", "m2", "m3"],
        )
        findings = _run(check_wiring_reachable, block, version=7)
        self.assertIn(
            "/architecture/wiring/2/from",
            _paths(findings, "E_WIRING_UNREACHABLE"),
        )
        # RV-10：未出现在任何 wiring 里的声明模块也要点名。
        unwired = _wire_block(
            [_edge(1, "entrypoint:EP-01", "m1#a")], modules=["m1", "m2"]
        )
        self.assertIn(
            "/architecture/modules/1",
            _paths(
                _run(check_wiring_reachable, unwired, version=7),
                "E_WIRING_UNREACHABLE",
            ),
        )

    def test_complete_path_accepted(self) -> None:
        block = _wire_block(
            [
                _edge(1, "entrypoint:EP-01", "m1#a"),
                _edge(2, "m1#a", "m2#b"),
            ]
        )
        self.assertNotIn(
            "E_WIRING_UNREACHABLE",
            codes_of(_run(check_wiring_reachable, block, version=7)),
        )

    def test_isolated_entry_rejected(self) -> None:
        block = _wire_block(
            [_edge(1, "entrypoint:EP-01", "m1#a")],
            entrypoints=["EP-01", "EP-02"],
        )
        findings = _run(check_wiring_reachable, block, version=7)
        self.assertIn(
            "/architecture/entrypoints/1",
            _paths(findings, "E_WIRING_UNREACHABLE"),
        )

    def test_unknown_node_rejected(self) -> None:
        block = _wire_block(
            [_edge(1, "entrypoint:EP-01", "no.such#x")],
            modules=["m1", "m2"],
        )
        findings = _run(check_wiring_reachable, block, version=7)
        self.assertIn(
            "/architecture/wiring/0/to",
            _paths(findings, "E_WIRING_UNREACHABLE"),
        )

    def test_shared_edge_per_entrypoint_accepted(self) -> None:
        block = _wire_block(
            [
                _edge(1, "entrypoint:EP-01", "shared#s"),
                _edge(2, "entrypoint:EP-02", "shared#s"),
                _edge(3, "shared#s", "m1#a"),
            ],
            entrypoints=["EP-01", "EP-02"],
            modules=["shared", "m1"],
        )
        self.assertNotIn(
            "E_WIRING_UNREACHABLE",
            codes_of(_run(check_wiring_reachable, block, version=7)),
        )


# --------------------------------------------------------------------------- #
# AC-148：触发器闭集
# --------------------------------------------------------------------------- #


def _trigger_block(touches: list[str]) -> dict:
    return {
        "schema": "codist/drawing@7",
        "tasks": [{"task_id": "T01", "touches": touches}],
    }


class Triggers(unittest.TestCase):
    def test_non_closed_word_rejected(self) -> None:
        findings = _run(
            check_triggers, _trigger_block(["persistence", "bogus"]), version=7
        )
        self.assertIn(
            "/tasks/0/touches/1", _paths(findings, "E_TRIGGER_UNKNOWN")
        )

    def test_module_name_as_trigger_rejected(self) -> None:
        findings = _run(
            check_triggers, _trigger_block(["drawing_checks"]), version=7
        )
        self.assertIn(
            "/tasks/0/touches/0", _paths(findings, "E_TRIGGER_UNKNOWN")
        )

    def test_empty_touches_accepted(self) -> None:
        findings = _run(check_triggers, _trigger_block([]), version=7)
        self.assertNotIn("E_TRIGGER_UNKNOWN", codes_of(findings))

    def test_closed_words_accepted(self) -> None:
        findings = _run(
            check_triggers,
            _trigger_block(["persistence", "errors", "contract"]),
            version=7,
        )
        self.assertNotIn("E_TRIGGER_UNKNOWN", codes_of(findings))


# --------------------------------------------------------------------------- #
# C-08：已注册图不回扫
# --------------------------------------------------------------------------- #


class Legacy(unittest.TestCase):
    def test_arch_check_warning_does_not_exit_2(self) -> None:
        """未承载 REQ 只告警：`arch check` 的退出码按 is_blocking 判，不能退 2。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd_block = {
                "schema": "codist/prd@2",
                "prd_id": "PRD-0001",
                "revision": 17,
                "requirements": [
                    {"req_id": "REQ-01", "acceptance": []},
                    {"req_id": "REQ-02", "acceptance": []},
                ],
                "acceptance": [],
            }
            digest = prd_hash(prd_block)
            (root / "prd").mkdir()
            (root / "prd" / "REGISTRY.json").write_text(
                json.dumps(
                    {
                        "schema": "codist/prd-registry@1",
                        "entries": [
                            {
                                "prd_id": "PRD-0001",
                                "revision": 17,
                                "prd_hash": digest,
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (root / "prd" / "PRD-0001.md").write_text(
                "```codist-prd\n"
                + json.dumps(prd_block, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8",
            )
            block = json.loads(json.dumps(SAMPLE))
            block["prd"]["hash"] = digest
            block["components"] = [{"id": "core", "req_refs": ["REQ-01"]}]
            path = write_arch(root, block)
            findings = arch_register.check_file(path, root)
            self.assertIn("W_ARCH_REQ_UNCOVERED", codes_of(findings))
            self.assertFalse(
                [item for item in findings if item["severity"] == "block"],
                findings,
            )
            with contextlib.redirect_stdout(io.StringIO()):
                code = arch.main(["check", str(path), "--root", str(root)])
            self.assertEqual(code, 0)

    def test_arch_register_path_uses_component_reqs(self) -> None:
        """真实 `arch_register.check_file` 路径：未注册新版本的组件规则会触发。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            (root / "prd" / "PRD-0001.md").write_text(
                "```codist-prd\n"
                + json.dumps(
                    {
                        "schema": "codist/prd@2",
                        "prd_id": "PRD-0001",
                        "revision": 1,
                        "requirements": [{"req_id": "REQ-01"}],
                    },
                    ensure_ascii=False,
                )
                + "\n```\n",
                encoding="utf-8",
            )
            arch = {
                "schema": "codist/arch@3",
                "arch_id": "ARCH-0001",
                "revision": 1,
                "components": [{"id": "core"}],
                "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
            }
            path = root / "ARCH-0001.md"
            path.write_text(
                "```codist-arch\n"
                + json.dumps(arch, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8",
            )
            findings = arch_register.check_file(path, root)
        self.assertIn(
            "/components/0/req_refs",
            _paths(findings, "E_ARCH_FIELD_MISSING"),
        )

    def test_at6_do_field_is_unknown(self) -> None:
        block = minimal_drawing(schema="codist/drawing@6")
        block["tasks"][0]["steps"][0]["do"] = "这一步做什么"
        findings = drawing.validate_machine(
            block, stage="list", prd_block=sample_block()
        )
        self.assertIn(
            "/tasks/0/steps/0/do", _paths(findings, "E_FIELD_UNKNOWN")
        )

    def test_at6_step_intent_is_not_judged(self) -> None:
        block = minimal_drawing(schema="codist/drawing@6")
        block["tasks"][0]["steps"][0]["intent"] = "yellow"
        block["tasks"][0]["steps"][0]["expect"] = "随便写"
        findings = drawing.validate_machine(
            block, stage="list", prd_block=sample_block()
        )
        self.assertNotIn("E_STEP_INTENT", codes_of(findings))

    def test_latest_registered_drawings_are_not_backscanned(self) -> None:
        latest: dict[str, int] = {}
        artifacts: dict[str, dict] = {}
        for path in sorted((ROOT / "drawings").glob("*.rev*.json")):
            match = re.fullmatch(r"(DRW-\d{4})\.rev(\d+)\.json", path.name)
            if match is None:
                continue
            drawing_id, revision = match.group(1), int(match.group(2))
            if revision > latest.get(drawing_id, 0):
                latest[drawing_id] = revision
                artifacts[drawing_id] = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(latest), 15)
        checked: set[str] = set()
        at7: set[str] = set()
        probe_triggered = False
        for drawing_id in sorted(latest):
            block, parse_findings = parse_document(
                (ROOT / "drawings" / f"{drawing_id}.md").read_text(encoding="utf-8")
            )
            self.assertEqual(parse_findings, [])
            self.assertIsNotNone(block)
            assert block is not None
            self.assertEqual(block.get("revision"), latest[drawing_id])
            # 最新 .rev*.json 是同一 (id, rev) 的投影：任务数就是本图的任务数。
            self.assertEqual(
                len(artifacts[drawing_id].get("tasks") or []),
                len(block.get("tasks") or []),
            )
            version = declarations.schema_version(block.get("schema"))
            self.assertIsNotNone(version)
            assert version is not None
            # DRW-0016 rev2 是仓库第一张真实 @7 图：@7 图本来就要被 @7 判据判，
            # 不属于“回溯”。这里只对 @7 之前的最新已注册图断言不被新规则回扫。
            if version >= 7:
                at7.add(drawing_id)
                checked.add(drawing_id)
                continue
            checked.add(drawing_id)
            findings: list[dict[str, str]] = []
            check_steps(block, findings, version=version)
            check_deliverable_index(block, findings, version=version, root=ROOT)
            check_created_coverage(block, findings, version=version, root=ROOT)
            check_tech_subset(block, findings, version=version, root=ROOT)
            check_wiring_reachable(block, findings, version=version)
            check_triggers(block, findings, version=version)
            leaked = [item for item in findings if item["code"] in NEW_CODES]
            self.assertEqual(leaked, [], f"{drawing_id} 被新规则回扫")
            checked.add(drawing_id)
            if not probe_triggered:
                forced: list[dict[str, str]] = []
                check_steps(block, forced, version=7)
                self.assertIn("E_STEP_INTENT", codes_of(forced))
                probe_triggered = True
        self.assertEqual(checked, set(latest))
        self.assertTrue(checked - at7, "至少要检查一张 @7 之前的最新已注册图")
        self.assertTrue(probe_triggered)


# --------------------------------------------------------------------------- #
# AC-141 / REQ-115：command 与 manual 的边界
# --------------------------------------------------------------------------- #


def _policy_ac(verify: dict, *, criterion: str = "c1 通过。") -> dict:
    return {"ac_id": "AC-141", "criterion": criterion, "verify": verify}


def _live_policy_findings(ac: dict) -> list[dict[str, str]]:
    """走 ``prd.validate_machine``：证明判定真的接在 ``prd check`` 的活路径上。

    只断言 AC-141 同一份判据产出的码与路径；其余结构/语义检查若产生噪音，
    用 ``code == E_AC_UNVERIFIABLE`` 过滤，不把“别处也报错”当成这条判据通过。
    """
    block = {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": 1,
        "title": "AC-141 判定夹具",
        "goal": "验证 command/manual 边界接进了 prd check",
        "requirements": [{
            "req_id": "REQ-01",
            "statement": "验收的 command 与 manual 边界可判。",
            "origin": "user",
            "source_refs": ["codist/2026-11-09-review-reqs#02"],
            "acceptance": [ac["ac_id"]],
        }],
        "acceptance": [ac],
    }
    return prd.validate_machine(block, stage="list")


class ManualPolicy(unittest.TestCase):
    """REQ-115 / AC-141：一条命令不得承载两个判据；manual 必须写 why/judge/due。"""

    def test_two_criteria_rejected(self) -> None:
        # 形式一：单条 command 的 criterion 点名两个测试目标，但 verify 只有一条命令。
        command = _policy_ac(
            {
                "kind": "command",
                "cmd": "{python} -m unittest tests.test_demo.Demo.test_ok",
                "expect_exit": 0,
            },
            criterion=(
                "tests.test_demo.Demo.test_ok 合法输入必须通过；"
                "tests.test_demo.Demo.test_bad 非法输入必须被拒。"
            ),
        )
        findings = case_and_manual_policy(command, "/acceptance/0/verify")
        self.assertEqual([item["code"] for item in findings], ["E_AC_UNVERIFIABLE"])
        message = findings[0]["message"]
        self.assertIn("AC-141", message)
        self.assertIn("tests.test_demo.Demo.test_ok", message)
        self.assertIn("tests.test_demo.Demo.test_bad", message)
        self.assertIn("两个以上", message)
        live = _live_policy_findings(command)
        self.assertEqual([item["code"] for item in live], ["E_AC_UNVERIFIABLE"], live)
        self.assertIn("tests.test_demo.Demo.test_bad", live[0]["message"])

        # 形式一b：只点名一个测试入口，但 criterion 用中文同时写了合法通过/非法拒绝。
        # 这是评审 r1 点名的缺口：不能靠“测试目标数量”代替“判据数量”。
        plain = _policy_ac(
            {
                "kind": "command",
                "cmd": "{python} -m unittest tests.test_demo",
                "expect_exit": 0,
            },
            criterion="合法输入通过；非法输入被拒。",
        )
        findings = case_and_manual_policy(plain, "/acceptance/0/verify")
        self.assertEqual([item["code"] for item in findings], ["E_AC_UNVERIFIABLE"])
        self.assertEqual(findings[0]["path"], "/acceptance/0/verify/cmd")
        for expected in ("AC-141", "合法", "非法", "两个判据"):
            self.assertIn(expected, findings[0]["message"])
        live = _live_policy_findings(plain)
        self.assertEqual([item["code"] for item in live], ["E_AC_UNVERIFIABLE"], live)

        # 单一否定 / 单一肯定不能被“通过”子串误判成两个判据。
        for criterion in ("输入校验不通过时拒绝。", "合法输入通过。", "非法输入被拒。"):
            with self.subTest(criterion=criterion):
                single = _policy_ac(
                    {
                        "kind": "command",
                        "cmd": "{python} -m unittest tests.test_demo",
                        "expect_exit": 0,
                    },
                    criterion=criterion,
                )
                self.assertEqual(
                    case_and_manual_policy(single, "/acceptance/0/verify"), []
                )

        # 形式二：两条 case 共用同一条命令，却一条期望通过、一条期望拒绝。
        shared = "{python} -m unittest tests.test_demo.Demo"
        cases = _policy_ac(
            {
                "kind": "cases",
                "cases": [
                    {"id": "c1", "cmd": shared, "expect_exit": 0},
                    {"id": "c2", "cmd": shared, "expect_exit": 2},
                ],
            },
            criterion="c1 合法输入通过；c2 非法输入被拒。",
        )
        findings = case_and_manual_policy(cases, "/acceptance/0/verify")
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0]["code"], "E_AC_UNVERIFIABLE")
        self.assertEqual(findings[0]["path"], "/acceptance/0/verify/cases/1/cmd")
        for expected in ("AC-141", shared, "c1", "c2", "合法通过", "非法拒绝"):
            self.assertIn(expected, findings[0]["message"])
        live = _live_policy_findings(cases)
        self.assertEqual([item["code"] for item in live], ["E_AC_UNVERIFIABLE"], live)
        self.assertEqual(live[0]["path"], "/acceptance/0/verify/cases/1/cmd")

    def test_missing_why_rejected(self) -> None:
        manual = _policy_ac({
            "kind": "manual",
            "steps": ["打开 docs/PROGRESS.md，确认表格没有代码围栏"],
            "judge": "operator",
            "due": "2026-12-31",
        })
        findings = case_and_manual_policy(manual, "/acceptance/0/verify")
        self.assertEqual([item["code"] for item in findings], ["E_AC_UNVERIFIABLE"])
        self.assertEqual(findings[0]["path"], "/acceptance/0/verify/why")
        self.assertIn("AC-141", findings[0]["message"])
        self.assertIn("why", findings[0]["message"])
        self.assertNotIn("judge", findings[0]["path"])
        live = _live_policy_findings(manual)
        self.assertEqual([item["code"] for item in live], ["E_AC_UNVERIFIABLE"], live)
        self.assertEqual(live[0]["path"], "/acceptance/0/verify/why")

    def test_missing_judge_or_due_rejected(self) -> None:
        # 缺 judge：只报 judge，不把 why/due 一起算缺。
        no_judge = _policy_ac({
            "kind": "manual",
            "steps": ["人工核对账本事件"],
            "why": "要人判断账本事件与重放结果是否等价，单条只读命令判不了",
            "due": "2026-12-31",
        })
        findings = case_and_manual_policy(no_judge, "/acceptance/0/verify")
        self.assertEqual([item["path"] for item in findings],
                         ["/acceptance/0/verify/judge"])
        self.assertIn("judge", findings[0]["message"])
        self.assertIn("AC-141", findings[0]["message"])

        # 缺 judge 与 due：两条各自点名。
        no_both = _policy_ac({
            "kind": "manual",
            "steps": ["人工核对账本事件"],
            "why": "要人判断账本事件与重放结果是否等价，单条只读命令判不了",
        })
        findings = case_and_manual_policy(no_both, "/acceptance/0/verify")
        self.assertEqual(
            {item["path"] for item in findings},
            {"/acceptance/0/verify/judge", "/acceptance/0/verify/due"},
        )
        messages = {item["path"]: item["message"] for item in findings}
        self.assertIn("judge", messages["/acceptance/0/verify/judge"])
        self.assertIn("due", messages["/acceptance/0/verify/due"])
        live = _live_policy_findings(no_both)
        self.assertEqual(
            {item["path"] for item in live if item["code"] == "E_AC_UNVERIFIABLE"},
            {"/acceptance/0/verify/judge", "/acceptance/0/verify/due"},
            live,
        )

    def test_single_readonly_command_accepted(self) -> None:
        command = _policy_ac(
            {
                "kind": "command",
                "cmd": "{python} -m codist.ledger verify --full",
                "expect_exit": 0,
            },
            criterion=(
                "tests.test_audit_fixes.CasesContract.test_c1_valid_cases_accepted "
                "退出 0。"
            ),
        )
        self.assertEqual(case_and_manual_policy(command, "/acceptance/0/verify"), [])
        self.assertEqual(_live_policy_findings(command), [])

        # c4 的反面：已知写操作不是只读判据，必须拒并点名写 token（评审 r1 的
        # “只读限制没有实现”）。切段是仓库里有明确副作用的命令。
        write = _policy_ac(
            {
                "kind": "command",
                "cmd": "{python} -m codist.ledger rotate --force",
                "expect_exit": 0,
            },
            criterion="切段成功。",
        )
        findings = case_and_manual_policy(write, "/acceptance/0/verify")
        self.assertEqual([item["code"] for item in findings], ["E_AC_UNVERIFIABLE"])
        self.assertEqual(findings[0]["path"], "/acceptance/0/verify/cmd")
        self.assertIn("rotate", findings[0]["message"])
        self.assertIn("只读", findings[0]["message"])
        live = _live_policy_findings(write)
        self.assertEqual([item["code"] for item in live], ["E_AC_UNVERIFIABLE"], live)

        # r2/r3/r4 的点名反例：统一入口、重复/缩写 --stage、registry rebuild、
        # arch rebuild、未登记只读入口（review_placeholder / dsh_bridge /
        # sources baseline --wr）。它们都不能因为“没命中写 token”被放行。
        rejected_commands = (
            "{python} -m codist plan",
            "{python} -m codist.plan --check",
            "{python} -m codist.drawing check drawings/DRW-0001.md --stage list --stage full",
            "{python} -m codist.drawing check drawings/DRW-0001.md --stage list --stage=full",
            "{python} -m codist drawing check drawings/DRW-0001.md --stage list --stage=full",
            "{python} -m codist.drawing check drawings/DRW-0001.md --stage=full",
            "{python} -m codist.drawing check drawings/DRW-0001.md --sta=full",
            "{python} -m codist.drawing check drawings/DRW-0001.md --stage list --sta=full",
            "{python} -m codist.plan --che",
            "{python} -m codist.drawing registry rebuild",
            "{python} -m codist.drawing registry bogus",
            "{python} -m codist.flow inbox",
            "{python} -m codist.arch diff --base a --head b",
            "{python} -m codist.arch rebuild",
            "{python} -m codist arch rebuild",
            "{python} -c open('readonly-probe.txt','w').close() -m codist.doctor",
            "{python} -m codist.review check reviews/RV-0007",
            "{python} -m codist.findings --severity p2 --open",
            "{python} -m codist.rules check",
            "{python} -m codist.sources baseline --wr",
            "{python} -m codist sources baseline --wr",
            "{python} -m codist.review_placeholder wake "
            "tests/fixtures/impact/lower-bound-bad/arch/ARCH-0001.md "
            "--at 2026-11-14T00:00:00Z",
            "{python} -m codist.dsh_bridge new --title audit "
            "--prompt-file dispatch/DRW-0016/T01/prompt.md --workspace demo",
        )
        for cmd in rejected_commands:
            with self.subTest(cmd=cmd):
                rejected = _policy_ac(
                    {"kind": "command", "cmd": cmd, "expect_exit": 0},
                    criterion="只读检查。",
                )
                findings = case_and_manual_policy(rejected, "/acceptance/0/verify")
                self.assertEqual([item["code"] for item in findings],
                                 ["E_AC_UNVERIFIABLE"], findings)
                self.assertEqual(findings[0]["path"], "/acceptance/0/verify/cmd")
                self.assertIn("只读", findings[0]["message"])
        arch = _policy_ac(
            {"kind": "command", "cmd": "{python} -m codist.arch rebuild",
             "expect_exit": 0},
            criterion="只读检查。",
        )
        self.assertIn(
            "缺 --dry-run",
            case_and_manual_policy(arch, "/acceptance/0/verify")[0]["message"],
        )

        # 显式只读开关与“最后值为 list”仍然通过。
        accepted_commands = (
            "{python} -m codist.drawing registry rebuild --check",
            "{python} -m codist.arch rebuild --dry-run",
            "{python} -m codist.drawing check drawings/DRW-0001.md --stage=full --stage list",
            "{python} -m codist drawing check drawings/DRW-0001.md --stage list",
        )
        for cmd in accepted_commands:
            with self.subTest(cmd=cmd):
                accepted_registry = _policy_ac(
                    {"kind": "command", "cmd": cmd, "expect_exit": 0},
                    criterion="注册表与账本一致。",
                )
                self.assertEqual(
                    case_and_manual_policy(accepted_registry, "/acceptance/0/verify"), []
                )

    def test_complete_manual_accepted(self) -> None:
        manual = _policy_ac({
            "kind": "manual",
            "steps": ["打开 docs/PROGRESS.md，确认表格没有代码围栏"],
            "why": "文档观感只能由人看一眼判断，单条只读命令判不了",
            "judge": "operator",
            "due": "2026-12-31",
        })
        self.assertEqual(case_and_manual_policy(manual, "/acceptance/0/verify"), [])
        # 走 prd check 的活路径也通过：顺带证明 why/judge/due 是 manual 的可选字段，
        # 不会被 E_FIELD_UNKNOWN 当成未知字段。
        self.assertEqual(_live_policy_findings(manual), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
