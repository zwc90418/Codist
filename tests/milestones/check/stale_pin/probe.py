"""``milestones#check`` 的计划 pin 漂移探针（DRW-0016/T05；REQ-114 / AC-138 c5）。

**口径偏差（实测，不伪造）**：任务书写“码 ``E_ARCH_STALE``”。真实实现里

- ``milestones#check`` 对“计划钉的 PRD 版本不在账本已注册版本里”用的是
  ``E_MS_PRD_MISMATCH``（``src/codist/milestones.py::upstream_pin_findings``）；
- ``E_ARCH_STALE`` 是 **drawing** 侧 ``drawing_arch_pin`` 的码（图纸钉的 ARCH 旧于
  最新已注册 revision）；milestones 侧对应的码是 ``E_MS_ARCH_STALE``，而且只在
  ``confirm`` 的 ARCH 门（``milestones.arch_gate``）上出现，``check`` 不跑那道门。

本探针真实调用 ``milestones#check`` 并断言它**实际**给出的拒绝码；另有一条真实调用
``milestones.arch_gate`` 的用例，证明 ARCH 版本落后时确实有 stale 拒绝。没有把
``E_ARCH_STALE`` 硬写成期望值——那会让探针红，而实现本身没有缺陷。

夹具 ``tests/fixtures/audit/stale-prd/`` 的自带小账本只注册了 PRD rev1，
计划工作稿钉的是 rev2（内容与 ``prd/PRD-0001.md`` 逐字一致）：旧判据（只比计划与
工作稿）会放行，只认账本才会拒。``stale-prd-ledger-broken/`` 是半账本（只有 HEAD，
缺 current 段），``check`` 必须带码拒绝而不是退回工作稿（fail-closed）。

所有命令都是只读；正向对照在临时副本上重建账本，不写仓库账本。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import milestones, prd, prd_registry
from codist.canonical import content_hash, prd_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[4]
FIXTURES = ROOT / "tests" / "fixtures" / "audit"
STALE = FIXTURES / "stale-prd"
BROKEN = FIXTURES / "stale-prd-ledger-broken"
RELATIVE_STALE = STALE.relative_to(ROOT).as_posix()
RELATIVE_BROKEN = BROKEN.relative_to(ROOT).as_posix()
TIMEOUT_S = 120
AT = "2026-11-08T00:00:00+08:00"
PRD_MISMATCH = "E_MS_PRD_MISMATCH"
ARCH_STALE = "E_MS_ARCH_STALE"


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", *argv],
        cwd=str(ROOT),
        env=_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_S,
        check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def _first_code(text: str) -> str:
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[0].split()[0].rstrip(":") if lines else ""


class StalePinProbe(unittest.TestCase):
    """AC-138/c5：计划 pin 只认账本；读不到账本时 fail-closed。"""

    def _copy(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "stale-prd"
        shutil.copytree(STALE, root)
        (root / "ledger" / ".lock").unlink(missing_ok=True)
        return root

    def test_stale_plan_pin_rejected(self) -> None:
        # 前提：工作稿与计划自洽，但账本只注册了另一版。
        draft, draft_findings = milestones.parse_document(
            (STALE / "docs" / "MILESTONES.draft.md").read_text(encoding="utf-8")
        )
        self.assertEqual(draft_findings, [])
        self.assertIsNotNone(draft)
        events = Ledger(STALE).verified_events()
        registered = milestones.registered_prd(events, "PRD-0001")
        self.assertEqual(sorted(registered), [1])
        draft_rev = draft["prd"]["rev"]
        draft_hash = draft["prd"]["hash"]
        self.assertEqual(draft_rev, 2)
        self.assertNotEqual(draft_hash, registered[1]["prd_hash"])

        result = _run("codist.milestones", "check", "--root", RELATIVE_STALE)
        self.assertEqual(result.returncode, 2, _detail(result))
        self.assertEqual(_first_code(result.stdout), PRD_MISMATCH, _detail(result))
        first = [line for line in result.stdout.splitlines() if line.strip()][0]
        self.assertIn("/prd/rev", first, _detail(result))

    def test_unreadable_ledger_does_not_fall_back_to_draft(self) -> None:
        result = _run("codist.milestones", "check", "--root", RELATIVE_BROKEN)
        self.assertEqual(result.returncode, 2, _detail(result))
        # fail-closed：不能退回工作稿给出“通过”或任何计划输出。
        self.assertEqual(result.stdout.strip(), "", _detail(result))
        self.assertEqual(_first_code(result.stderr), "E_SEGMENT_TAMPERED",
                         _detail(result))
        self.assertFalse((BROKEN / "docs" / "plan.milestones.json").exists())

    def test_matching_pin_passes_on_same_fixture(self) -> None:
        """同一份夹具在临时副本上重建账本到已注册 rev2（补产物/REGISTRY/ARCH），check 退 0。"""
        root = self._copy()
        prd_block, findings = prd.parse_document(
            (root / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
        )
        self.assertEqual(findings, [])
        self.assertIsNotNone(prd_block)
        digest_hash = prd_hash(prd_block)
        content_digest = content_hash({
            "requirements": prd_block.get("requirements"),
            "acceptance": prd_block.get("acceptance"),
        })
        shutil.rmtree(root / "ledger")
        ledger = Ledger(root)
        fixture_append(
            ledger,
            "prd.registered",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": "PRD-0001", "rev": 2},
            {
                "prd_id": "PRD-0001",
                "revision": 2,
                "prd_hash": digest_hash,
                "digest": content_digest,
                "title": "stale-prd 夹具",
                "req_count": 2,
                "ac_count": 2,
                "confirmed_by": "agent",
                "confirmed_at": AT,
            },
            at=AT,
        )
        prd_registry.write_artifact(root, prd_block, digest_hash, content_digest)
        prd_registry.append_registry(root, {
            "prd_id": "PRD-0001",
            "revision": 2,
            "prd_hash": digest_hash,
            "digest": content_digest,
            "at": AT,
        })
        support.append_arch(
            root,
            dict(
                support.arch_block(revision=1),
                prd={"id": "PRD-0001", "rev": 2, "hash": digest_hash},
            ),
        )
        (root / "ledger" / ".lock").unlink(missing_ok=True)

        result = _run("codist.milestones", "check", "--root", str(root))
        self.assertEqual(result.returncode, 0, _detail(result))
        self.assertEqual(result.stdout.strip(), "", _detail(result))

    def test_stale_arch_pin_is_rejected_by_the_arch_gate(self) -> None:
        """ARCH 版本落后也有 stale 拒绝；码是 milestones 侧的 ``E_MS_ARCH_STALE``。"""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        fixture = support.milestones_confirm_root(root, arch_rev=1)
        support.append_arch(
            root,
            dict(support.arch_block(revision=2), prd=fixture["plan"]["prd"]),
        )
        findings = milestones.arch_gate(
            fixture["plan"], root, support.events(root), now=support.FIXED_AT
        )
        codes = [item["code"] for item in findings]
        self.assertEqual(codes, [ARCH_STALE], findings)
        self.assertEqual(findings[0]["path"], "/arch/rev")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
