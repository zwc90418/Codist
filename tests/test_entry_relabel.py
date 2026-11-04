"""``E_ENTRY_RELABELED``（codex round10 P1-1）与 ``@5`` 引用理由（reason）。

四组判据，全部纯函数、不读工作树：

1. **同签名 + created_by 被拒**：入口 ``invoke`` 与已注册图里的入口逐字同签名，而本图
   既没声明/接收该 CLI 模块、这条入口也没有本图 wiring —— 消费既有命令不等于创建入口；
2. **ref 形式通过**：同样的入口改成 ``ref`` 指向原图就不报（创建者从原图读）；
3. **跨里程碑/无 handover 边的 ref 正例**（本轮核心）：``@5`` 的 ``ref.reason`` 让“引用
   更早/同里程碑已注册入口”不必造 handover 边；缺 reason 仍报 ``E_ENTRY_REF_NO_DEPENDENCY``；
4. **纯消费 ref**：没有本图承载符号（没有 wiring）时不需要 ``resolution_by``；``@4`` 的
   旧口径不变（``reason`` 仍是未定义字段）。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.drawing import load_milestone_ranks
from codist.drawing_selfproof import check_entrypoint_relabels, check_references
from codist.drawing_schema import check_structure
from tests.support import ROOT, codes_of

DEMO_INVOKE = "{python} -m codist.demo run"
LATE_INVOKE = "{python} -m codist.late run"

#: 另一张“已注册图”的入口表（``load_registered_entrypoints`` 的形状）。
SIBLINGS = [
    {
        "drawing_id": "DRW-9000",
        "revision": 3,
        "entrypoint": "EP-01",
        "invoke": DEMO_INVOKE,
        "created_by": "T09",
    }
]


def block_with(entry: dict, *, modules: list[dict] | None = None,
               wiring: list[dict] | None = None, handover: list[dict] | None = None,
               schema: str = "codist/drawing@5") -> dict:
    return {
        "schema": schema,
        "drawing_id": "DRW-9001",
        "revision": 1,
        "milestone": "M2",
        "architecture": {
            "modules": modules or [],
            "entrypoints": [entry],
            "wiring": wiring or [],
        },
        "tasks": [
            {
                "task_id": "T01",
                "steps": [
                    {
                        "n": 1,
                        "action": "跑入口",
                        "run": {"id": "C-01", "cmd": DEMO_INVOKE, "expect_exit": 0},
                    }
                ],
                "done_when": {"evidence": ["C-01"], "fail": ["退出 0 但没断言"]},
            }
        ],
        "handover": handover or [],
    }


def created_entry(*, invoke: str = DEMO_INVOKE, entry_id: str = "EP-01") -> dict:
    return {
        "id": entry_id,
        "kind": "cli",
        "created_by": "T01",
        "invoke": invoke,
        "auth": "none",
        "limits": {"timeout_s": 30},
        "e2e": {"cmd": invoke, "expect_exit": 0},
    }


def ref_entry(*, reason: str | None = None, ref: dict | None = None) -> dict:
    entry: dict = {
        "id": "EP-01",
        "kind": "cli",
        "ref": ref
        or {"drawing_id": "DRW-9000", "revision": 3, "entrypoint": "EP-01"},
        "auth": "none",
        "limits": {"timeout_s": 30},
        "e2e": {"cmd": DEMO_INVOKE, "expect_exit": 0},
    }
    if reason is not None:
        entry["ref"] = dict(entry["ref"], reason=reason)
    return entry


def registered_view(*, milestone: str | None = "M1") -> dict:
    """``load_referenced_drawings`` 形状的被引用图内容（DRW-9000 rev3，默认 M1）。"""
    view = {
        "drawing_id": "DRW-9000",
        "revision": 3,
        "drawing_hash": "d" * 64,
        "schema": "codist/drawing@5",
        "tasks": [
            {
                "task_id": "T09",
                "steps": [],
                "done_when": {"evidence": [], "fail": ["x"]},
            }
        ],
        "entrypoints": [
            {
                "id": "EP-01",
                "kind": "cli",
                "created_by": "T09",
                "invoke": DEMO_INVOKE,
                "auth": "none",
                "limits": {"timeout_s": 30},
                "e2e": {"cmd": DEMO_INVOKE, "expect_exit": 0},
            }
        ],
        "architecture": {"wiring": [], "entrypoints": []},
        "handover": [],
    }
    if milestone is not None:
        view["milestone"] = milestone
    return {"DRW-9000@3": view}


#: 已确认划分的先后：M1 在 M2 之前（``load_milestone_ranks`` 的形状）。
RANKS = {"M1": 0, "M2": 1, "M3": 2}


def reference_findings(
    entry: dict,
    *,
    handover: list[dict] | None = None,
    wiring: list[dict] | None = None,
    milestone: str = "M2",
    view_milestone: str | None = "M1",
    ranks: dict[str, int] | None = None,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    block = block_with(entry, wiring=wiring, handover=handover)
    block["milestone"] = milestone
    check_references(
        block,
        findings,
        referenced=registered_view(milestone=view_milestone),
        registry_entries=[
            {"drawing_id": "DRW-9000", "revision": 3, "drawing_hash": "d" * 64}
        ],
        milestone_ranks=RANKS if ranks is None else ranks,
    )
    return findings


class EntryRelabelTest(unittest.TestCase):
    """同签名 + ``created_by`` 就是给既有入口换属主（codex round10 P1-1 的回归判据）。"""

    def test_same_signature_created_by_is_rejected(self) -> None:
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(created_entry()), findings, registered_entrypoints=SIBLINGS
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        self.assertIn("DRW-9000", findings[0]["message"])
        self.assertEqual(findings[0]["path"], "/architecture/entrypoints/0")

    def test_ref_form_is_the_fix(self) -> None:
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(ref_entry(reason="只消费既有 CLI，没有本图承载符号")),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])

    def test_owned_module_is_exempt(self) -> None:
        """本图真的声明了该 CLI 模块（有属主）时，created_by 是合法的创建形式。"""
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(
                created_entry(),
                modules=[
                    {
                        "id": "demo",
                        "layer": "cli",
                        "path_prefix": "src/codist/demo.py",
                        "responsibility": "demo CLI",
                        "change_reason": "r",
                    }
                ],
            ),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])

    def test_handed_in_module_is_exempt(self) -> None:
        """模块已移交给本图（``to_drawing`` 是本图）时也算本图的能力。"""
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(
                created_entry(),
                handover=[
                    {
                        "module": "demo",
                        "to_drawing": "DRW-9001",
                        "to_task": "T01",
                        "capability_ref": "operator@2026-11-04:test#handover",
                    }
                ],
            ),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])

    def test_local_wiring_is_exempt(self) -> None:
        """有本图 wiring 的入口是承载入口，不在“只为让步骤解析”的判据里。"""
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(
                created_entry(),
                wiring=[
                    {
                        "id": "W-01",
                        "from": "entrypoint:EP-01",
                        "to": "demo#main",
                        "negative_case": "坏参数退出 2",
                    }
                ],
            ),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])

    def test_at4_is_not_judged(self) -> None:
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(created_entry(), schema="codist/drawing@4"),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])

    def test_without_catalogue_the_rule_does_not_guess(self) -> None:
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(block_with(created_entry()), findings)
        self.assertEqual(findings, [])

    def test_different_signature_is_not_this_defect(self) -> None:
        """``--write`` 与 ``--check`` 是不同签名：这条判据不报（由人工/评审判）。"""
        findings: list[dict[str, str]] = []
        check_entrypoint_relabels(
            block_with(created_entry(invoke="{python} -m codist.demo run --write")),
            findings,
            registered_entrypoints=SIBLINGS,
        )
        self.assertEqual(findings, [])


class RefReasonTest(unittest.TestCase):
    """``@5`` 的 ``ref.reason``：允许引用更早/同里程碑入口，但必须写清理由。"""

    def test_ref_with_reason_passes_without_handover_edge(self) -> None:
        findings = reference_findings(
            ref_entry(reason="operator@2026-11-04T19:18: 引用更早里程碑的既有入口")
        )
        self.assertEqual(findings, [])

    def test_same_milestone_ref_passes_without_handover_edge(self) -> None:
        findings = reference_findings(
            ref_entry(reason="同里程碑：只消费既有入口"), milestone="M1", view_milestone="M1"
        )
        self.assertEqual(findings, [])

    def test_later_milestone_ref_is_rejected(self) -> None:
        """codex round11 P1：``ref.reason`` 只能替代“更早或同里程碑”的依赖边。"""
        findings = reference_findings(
            ref_entry(reason="想引用更晚的里程碑"), milestone="M1", view_milestone="M2"
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_REF_NO_DEPENDENCY"])
        self.assertIn("更晚", findings[0]["message"])

    def test_unprovable_milestone_is_rejected(self) -> None:
        """目标图的可信产物没带 milestone（或划分表读不到）时不可证——失败方向是拒。"""
        missing = reference_findings(
            ref_entry(reason="x"), milestone="M2", view_milestone=None
        )
        self.assertEqual(codes_of(missing), ["E_ENTRY_REF_NO_DEPENDENCY"])
        unknown = reference_findings(ref_entry(reason="x"), ranks={})
        self.assertEqual(codes_of(unknown), ["E_ENTRY_REF_NO_DEPENDENCY"])

    def test_ref_without_reason_still_needs_the_edge(self) -> None:
        findings = reference_findings(ref_entry())
        self.assertEqual(codes_of(findings), ["E_ENTRY_REF_NO_DEPENDENCY"])

    def test_empty_reason_is_rejected(self) -> None:
        findings = reference_findings(ref_entry(reason="   "))
        self.assertEqual(codes_of(findings), ["E_ENTRY_REF_CONFLICT"])

    def test_pure_consumption_ref_needs_no_resolution_by(self) -> None:
        """没有本图承载符号（没有 wiring）时，不需要 resolution_by；理由在 ref.reason。"""
        entry = ref_entry(reason="只消费既有 CLI")
        self.assertNotIn("resolution_by", entry)
        self.assertEqual(reference_findings(entry), [])

    def test_filled_resolution_by_is_still_judged_on_a_pure_consumption_ref(self) -> None:
        """codex round11 P2：“允许省略”不等于“填了免检”。"""
        for value, expected in (
            (42, "E_ENTRY_REF_CONFLICT"),
            (["T99"], "E_ENTRY_REF_RESOLUTION"),
            (["T01", "T01"], "E_ENTRY_REF_RESOLUTION"),
        ):
            with self.subTest(resolution_by=value):
                entry = ref_entry(reason="只消费既有 CLI")
                entry["resolution_by"] = value
                self.assertIn(expected, codes_of(reference_findings(entry)))

    def test_wired_ref_still_needs_resolution_by(self) -> None:
        """有 wiring 的引用入口仍按 @4/@5 的解析归属判（不放宽）。"""
        entry = ref_entry(reason="消费既有入口并接到本图模块")
        findings = reference_findings(
            entry,
            wiring=[
                {
                    "id": "W-01",
                    "from": "entrypoint:EP-01",
                    "to": "demo#main",
                    "negative_case": "坏参数退出 2",
                }
            ],
        )
        self.assertIn("E_ENTRY_REF_CONFLICT", codes_of(findings))

    def test_at4_ref_rejects_reason(self) -> None:
        """``reason`` 是 ``@5`` 的字段：``@4`` 出现它仍按未定义字段拒（R12/C-1）。"""
        findings: list[dict[str, str]] = []
        block = block_with(ref_entry(reason="x"), schema="codist/drawing@4")
        check_structure(block, "full", findings)
        self.assertIn("E_FIELD_UNKNOWN", codes_of(findings))

    def test_at5_ref_accepts_reason(self) -> None:
        findings: list[dict[str, str]] = []
        check_structure(block_with(ref_entry(reason="引用更早里程碑的既有入口")), "full", findings)
        self.assertNotIn("E_FIELD_UNKNOWN", codes_of(findings))


class MilestoneRankTest(unittest.TestCase):
    """先后序号只从**严格**的已确认划分表来；非法或并列一律“不可证”。"""

    def ranks_for(self, payload: object) -> dict[str, int]:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "docs"
            directory.mkdir()
            (directory / "plan.milestones.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )
            return load_milestone_ranks(tmp)

    def test_real_plan_is_a_total_order(self) -> None:
        ranks = load_milestone_ranks(ROOT)
        self.assertEqual(ranks["M1"], 0)
        self.assertLess(ranks["M1"], ranks["M2"])
        self.assertLess(ranks["M2"], ranks["M3"])

    def test_invalid_plans_are_unprovable(self) -> None:
        for name, payload in (
            ("重复 id", {"milestones": [
                {"id": "M1", "after": ["M2"]},
                {"id": "M2", "after": []},
                {"id": "M2", "after": []},
            ]}),
            ("after 不是数组", {"milestones": [{"id": "M1", "after": 42}]}),
            ("after 指到未声明前置", {"milestones": [{"id": "M1", "after": ["M9"]}]}),
            ("成环", {"milestones": [
                {"id": "M1", "after": ["M2"]}, {"id": "M2", "after": ["M1"]},
            ]}),
            ("并列（全序不成立）", {"milestones": [
                {"id": "M1", "after": []}, {"id": "M2", "after": []},
            ]}),
            ("缺 id", {"milestones": [{"after": []}]}),
            ("空 id", {"milestones": [{"id": "", "after": []}]}),
            ("纯空白 id", {"milestones": [{"id": "   ", "after": []}]}),
            ("不是数组", {"milestones": {}}),
            ("空数组", {"milestones": []}),
        ):
            with self.subTest(case=name):
                self.assertEqual(self.ranks_for(payload), {})

    def test_missing_file_is_unprovable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_milestone_ranks(tmp), {})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
