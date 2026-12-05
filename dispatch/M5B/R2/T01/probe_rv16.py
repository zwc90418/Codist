"""RV-16 探针：目录链接指向 src/、末端文件尚不存在、created 覆盖该 ref。"""
import os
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

REF = "tests/alias/test_future.py"


def make_link(root: Path) -> None:
    source = root / "src" / "codist"
    source.mkdir(parents=True, exist_ok=True)
    link = root / "tests" / "alias"
    link.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(source)],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def block_of(ref: str) -> dict:
    block = _clean_at7_block()
    deliverable = block["tasks"][0]["deliverables"][0]
    deliverable.pop("infrastructure", None)
    deliverable["produces"] = [{"kind": "test", "ref": ref}]
    block["tasks"][0]["declarations"]["created"] = [
        {"path": ref, "reason": "声明创建（链接指向 src/）"}
    ]
    return block


# ① 直接调用
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    make_link(root)
    findings = []
    check_deliverable_index(block_of(REF), findings, version=7, root=root)
    print("direct:", _paths(findings, "E_DELIVERABLE_INDEX"))
    print("target exists:", (root / "src" / "codist" / "test_future.py").exists())
    print("resolved:", (root / REF).resolve())

# ② 真实完整入口
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "prd").mkdir()
    prd_path = root / "prd" / "PRD-0001.md"
    prd_path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
    assert prd.register_file(prd_path, root=root)["ok"]
    write_review_record(root, signed_sample())
    arch_support.install(root)
    (root / "docs").mkdir()
    block = block_of(REF)
    (root / "docs" / "plan.milestones.json").write_text(
        '{"milestones": [{"id": "%s", "after": []}]}' % block["milestone"],
        encoding="utf-8",
    )
    make_link(root)
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    (root / "dispatch" / block["drawing_id"]).mkdir(parents=True)
    (root / "drawings").mkdir()
    path = root / "drawings" / "DRW-0001.md"
    path.write_text(drawing_markdown(block), encoding="utf-8")
    write_dry_run(root, block)
    findings = drawing.check_file(path, stage="full", root=root)
    print("full:", _paths(findings, "E_DELIVERABLE_INDEX"))
