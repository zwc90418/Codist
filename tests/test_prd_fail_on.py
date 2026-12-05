"""``prd check --fail-on``：只把点名的码升为 blocking（AC-68/AC-69 的按码收紧）。

收据面：

- 不传 ``--fail-on`` 时退出码与输出逐字不变（warning 不阻断）；
- 命中点名的码 → 退出 3；没命中的 warning 不升级；
- 多码 / 逗号分隔 / 重复出现都能用；
- 空码、未知码 → 退出 2，stderr 首行是 ``E_*`` 文案（不静默忽略）；
- ``--strict`` 仍是「所有 warning 升 error」的既有开关（退 2），二者同时出现取更严；
- 真实 PRD 上 ``--fail-on E_AC_UNREACHABLE`` 退 3（预期：11 条不可达 AC 是 warning）。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist import prd

from tests.support import ROOT, sample_block, sample_markdown, signed_sample


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = prd.main(argv)
    return code, out.getvalue(), err.getvalue()


def _codes(stdout: str) -> list[str]:
    return [item["code"] for item in json.loads(stdout or "[]")]


class FailOnTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        block = copy.deepcopy(signed_sample())
        # 一条不可达 AC（测试目标在临时根里不存在）→ E_AC_UNREACHABLE（warn）。
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": "{python} -m unittest tests.test_not_delivered_yet",
            "expect_exit": 0,
        }
        # 一条未登记的名字 → E_REQ_REF_UNKNOWN（warn），用来证明“只升点名的码”。
        block["requirements"][0]["statement"] += " 夹具引用 `fixture.unknown_name`。"
        self.block = block
        self.path = self.root / "prd" / "PRD-0001.md"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(sample_markdown(block), encoding="utf-8")

    def check(self, *extra: str) -> tuple[int, str, str]:
        return _run(["check", str(self.path), "--stage", "list", "--root", str(self.root), *extra])

    def test_no_flag_keeps_warning_non_blocking(self) -> None:
        code, stdout, stderr = self.check()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stderr, "")
        codes = _codes(stdout)
        self.assertIn("E_AC_UNREACHABLE", codes)
        self.assertIn("E_REQ_REF_UNKNOWN", codes)

    def test_named_code_becomes_blocking(self) -> None:
        code, stdout, _ = self.check("--fail-on", "E_AC_UNREACHABLE")
        self.assertEqual(code, 3)
        self.assertIn("E_AC_UNREACHABLE", stdout)

    def test_only_the_named_code_is_upgraded(self) -> None:
        # E_AC_UNREACHABLE 不是点名的那条：它仍是 warning，不阻断。
        code, _, _ = self.check("--fail-on", "E_AC_UNKNOWN_REF")
        self.assertEqual(code, 0)
        # 点名 E_REQ_REF_UNKNOWN 才阻断；输出里另一条 warning 仍照常打印。
        code, stdout, _ = self.check("--fail-on", "E_REQ_REF_UNKNOWN")
        self.assertEqual(code, 3)
        self.assertIn("E_AC_UNREACHABLE", stdout)

    def test_multiple_codes_and_comma_separated(self) -> None:
        for extra in (
            ("--fail-on", "E_AC_UNREACHABLE,E_REQ_REF_UNKNOWN"),
            ("--fail-on", "E_AC_UNREACHABLE", "--fail-on", "E_REQ_REF_UNKNOWN"),
        ):
            with self.subTest(extra=extra):
                code, stdout, _ = self.check(*extra)
                self.assertEqual(code, 3)
                self.assertIn("E_AC_UNREACHABLE", stdout)

    def test_empty_code_is_a_coded_usage_error(self) -> None:
        code, stdout, stderr = self.check("--fail-on", "")
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertTrue(stderr.splitlines()[0].startswith("E_"), stderr)
        self.assertIn("E_FAIL_ON_EMPTY", stderr)

    def test_unknown_code_is_a_coded_usage_error(self) -> None:
        for value in ("E_MADE_UP", "E_AC_UNREACHABLE,E_MADE_UP", "  "):
            with self.subTest(value=value):
                code, stdout, stderr = self.check("--fail-on", value)
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                first = stderr.splitlines()[0]
                self.assertTrue(first.startswith("E_"), first)
                self.assertIn("E_FAIL_ON_", first)

    def test_strict_semantics_unchanged(self) -> None:
        code, _, _ = self.check("--strict")
        self.assertEqual(code, 2)

    def test_strict_with_fail_on_takes_the_stricter_all_warnings_gate(self) -> None:
        code, _, _ = self.check("--strict", "--fail-on", "E_AC_UNREACHABLE")
        self.assertEqual(code, 2)

    def test_flag_does_not_change_the_json_payload(self) -> None:
        _, plain, _ = self.check()
        _, flagged, _ = self.check("--fail-on", "E_AC_UNREACHABLE")
        self.assertEqual(plain, flagged, "加 --fail-on 只改退出码，不该动 findings 输出")

    def test_clean_prd_stays_zero_with_flag(self) -> None:
        clean = copy.deepcopy(sample_block())
        clean["confirmation"] = copy.deepcopy(signed_sample()["confirmation"])
        path = self.root / "prd" / "PRD-0001.md"
        path.write_text(sample_markdown(clean), encoding="utf-8")
        # 临时根里没有任何验收目标，所以仍会有 warning；用一个不存在的码验证“命中才阻断”。
        code, _, _ = self.check("--fail-on", "E_AC_UNKNOWN_REF")
        self.assertEqual(code, 0)


class RealPrdFailOnTest(unittest.TestCase):
    """真实 PRD 的预期结果（只读；写进 report，不作为“修好”的判据）。"""

    REAL = ROOT / "prd" / "PRD-0001.md"

    def test_real_prd_default_exit_zero(self) -> None:
        """真实 PRD rev31 的契约债按 R1 棘轮基线降级为 warn，默认门禁 exit 0。

        债本身仍逐条可枚举（``E_PRD_CONTRACT_DEBT`` 带 owner/due），
        ``E_AC_UNREACHABLE`` 仍是既有 warning；基线外的新债会重新阻断。
        """
        code, stdout, stderr = _run(
            ["check", str(self.REAL), "--root", str(ROOT)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("E_PRD_CONTRACT_DEBT", stdout)
        self.assertIn("AC-40", stdout)
        self.assertIn("E_AC_UNREACHABLE", stdout)
        self.assertNotIn("E_AC_UNVERIFIABLE", stdout)

    def test_real_prd_fail_on_unreachable_exits_three(self) -> None:
        code, stdout, stderr = _run(
            [
                "check", str(self.REAL), "--root", str(ROOT),
                "--fail-on", "E_AC_UNREACHABLE",
            ]
        )
        self.assertEqual(code, 3, stderr)
        self.assertIn("E_AC_UNREACHABLE", stdout)


if __name__ == "__main__":
    unittest.main()
