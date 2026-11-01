"""AC-29 的命令形态：``codist.milestones propose --prd <path>`` 只打印建议、不写文件。

REQ-55/AC-29：提议只打印划分建议，不写 ``docs/plan.milestones.json``；没有确认事件就不生成文件。
``--prd`` 是 AC-29 命令里显式给的路径，缺它时回落到 ``<root>/prd/PRD-0001.md``。
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import unittest
from pathlib import Path

from codist import milestones

ROOT = Path(__file__).resolve().parents[1]


def current_prd() -> tuple[int, int]:
    """当版 PRD 的 (revision, 需求条数)：断言不许写死版本号（PRD 每版都会涨）。"""
    from codist.prd_parse import parse_document as parse_prd

    block, findings = parse_prd((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block["revision"], len(block["requirements"])


def snapshot() -> dict[str, str]:
    result = {}
    for name in ("docs/plan.milestones.json", "docs/MILESTONES.draft.md"):
        path = ROOT / name
        if path.exists():
            result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


class ProposeWithPrdFlagTest(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str]:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            code = milestones.main([*args, "--root", str(ROOT)])
        return code, buffer.getvalue()

    def test_propose_with_explicit_prd_exits_zero_and_prints(self) -> None:
        code, output = self.run_cli("propose", "--prd", "prd/PRD-0001.md")
        self.assertEqual(code, 0, output)
        revision, count = current_prd()
        self.assertIn(f"rev{revision}", output)
        self.assertIn(f"{count} 条需求", output)

    def test_propose_writes_nothing(self) -> None:
        before = snapshot()
        code, output = self.run_cli("propose", "--prd", "prd/PRD-0001.md")
        self.assertEqual(code, 0, output)
        self.assertEqual(snapshot(), before, "提议不得写 plan.milestones.json 或草稿")

    def test_missing_prd_path_exits_three(self) -> None:
        code, output = self.run_cli("propose", "--prd", "prd/NOT-THERE.md")
        self.assertEqual(code, 3, output)
        self.assertIn("E_MS_PRD_MISMATCH", output)

    def test_without_flag_falls_back_to_root_prd(self) -> None:
        code, output = self.run_cli("propose")
        self.assertEqual(code, 0, output)
        revision, _ = current_prd()
        self.assertIn(f"rev{revision}", output)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
