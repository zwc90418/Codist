"""AC-131 / T07：无图纸可映射时必须显式写「无图纸可映射」。

本测试**使用图纸创建的两版 PRD 夹具**，不读真实仓库的 ``prd/PRD-0001.md``：

- ``prd/PRD-0001.rev1.json`` 是 rev1 注册产物（真 hash + digest），
  ``prd/REGISTRY.json`` 登记同一版，``--root`` 指向临时根；
- ``prd/PRD-0001.md`` 是 rev2 head，CLI 收到的是它的**绝对路径**；
- 断言落在行为上：exact diff（REQ-01 statement / AC-01 criterion 的字段级 changed）、
  ``no_drawing_mapping`` 与「无图纸可映射」，并证明 base 确实从注册索引取而不是真仓库。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import impact_prd
from codist.canonical import canonical_bytes, prd_digest, prd_hash

ROOT = Path(__file__).resolve().parents[1]


def _machine(revision: int, statement: str) -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "title": "fixture",
        "goal": "fixture",
        "requirements": [
            {
                "req_id": "REQ-01",
                "statement": statement,
                "origin": "user",
                "source_refs": ["demo/doc#01"],
                "acceptance": ["AC-01"],
            }
        ],
        "acceptance": [
            {
                "ac_id": "AC-01",
                "criterion": statement,
                "verify": {"kind": "manual", "steps": ["x"]},
            }
        ],
        "out_of_scope": [],
        "undecided": [],
    }


class NoMappingCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        self.base = _machine(1, "旧")
        self.head = _machine(2, "新")
        base_hash = prd_hash(self.base)
        base_digest = prd_digest(
            self.base["requirements"], self.base["acceptance"]
        )
        artifact = {
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": 1,
            "prd_hash": base_hash,
            "digest": base_digest,
            "machine": self.base,
        }
        (self.root / "prd" / "PRD-0001.rev1.json").write_bytes(
            canonical_bytes(artifact) + b"\n"
        )
        registry = {
            "schema": "codist/prd-registry@1",
            "entries": [
                {
                    "prd_id": "PRD-0001",
                    "revision": 1,
                    "prd_hash": base_hash,
                    "digest": base_digest,
                }
            ],
        }
        (self.root / "prd" / "REGISTRY.json").write_bytes(
            canonical_bytes(registry) + b"\n"
        )
        self.head_path = self.root / "prd" / "PRD-0001.md"
        self.head_path.write_text(
            "# fixture\n\n```codist-prd\n"
            + json.dumps(self.head, ensure_ascii=False, indent=2)
            + "\n```\n",
            encoding="utf-8",
            newline="\n",
        )

    def _run(self, *extra: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [
                sys.executable, "-m", "codist.impact", "prd-candidates",
                # 绝对 head 路径：impact.py 直接读这个路径，--root 不参与其解析。
                str(self.head_path), "--root", str(self.root), *extra,
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )

    def test_cli_prints_explicit_message_and_exits_zero(self) -> None:
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("无图纸可映射", result.stdout)
        self.assertIn("drawings: []", result.stdout)
        # 两版夹具之间真实发生的是 REQ-01 / AC-01 的变更，不是真实 PRD 的 diff。
        self.assertIn("REQ-01", result.stdout)
        self.assertIn("AC-01", result.stdout)

    def test_json_has_explicit_flag(self) -> None:
        result = self._run("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        document = json.loads(result.stdout)
        self.assertTrue(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "无图纸可映射")
        self.assertEqual(document["problems"], [])
        self.assertEqual(document["drawings"], [])
        self.assertEqual(document["modules"], [])
        self.assertEqual(document["components"], [])
        # exact diff：base 真被读到了（否则 REQ-01/AC-01 会整条 added），
        # 且 changed 精确到字段级。
        self.assertEqual(
            document["changed"],
            {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        )
        self.assertEqual(
            document["diff"]["requirements"],
            {
                "added": [],
                "removed": [],
                "changed": [{"id": "REQ-01", "fields": ["statement"]}],
                "id_field": "req_id",
            },
        )
        self.assertEqual(
            document["diff"]["acceptance"],
            {
                "added": [],
                "removed": [],
                "changed": [{"id": "AC-01", "fields": ["criterion"]}],
                "id_field": "ac_id",
            },
        )

    def test_base_comes_from_the_registered_index(self) -> None:
        """抽掉 rev1 的注册条目后，同一 head 变成「整条新增」：证明 base 不是真仓库 PRD。"""
        empty = {"schema": "codist/prd-registry@1", "entries": []}
        (self.root / "prd" / "REGISTRY.json").write_bytes(
            canonical_bytes(empty) + b"\n"
        )
        result = self._run("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        document = json.loads(result.stdout)
        self.assertTrue(document["no_drawing_mapping"])
        self.assertEqual(
            document["diff"]["requirements"]["added"], ["REQ-01"]
        )
        self.assertEqual(
            document["diff"]["requirements"]["changed"], []
        )
        self.assertEqual(
            document["diff"]["acceptance"]["added"], ["AC-01"]
        )
        self.assertEqual(
            document["diff"]["acceptance"]["changed"], []
        )

    def test_no_changes_is_not_no_mapping(self) -> None:
        document = impact_prd.candidates(
            {
                "requirements": {"added": [], "removed": [], "changed": []},
                "acceptance": {"added": [], "removed": [], "changed": []},
            },
            [],
            {},
        )
        self.assertFalse(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "两版 PRD 的 REQ/AC 无变化")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
