"""RV-17 探针：tests 根目录自身链接到 src/codist 时，两入口都必须拒。"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing, prd
from codist.drawing_checks import check_deliverable_index
from codist.drawing_schema import drawing_hash
from tests import arch_support
from tests.change_support import write_dry_run
from tests.drawing_support import drawing_markdown
from tests.support import sample_markdown, signed_sample, write_review_record
from tests.test_m5b_checks import _clean_at7_block, _paths

REF = "tests/test_future.py"


def make_root_link(root: Path) -> Path:
    source = root / "src" / "codist"
    source.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(root / "tests"), str(source)],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return source


def block_of() -> dict:
    block = _clean_at7_block()
    deliverable = block["tasks"][0]["deliverables"][0]
    deliverable.pop("infrastructure", None)
    deliverable["produces"] = [{"kind": "test", "ref": REF}]
    block["tasks"][0]["declarations"]["created"] = [
        {"path": REF, "reason": "声明创建（tests 根链接指向 src/）"}
    ]
    return block


# ① 直接调用：目标不存在 / 已存在
for exists in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = make_root_link(root)
        if exists:
            (source / "test_future.py").write_text("VALUE = 1\n", encoding="utf-8")
        findings = []
        check_deliverable_index(block_of(), findings, version=7, root=root)
        print(f"direct exists={exists}:", _paths(findings, "E_DELIVERABLE_INDEX"))

# ② 真实完整入口：目标不存在 / 已存在
for exists in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "prd").mkdir()
        prd_path = root / "prd" / "PRD-0001.md"
        prd_path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
        assert prd.register_file(prd_path, root=root)["ok"]
        write_review_record(root, signed_sample())
        arch_support.install(root)
        (root / "docs").mkdir()
        block = block_of()
        (root / "docs" / "plan.milestones.json").write_text(
            '{"milestones": [{"id": "%s", "after": []}]}' % block["milestone"],
            encoding="utf-8",
        )
        source = make_root_link(root)
        if exists:
            (source / "test_future.py").write_text("VALUE = 1\n", encoding="utf-8")
        block["confirmation"]["drawing_hash"] = drawing_hash(block)
        (root / "dispatch" / block["drawing_id"]).mkdir(parents=True)
        (root / "drawings").mkdir()
        path = root / "drawings" / "DRW-0001.md"
        path.write_text(drawing_markdown(block), encoding="utf-8")
        write_dry_run(root, block)
        findings = drawing.check_file(path, stage="full", root=root)
        print(f"full   exists={exists}:", _paths(findings, "E_DELIVERABLE_INDEX"))
