"""``SKILL.md`` 与图纸工具不得漂移（RUN8 r4 的 P2：教程教了、工具不认，或反过来）。

不调用 CLI、不跑 ``drawing check``（沙箱依赖太重）、不写盘；只读静态文本 + 常量，
并用**纯检查函数**把教程里的 red/green 示例过一遍，证明示例真的能过它教的判据。
"""

from __future__ import annotations

import copy
import json
import re
import unittest

from codist.drawing_checks import _check_step_intent
from codist.drawing_codes import DRAWING_CODES
from codist.entry_authority import MAX_RESOLUTION_HOPS

from tests.support import ROOT

SKILL = ROOT / "skills" / "codist-flow" / "SKILL.md"
CODES_DOC = ROOT / "docs" / "DRAWING-CODES.md"
ARTIFACT_SRC = ROOT / "src" / "codist" / "drawing_artifact.py"
CHECKS_SRC = ROOT / "src" / "codist" / "drawing_checks.py"
SCHEMA_SRC = ROOT / "src" / "codist" / "drawing_schema.py"

POSITIVE_MARKER = "正例（red + green 各一步"
RESOLUTION_HEADING = "### 入口解析归属：`resolution_by`"
DECLARATION_HEADING = "## 图纸声明要说真话"

#: red ``expect`` 必须点名一条真实调用边：``entrypoint:EP-xx``，或 wiring 的 ``from -> to``。
EDGE_RE = re.compile(r"entrypoint:EP-\d{2}|\b[A-Za-z0-9_.#-]+\s*->\s*[A-Za-z0-9_.#:-]+\b")
CASE_RE = re.compile(r"AC-\d+/c\d+")
UNITTEST_PREFIX = "{python} -m unittest"
CODE_ROW_RE = re.compile(r"^\| `([EW]_[A-Z0-9_]+)` \| ([^|]+?) \|")
CODE_RE = re.compile(r"\bE_[A-Z0-9_]+\b")

#: 与 ``check_artifact_entries`` 相反的措辞：空数组不是"可以"，而是 ``E_FIELD_OUT_OF_RANGE``。
FORBIDDEN_EMPTY_ARRAY_PHRASES = (
    "可为空数组",
    "可以为空数组",
    "允许空数组",
    "空数组也可以",
    "可为空",
)


def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def codes_doc_text() -> str:
    return CODES_DOC.read_text(encoding="utf-8")


def documented_group(code: str) -> str | None:
    """码表里该码所在的「组」列（形如 ``8.16 严判与自证``）；没登记返回 ``None``。"""
    for line in codes_doc_text().splitlines():
        match = CODE_ROW_RE.match(line)
        if match and match.group(1) == code:
            return match.group(2).strip()
    return None


def fenced_block(text: str, marker: str) -> str:
    """取 ``marker`` 之后的第一个 ```json 围栏正文。"""
    start = text.index(marker)
    fence = text.index("```json", start)
    body_start = text.index("\n", fence) + 1
    return text[body_start:text.index("```", body_start)]


def json_objects(block: str) -> list[dict]:
    """解析连续写在一起的 JSON 对象（示例一个 step 一个对象，允许跨行）。"""
    decoder = json.JSONDecoder()
    items: list[dict] = []
    index = 0
    while True:
        while index < len(block) and block[index].isspace():
            index += 1
        if index >= len(block):
            return items
        value, index = decoder.raw_decode(block, index)
        items.append(value)


def tutorial_block(steps: list[dict]) -> dict:
    """最小图纸块：``EP-01`` 真实存在，且 invoke 与示例命令在同一条边上。"""
    return {
        "architecture": {
            "entrypoints": [
                {
                    "id": "EP-01",
                    "invoke": "{python} -m unittest tests.test_x.Case",
                    "e2e": {
                        "target": "tests.test_x.Case",
                        "cmd": "{python} -m unittest tests.test_x.Case",
                        "expect_exit": 0,
                    },
                }
            ],
            "wiring": [
                {"id": "W-01", "from": "entrypoint:EP-01", "to": "codist.demo#run"}
            ],
        },
        "tasks": [{"task_id": "T01", "steps": steps}],
    }


def step_codes(steps: list[dict], index: int) -> list[str]:
    findings: list[dict[str, str]] = []
    _check_step_intent(tutorial_block(steps), steps[index], 0, index, findings)
    return [item["code"] for item in findings]


class RedGreenExampleTest(unittest.TestCase):
    """P2-2：red 示例必须点名真实入口，且同一条 ``unittest`` 命令在 green 步转绿。"""

    def example_steps(self) -> list[dict]:
        return json_objects(fenced_block(skill_text(), POSITIVE_MARKER))

    def test_example_is_one_red_and_one_green_step(self) -> None:
        steps = self.example_steps()
        self.assertEqual([step.get("intent") for step in steps], ["red", "green"])
        self.assertEqual([step.get("n") for step in steps], [1, 2])

    def test_red_expect_names_a_real_edge_and_an_assertion(self) -> None:
        red = self.example_steps()[0]
        expect = red["expect"]
        self.assertIn("AssertionError", expect)
        self.assertRegex(expect, EDGE_RE)
        self.assertRegex(expect, CASE_RE)
        self.assertNotEqual(red["run"]["expect_exit"], 0)
        self.assertTrue(red["run"]["cmd"].startswith(UNITTEST_PREFIX))

    def test_green_reuses_the_same_command_and_passes(self) -> None:
        red, green = self.example_steps()
        self.assertEqual(green["run"]["cmd"], red["run"]["cmd"])
        self.assertEqual(green["run"]["expect_exit"], 0)
        self.assertRegex(green["expect"], EDGE_RE)

    def test_both_steps_name_the_same_declared_entrypoint(self) -> None:
        """green 的入口也要真实：只改 green 成 EP-99 也必须被这条断言拦住。"""
        red, green = self.example_steps()
        red_edges = set(re.findall(r"entrypoint:(EP-\d{2})", red["expect"]))
        green_edges = set(re.findall(r"entrypoint:(EP-\d{2})", green["expect"]))
        self.assertTrue(red_edges)
        self.assertEqual(red_edges, green_edges)
        declared = {entry["id"] for entry in tutorial_block([])["architecture"]["entrypoints"]}
        self.assertLessEqual(red_edges, declared)

    def test_example_passes_the_real_checker(self) -> None:
        """直接跑 ``_check_step_intent``：示例本身必须过它教的判据，不是只在文本上像。"""
        steps = self.example_steps()
        self.assertEqual(step_codes(steps, 0), [])
        self.assertEqual(step_codes(steps, 1), [])

    def test_dropping_the_edge_name_would_be_rejected(self) -> None:
        """RUN8 的原形状：``expect`` 只有 ``AssertionError: AC-149/c2``。"""
        steps = copy.deepcopy(self.example_steps())
        steps[0]["expect"] = "AssertionError: AC-149/c2 坏输入被接受"
        self.assertIn("E_STEP_INTENT", step_codes(steps, 0))

    def test_cli_instead_of_unittest_would_be_rejected(self) -> None:
        steps = copy.deepcopy(self.example_steps())
        steps[0]["run"]["cmd"] = (
            "{python} -m codist.ledger append --dry-run --event bad.json"
        )
        self.assertIn("E_STEP_INTENT", step_codes(steps, 0))

    def test_tutorial_points_to_the_edge_check(self) -> None:
        """示例旁边的说明必须把"同一条边"和 ``E_STEP_INTENT`` 讲清，否则示例仍会漂。"""
        text = skill_text()
        start = text.index(POSITIVE_MARKER)
        note = text[start:text.index("反例（", start)]
        self.assertIn("invoke", note)
        self.assertIn("同一条边", note)
        self.assertIn("E_STEP_INTENT", note)
        self.assertIn("E_STEP_INTENT", DRAWING_CODES)
        self.assertEqual(documented_group("E_STEP_INTENT").split()[0], "8.21")

    def test_red_not_test_code_is_registered(self) -> None:
        self.assertIn("E_STEP_RED_NOT_TEST", DRAWING_CODES)
        self.assertIn("E_STEP_RED_NOT_TEST", skill_text())


class ConsumesTutorialTest(unittest.TestCase):
    """P2-1 / P2-3 / P2-4：空数组是拒绝而不是可选；两个闭包错误码各归各的场景。"""

    def test_no_empty_consumes_array_advice(self) -> None:
        text = skill_text()
        for phrase in FORBIDDEN_EMPTY_ARRAY_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, text)
        self.assertIn("不要写空数组", text)
        self.assertIn("E_FIELD_OUT_OF_RANGE", text)

    def test_empty_array_message_matches_implementation(self) -> None:
        """教程说的"没有产物就删掉这个键"必须是 ``drawing_artifact`` 的原文。"""
        source = ARTIFACT_SRC.read_text(encoding="utf-8")
        self.assertIn("E_FIELD_OUT_OF_RANGE", source)
        self.assertIn("没有产物就删掉这个键", source)
        self.assertIn("E_FIELD_OUT_OF_RANGE", DRAWING_CODES)

    def test_closure_codes_are_registered_and_explained_per_scenario(self) -> None:
        text = skill_text()
        for code in ("E_CONSUME_OUTSIDE_DEPENDENCY", "E_STEP_CONSUMES_BEFORE_PRODUCE"):
            with self.subTest(code=code):
                self.assertIn(code, DRAWING_CODES)
                self.assertIn(code, text)
                self.assertEqual(documented_group(code).split()[0], "8.16")
        # 跨任务 → outside dependency；同任务 → before produce。两者不能讲反。
        lines = text.splitlines()
        self.assertTrue(
            any("E_CONSUME_OUTSIDE_DEPENDENCY" in line and "跨任务" in line for line in lines),
            "E_CONSUME_OUTSIDE_DEPENDENCY 必须写在跨任务那一段",
        )
        self.assertTrue(
            any("E_STEP_CONSUMES_BEFORE_PRODUCE" in line and "同一任务" in line for line in lines),
            "E_STEP_CONSUMES_BEFORE_PRODUCE 必须写在同一任务那一段",
        )

    def test_one_usable_producer_rule_is_taught(self) -> None:
        text = skill_text()
        self.assertIn("只需要一个可用生产者", text)
        self.assertIn("闭包内其他任务的生产者", text)
        # 跨任务只看 depends_on；步骤编号先后不能替代依赖边。
        self.assertIn("步骤编号的先后不修复跨任务判定", text)

    def test_not_consumed_is_scoped_to_unused_only(self) -> None:
        """``not_consumed`` 只豁免"产物无人消费"，不能豁免未生产/顺序/回指。"""
        text = skill_text()
        self.assertIn("not_consumed", text)
        self.assertIn("W_ARTIFACT_UNUSED_EXEMPT", text)
        self.assertIn("E_ARTIFACT_UNUSED", text)
        self.assertRegex(
            text,
            r"不豁免[^\n]*E_ARTIFACT_UNPRODUCED[^\n]*不豁免[^\n]*"
            r"E_CONSUME_OUTSIDE_DEPENDENCY[^\n]*E_STEP_CONSUMES_BEFORE_PRODUCE",
        )

    def test_derived_consumption_is_mentioned(self) -> None:
        self.assertIn("派生", skill_text())


class ResolutionByTutorialTest(unittest.TestCase):
    """P2-2（RUN8 r4）：``resolution_by`` 的顺序合同必须有一节可查。"""

    def section(self) -> str:
        text = skill_text()
        start = text.index(RESOLUTION_HEADING)
        return text[start:text.index("\n### ", start + 1)]

    def test_section_teaches_first_touch_order_dedup_and_creator(self) -> None:
        section = self.section()
        for needle in ("首次触达", "去重", "created_by", "无环"):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)
        self.assertRegex(section, r"八跳|8 跳")

    def test_shape_matches_schema_single_hop_string_still_accepted(self) -> None:
        """``@5`` 不是"只收数组"：单跳字符串兼容，schema 的报错文案有原话。"""
        section = self.section()
        self.assertIn("单跳仍接受字符串", section)
        self.assertIn("单跳的字符串形式", SCHEMA_SRC.read_text(encoding="utf-8"))

    def test_coverage_and_order_codes_are_not_conflated(self) -> None:
        """漏跳先报 CROSS_AUTHORITY；凑数/换序才是 RESOLUTION_ORDER。"""
        section = self.section()
        self.assertRegex(section, r"漏掉[^\n]*E_ENTRY_CROSS_AUTHORITY")
        self.assertRegex(section, r"顺序不对[^\n]*E_RESOLUTION_ORDER")

    def test_every_code_citation_pairs_with_its_section(self) -> None:
        """每个「码 + §x.y」的段落都要**逐处精确**对得上，且非法写法不能靠跳过蒙混。"""
        chunks = re.split(r"\n- ", "\n" + self.section())
        for chunk in chunks:
            if "§" not in chunk:
                continue
            # ``§`` 后面必须是完整、合法的层级编号；``§x8.16``、``§8.16..`` 都直接失败。
            citations = re.findall(r"§\s*([^\s，。；、）)]+)", chunk)
            self.assertEqual(
                chunk.count("§"), len(citations), f"有 § 没带编号：{chunk}"
            )
            for cited in citations:
                self.assertRegex(cited, r"^\d+(?:\.\d+)*$", f"无法识别的小节号：§{cited}")
            self.assertEqual(
                len(set(citations)), 1, f"同一段里出现多个不同的小节引用：{citations}"
            )
            cited = citations[0]
            codes = CODE_RE.findall(chunk)
            self.assertTrue(codes, f"引用 §{cited} 的段落没点名错误码：{chunk}")
            for code in codes:
                with self.subTest(code=code, section=cited):
                    group = documented_group(code)
                    self.assertIsNotNone(group, f"{code} 不在码表")
                    self.assertEqual(
                        group.split()[0],
                        cited,
                        f"{code} 的码表小节是 {group!r}，教程引用了 §{cited}",
                    )

    def test_hop_limit_matches_the_constant(self) -> None:
        section = self.section()
        self.assertEqual(MAX_RESOLUTION_HOPS, 8)
        self.assertIn(f"MAX_RESOLUTION_HOPS = {MAX_RESOLUTION_HOPS}", section)
        self.assertIn("八跳", section)

    def test_example_is_two_lines_and_excludes_creator(self) -> None:
        block = fenced_block(self.section(), "```json")
        lines = [line for line in block.splitlines() if line.strip()]
        self.assertEqual(len(lines), 2, "resolution_by 示例约定 2 行")
        payload = json.loads("{" + ",".join(line.rstrip(",") for line in lines) + "}")
        self.assertEqual(payload["created_by"], "T01")
        self.assertEqual(payload["resolution_by"], ["T03", "T05"])
        self.assertNotIn(payload["created_by"], payload["resolution_by"])
        self.assertEqual(len(set(payload["resolution_by"])), len(payload["resolution_by"]))

    def test_resolution_codes_are_registered_and_named(self) -> None:
        section = self.section()
        for code in ("E_RESOLUTION_ORDER", "E_RESOLUTION_CHAIN", "E_ENTRY_CROSS_AUTHORITY"):
            with self.subTest(code=code):
                self.assertIn(code, DRAWING_CODES)
                self.assertIn(code, section)


class ArchStaleTutorialTest(unittest.TestCase):
    """P2（r2）：``E_ARCH_STALE`` 不是版本号驱动，语义内容相同要豁免。"""

    def test_semantic_content_exemption_is_taught(self) -> None:
        text = skill_text()
        self.assertIn("语义内容相同", text)
        # 方向也要锁住：相同内容必须写「不报」，不能讲反。
        self.assertRegex(text, r"语义内容相同[^\n]*不报")
        source = (ROOT / "src" / "codist" / "drawing_arch_pin.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("slice_digest.verify_upstream_pin", source)
        self.assertIn("E_ARCH_STALE", DRAWING_CODES)


class CreatedCoverageTutorialTest(unittest.TestCase):
    """P2-4：``created`` 覆盖的三条例外必须与 ``drawing_checks`` 一致。"""

    def section(self) -> str:
        text = skill_text()
        return text[text.index(DECLARATION_HEADING):]

    def test_three_exceptions_are_taught(self) -> None:
        section = self.section()
        for needle in ("不晚于", "既有文件", "infrastructure", "AST", "暂缓"):
            with self.subTest(needle=needle):
                self.assertIn(needle, section)

    def test_created_coverage_code_and_section_are_cited(self) -> None:
        section = self.section()
        self.assertIn("E_CREATED_COVERAGE", section)
        self.assertIn("E_CREATED_COVERAGE", DRAWING_CODES)
        self.assertEqual(documented_group("E_CREATED_COVERAGE").split()[0], "8.21")
        self.assertRegex(section, r"§\s*8\.21")

    def test_created_coverage_guard_is_v7_only_and_really_used(self) -> None:
        """教程写"@7 起"必须与实现的版本门一致，且门确实在函数体里。"""
        source = CHECKS_SRC.read_text(encoding="utf-8")
        body = re.search(
            r"\ndef check_created_coverage\(.*?\n(?=\ndef |\n# ---)", source, re.S
        )
        self.assertIsNotNone(body, "check_created_coverage 不存在")
        self.assertIn("if not _needs_v7(block, version):", body.group(0))
        self.assertIn("_existing_declared(", body.group(0))
        self.assertIn("_ast_has_method(", body.group(0))
        self.assertIn("E_CREATED_COVERAGE", DRAWING_CODES)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
