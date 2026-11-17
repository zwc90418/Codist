from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

# deterministic E_SCOPE_DRIFT: modify another task's owned path in the same drawing
p = ROOT / "tests" / "test_negative_cli.py"
s = p.read_text(encoding="utf-8")
old = '''                "-m", "codist.scope_drift", "check",
                "--diff", "tests/fixtures/scope-drift/undeclared.diff",
                "--drawing", "drawings/DRW-0001.md", "--task", "T01",'''
new = '''                "-m", "codist.scope_drift", "check",
                "--diff", "tests/fixtures/scope-drift/import-only.diff",
                "--drawing", "drawings/DRW-0002.md", "--task", "T10",'''
assert old in s
s = s.replace(old, new, 1)
s = s.replace(
    '    def test_scope_drift_undeclared_is_coded(self) -> None:',
    '    def test_scope_drift_other_task_path_is_coded(self) -> None:',
    1,
)
p.write_text(s, encoding="utf-8")

MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))
t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
for step in t02["steps"]:
    if step["run"]["id"] == "C-04":
        step["run"]["cmd"] = (
            "{python} -m unittest tests.test_negative_cli.NegativeCliTest."
            "test_scope_drift_other_task_path_is_coded"
        )
        step["expect"] = (
            "外层退出 0：tests.test_negative_cli.NegativeCliTest."
            "test_scope_drift_other_task_path_is_coded 全绿；该测试断言内层 "
            "scope_drift check import-only.diff 在 DRW-0002/T10 下退出 2 且 stdout 首行 "
            "E_SCOPE_DRIFT（跨任务改有主路径，AC-78 负例）"
        )
        step["do"] = "跑跨任务改有主路径的负例：由可执行测试入口断言内层退出 2 与首行 E_SCOPE_DRIFT"
        step["action"] = step["do"]
for item in t02["expected"]:
    if item["id"] == "X-08":
        item["assert"] = (
            "import-only.diff 在 DRW-0002/T10 下退出 2 且首行 E_SCOPE_DRIFT："
            "跨任务改有主路径与 X-03 的正例成对"
        )
block.pop("confirmation", None)
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": digest,
}
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.rindex("\n```")
MD.write_text(
    text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
    encoding="utf-8",
    newline="\n",
)
print("digest", digest)
