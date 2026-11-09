"""RV-15 探针：带 .. 的 tests/ 前缀必须被直接调用与真实完整入口同时拒。"""
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing
from codist.drawing_checks import check_deliverable_index
from codist.drawing_schema import drawing_hash
from tests import arch_support
from tests.change_support import write_dry_run
from tests.drawing_support import drawing_markdown
from tests.support import sample_markdown, signed_sample, write_review_record
from codist import prd
from tests.test_m5b_checks import _clean_at7_block, _paths

REFS = (
    "src/codist/demo.py",
    "tests/../src/codist/demo.py",
    "tests/./../src/codist/demo.py",
)


def direct(ref):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src" / "codist").mkdir(parents=True)
        (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
        block = _clean_at7_block()
        deliverable = block["tasks"][0]["deliverables"][0]
        deliverable.pop("infrastructure", None)
        deliverable["produces"] = [{"kind": "test", "ref": ref}]
        block["tasks"][0]["declarations"]["created"] = [
            {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
        ]
        findings = []
        check_deliverable_index(block, findings, version=7, root=root)
        return _paths(findings, "E_DELIVERABLE_INDEX")


def full(ref):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "prd").mkdir()
        prd_path = root / "prd" / "PRD-0001.md"
        prd_path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
        assert prd.register_file(prd_path, root=root)["ok"]
        write_review_record(root, signed_sample())
        arch_support.install(root)
        (root / "docs").mkdir()
        block = _clean_at7_block()
        (root / "docs" / "plan.milestones.json").write_text(
            '{"milestones": [{"id": "%s", "after": []}]}' % block["milestone"],
            encoding="utf-8",
        )
        (root / "src" / "codist").mkdir(parents=True)
        (root / "src" / "codist" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
        deliverable = block["tasks"][0]["deliverables"][0]
        deliverable.pop("infrastructure", None)
        deliverable["produces"] = [{"kind": "test", "ref": ref}]
        block["tasks"][0]["declarations"]["created"] = [
            {"path": "tests/test_demo.py", "reason": "本任务的测试文件"}
        ]
        block["confirmation"]["drawing_hash"] = drawing_hash(block)
        (root / "dispatch" / block["drawing_id"]).mkdir(parents=True)
        (root / "drawings").mkdir()
        path = root / "drawings" / "DRW-0001.md"
        path.write_text(drawing_markdown(block), encoding="utf-8")
        write_dry_run(root, block)
        findings = drawing.check_file(path, stage="full", root=root)
        return _paths(findings, "E_DELIVERABLE_INDEX")


for ref in REFS:
    print(f"{ref:36} direct={direct(ref)} full={full(ref)}")
