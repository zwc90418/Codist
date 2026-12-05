"""交付物追溯收据（AC-81 / REQ-62）。

四组判定各有一条真收据：命令型 AC 必须被认领任务的步骤执行（按归一化目标集合，
不按字面字符串）；REQ 认领了就必须有交付物回指（或 infrastructure 登记）；
``traces`` 只证明引用存在，换了无关步骤/测试一律拒；正常图通过。
"""

from __future__ import annotations

import copy
import json
from datetime import date
import unittest

from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing import test_target_resolver
from codist.drawing_checks import run_checks
from codist.drawing_selfproof import (
    TargetFile,
    TargetResolver,
    _covers,
    _discoverable,
    command_key,
)

from tests.drawing_support import (
    STRICT_ENTRY_CMD,
    strict_drawing,
    strict_prd_block,
)
from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "executability"
TRACE_CODES = frozenset({
    "E_DELIVERABLE_NO_REQ",
    "E_AC_NOT_EXECUTED",
    "E_TRACE_UNKNOWN",
})
#: 真仓库里的目标解析器：discover 覆盖要按真实来源文件与包边界判（不猜点号段数）。
RESOLVE = test_target_resolver(ROOT)


def codes_of(
    block: dict,
    prd_block: dict | None = None,
    resolver=RESOLVE,
) -> list[str]:
    findings: list[dict[str, str]] = []
    run_checks(
        block,
        strict_prd_block() if prd_block is None else prd_block,
        findings,
        known_codes=KNOWN_REJECT_CODES,
        resolve_target=resolver,
        today=date(2026, 11, 19),
    )
    return sorted(item["code"] for item in findings if item["code"] in TRACE_CODES)


def messages_of(block: dict) -> list[str]:
    findings: list[dict[str, str]] = []
    run_checks(block, strict_prd_block(), findings, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
    return [item["message"] for item in findings if item["code"] == "E_AC_NOT_EXECUTED"]


class DeliverableTraceTest(unittest.TestCase):
    def test_compliant_drawing_passes(self) -> None:
        self.assertEqual(codes_of(strict_drawing()), [])

    def test_unrelated_step_is_rejected_and_names_the_ac(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_unrelated"
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])
        message = messages_of(block)[0]
        self.assertIn("AC-01", message)
        self.assertIn("tests.test_demo", message)

    def test_verbose_unittest_flag_is_the_same_target(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest -v tests.test_demo"
        self.assertEqual(codes_of(block), [])

    def test_multiple_targets_cover_the_ac(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest -v tests.test_demo tests.test_other"
        )
        self.assertEqual(codes_of(block), [])

    def test_entrypoint_command_ac_is_compared_by_entrypoint(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": STRICT_ENTRY_CMD,
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)  # C-02 跑的就是这个入口
        self.assertEqual(codes_of(block, prd), [])

    def test_an_extra_flag_is_not_the_same_entrypoint_call(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": STRICT_ENTRY_CMD,
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)
        block["tasks"][0]["steps"][1]["run"]["cmd"] = STRICT_ENTRY_CMD + " --bad"
        self.assertEqual(codes_of(block, prd), ["E_AC_NOT_EXECUTED"])

    def test_discover_scope_is_part_of_the_signature(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": "{python} -m unittest discover -s tests",
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest discover -s tests/unit"
        )
        self.assertEqual(codes_of(block, prd), ["E_AC_NOT_EXECUTED"])
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest discover -s tests"
        )
        self.assertEqual(codes_of(block, prd), [])

    def test_unittest_filter_is_part_of_the_signature(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest -k nonexistent tests.test_demo"
        )
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])

    def test_claimed_ac_without_any_step_is_rejected(self) -> None:
        block = strict_drawing()
        block["scope"]["ac_refs"].append("AC-02")
        block["tasks"][0]["traces"]["ac_refs"].append("AC-02")
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])

    def test_req_added_to_traces_without_deliverable_is_rejected(self) -> None:
        block = strict_drawing()
        block["scope"]["req_refs"].append("REQ-02")
        block["tasks"][0]["traces"]["req_refs"].append("REQ-02")
        self.assertEqual(codes_of(block), ["E_DELIVERABLE_NO_REQ"])

    def test_req_covered_when_a_deliverable_points_at_it(self) -> None:
        block = strict_drawing()
        block["scope"]["req_refs"].append("REQ-02")
        block["tasks"][0]["traces"]["req_refs"].append("REQ-02")
        block["tasks"][0]["deliverables"][0]["req_refs"].append("REQ-02")
        self.assertEqual(codes_of(block), [])

    def test_deliverable_without_req_or_infrastructure_is_rejected(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0].pop("req_refs")
        self.assertEqual(codes_of(block), ["E_DELIVERABLE_NO_REQ", "E_DELIVERABLE_NO_REQ"])

    def test_infrastructure_registration_is_accepted(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append({
            "id": "D-02",
            "kind": "artifact",
            "name": "临时排障输出",
            "shape": "stdout 摘要，不属于任何 REQ",
            "infrastructure": {"owner": "T01", "reason": "诊断用，随实现退役"},
        })
        self.assertEqual(codes_of(block), [])

    def test_infrastructure_without_reason_is_not_a_deliverable_claim(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0] = {
            "id": "D-01",
            "kind": "api",
            "name": "demo.run",
            "shape": "run(args) -> int",
            "infrastructure": {"owner": "T01"},
        }
        self.assertIn("E_DELIVERABLE_NO_REQ", codes_of(block))

    def test_unknown_req_ref_is_rejected(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0]["req_refs"] = ["REQ-9999"]
        self.assertIn("E_TRACE_UNKNOWN", codes_of(block))

    def test_three_task_swap_does_not_leak_into_other_tasks(self) -> None:
        block = strict_drawing()
        second = copy.deepcopy(block["tasks"][0])
        second["task_id"] = "T02"
        second["depends_on"] = ["T01"]
        second["declarations"] = {}
        block["tasks"].append(second)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_other"
        codes = codes_of(block)
        self.assertIn("E_AC_NOT_EXECUTED", codes)
        self.assertEqual(codes.count("E_AC_NOT_EXECUTED"), 1)

    def test_fixture_eleven_matches_the_named_case(self) -> None:
        item = json.loads((FIXTURES / "04b-ac-not-executed.json").read_text(encoding="utf-8"))
        self.assertEqual(codes_of(item["block"]), item["expected_codes"])


class DiscoverCoverageTest(unittest.TestCase):
    """P0 口径（8.16）：整仓 discover 覆盖其 -s/-t/-p 范围内能被发现的用例。

    正向：``{python} -m unittest discover -s tests -t .`` 真的收集到
    ``tests.test_arch_schema``（真仓库里存在、且在包目录下），所以认领 AC 的任务
    算“执行过它的验收命令”。反向不放宽：范围外、``-k`` 收窄、目标带选项或有多目标、
    来源文件解不出来（方法名/类名冒充文件名、非包目录），一律不算执行；单模块步骤
    也不能反过来冒充整仓 discover。
    """

    @staticmethod
    def _with_ac(cmd: str, step: str) -> list[str]:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {"kind": "command", "cmd": cmd, "expect_exit": 0}
        block = strict_drawing(prd)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = step
        return codes_of(block, prd)

    def test_whole_repo_discover_covers_a_named_module(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest discover -s tests -t .",
            ),
            [],
        )

    def test_discover_without_options_covers_the_whole_tree(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest discover",
            ),
            [],
        )

    def test_target_outside_the_start_dir_is_not_covered(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest discover -s tests/unit -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_verbose_flag_does_not_turn_discover_into_a_test_name(self) -> None:
        # ``-v discover`` 里的 discover 是测试名，不是子命令（Python 同此）。
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest -v discover -s tests -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_narrowing_filter_is_not_covered(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest discover -s tests -t . -k schema",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_pattern_narrows_the_covered_modules(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema",
                "{python} -m unittest discover -s tests -t . -p test_arch*.py",
            ),
            [],
        )
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_layers",
                "{python} -m unittest discover -s tests -t . -p test_arch*.py",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_discover_value_option_without_a_value_is_not_coverage(self) -> None:
        """codex round9 P1-1：``discover -p/-s/-t`` 缺值时真实 CLI 退 2，不能按默认范围认覆盖。"""
        for step in (
            "{python} -m unittest discover -p",
            "{python} -m unittest discover -s",
            "{python} -m unittest discover -t",
            "{python} -m unittest discover -s tests -t . -p",
            "{python} -m unittest discover -p -s tests",
        ):
            with self.subTest(step=step):
                self.assertEqual(
                    self._with_ac("{python} -m unittest tests.test_arch_schema", step),
                    ["E_AC_NOT_EXECUTED"],
                )

    def test_negative_option_value_is_a_value_not_a_missing_one(self) -> None:
        """codex round9b P1：argparse 接受 ``--durations -1``；不能把负数当缺值。"""
        command = "{python} -m unittest tests.test_arch_schema --durations -1"
        self.assertEqual(self._with_ac(command, command), [])
        self.assertEqual(
            self._with_ac(
                command,
                "{python} -m unittest tests.test_arch_schema --durations -v -1",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_target_with_extra_options_is_not_covered(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema -k schema",
                "{python} -m unittest discover -s tests -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_multi_target_ac_is_not_covered(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_arch_schema tests.test_layers",
                "{python} -m unittest discover -s tests -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_method_name_cannot_impersonate_a_file(self) -> None:
        # codex round8 P1：`tests.test_x.Case.test_arch_*` 按段数会被拼成
        # `.../test_arch_*.py` 冒充 pattern；来源文件必须由工作树解出（这里解到
        # tests/test_layers.py，不匹配 `-p test_arch*.py`，所以不算）。
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest "
                "tests.test_layers.LayersTest.test_archived_head_hit_uses_zero_full_reads",
                "{python} -m unittest discover -s tests -t . -p test_arch*.py",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_unresolvable_target_is_not_covered(self) -> None:
        # 真仓库里没有 tests.test_demo / tests/helpers/test_demo.py：解不出来源文件就不认。
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests.test_demo",
                "{python} -m unittest discover -s tests -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest tests/helpers/test_demo.py",
                "{python} -m unittest discover -s tests -t .",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_non_package_directory_is_not_covered(self) -> None:
        """纯函数层：从 start 到文件之间的目录不是包，discovery 不会递归进去。"""
        self.assertFalse(_discoverable("tests/helpers/test_x.py", frozenset({"tests"}), "tests"))
        self.assertTrue(
            _discoverable("tests/sub/test_x.py", frozenset({"tests", "tests/sub"}), "tests")
        )
        self.assertTrue(_discoverable("tests/test_x.py", frozenset({"tests"}), "tests"))

    def test_resolver_facts_decide_coverage(self) -> None:
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest tests.helpers.test_x")
        not_a_package = TargetResolver(
            resolve=lambda name: TargetFile("tests/helpers/test_x.py", frozenset({"tests"})),
            is_directory=lambda path: path in (".", "tests"),
            is_package=lambda path: path == "tests",
        )
        a_package = TargetResolver(
            resolve=lambda name: TargetFile(
                "tests/helpers/test_x.py", frozenset({"tests", "tests/helpers"})
            ),
            is_directory=lambda path: path in (".", "tests", "tests/helpers"),
            is_package=lambda path: path in ("tests", "tests/helpers"),
        )
        self.assertFalse(_covers(step, target, not_a_package))
        self.assertTrue(_covers(step, target, a_package))
        self.assertFalse(_covers(step, target, None), "没有解析事实就不许认覆盖")

    def test_start_and_top_must_be_real_directories(self) -> None:
        """codex round8c：`-t` 指向文件时真实 discovery 直接报错，不许算覆盖。"""
        step = command_key(
            "{python} -m unittest discover -s tests -t tests/test_arch_schema.py"
        )
        target = command_key("{python} -m unittest tests.test_arch_schema")
        self.assertFalse(_covers(step, target, RESOLVE))
        outside = command_key("{python} -m unittest discover -s . -t tests")
        self.assertFalse(_covers(outside, target, RESOLVE), "start 必须在 top 之内")
        absolute = command_key("{python} -m unittest discover -s / -t /")
        self.assertFalse(_covers(absolute, target, RESOLVE), "绝对路径的 -s/-t 一律不认")

    def test_start_must_be_importable_when_below_top(self) -> None:
        """codex round8d：`-s tests/fixtures -t .` 真实 load 直接 ImportError。"""
        step = command_key("{python} -m unittest discover -s tests/fixtures -t .")
        target = command_key("{python} -m unittest tests.test_arch_schema")
        self.assertFalse(_covers(step, target, RESOLVE))
        same = command_key("{python} -m unittest discover -s tests -t tests")
        self.assertFalse(
            _covers(same, target, RESOLVE),
            "`-t` 不是仓库根时模块导入名会变，与 AC 的模块身份对不上 → 不认",
        )

    def test_target_attribute_suffix_is_not_covered(self) -> None:
        """codex round8e：类/方法级目标不认（属性是否真被 collect 不可证）。"""
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest tests.test_arch_schema.NeverDefined")
        self.assertFalse(_covers(step, target, RESOLVE))

    def test_target_must_match_real_directory_case(self) -> None:
        """codex round8e：Windows 大小写不敏感，不能拿它证明模块可导入。"""
        step = command_key("{python} -m unittest discover -s tests -t . -p TEST_ARCH_SCHEMA.py")
        target = command_key("{python} -m unittest tests.TEST_ARCH_SCHEMA")
        self.assertFalse(_covers(step, target, RESOLVE))

    def test_target_prefix_is_not_normalized(self) -> None:
        """codex round8e：`./tests.test_x` 是无效目标，不许替调用者改成有效目标。"""
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest ./tests.test_arch_schema")
        self.assertFalse(_covers(step, target, RESOLVE))

    def test_package_level_load_tests_is_not_covered(self) -> None:
        """codex round8e：包钩子同样会截断收集（由读取层并入 has_load_tests）。"""
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest tests.test_arch_schema")
        resolver = TargetResolver(
            resolve=lambda name: TargetFile(
                "tests/test_arch_schema.py", frozenset({"tests"}), has_load_tests=True
            ),
            is_directory=lambda path: path in (".", "tests"),
            is_package=lambda path: path == "tests",
        )
        self.assertFalse(_covers(step, target, resolver))

    def test_pattern_character_class_is_preserved(self) -> None:
        """codex round8d：`-p '[!t]*.py'` 的方括号不是“可选段”，不能删。"""
        narrowed = command_key(
            "{python} -m unittest discover -s tests -t . -p [!t]*.py"
        )
        target = command_key("{python} -m unittest tests.test_arch_schema")
        self.assertFalse(_covers(narrowed, target, RESOLVE))
        allowed = command_key(
            "{python} -m unittest discover -s tests -t . -p test_arch_schem[ab].py"
        )
        self.assertTrue(_covers(allowed, target, RESOLVE))

    def test_path_form_target_is_not_covered(self) -> None:
        """路径形式会被 unittest 再转成模块名导入，可能被同名模块遮蔽；不认。"""
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest tests/test_arch_schema.py")
        self.assertFalse(_covers(step, target, RESOLVE))

    def test_load_tests_protocol_is_not_covered(self) -> None:
        """模块定义了 ``load_tests`` 会改写收集集合，纯函数层不认它已被跑过。"""
        step = command_key("{python} -m unittest discover -s tests -t .")
        target = command_key("{python} -m unittest tests.test_arch_schema")
        resolver = TargetResolver(
            resolve=lambda name: TargetFile(
                "tests/test_arch_schema.py", frozenset({"tests"}), has_load_tests=True
            ),
            is_directory=lambda path: path in (".", "tests"),
            is_package=lambda path: path == "tests",
        )
        self.assertFalse(_covers(step, target, resolver))

    def test_failfast_is_not_noise(self) -> None:
        """`-f` 会截断执行（第一个失败之后的用例不跑），不能当纯展示旗标剥掉。"""
        step = command_key("{python} -m unittest discover -s tests -t . -f")
        target = command_key("{python} -m unittest tests.test_arch_schema")
        self.assertFalse(_covers(step, target, RESOLVE))
        failfast_target = command_key("{python} -m unittest -f tests.test_arch_schema")
        self.assertFalse(
            _covers(
                command_key("{python} -m unittest discover -s tests -t ."),
                failfast_target,
                RESOLVE,
            )
        )

    def test_verbose_target_flag_is_still_the_same_target(self) -> None:
        # `-v` 这类只影响输出的旗标不进签名（与既有口径一致，步骤的噪声旗标同样忽略）。
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest -v tests.test_arch_schema",
                "{python} -m unittest discover -s tests -t .",
            ),
            [],
        )

    def test_single_module_step_does_not_cover_whole_repo_discover(self) -> None:
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest discover -s tests -t .",
                "{python} -m unittest tests.test_arch_schema",
            ),
            ["E_AC_NOT_EXECUTED"],
        )

    def test_discover_range_is_part_of_the_signature(self) -> None:
        # 目标自己也是 discover：只有同范围（含 -t）才算执行。
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest discover -s tests -t .",
                "{python} -m unittest discover -s tests",
            ),
            ["E_AC_NOT_EXECUTED"],
        )
        self.assertEqual(
            self._with_ac(
                "{python} -m unittest discover -s tests -t .",
                "{python} -m unittest discover -s tests -t .",
            ),
            [],
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
