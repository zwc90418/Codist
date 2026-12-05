"""``prd#check_file`` 的身份负例探针（DRW-0016/T02；REQ-109 / AC-133 c2）。

两条回归断言，都跑在**临时根**里，不写仓库、不碰仓库账本：

1. **operator 署名但没有授权来源**的 PRD：``prd#check_file`` 拒绝，**首条**拒绝码是
   ``E_FIELD_OUT_OF_RANGE``；真实 CLI（``py -m codist.prd check --stage list``）退 2、
   stdout 的第一条 finding 也是这个码；临时根逐字节不变（只读判定不落盘）。
2. **带授权来源的正当代签**（``confirmation.by=agent`` +
   ``authorization=operator@<时点或决定号>:<理由>``，即本仓对 capability_ref 的等价写法）
   通过：``check_file`` 零 finding，CLI 退 0。

判据只用退出码与拒绝码，不断言文案；夹具放在 tempfile 里，跑完即删。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd, prd_schema
from tests.support import sample_block, sample_markdown

ROOT = Path(__file__).resolve().parents[4]
TIMEOUT_S = 120
SIGNED_AT = "2026-11-08T19:00:00+08:00"
#: 正当代签的授权来源（本仓既有形式：``operator@<时点或决定号>:<理由>``）。
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员授权 agent 代签本轮 PRD（探针）"
#: 越权形态的拒绝码（``prd.py`` 把 ``E_IDENTITY_UNAUTHORIZED`` 映射到已登记的 PRD 码）。
REJECT_CODE = "E_FIELD_OUT_OF_RANGE"


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("PYTHONPATH", str((ROOT / "src").resolve()))
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", *argv],
        cwd=str(ROOT), env=_env(), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=TIMEOUT_S, check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class CheckFileNegativeProbe(unittest.TestCase):
    """AC-133/c2：无授权来源的 operator 署名被拒；有授权来源的代签通过。"""

    def _prd_root(self, confirmation: dict) -> tuple[Path, Path]:
        """临时根 + ``prd/PRD-0001.md``；``confirmation`` 是本用例要签的那一版。"""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "repo"
        (root / "prd").mkdir(parents=True)
        block = sample_block()
        block.pop("confirmation", None)
        block["confirmation"] = dict(confirmation)
        block["confirmation"]["digest"] = prd_schema.confirmation_hash(block)
        path = root / "prd" / "PRD-0001.md"
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        return root, path

    def _check_file(self, root: Path, path: Path) -> list[dict[str, str]]:
        return prd.check_file(path, stage="list", root=root, today=date(2026, 11, 19))

    def test_unauthorized_operator_signature_rejected(self) -> None:
        # 手写 operator、没有任何授权来源：这是 AC-133/c2 的复现形态。
        root, path = self._prd_root({"by": "operator", "at": SIGNED_AT})
        before = _snapshot(root)

        findings = self._check_file(root, path)
        self.assertTrue(findings, "无授权来源的 operator 署名必须被 prd#check_file 拒绝")
        self.assertEqual(findings[0]["code"], REJECT_CODE,
                         f"首条拒绝码必须是 {REJECT_CODE}，实际 {findings[0]!r}")
        self.assertEqual(findings[0]["severity"], "block")

        result = _run("codist.prd", "check", str(path), "--stage", "list",
                      "--root", str(root))
        self.assertEqual(result.returncode, 2, _detail(result))
        reported = json.loads(result.stdout)
        self.assertEqual([item["code"] for item in reported][0], REJECT_CODE,
                         _detail(result))
        self.assertEqual(_snapshot(root), before,
                         "只读检查不得改写临时根里的任何文件")
        self.assertFalse((root / "ledger").exists(),
                         "只读检查不得创建账本目录")

    def test_delegated_signature_with_authorization_accepted(self) -> None:
        # 正当代签：实际签署者是 agent，授权来源显式写在 confirmation 里。
        root, path = self._prd_root({
            "by": "agent",
            "at": SIGNED_AT,
            "authorization": AUTHORIZATION,
        })
        before = _snapshot(root)

        findings = self._check_file(root, path)
        self.assertEqual(findings, [], f"带授权来源的正当代签必须通过：{findings!r}")

        result = _run("codist.prd", "check", str(path), "--stage", "list",
                      "--root", str(root))
        self.assertEqual(result.returncode, 0, _detail(result))
        # CLI 会连 warn 一起打印（AC 可解析性警告依赖临时根里没有 src/）；只要没有
        # block，退出码就是 0。身份判据的拒绝码不得出现在这里。
        reported = json.loads(result.stdout)
        self.assertEqual([item["code"] for item in reported if item["severity"] != "warn"],
                         [], _detail(result))
        self.assertNotIn(REJECT_CODE, [item["code"] for item in reported], _detail(result))
        self.assertEqual(_snapshot(root), before,
                         "只读检查不得改写临时根里的任何文件")

    def test_operator_without_authorization_is_the_only_defect(self) -> None:
        """同一份夹具补上授权来源后即通过：证明拒绝来自身份判据，不是别处连带报错。"""
        without = self._prd_root({"by": "operator", "at": SIGNED_AT})
        self.assertTrue(self._check_file(*without))
        with_grant = self._prd_root({
            "by": "operator",
            "at": SIGNED_AT,
            "authorization": AUTHORIZATION,
        })
        self.assertEqual(self._check_file(*with_grant), [],
                         "operator + 显式授权来源是合法签名")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
