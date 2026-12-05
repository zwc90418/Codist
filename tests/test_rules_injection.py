"""AC-40 / AC-41 / AC-46 的机器半：规则文件检测、规则块四态与注入（REQ-29）。

三条边界都按图纸口径钉住：

- **不默认 AGENTS.md**：项目里没有候选、或候选多于一个且判断不了时，选择函数返回
  ``None`` + 问人的理由，注入一律阻塞（``BLOCK_CONFIRM_REQUIRED``）；
- **过期不静默使用**：版本 / digest 与工具不一致就是 ``STALE``，``rules check`` 退出 2；
- **重复注入不留第二份**：按标记原地替换，两次注入字节相同。

人工判定（AC-40 / AC-46）不在这里冒充：本文件只证明机器半，人工记录在
``dispatch/M6/manual.jsonl``。
"""

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import doctor, rules

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "rules"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


def _block_count(text: str) -> int:
    return text.count(doctor.RULES_BEGIN)


class _ProjectCase(unittest.TestCase):
    """每个用例一个临时项目根；种子文件按相对路径写进去。"""

    def project(self, seed: dict[str, str] | None = None) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for relative, text in (seed or {}).items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        return root

    def from_fixture(self, name: str) -> Path:
        source = FIXTURES / name
        self.assertTrue(source.is_dir(), f"夹具缺失：{source}")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "project"
        shutil.copytree(source, root)
        return root


class RuleBlock(_ProjectCase):
    """AC-40 / AC-46 机器半：四种候选、判断不了阻塞、注入与替换。"""

    def test_c1_detects_each_of_the_four_candidates(self) -> None:
        for candidate in doctor.RULE_CANDIDATES:
            with self.subTest(candidate=candidate):
                root = self.project({candidate: "# 项目规则\n\n还没有 codist 规则块。\n"})
                found = doctor.detect_rule_files(root)
                self.assertEqual([path.relative_to(root).as_posix() for path in found],
                                 [candidate])
                target, reason = doctor.select_rule_file(root)
                self.assertIsNotNone(target, reason)
                self.assertEqual(target, root / candidate)

    def test_c2_no_candidate_does_not_default_to_agents(self) -> None:
        root = self.project({"README.md": "# 没有规则文件\n"})
        target, reason = doctor.select_rule_file(root)
        self.assertIsNone(target)
        self.assertIn("不默认 AGENTS.md", reason)
        self.assertFalse((root / "AGENTS.md").exists(), "不许凭默认值创建 AGENTS.md")
        status = doctor.check_rules(root)
        self.assertEqual(status.state, "MISSING")
        self.assertEqual(status.code, "", "MISSING 是未注入，不是坏块码")

    def test_c3_ambiguous_candidates_do_not_default_to_agents(self) -> None:
        root = self.project({
            "AGENTS.md": "# AGENTS\n",
            "CLAUDE.md": "# CLAUDE\n",
        })
        target, reason = doctor.select_rule_file(root)
        self.assertIsNone(target, "两个候选都没有块时不许替人挑 AGENTS.md")
        self.assertIn("问人", reason)

    def test_c4_existing_block_wins_among_candidates(self) -> None:
        root = self.project({
            "AGENTS.md": "# AGENTS\n",
            "CLAUDE.md": "# CLAUDE\n\n" + doctor.render_rules_block(),
        })
        target, reason = doctor.select_rule_file(root)
        self.assertEqual(target, root / "CLAUDE.md",
                         "多个候选里已有规则块的那个才是项目实际在用的文件")
        self.assertIn("已有 codist 规则块", reason)

    def test_c5_first_injection_requires_confirmation(self) -> None:
        root = self.from_fixture("claude-only")
        before = _read(root / "CLAUDE.md")
        with self.assertRaises(doctor.RuleDecisionRequired) as caught:
            doctor.inject_rules(root)
        self.assertEqual(caught.exception.code, "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(_read(root / "CLAUDE.md"), before, "未确认不许落盘")
        self.assertFalse((root / "AGENTS.md").exists())

    def test_c6_confirmed_injection_writes_version_and_digest(self) -> None:
        root = self.from_fixture("claude-only")
        result = doctor.inject_rules(root, confirmed=True)
        self.assertEqual(result["path"], "CLAUDE.md", "只有 CLAUDE.md 时必须写 CLAUDE.md")
        self.assertEqual(result["before"], "MISSING")
        self.assertEqual(result["after"], "OK")
        text = _read(root / "CLAUDE.md")
        self.assertIn(f"{doctor.RULES_VERSION_KEY}: {doctor.RULES_VERSION}", text)
        self.assertIn(doctor.rules_digest(), text)
        self.assertEqual(_block_count(text), 1)
        self.assertFalse((root / "AGENTS.md").exists(), "不许顺手建 AGENTS.md")
        self.assertEqual(doctor.check_rules(root).state, "OK")

    def test_c7_reinjection_keeps_exactly_one_block(self) -> None:
        root = self.from_fixture("agents-only")
        doctor.inject_rules(root, confirmed=True)
        once = _read_bytes(root / "AGENTS.md")
        doctor.inject_rules(root, confirmed=True)
        twice = _read_bytes(root / "AGENTS.md")
        self.assertEqual(once, twice, "重复注入必须字节相同（原地替换，不追加）")
        self.assertEqual(_block_count(twice.decode("utf-8")), 1)
        self.assertEqual(doctor.check_rules(root).state, "OK")

    def test_c8_stale_block_is_replaced_in_place(self) -> None:
        root = self.from_fixture("stale")
        before = _read(root / "AGENTS.md")
        self.assertEqual(doctor.check_rules(root).state, "STALE")
        result = doctor.inject_rules(root)
        self.assertEqual(result["before"], "STALE")
        self.assertEqual(result["after"], "OK")
        after = _read(root / "AGENTS.md")
        self.assertEqual(_block_count(after), 1)
        self.assertIn("这不是围栏，下面才是规则块", after, "块外的正文必须原样保留")
        self.assertNotEqual(before, after)

    def test_c9_duplicate_blocks_are_refused_not_merged(self) -> None:
        block = doctor.render_rules_block()
        root = self.project({"AGENTS.md": block + "\n" + block})
        status = doctor.check_rules(root)
        self.assertEqual(status.state, "DRIFT")
        self.assertEqual(status.code, "E_BLOCK_DUPLICATE")
        with self.assertRaises(doctor.RuleDecisionRequired):
            doctor.inject_rules(root, confirmed=True)

    def test_c10_undecidable_project_blocks_even_when_confirmed(self) -> None:
        root = self.project({"README.md": "# 没有规则文件\n"})
        with self.assertRaises(doctor.RuleDecisionRequired) as caught:
            doctor.inject_rules(root, confirmed=True)
        self.assertEqual(caught.exception.code, "BLOCK_CONFIRM_REQUIRED")
        self.assertFalse((root / "AGENTS.md").exists())

    def test_c11_invalid_utf8_file_is_refused_not_overwritten(self) -> None:
        """读不懂的文件不许被当成“没有块”覆盖（codex r1 P1）。"""
        root = self.project()
        target = root / "AGENTS.md"
        target.write_bytes(b"# \xff\xfe not utf-8\n")
        before = target.read_bytes()
        status = doctor.check_rules(root)
        self.assertEqual(status.state, "DRIFT")
        self.assertEqual(status.code, "E_DOC_BOM")
        with self.assertRaises(doctor.RuleDecisionRequired):
            doctor.inject_rules(root, confirmed=True)
        self.assertEqual(target.read_bytes(), before, "不可判定就不许写回")

    def test_c12_crlf_file_keeps_its_line_endings(self) -> None:
        """写回是字节级的：块外行尾不能被换行翻译改掉。"""
        root = self.project()
        target = root / "AGENTS.md"
        target.write_bytes(b"# rules\r\n\r\nkeep me\r\n")
        result = doctor.inject_rules(root, confirmed=True)
        self.assertEqual(result["after"], "OK")
        raw = target.read_bytes()
        self.assertIn(b"keep me\r\n", raw, "块外正文与行尾必须原样保留")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), "注入不得引入裸 LF")
        self.assertEqual(doctor.check_rules(root).state, "OK")

    def test_c13_unreadable_candidate_blocks_the_selection(self) -> None:
        """多候选里有一个读不到：选择阶段就阻塞，不许拿“读不到”当“没有块”（codex r2 P1）。"""
        root = self.project({"AGENTS.md": "# A\n", "CLAUDE.md": "# C\n"})
        original = Path.read_bytes

        def fake(path: Path) -> bytes:
            if path.name == "CLAUDE.md":
                raise OSError(13, "permission denied")
            return original(path)

        with mock.patch.object(Path, "read_bytes", fake):
            target, reason = doctor.select_rule_file(root)
            self.assertIsNone(target)
            self.assertIn("读不到", reason)
            with self.assertRaises(doctor.RuleDecisionRequired):
                doctor.inject_rules(root, confirmed=True)
        self.assertEqual((root / "AGENTS.md").read_text(encoding="utf-8"), "# A\n")
        self.assertEqual((root / "CLAUDE.md").read_text(encoding="utf-8"), "# C\n")


class RuleCheck(_ProjectCase):
    """AC-41：四态 OK / STALE / DRIFT / MISSING 各自可判，过期不静默使用。"""

    def states(self) -> dict[str, doctor.RulesStatus]:
        ok_root = self.from_fixture("agents-only")
        doctor.inject_rules(ok_root, confirmed=True)
        return {
            "OK": doctor.check_rules(ok_root),
            "STALE": doctor.check_rules(self.from_fixture("stale")),
            "DRIFT": doctor.check_rules(self.from_fixture("missing-version")),
            "MISSING": doctor.check_rules(self.from_fixture("none")),
        }

    def test_c1_stale_version_or_digest_is_reported_stale(self) -> None:
        status = doctor.check_rules(self.from_fixture("stale"))
        self.assertEqual(status.state, "STALE")
        self.assertEqual(status.code, "", "STALE 没有已登记码，不许伪造")
        self.assertEqual(status.version, 1)
        self.assertNotEqual(status.digest, doctor.rules_digest())
        self.assertIn("过期", status.message)

    def test_c2_missing_version_is_drift_field_missing(self) -> None:
        status = doctor.check_rules(self.from_fixture("missing-version"))
        self.assertEqual(status.state, "DRIFT")
        self.assertEqual(status.code, "E_FIELD_MISSING")
        self.assertIn(doctor.RULES_VERSION_KEY, status.message)

    def test_c3_missing_block_is_missing_state(self) -> None:
        status = doctor.check_rules(self.from_fixture("agents-only"))
        self.assertEqual(status.state, "MISSING")
        self.assertEqual(status.code, "")

    def test_c4_all_four_states_are_distinct_and_reachable(self) -> None:
        found = {name: status.state for name, status in self.states().items()}
        self.assertEqual(found, {"OK": "OK", "STALE": "STALE",
                                 "DRIFT": "DRIFT", "MISSING": "MISSING"})

    def test_c5_cli_exit_codes_follow_the_four_states(self) -> None:
        for name, expected in (("OK", 0), ("MISSING", 0), ("STALE", 2), ("DRIFT", 2)):
            with self.subTest(state=name):
                root = {
                    "OK": None, "MISSING": "none", "STALE": "stale",
                    "DRIFT": "missing-version",
                }[name]
                if root is None:
                    path = self.from_fixture("agents-only")
                    doctor.inject_rules(path, confirmed=True)
                else:
                    path = self.from_fixture(root)
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = rules.main(["check", "--root", str(path)])
                self.assertEqual(code, expected, err.getvalue())
                if expected == 2:
                    first = err.getvalue().splitlines()[0]
                    self.assertTrue(
                        first.startswith("E_") or first.startswith("STALE:"), first
                    )

    def test_c6_judgement_lives_in_doctor_only(self) -> None:
        root = self.from_fixture("stale")
        sentinel = doctor.RulesStatus("OK", "AGENTS.md", 1, doctor.rules_digest(), "",
                                      "stub")
        with mock.patch.object(doctor, "check_rules", return_value=sentinel) as patched:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = rules.main(["check", "--root", str(root)])
        self.assertEqual(code, 0)
        patched.assert_called_once()
        self.assertIn("规则块状态: OK", out.getvalue(), "rules 不另写一套判定")

    def test_c7_bad_version_and_digest_shape_are_drift(self) -> None:
        for name, text in (
            ("version", f"{doctor.RULES_BEGIN}\n{doctor.RULES_VERSION_KEY}: x\n"
                        f"{doctor.RULES_DIGEST_KEY}: {'0' * 64}\n\nbody\n{doctor.RULES_END}\n"),
            ("digest", f"{doctor.RULES_BEGIN}\n{doctor.RULES_VERSION_KEY}: {doctor.RULES_VERSION}\n"
                       f"{doctor.RULES_DIGEST_KEY}: not-a-digest\n\nbody\n{doctor.RULES_END}\n"),
        ):
            with self.subTest(field=name):
                root = self.project({"AGENTS.md": text})
                status = doctor.check_rules(root)
                self.assertEqual(status.state, "DRIFT")
                self.assertEqual(status.code, "E_FIELD_OUT_OF_RANGE")

    def test_c8_tampered_body_with_matching_metadata_is_stale(self) -> None:
        text = doctor.render_rules_block()
        tampered = text.replace(
            doctor.rules_body(), doctor.rules_body() + "\n额外一行（块被改过）"
        )
        root = self.project({"AGENTS.md": tampered})
        status = doctor.check_rules(root)
        self.assertEqual(status.state, "STALE")
        self.assertIn("正文", status.message)

    def test_c9_unpaired_marker_is_drift_block_missing(self) -> None:
        root = self.project({"AGENTS.md": "# rules\n\n" + doctor.RULES_BEGIN + "\n"})
        status = doctor.check_rules(root)
        self.assertEqual(status.state, "DRIFT")
        self.assertEqual(status.code, "E_BLOCK_MISSING")


class UnconfirmedProbe(_ProjectCase):
    """AC-40：未确认不开工——首次接入的确认门只在注入路径上，且不落盘。"""

    def test_c1_unconfirmed_first_injection_blocks(self) -> None:
        root = self.from_fixture("agents-only")
        with self.assertRaises(doctor.RuleDecisionRequired) as caught:
            doctor.inject_rules(root, confirmed=False)
        self.assertEqual(caught.exception.code, "BLOCK_CONFIRM_REQUIRED")
        self.assertNotIn(doctor.RULES_BEGIN, _read(root / "AGENTS.md"))

    def test_c2_confirmed_same_call_proceeds(self) -> None:
        root = self.from_fixture("agents-only")
        self.assertEqual(doctor.inject_rules(root, confirmed=True)["after"], "OK")

    def test_c3_reinjection_of_a_known_block_needs_no_new_confirmation(self) -> None:
        root = self.from_fixture("agents-only")
        doctor.inject_rules(root, confirmed=True)
        # 已有块时再注入只是刷新版本，不需要重新走首次接入确认。
        self.assertEqual(doctor.inject_rules(root)["action"], "replaced")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
