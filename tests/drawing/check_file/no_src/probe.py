"""``drawing#check_file`` 的缺源码树探针（DRW-0016/T04；REQ-112 / AC-136 c2）。

判定面：``tests/fixtures/audit/no-src/`` 是一个**没有 ``src/``** 的独立根，
图纸声明了一个解析不到的入口模块。两条回归都跑真实 CLI
（``py -m codist.drawing check … --stage list``），断言退出码与首条 finding 的码，
不断言文案：

1. **声明不足以判定 → 拒绝**：把入口 invoke 换成本图已声明的模块、步骤命令仍指向
   未声明的 ``codist.no_src_fixture_missing``，``drawing#check_file`` 必须退 2，
   **首条**码是 ``E_STEP_CMD_UNRESOLVED``；同一份输出里还必须出现 AC 可解析门的
   ``E_AC_UNREACHABLE``（点名 ``/acceptance/0/verify/cmd``）。这两条同时成立才证明
   「缺 ``src/`` 不再短路」：根上没有源码树时，步骤命令与 AC 命令两处都仍被判定。
2. **声明足够 → 放行**：同一份没有 ``src/`` 的根，只补上
   ``architecture.modules[].path_prefix = src/codist/no_src_fixture_missing.py``
   （并补一条到该模块的 wiring），CLI 必须退 0。这证明放行依据是声明，不是目录存在性。

夹具放在 tempfile 里，跑完即删；临时根里的账本/注册表只用于让 CLI 的其他噪声门
（PRD 登记、图纸登记）不污染目标码，不写仓库账本，也不改
``tests/fixtures/audit/no-src/`` 本身。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import drawing, prd, prd_registry
from codist.canonical import content_hash, prd_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[4]
FIXTURE = ROOT / "tests" / "fixtures" / "audit" / "no-src"
TIMEOUT_S = 120
FIXED_AT = "2026-11-08T00:00:00+08:00"
PRD_ID = "PRD-9001"
STEP_CODE = "E_STEP_CMD_UNRESOLVED"
AC_CODE = "E_AC_UNREACHABLE"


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


def _codes(reported: list[dict]) -> list[str]:
    return [item["code"] for item in reported]


def _write_drawing(root: Path, block: dict) -> Path:
    path = root / "DRW-0001.md"
    path.write_text(
        "# no-src probe\n\n```codist-drawing\n"
        + json.dumps(block, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
        newline="\n",
    )
    return path


def _register_prd(root: Path, prd_block: dict) -> str:
    """把夹具自带的 PRD 登记进临时账本/注册表/产物，返回真实 prd_hash。"""
    digest_hash = prd_hash(prd_block)
    content_digest = content_hash({
        "requirements": prd_block.get("requirements"),
        "acceptance": prd_block.get("acceptance"),
    })
    prd_registry.write_artifact(root, prd_block, digest_hash, content_digest)
    prd_registry.append_registry(root, {
        "prd_id": PRD_ID,
        "revision": prd_block["revision"],
        "prd_hash": digest_hash,
        "digest": content_digest,
        "at": FIXED_AT,
    })
    fixture_append(
        Ledger(root),
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": PRD_ID, "rev": prd_block["revision"]},
        {
            "prd_id": PRD_ID,
            "revision": prd_block["revision"],
            "prd_hash": digest_hash,
            "digest": content_digest,
            "title": str(prd_block.get("title") or "no-src probe"),
            "req_count": len(prd_block.get("requirements") or []),
            "ac_count": len(prd_block.get("acceptance") or []),
            "confirmed_by": "agent",
            "confirmed_at": FIXED_AT,
        },
        at=FIXED_AT,
    )
    return digest_hash


def _register_drawing(root: Path, block: dict, prd_hash_value: str) -> None:
    """让临时图被视为已登记：避免首次出图的评审记录门抢在目标码前面。"""
    entry = {
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": drawing_hash(block),
        "prd_hash": prd_hash_value,
        "at": FIXED_AT,
    }
    registry = root / "drawings" / "REGISTRY.json"
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(
        json.dumps(
            {"schema": "codist/drawing-registry@1", "entries": [entry]},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


class NoSrcProbe(unittest.TestCase):
    """AC-136/c2：缺 ``src/`` 不再短路 AC 可解析门；声明足够时放行。"""

    def _fixture_copy(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "no-src"
        shutil.copytree(FIXTURE, root)
        return root

    def _parse_prd(self, root: Path) -> dict:
        block, findings = prd.parse_document(
            (root / "prd" / f"{PRD_ID}.md").read_text(encoding="utf-8")
        )
        self.assertEqual(findings, [], "前提：夹具 PRD 机器块可解析")
        self.assertIsNotNone(block)
        return block

    def _prepare(self, root: Path, block: dict) -> Path:
        block["schema"] = "codist/drawing@3"
        path = _write_drawing(root, block)
        prd_block = self._parse_prd(root)
        registered = _register_prd(root, prd_block)
        _register_drawing(root, block, registered)
        return path

    def test_fixture_has_no_source_tree(self) -> None:
        # 负例的前提必须是事实：夹具根没有 src/，且图纸/PRD 都在。
        self.assertTrue((FIXTURE / "DRW-0001.md").is_file())
        self.assertTrue((FIXTURE / "prd" / f"{PRD_ID}.md").is_file())
        self.assertFalse((FIXTURE / "src").exists(), "夹具根必须没有 src/")

    def test_insufficient_declaration_rejected(self) -> None:
        root = self._fixture_copy()
        self.assertFalse((root / "src").exists())
        block, parse = drawing.read_document(root / "DRW-0001.md")
        self.assertEqual(parse, [])
        # 入口指向已声明模块，步骤命令仍指向未声明模块：声明不足以判定步骤命令。
        block["architecture"]["entrypoints"][0]["invoke"] = (
            "{python} -m codist.fixture_other --check"
        )
        block["architecture"]["entrypoints"][0]["e2e"]["cmd"] = (
            "{python} -m codist.fixture_other --check"
        )
        path = self._prepare(root, block)

        result = _run(
            "codist.drawing", "check", str(path), "--stage", "list",
            "--root", str(root), "--json",
        )
        self.assertEqual(result.returncode, 2, _detail(result))
        reported = json.loads(result.stdout)
        codes = _codes(reported)
        self.assertTrue(codes, "拒绝必须逐条报 finding")
        self.assertEqual(codes[0], STEP_CODE,
                         f"首条拒绝码必须是 {STEP_CODE}；实际 {codes}")
        step = next(item for item in reported if item["code"] == STEP_CODE)
        self.assertEqual(step["path"], "/tasks/0/steps/0/run/cmd")
        # AC 可解析门同一轮也必须判：这是“缺 src/ 不短路”的另一半证据。
        self.assertIn(AC_CODE, codes, f"AC 门也必须报；实际 {codes}")
        ac = next(item for item in reported if item["code"] == AC_CODE)
        self.assertEqual(ac["path"], "/acceptance/0/verify/cmd")

    def test_sufficient_declaration_accepted(self) -> None:
        root = self._fixture_copy()
        self.assertFalse((root / "src").exists())
        block, parse = drawing.read_document(root / "DRW-0001.md")
        self.assertEqual(parse, [])
        # 只补声明：modules[].path_prefix + 一条到该模块的 wiring；没有任何源码文件。
        block["architecture"]["modules"].append({
            "id": "no_src_fixture_missing",
            "layer": "io",
            "path_prefix": "src/codist/no_src_fixture_missing.py",
            "responsibility": "夹具模块（声明存在、文件不存在）",
            "change_reason": "声明即判据",
        })
        block["architecture"]["wiring"].append({
            "id": "W-02",
            "from": "entrypoint:EP-01",
            "to": "no_src_fixture_missing#run",
            "negative_case": "坏参数返回 2",
            "e2e": {
                "cmd": "{python} -m codist.no_src_fixture_missing --check",
                "expect_exit": 0,
            },
            "negative": {
                "cmd": "{python} -m codist.no_src_fixture_missing --check --bad",
                "expect_exit": 2,
            },
        })
        block["tasks"][0]["declarations"]["authority_of"].append(
            "no_src_fixture_missing#run"
        )
        path = self._prepare(root, block)
        self.assertFalse((root / "src").exists(), "放行时源码文件仍不存在")

        result = _run(
            "codist.drawing", "check", str(path), "--stage", "list",
            "--root", str(root), "--json",
        )
        self.assertEqual(result.returncode, 0, _detail(result))
        reported = json.loads(result.stdout)
        self.assertEqual(reported, [], f"声明足够时必须放行：{reported}")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
