"""AC-131 / T07：真实 ``impact check`` 消费 PRD 候选下限。

坏夹具 ``tests/fixtures/impact/lower-bound-bad/``：PRD rev1→rev2 让 REQ-01 变化、
新增 AC-02，图纸 scope 命中，候选集为 components=[c1] / modules=[m2] /
drawings=[DRW-0001]；影响记录的 affected 为空，必须退 2。

好例把同一份夹具复制到临时目录，补全 affected 后必须退 0（相等或加宽）。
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

from codist import drawing_parse, impact_prd

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "impact" / "lower-bound-bad"
RECORD = "arch/impacts/PRD-0001.rev2__ARCH-0001.rev1.json"
DRAWING = "drawings/DRW-0001.md"


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    return _run_args(("check", "--root", str(root)))


def _run_candidates(root: Path) -> subprocess.CompletedProcess[str]:
    return _run_args(("prd-candidates", str(root / "prd" / "PRD-0001.md"), "--root", str(root)))


def _run_args(args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "codist.impact", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )


class LowerBoundTest(unittest.TestCase):
    def test_bad_fixture_exits_two(self) -> None:
        result = _run(FIXTURE)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_IMPACT_PRD_FLOOR", result.stdout)
        self.assertIn("m2", result.stdout)
        self.assertIn("c1", result.stdout)

    def test_equal_affected_passes(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / "root"
            shutil.copytree(FIXTURE, copy)
            path = copy / RECORD
            record = json.loads(path.read_text(encoding="utf-8"))
            record["affected"] = {
                "components": ["c1"],
                "modules": ["m2"],
                "drawings": ["DRW-0001"],
                "milestones": [],
            }
            path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            result = _run(copy)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("E_IMPACT_PRD_FLOOR", result.stdout)

    def test_drawing_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / "root"
            shutil.copytree(FIXTURE, copy)
            path = copy / DRAWING
            block, findings = drawing_parse.parse_document(
                path.read_text(encoding="utf-8")
            )
            self.assertEqual(findings, [])
            block["revision"] = 2
            path.write_text(
                "# fixture\n\n```codist-drawing\n"
                + json.dumps(block, ensure_ascii=False, indent=2)
                + "\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            result = _run(copy)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("E_IMPACT_PRD_DRAWING", result.stdout)
            candidates = _run_candidates(copy)
            self.assertEqual(
                candidates.returncode, 2, candidates.stdout + candidates.stderr
            )
            self.assertIn("E_IMPACT_PRD_DRAWING", candidates.stdout)

    def test_prd_history_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / "root"
            shutil.copytree(FIXTURE, copy)
            base_path = copy / "prd" / "PRD-0001.rev1.json"
            head_path = copy / "prd" / "PRD-0001.rev2.json"
            base = json.loads(base_path.read_text(encoding="utf-8"))
            head = json.loads(head_path.read_text(encoding="utf-8"))
            base["machine"]["requirements"] = head["machine"]["requirements"]
            base["machine"]["acceptance"] = head["machine"]["acceptance"]
            base_path.write_text(
                json.dumps(base, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            result = _run(copy)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("E_IMPACT_PRD_ARTIFACT", result.stdout)

    def test_arch_component_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / "root"
            shutil.copytree(FIXTURE, copy)
            arch_path = copy / "arch" / "ARCH-0001.md"
            from codist.arch_schema import parse as parse_arch

            arch, findings = parse_arch(arch_path.read_text(encoding="utf-8"))
            self.assertEqual(findings, [])
            for module in arch["modules"]:
                module.pop("component", None)
            arch_path.write_text(
                "# fixture\n\n```codist-arch\n"
                + json.dumps(arch, ensure_ascii=False, indent=2)
                + "\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            result = _run(copy)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("E_IMPACT_PRD_COMPONENT", result.stdout)

    def test_wider_affected_passes(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / "root"
            shutil.copytree(FIXTURE, copy)
            path = copy / RECORD
            record = json.loads(path.read_text(encoding="utf-8"))
            record["affected"] = {
                "components": ["c1", "c2"],
                "modules": ["m2", "m9"],
                "drawings": ["DRW-0001", "DRW-0002"],
                "milestones": ["M1"],
            }
            path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            result = _run(copy)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class FloorFindingsTest(unittest.TestCase):
    def test_missing_record_is_a_finding(self) -> None:
        floor = {"components": ["c1"], "modules": ["m2"], "drawings": ["DRW-0001"], "milestones": []}
        findings = impact_prd.floor_findings(None, floor)
        self.assertEqual(findings[0]["code"], "E_IMPACT_PRD_FLOOR")

    def test_superset_is_accepted(self) -> None:
        floor = {"components": ["c1"], "modules": ["m2"], "drawings": ["DRW-0001"], "milestones": []}
        record = {
            "affected": {
                "components": ["c1", "c2"],
                "modules": ["m2"],
                "drawings": ["DRW-0001"],
                "milestones": [],
            }
        }
        self.assertEqual(impact_prd.floor_findings(record, floor), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
