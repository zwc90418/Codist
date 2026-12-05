"""``E_ENTRY_RELABELED``（codex round10 P1-1 + A6a 家族判据）与 ``@5`` 引用理由（reason）。

五组判据，全部纯函数、不读工作树：

1. **同签名 + created_by 被拒**：入口 ``invoke`` 与已注册图里的入口逐字同签名，而本图
   既没声明/接收该 CLI 模块、这条入口也没有本图 wiring —— 消费既有命令不等于创建入口；
2. **同 CLI 家族（不同子命令/旗标）+ created_by 被拒**（A6a，operator 2026-11-04 选
   “扩”）：模块根相同即同族；``--help`` / ``--stdout`` 不是豁免形态，只有本图声明模块、
   接收 handover 或有 wiring 才是承载入口；
3. **ref 形式通过**：同样的入口改成 ``ref`` 指向原图就不报（创建者从原图读）；
4. **跨里程碑/无 handover 边的 ref 正例**：``@5`` 的 ``ref.reason`` 让“引用更早/同里程碑
   已注册入口”不必造 handover 边；缺 reason 仍报 ``E_ENTRY_REF_NO_DEPENDENCY``；
5. **纯消费 ref**：没有本图承载符号（没有 wiring）时不需要 ``resolution_by``；``@4`` 的
   旧口径不变（``reason`` 仍是未定义字段）。

A6a-fix 起，家族只在**显式** ``{python} -m <module>`` 上成立（裸命令/``unittest`` 运行器
不进索引）；豁免只认形状完整的证据（malformed ``ref``/handover/wiring 不放行本码），
handover 的 ``module`` 还必须映射到**同一个完整模块名**（basename 相同不算）。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing_inputs import load_milestone_after
from codist.drawing_checks import run_checks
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


def sibling(invoke: str, *, drawing_id: str = "DRW-9000", entrypoint: str = "EP-01") -> dict:
    """另一张已注册图的入口（``load_registered_entrypoints`` 的形状）。"""
    return {
        "drawing_id": drawing_id,
        "revision": 3,
        "entrypoint": entrypoint,
        "invoke": invoke,
        "created_by": "T09",
    }


def block_with(entry: dict | list[dict], *, modules: list[dict] | None = None,
               wiring: list[dict] | None = None, handover: list[dict] | None = None,
               schema: str = "codist/drawing@5") -> dict:
    entries = entry if isinstance(entry, list) else [entry]
    return {
        "schema": schema,
        "drawing_id": "DRW-9001",
        "revision": 1,
        "milestone": "M2",
        "architecture": {
            "modules": modules or [],
            "entrypoints": entries,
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


def demo_module(*, path_prefix: str = "src/codist/demo.py", module_id: str = "demo") -> dict:
    return {
        "id": module_id,
        "layer": "cli",
        "path_prefix": path_prefix,
        "responsibility": "demo CLI",
        "change_reason": "r",
    }


def local_wiring() -> list[dict]:
    return [
        {
            "id": "W-01",
            "from": "entrypoint:EP-01",
            "to": "demo#main",
            "negative_case": "坏参数退出 2",
        }
    ]


def self_handover(module: str = "demo") -> list[dict]:
    """本图 ``handover`` 里把 ``module`` 交给本图（``to_drawing=DRW-9001``）。"""
    return [
        {
            "module": module,
            "to_drawing": "DRW-9001",
            "to_task": "T01",
            "capability_ref": "operator@2026-11-04:test#handover",
        }
    ]


def relabel_findings(
    entry: dict | list[dict],
    *,
    modules: list[dict] | None = None,
    wiring: list[dict] | None = None,
    handover: list[dict] | None = None,
    schema: str = "codist/drawing@5",
    registered: list[dict] | None = None,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_entrypoint_relabels(
        block_with(entry, modules=modules, wiring=wiring, handover=handover, schema=schema),
        findings,
        registered_entrypoints=SIBLINGS if registered is None else registered,
    )
    return findings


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


MILESTONE_AFTER = {"M1": (), "M2": ("M1",), "M3": ("M2",)}


def reference_findings(
    entry: dict,
    *,
    handover: list[dict] | None = None,
    wiring: list[dict] | None = None,
    milestone: str = "M2",
    view_milestone: str | None = "M1",
    after: dict[str, tuple[str, ...]] | None = MILESTONE_AFTER,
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
        milestone_after=after,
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
                modules=[demo_module()],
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

    def test_different_subcommand_is_now_the_same_family(self) -> None:
        """A6a（operator 2026-11-04 选“扩”）：``--write`` 与 ``--check`` 同属 CLI 家族。

        旧口径（逐字同签名）把这一条留给评审按 REQ-58 判；扩到家族后，同模块的
        不同子命令/旗标同样是“给既有入口换属主”，必须写成 ``ref``。
        """
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo run --write")
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        self.assertIn("同 CLI 家族 codist.demo", findings[0]["message"])

    def test_different_module_is_not_this_defect(self) -> None:
        """模块根不同（``codist.demo`` vs ``codist.late``）不是同一家族。"""
        findings = relabel_findings(created_entry(invoke=LATE_INVOKE))
        self.assertEqual(findings, [])


class EntryFamilyRelabelTest(unittest.TestCase):
    """A6a：同 CLI 家族（模块根相同、子命令/参数不同）+ created_by 也是换属主。"""

    def test_same_module_different_subcommand_is_rejected(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check")
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        message = findings[0]["message"]
        self.assertIn("同 CLI 家族 codist.demo", message)
        self.assertIn("DRW-9000", message)
        self.assertIn("EP-01", message)
        self.assertIn("子命令/参数不同", message)
        self.assertIn("未声明/未接收", message)
        self.assertIn("wiring", message)
        self.assertEqual(findings[0]["path"], "/architecture/entrypoints/0")

    def test_at6_is_judged_too(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            schema="codist/drawing@6",
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_help_variant_is_not_exempt(self) -> None:
        """``--help`` 不是“另一种合法创建形态”：同模块 + created_by 仍要 ref。"""
        findings = relabel_findings(created_entry(invoke="{python} -m codist.demo --help"))
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        self.assertIn("子命令/参数不同", findings[0]["message"])

    def test_stdout_variant_is_not_exempt(self) -> None:
        """``--stdout``（只改输出的旗标）同样不改 CLI 家族归属。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo run --stdout")
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_help_variant_with_declared_module_is_exempt(self) -> None:
        """豁免不是按形态一刀切：本图声明了模块时，``--help`` 入口也是承载入口。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo --help"),
            modules=[demo_module()],
        )
        self.assertEqual(findings, [])

    def test_package_prefix_exempts_a_submodule_entry(self) -> None:
        """``path_prefix`` 是包目录时，其下子模块的入口也属本图。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo.cli check"),
            modules=[demo_module(path_prefix="src/codist/demo")],
        )
        self.assertEqual(findings, [])

    def test_declared_module_exempts_a_different_subcommand(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            modules=[demo_module()],
        )
        self.assertEqual(findings, [])

    def test_handed_in_module_exempts_a_different_subcommand(self) -> None:
        handover = [
            {
                "module": "demo",
                "to_drawing": "DRW-9001",
                "to_task": "T01",
                "capability_ref": "operator@2026-11-04:test#handover",
            }
        ]
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            handover=handover,
            modules=[demo_module()],
        )
        self.assertEqual(findings, [])

    def test_wiring_exempts_a_different_subcommand(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"), wiring=local_wiring()
        )
        self.assertEqual(findings, [])

    def test_same_drawing_subcommands_are_not_cross_drawing_twins(self) -> None:
        """同一张图内的不同子命令不是“另一张已注册图里的同家族入口”。"""
        entries = [
            created_entry(invoke=DEMO_INVOKE, entry_id="EP-01"),
            created_entry(invoke="{python} -m codist.demo check", entry_id="EP-02"),
        ]
        own_registry = [
            {
                "drawing_id": "DRW-9001",
                "revision": 1,
                "entrypoint": entry["id"],
                "invoke": entry["invoke"],
                "created_by": "T01",
            }
            for entry in entries
        ]
        self.assertEqual(relabel_findings(entries, registered=own_registry), [])

    def test_different_module_root_is_not_a_family_hit(self) -> None:
        """``codist.demo`` 与 ``codist.demo_extra`` 只共享前缀，不是同一模块根。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo_extra run")
        )
        self.assertEqual(findings, [])

    def test_ref_form_is_exempt_for_the_family_rule(self) -> None:
        findings = relabel_findings(
            ref_entry(reason="只消费既有 CLI，没有本图承载符号")
        )
        self.assertEqual(findings, [])

    def test_run_checks_path_reports_the_family_hit(self) -> None:
        """``check`` 与 ``audit`` 都经 ``run_checks``：同一条判据不能只在单测里成立。"""
        findings: list[dict[str, str]] = []
        run_checks(
            block_with(created_entry(invoke="{python} -m codist.demo check")),
            None,
            findings,
            known_codes=KNOWN_REJECT_CODES,
            registered_entrypoints=SIBLINGS,
            as_if_version=5,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_ENTRY_RELABELED", codes_of(findings))

    def test_exact_signature_message_still_says_so(self) -> None:
        """逐字同签名是家族的特例，finding 要能区分二者。"""
        findings = relabel_findings(created_entry())
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        self.assertIn("逐字同签名", findings[0]["message"])

    def test_missing_catalogue_does_not_guess(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"), registered=[]
        )
        self.assertEqual(findings, [])


class ExplicitModuleFamilyTest(unittest.TestCase):
    """A6a-fix P1：家族只从显式 ``{python} -m <module>`` 建，裸命令/运行器不进索引。"""

    def test_two_bare_commands_sharing_first_token_are_not_a_family(self) -> None:
        """``rm -rf build`` 与 ``rm -rf dist`` 只共享系统命令名，不是本仓 CLI 家族。"""
        findings = relabel_findings(
            created_entry(invoke="rm -rf dist"),
            registered=[sibling("rm -rf build")],
        )
        self.assertEqual(findings, [])

    def test_bare_sibling_does_not_join_an_explicit_module_entry(self) -> None:
        """对照表里的裸命令不能拿首 token 冒充模块，从而把显式入口误报成同族。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.plan --check"),
            registered=[sibling("codist.plan --check")],
        )
        self.assertEqual(findings, [])

    def test_runner_whitelist_is_not_a_cli_family(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m unittest tests.test_a"),
            registered=[sibling("{python} -m unittest tests.test_b")],
        )
        self.assertEqual(findings, [])

    def test_plan_and_plan_model_are_different_families(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.plan_model"),
            registered=[sibling("{python} -m codist.plan --check")],
        )
        self.assertEqual(findings, [])

    def test_explicit_module_family_is_still_reported(self) -> None:
        """修复没有把合法家族一起关掉：显式 ``{python} -m`` 同模块仍命中。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.plan --stdout"),
            registered=[sibling("{python} -m codist.plan --check")],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])
        self.assertIn("同 CLI 家族 codist.plan", findings[0]["message"])


class ExemptionShapeTest(unittest.TestCase):
    """A6a-fix P2：豁免只认形状完整的证据，malformed 形状不能误豁免本码。"""

    def test_handover_missing_to_drawing_does_not_exempt(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            handover=[{"module": "demo", "to_task": "T01"}],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_handover_to_another_drawing_does_not_exempt(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            handover=[{"module": "demo", "to_drawing": "DRW-9999", "to_task": "T01"}],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_wiring_from_another_entrypoint_does_not_exempt(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            wiring=[
                {
                    "id": "W-01",
                    "from": "entrypoint:EP-02",
                    "to": "demo#main",
                    "negative_case": "坏参数退出 2",
                }
            ],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_wiring_from_a_non_entrypoint_node_does_not_exempt(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            wiring=[
                {
                    "id": "W-01",
                    "from": "module:demo",
                    "to": "demo#main",
                    "negative_case": "坏参数退出 2",
                }
            ],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_non_dict_ref_does_not_exempt(self) -> None:
        entry = created_entry(invoke="{python} -m codist.demo check")
        entry["ref"] = "DRW-9000@3#EP-01"
        self.assertEqual(codes_of(relabel_findings(entry)), ["E_ENTRY_RELABELED"])

    def test_ref_missing_a_key_does_not_exempt(self) -> None:
        entry = created_entry(invoke="{python} -m codist.demo check")
        entry["ref"] = {"drawing_id": "DRW-9000", "revision": 3}
        self.assertEqual(codes_of(relabel_findings(entry)), ["E_ENTRY_RELABELED"])

    def test_complete_ref_is_still_the_exempt_form(self) -> None:
        """形状完整的 ``ref`` 仍是合法引用形式；收紧只针对 malformed。"""
        findings = relabel_findings(ref_entry(reason="只消费既有 CLI，没有本图承载符号"))
        self.assertEqual(findings, [])


class HandoverModuleMappingTest(unittest.TestCase):
    """A6a-fix P1（codex 复评）：handover 豁免按完整模块名，不按 basename。"""

    def test_handover_for_codist_demo_does_not_exempt_other_demo(self) -> None:
        """``demo`` 的 ``path_prefix`` 是 ``codist/demo.py``，不能豁免 ``other.demo``。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m other.demo check"),
            modules=[demo_module()],
            handover=self_handover("demo"),
            registered=[sibling("{python} -m other.demo run")],
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_handover_for_other_demo_does_not_exempt_codist_demo(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            modules=[demo_module(path_prefix="src/other/demo.py")],
            handover=self_handover("demo"),
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_handover_module_must_be_declared_to_exempt(self) -> None:
        """模块不在本图 ``architecture.modules`` 里时映射不出完整模块名：不豁免。"""
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo check"),
            handover=self_handover("demo"),
        )
        self.assertEqual(codes_of(findings), ["E_ENTRY_RELABELED"])

    def test_full_module_mapping_is_still_the_exempt_form(self) -> None:
        findings = relabel_findings(
            created_entry(invoke="{python} -m codist.demo.cli check"),
            modules=[demo_module(path_prefix="src/codist/demo")],
            handover=self_handover("demo"),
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
        self.assertIn("没有带 milestone", missing[0]["message"])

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


class MilestoneAfterTest(unittest.TestCase):
    """从划分表读取前置关系，按引用双方的里程碑逐对作证。"""

    def after_for(self, payload: object) -> dict[str, tuple[str, ...]] | None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "docs"
            directory.mkdir()
            (directory / "plan.milestones.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )
            return load_milestone_after(tmp)

    def test_parallel_plan_still_proves_comparable_references(self) -> None:
        after = self.after_for({"milestones": [
            {"id": "M4", "after": ["M2"]},
            {"id": "M3", "after": ["M1"]},
            {"id": "M1", "after": []},
            {"id": "M2", "after": ["M1"]},
        ]})
        self.assertEqual(after, {"M1": (), "M2": ("M1",), "M3": ("M1",), "M4": ("M2",)})
        entry = ref_entry(reason="消费既有入口")
        self.assertEqual(reference_findings(entry, milestone="M4", after=after), [])
        findings = reference_findings(entry, milestone="M4", view_milestone="M3", after=after)
        self.assertEqual(codes_of(findings), ["E_ENTRY_REF_NO_DEPENDENCY"])
        self.assertIn("并行", findings[0]["message"])

    def test_invalid_plan_shapes_are_unreadable(self) -> None:
        for name, payload in (
            ("重复 id", {"milestones": [
                {"id": "M1", "after": ["M2"]},
                {"id": "M2", "after": []},
                {"id": "M2", "after": []},
            ]}),
            ("after 不是数组", {"milestones": [{"id": "M1", "after": 42}]}),
            ("缺 id", {"milestones": [{"after": []}]}),
            ("空 id", {"milestones": [{"id": "", "after": []}]}),
            ("纯空白 id", {"milestones": [{"id": "   ", "after": []}]}),
            ("不是数组", {"milestones": {}}),
            ("空数组", {"milestones": []}),
        ):
            with self.subTest(case=name):
                self.assertIsNone(self.after_for(payload))

    def test_invalid_after_graphs_are_read_but_cannot_prove_order(self) -> None:
        for dependencies in (["M9"], ["M1"]):
            with self.subTest(dependencies=dependencies):
                after = self.after_for({"milestones": [
                    {"id": "M1", "after": dependencies}, {"id": "M2", "after": ["M1"]},
                ]})
                self.assertIsNotNone(after)
                findings = reference_findings(ref_entry(reason="消费既有入口"), after=after)
                self.assertEqual(codes_of(findings), ["E_ENTRY_REF_NO_DEPENDENCY"])
                self.assertIn("after 关系无效", findings[0]["message"])

    def test_missing_or_broken_plan_reports_unreadable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "docs" / "plan.milestones.json"
            plan.parent.mkdir()
            for broken in (False, True):
                with self.subTest(broken=broken):
                    if broken:
                        plan.write_text("{", encoding="utf-8")
                    after = load_milestone_after(tmp)
                    self.assertIsNone(after)
                    findings = reference_findings(ref_entry(reason="消费既有入口"), after=after)
                    self.assertEqual(codes_of(findings), ["E_ENTRY_REF_NO_DEPENDENCY"])
                    self.assertIn("读不到可核对的已确认里程碑划分", findings[0]["message"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
