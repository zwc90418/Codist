"""AC-47 / AC-48 的机器半：五片 skill + 一片路由、行数、无契约正文、命令漂移（REQ-30/31）。

``SkillInventory`` 证明清单与形状；``SkillDrift`` 证明 skill 引用的命令**被工具自己的
argparse 拒绝**时报 ``SKILL_DRIFT`` 并阻塞。判据用真实 parser：doctor 把目标 CLI 的
``main`` 跑到 ``parse_args`` 那一刻截获 parser，再用它判 skill 里的 argv
（不再由 doctor 重写一套 argparse 语义，r1–r8 的边角分歧都出在那套重写上）。

人工判定（AC-47）在 ``dispatch/M6/manual.jsonl``，本文件不冒充。
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import doctor

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "skills"
EXPECTED_NAMES = tuple(name for name, _ in doctor.SKILL_SLICES) + (doctor.SKILL_ROUTER[0],)

#: 手写的“契约正文”反例：字段表 / 字段枚举 / 机器块 / 码表行。
CONTRACT_SAMPLE = (
    "| 字段 | 类型 | 必填 |\n|---|---|---|\n| kind | string | 是 |\n"
    "- `kind`：`api` / `type` / `schema`\n"
    '```json\n{"id":"D-01","kind":"api","shape":"x"}\n```\n'
    "| `E_SOMETHING` | §8.1 |\n"
)


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _first_message(findings: list[dict[str, str]]) -> str:
    return " ".join(item["message"] for item in findings)


def _problem(command: str) -> str:
    references = doctor.skill_commands(command)
    assert len(references) == 1, references
    return doctor._command_problem(references[0])


def _args(command: str) -> tuple[str, ...]:
    references = doctor.skill_commands(command)
    assert len(references) == 1, references
    return references[0].args


class SkillInventory(unittest.TestCase):
    """AC-47 机器半：清单、行数上限、无契约正文、一次只加载一片。"""

    def test_c1_real_repo_lists_five_slices_and_one_router(self) -> None:
        entries = doctor.skills_inventory(ROOT)
        self.assertEqual(tuple(entry.name for entry in entries), EXPECTED_NAMES)
        self.assertEqual([entry.kind for entry in entries], ["slice"] * 5 + ["router"])
        for entry in entries:
            self.assertTrue(entry.exists, f"缺 {entry.rel}")
            self.assertGreater(entry.lines, 0, entry.rel)

    def test_c2_real_pieces_are_within_the_line_limits(self) -> None:
        for entry in doctor.skills_inventory(ROOT):
            limit = (
                doctor.ROUTER_MAX_LINES
                if entry.kind == "router"
                else doctor.SLICE_MAX_LINES
            )
            with self.subTest(skill=entry.name):
                self.assertLessEqual(entry.lines, limit)
        self.assertEqual((doctor.SLICE_MAX_LINES, doctor.ROUTER_MAX_LINES), (200, 50))

    def test_c3_every_piece_says_one_slice_at_a_time(self) -> None:
        for entry in doctor.skills_inventory(ROOT):
            with self.subTest(skill=entry.name):
                self.assertIn(doctor.ONE_SLICE_PHRASE, entry.text)

    def test_c4_real_pieces_do_not_copy_contract_bodies(self) -> None:
        for entry in doctor.skills_inventory(ROOT):
            with self.subTest(skill=entry.name):
                self.assertEqual(doctor._contract_offenders(entry.text), [])
                self.assertNotIn('"schema": "codist/', entry.text)

    def test_c5_real_repo_passes_the_whole_skills_check(self) -> None:
        report = doctor.check_skills(ROOT)
        self.assertEqual(report.findings, [])
        self.assertGreaterEqual(report.references, 5)

    def test_c6_complete_fixture_passes(self) -> None:
        self.assertEqual(doctor.check_skills(FIXTURES / "complete").findings, [])

    def test_c7_missing_piece_is_field_missing(self) -> None:
        report = doctor.check_skills(FIXTURES / "missing-one")
        self.assertEqual(_codes(report.findings), ["E_FIELD_MISSING"])
        self.assertIn("codist-supervisor", report.findings[0]["path"])

    def test_c8_over_limit_router_is_out_of_range(self) -> None:
        report = doctor.check_skills(FIXTURES / "over-limit")
        self.assertEqual(_codes(report.findings), ["E_FIELD_OUT_OF_RANGE"])
        self.assertIn(doctor.SKILL_ROUTER[0], report.findings[0]["path"])

    def test_c9_every_slice_points_at_the_contract_owner(self) -> None:
        for entry in doctor.skills_inventory(ROOT):
            with self.subTest(skill=entry.name):
                self.assertTrue(
                    ("docs/" in entry.text) or ("校验器" in entry.text),
                    f"{entry.name} 没有把契约指向 docs 或校验器",
                )

    def test_c10_cli_lists_the_six_pieces(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = doctor.main(["--skills"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        for name in EXPECTED_NAMES:
            self.assertIn(name, text)
        self.assertIn(doctor.ONE_SLICE_PHRASE, text)

    def test_c11_drawing_skill_carries_at7_criteria(self) -> None:
        text = (ROOT / "skills" / "codist-drawing" / "SKILL.md").read_text(encoding="utf-8")
        for term in (
            "E_STEP_RED_NOT_TEST",
            "E_STEP_INTENT",
            "E_RED_EXPECT_ZERO",
            "run.id",
            "交付物级",
            "E_WIRING_NO_NEGATIVE_CODE",
            "E_AC_CASE_UNPROVEN",
            "E_E2E_MISMATCH",
            "DRAWING-CODES.md",
            "同一条命令",
            "UTF-8",
            "BOM",
            "Set-Content",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_c12_review_skill_teaches_machine_axes(self) -> None:
        text = (ROOT / "skills" / "codist-review" / "SKILL.md").read_text(encoding="utf-8")
        for term in ("axes(", "check_axes", "不能覆盖", "E_FIELD_OUT_OF_RANGE"):
            with self.subTest(term=term):
                self.assertIn(term, text)


class SkillDrift(unittest.TestCase):
    """AC-48 拒绝面：真实 argparse 不接受 skill 写的命令即 SKILL_DRIFT。"""

    def test_c1_unknown_module_is_drift_and_blocks(self) -> None:
        report = doctor.check_skills(FIXTURES / "drift")
        self.assertEqual(_codes(report.findings), ["SKILL_DRIFT"])
        self.assertIn("codist.nonexistent", _first_message(report.findings))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = doctor.main(["--skills", "--root", str(FIXTURES / "drift")])
        self.assertEqual(code, 2)
        self.assertTrue(err.getvalue().splitlines()[0].startswith("SKILL_DRIFT:"))

    def test_c2_unknown_positional_is_drift(self) -> None:
        problem = _problem("{python} -m codist.next frobnicate")
        self.assertIn("SKILL_DRIFT", problem)
        self.assertIn("frobnicate", problem)

    def test_c3_unknown_flag_is_drift(self) -> None:
        problem = _problem("{python} -m codist.plan --frobnicate")
        self.assertIn("SKILL_DRIFT", problem)
        self.assertIn("--frobnicate", problem)

    def test_c4_real_commands_are_supported(self) -> None:
        for command in (
            "{python} -m codist.arch check arch/ARCH-0001.md",
            "{python} -m codist.arch register arch/ARCH-0001.md",
            "{python} -m codist.milestones confirm docs/MILESTONES.draft.md",
            "{python} -m codist.closure check --milestone M6",
            "{python} -m codist.sources check --prd prd/PRD-0001.md",
            "{python} -m codist.review_debt check",
            "{python} -m codist.__main__ init demo",
            "{python} -m codist.drawing registry rebuild --check",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c5_every_command_in_the_real_slices_is_supported(self) -> None:
        seen = 0
        for entry in doctor.skills_inventory(ROOT):
            for reference in doctor.skill_commands(entry.text):
                seen += 1
                with self.subTest(skill=entry.name, line=reference.line):
                    self.assertEqual(doctor._command_problem(reference), "")
        self.assertGreaterEqual(seen, 5)

    def test_c6_prose_after_an_inline_command_is_not_arguments(self) -> None:
        self.assertEqual(
            _args("`{python} -m codist.next` 说阶段是 `prd` 时就加载这一片。"), ()
        )

    def test_c7_fenced_command_keeps_all_tokens(self) -> None:
        self.assertEqual(
            _args(
                "```bat\n"
                "{python} -m codist.drawing check --stage list drawings/DRW-0001.md\n"
                "```\n"
            ),
            ("check", "--stage", "list", "drawings/DRW-0001.md"),
        )

    def test_c8_flag_after_a_value_is_still_checked(self) -> None:
        self.assertIn("SKILL_DRIFT", _problem("{python} -m codist.plan --root . --frobnicate"))
        self.assertIn(
            "SKILL_DRIFT",
            _problem("{python} -m codist.prd check prd/PRD-0001.md --frobnicate"),
        )

    def test_c9_flag_is_bound_to_its_own_subcommand(self) -> None:
        self.assertEqual(
            _problem("{python} -m codist.prd check prd/PRD-0001.md --strict"), ""
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("{python} -m codist.prd register prd/PRD-0001.md --strict"),
        )

    def test_c10_missing_required_subcommand_is_drift(self) -> None:
        self.assertIn("SKILL_DRIFT", _problem("{python} -m codist.prd"))

    def test_c11_contract_body_detector_catches_a_hand_written_sample(self) -> None:
        offenders = doctor._contract_offenders(CONTRACT_SAMPLE)
        self.assertGreaterEqual(len(offenders), 3, offenders)
        for marker in ("字段表", "字段枚举", "契约字段示例", "码表行"):
            self.assertIn(marker, " ".join(offenders))

    def test_c12_real_slices_have_no_contract_patterns_independently(self) -> None:
        """测试自带一份独立正则，不复用 ``doctor`` 的实现。"""
        forbidden = re.compile(
            r'"schema"\s*:\s*"codist/'
            r"|\|\s*`?[EW]_[A-Z0-9_]+`?\s*\|"
            r"|\|\s*字段\s*\|\s*(?:类型|必填|约束)"
            r'|"(?:kind|shape|invariants)"\s*:'
        )
        for entry in doctor.skills_inventory(ROOT):
            with self.subTest(skill=entry.name):
                self.assertIsNone(forbidden.search(entry.text), entry.rel)

    def test_c13_conditional_flag_in_a_loop_is_per_subcommand(self) -> None:
        self.assertEqual(
            _problem("{python} -m codist.arch check arch/ARCH-0001.md --placeholder"), ""
        )
        for command in (
            "{python} -m codist.arch register arch/ARCH-0001.md --placeholder",
            "{python} -m codist.arch check arch/ARCH-0001.md --no-placeholder",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c14_nested_subcommand_path_is_kept(self) -> None:
        self.assertEqual(_problem("{python} -m codist.drawing registry rebuild --check"), "")
        self.assertIn(
            "SKILL_DRIFT", _problem("{python} -m codist.drawing registry frobnicate")
        )
        self.assertIn("SKILL_DRIFT", _problem("{python} -m codist.drawing registry --check"))
        self.assertEqual(
            _args("{python} -m codist.drawing registry rebuild --check\n"),
            ("registry", "rebuild", "--check"),
        )

    def test_c15_unified_entry_matches_the_module_entry(self) -> None:
        for command in (
            "{python} -m codist drawing registry rebuild --check",
            "{python} -m codist prd check prd/PRD-0001.md --root .",
            "{python} -m codist plan --check",
            "{python} -m codist init demo",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")
        for command in (
            "{python} -m codist prd frobnicate",
            "{python} -m codist claims",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c16_check_skills_uses_the_real_parser(self) -> None:
        """正式入口 ``check_skills`` 也走真实 parser（不是只看单元级 helper）。"""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "skills-root"
        shutil.copytree(FIXTURES / "complete", root)
        target = root / "skills" / "codist-supervisor" / "SKILL.md"
        target.write_text(
            target.read_text(encoding="utf-8")
            + "\n```bat\n"
            + "{python} -m codist.drawing registry rebuild --check\n"
            + "{python} -m codist prd check prd/PRD-0001.md --root .\n"
            + "{python} -m codist plan --check\n"
            + "```\n",
            encoding="utf-8",
            newline="\n",
        )
        self.assertEqual(doctor.check_skills(root).findings, [])

    def test_c17_flags_before_the_subcommand_do_not_hide_it(self) -> None:
        self.assertEqual(_problem("{python} -m codist.sources --root . check"), "")
        self.assertEqual(_problem("{python} -m codist.sources check --root ."), "")

    def test_c18_every_cli_module_yields_a_parser(self) -> None:
        """每个 CLI 模块都能被截获 parser（否则漂移判据会误报整片）。"""
        from codist.checklist import enumerate_inventory

        missing = []
        for capability in enumerate_inventory():
            if not capability.startswith("cli:codist."):
                continue
            module = capability[len("cli:"):].split("#", 1)[0]
            # ``__main__`` 要先有一个转发的子命令才会走到 parse_args。
            argv = ["next"] if module == "codist.__main__" else []
            if doctor._capture_parser(module, argv) is None:
                missing.append(module)
        self.assertEqual(missing, [])

    def test_c19_helper_built_parser_is_captured(self) -> None:
        """``dsh_bridge`` 的 parser 建在 ``_arguments(argv)`` 里。"""
        command = (
            "{python} -m codist.dsh_bridge new --title t --prompt-file p --workspace w"
        )
        self.assertEqual(_problem(command), "")

    def test_c20_boolean_optional_action_and_help_are_supported(self) -> None:
        for command in (
            "{python} -m codist.drawing check drawings/DRW-0019.md --stage list --no-strict",
            "{python} -m codist.drawing audit DRW-0019 --no-strict",
            "{python} -m codist.impact status --help",
            "{python} -m codist.plan --help",
            "{python} -m codist.drawing check drawings/DRW-0019.md --help",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c21_flag_arity_decides_what_is_a_value(self) -> None:
        for command in (
            "{python} -m codist.sources --root check frobnicate",
            "{python} -m codist.sources --json frobnicate check",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))
        for command in (
            "{python} -m codist.sources --root . check",
            "{python} -m codist.sources --json check",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c22_parent_level_help_is_supported(self) -> None:
        for command in (
            "{python} -m codist.prd --help",
            "{python} -m codist.drawing registry --help",
            "{python} -m codist.sources --help",
            "{python} -m codist.milestones --help",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")
        self.assertIn("SKILL_DRIFT", _problem("{python} -m codist.prd frobnicate --help"))

    def test_c23_missing_value_before_an_unknown_flag_is_still_checked(self) -> None:
        for command in (
            "{python} -m codist.sources --root --frobnicate check",
            "{python} -m codist.plan --root --frobnicate",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))
        self.assertEqual(_problem("{python} -m codist.plan --root . --check"), "")

    def test_c24_short_flags_are_checked_and_h_is_help(self) -> None:
        for command in ("{python} -m codist.plan -Z", "{python} -m codist.sources check -Z"):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))
        for command in ("{python} -m codist.prd -h", "{python} -m codist.drawing registry -h"):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c25_flag_level_must_match_its_parser(self) -> None:
        self.assertIn(
            "SKILL_DRIFT",
            _problem("{python} -m codist.prd --strict check prd/PRD-0001.md"),
        )
        self.assertEqual(
            _problem("{python} -m codist.prd check prd/PRD-0001.md --strict"), ""
        )

    def test_c26_quoted_argument_is_one_token(self) -> None:
        self.assertEqual(
            _args('{python} -m codist.sources --root "a b" check'),
            ("--root", "a b", "check"),
        )
        self.assertEqual(_problem('{python} -m codist.sources --root "a b" check'), "")

    def test_c27_unique_prefix_abbreviation_follows_argparse(self) -> None:
        for command in (
            "{python} -m codist.plan --che",
            "{python} -m codist.sources --roo . check",
        ):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")
        self.assertIn("SKILL_DRIFT", _problem("{python} -m codist.sources --p . check"))

    def test_c28_inline_value_does_not_consume_the_next_token(self) -> None:
        self.assertEqual(_problem("{python} -m codist.sources --root=. check"), "")
        self.assertIn(
            "SKILL_DRIFT",
            _problem("{python} -m codist.sources --root=. frobnicate check"),
        )

    def test_c29_quoted_values_are_not_comments(self) -> None:
        self.assertEqual(_problem('{python} -m codist.sources --root "#dir" check'), "")
        self.assertIn(
            "SKILL_DRIFT", _problem('{python} -m codist.plan --root "#dir" --frobnicate')
        )
        # 契约：命令要么单独一行，要么包在反引号里；行尾夹注释不属于受支持的写法
        self.assertIn(
            "SKILL_DRIFT", _problem("{python} -m codist.plan --check # 说明文字")
        )

    def test_c30_help_abbreviation_is_supported(self) -> None:
        for command in ("{python} -m codist.plan --he", "{python} -m codist.prd --he"):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c31_double_dash_ends_options(self) -> None:
        self.assertEqual(_problem("{python} -m codist.sources -- check"), "")

    def test_c32_inline_quoted_value_is_one_token(self) -> None:
        self.assertEqual(_problem('{python} -m codist.sources --root="a b" check'), "")
        self.assertIn(
            "SKILL_DRIFT",
            _problem('{python} -m codist.plan --root="a # b" --frobnicate'),
        )

    def test_c33_quoted_punctuation_is_kept(self) -> None:
        self.assertIn("SKILL_DRIFT", _problem('{python} -m codist.sources "check)"'))

    def test_c34_double_dash_before_a_subcommand(self) -> None:
        self.assertIn(
            "SKILL_DRIFT",
            _problem("{python} -m codist.prd -- check prd/PRD-0001.md --frobnicate"),
        )

    def test_c35_negative_value_is_a_value(self) -> None:
        self.assertEqual(_problem("{python} -m codist.sources --root -1 check"), "")

    def test_c36_flag_value_count_is_checked(self) -> None:
        for command in (
            "{python} -m codist.plan --check=true",
            "{python} -m codist.plan --root",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c37_escaped_quote_inside_double_quotes(self) -> None:
        """双引号里的 ``\\"`` 是字面引号；引号外的转义按“不支持改写”拒绝。"""
        command = '{python} -m codist.plan --root "a\\" # b" --frobnicate'
        self.assertIn("SKILL_DRIFT", _problem(command))
        self.assertIn(
            "SKILL_DRIFT", _problem("```sh\n{python} -m codist.plan \\#\n```\n")
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem('```sh\n{python} -m codist.sources "\\check"\n```\n'),
        )

    def test_c38_backtick_inside_quotes_is_literal(self) -> None:
        """围栏里 ``--root '`'`` 的反引号是实参，不许截断（codex r9 P1）。"""
        command = "```sh\n{python} -m codist.plan --root '`' --frobnicate\n```\n"
        self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c39_fenced_tokens_keep_their_punctuation(self) -> None:
        """围栏里 ``check]`` 就是 ``check]``，不许裁成合法子命令（codex r9 P1）。"""
        command = "```sh\n{python} -m codist.sources check]\n```\n"
        self.assertIn("SKILL_DRIFT", _problem(command))
        self.assertEqual(_args("`{python} -m codist.sources check`。"), ("check",))

    def test_c40_unified_entry_help_is_supported(self) -> None:
        """``{python} -m codist --help`` 在 parse_args 之前就退 0（codex r9 P2）。"""
        for command in ("{python} -m codist --help", "{python} -m codist -h"):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c41_shell_syntax_is_refused_not_simulated(self) -> None:
        """doctor 不模拟 shell：控制符/重定向/续行/未闭合引号一律判漂移（codex r9/r10）。"""
        for command in (
            "{python} -m codist.plan --check; echo done",
            "{python} -m codist.plan --check>out",
            "{python} -m codist.plan --check&&echo done",
            "{python} -m codist.plan --check 2>out",
            "```sh\n{python} -m codist.plan --check\\\n --frobnicate\n```\n",
            "```sh\n{python} -m codist.sources \"check\n```\n",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c42_tilde_fences_and_inline_spans_keep_punctuation(self) -> None:
        """``~~~`` 围栏与任意长度行内 span 都是代码范围（codex r10 P1）。"""
        for command in (
            "~~~sh\n{python} -m codist.sources check]\n~~~\n",
            "`{python} -m codist.sources check]`",
            "``{python} -m codist.sources check]``",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c43_hash_in_a_code_range_is_an_argument(self) -> None:
        """代码范围里的 ``#`` 是实参，不是注释（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```sh\n{python} -m codist.plan # --frobnicate\n```\n"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```sh\n{python} -m codist.plan # ;\n```\n"),
        )

    def test_c44_inline_span_may_have_spaces_around_the_command(self) -> None:
        """``  ` {python} … check] ` `` 也是行内代码（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT", _problem("` {python} -m codist.sources check] `")
        )

    def test_c45_fence_type_and_length_are_tracked(self) -> None:
        """``~~~`` 围栏里的 ``` 不关闭围栏；四反引号里的三反引号同样（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("~~~sh\n```\n{python} -m codist.sources check]\n~~~\n"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("````text\n```\n{python} -m codist.sources check]\n````\n"),
        )

    def test_c46_single_quotes_keep_backslashes(self) -> None:
        """单引号里反斜杠是字面量，合法 plain 命令不许误拒（codex r11 P2）。"""
        self.assertEqual(
            _problem("```sh\n{python} -m codist.sources --root '\\dir' check\n```\n"),
            "",
        )
        self.assertEqual(
            _args("```sh\n{python} -m codist.sources --root 'a\\\"b' check\n```\n")[1],
            'a\\"b',
        )

    def test_c47_backtick_fence_info_cannot_contain_backticks(self) -> None:
        """`` ```{python} … ``` `` 是行内代码，不是开围栏（codex r12 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```{python} -m codist.sources check]```"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("````{python} -m codist.sources check]````"),
        )

    def test_c48_unmatched_backtick_does_not_swallow_a_later_span(self) -> None:
        """行首孤立反引号是普通文本，后面的双反引号 span 仍然成立（codex r13 P2）。"""
        self.assertEqual(
            _args("A lone ` before ``{python} -m codist.sources check``"),
            ("check",),
        )
        self.assertEqual(
            _problem("A lone ` before ``{python} -m codist.sources check``"), ""
        )

    def test_c49_escaped_backtick_is_not_a_code_delimiter(self) -> None:
        """被反斜杠转义的反引号不是代码分隔符（codex r14 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("An escaped \\` before `{python} -m codist.sources check]`"),
        )
        # 偶数个反斜杠是字面反斜杠，后面的反引号重新成为分隔符
        self.assertIn(
            "SKILL_DRIFT",
            _problem("Even \\\\ before `{python} -m codist.sources check]`"),
        )

    def test_c50_backslash_inside_a_span_is_literal(self) -> None:
        """代码 span 内不处理转义：闭合反引号照常闭合（codex r15 P1）。"""
        command = "`prefix\\` `{python} -m codist.sources check]`"
        self.assertIn("SKILL_DRIFT", _problem(command))


#: F1（REQ-142/143）：skill 必须教到的六组教学内容；每组内的词都要出现。
TEACHING_GROUPS: dict[str, tuple[str, ...]] = {
    "submit_materials": ("草稿", "评审报告", "findings", "收据"),
    "sign_authority": ("签署", "督导"),
    "p2_handover": ("P2", "督导", "接收"),
    "argue_unresolved": ("argue", "未裁决"),
    "waive_authority": ("waive", "督导"),
    "type_match": ("type", "worker_type"),
}


def _teaching_findings(text: str) -> list[str]:
    """缺哪组教学内容；纯函数，供真实 skill 与反例夹具共用同一判据。"""
    return [
        name for name, terms in TEACHING_GROUPS.items()
        if not all(term in text for term in terms)
    ]


class SkillTeaching(unittest.TestCase):
    """F1：skill 交付必须对照现行的提交与权限合同（REQ-142/143）。

    C-11/AC-47 原来只查片数、长度、契约引用与单片加载，查不出“从检查直接进注册”。
    这里对 ``skills/codist-prd/SKILL.md`` 做教学内容对照，并用一份缺 P2/waive 的
    反例夹具证明判据不是恒真。
    """

    def test_c1_real_prd_slice_teaches_submit_and_permissions(self) -> None:
        text = (ROOT / "skills" / "codist-prd" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(_teaching_findings(text), [])
        # 教学顺序：先提交四件，再签署，最后注册；不许从检查直接进注册。
        submit = text.index("提交与权限合同")
        register = text.index("{python} -m codist.prd register")
        self.assertLess(submit, register)
        self.assertNotIn("检查通过就注册", text)

    def test_c2_missing_p2_and_waive_is_rejected(self) -> None:
        broken = (FIXTURES / "teaching-missing" / "SKILL.md").read_text(encoding="utf-8")
        missing = _teaching_findings(broken)
        self.assertIn("p2_handover", missing)
        self.assertIn("waive_authority", missing)
        self.assertNotIn("submit_materials", missing)
        self.assertNotIn("type_match", missing)

    def test_c3_no_teaching_terms_at_all_is_rejected(self) -> None:
        self.assertEqual(
            sorted(_teaching_findings("")), sorted(TEACHING_GROUPS)
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
