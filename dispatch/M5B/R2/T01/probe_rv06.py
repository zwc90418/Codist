"""RV-06 探针：kind=test 的三种归宿。"""
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from codist.drawing_checks import check_deliverable_index
from tests.test_m5b_checks import _clean_at7_block


def run(title, ref, created=("tests/test_demo.py",), files=()):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, body in files:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
        block = _clean_at7_block()
        block["tasks"][0]["declarations"]["created"] = [
            {"path": path, "reason": "本任务创建"} for path in created
        ]
        block["tasks"][0]["deliverables"][0]["produces"] = [{"kind": "test", "ref": ref}]
        findings = []
        check_deliverable_index(block, findings, version=7, root=root)
        print(title, [(i["code"], i["path"]) for i in findings])


run(
    "a) created, file absent:",
    "tests/test_r2_nonexistent.py",
    created=("tests/test_demo.py", "tests/test_r2_nonexistent.py"),
)
run(
    "a2) created, file absent, created not covering:",
    "tests/test_r2_nonexistent.py",
)
run(
    "b) file exists, method absent:",
    "tests/test_r2_exists.py::DemoTest.test_missing",
    files=[("tests/test_r2_exists.py", "class DemoTest:\n    def test_present(self):\n        pass\n")],
)
run(
    "c) file exists, method present:",
    "tests/test_r2_exists.py::DemoTest.test_present",
    files=[("tests/test_r2_exists.py", "class DemoTest:\n    def test_present(self):\n        pass\n")],
)
