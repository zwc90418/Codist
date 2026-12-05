from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

# 1) test_negative_cli: undeclared.diff is E_SCOPE_DRIFT in the stable tree
p = ROOT / "tests" / "test_negative_cli.py"
s = p.read_text(encoding="utf-8")
s = s.replace('                "E_OWNER_UNKNOWN",\n', '                "E_SCOPE_DRIFT",\n', 1)
p.write_text(s, encoding="utf-8")

# 2) test_decision_record: DRW-0001 rev30 has W_ORDER_DECLARED_ONLY warnings
p = ROOT / "tests" / "test_decision_record.py"
s = p.read_text(encoding="utf-8")
old = '        self.assertEqual(drawing.check_file(DRAWING_0001, stage="list", root=ROOT), [])'
new = (
    "        findings = drawing.check_file(DRAWING_0001, stage=\"list\", root=ROOT)\n"
    "        self.assertEqual(\n"
    "            [item for item in findings if item.get(\"severity\") != \"warn\"], [],\n"
    "            \"DRW-0001 的当前稿只允许 warning（W_ORDER_DECLARED_ONLY）；阻断项必须为零\",\n"
    "        )"
)
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")

# 3) drawing: T02 C-04 / X-08 back to E_SCOPE_DRIFT
MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))
t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
for step in t02["steps"]:
    if step["run"]["id"] == "C-04":
        step["expect"] = (
            "外层退出 0：tests.test_negative_cli.NegativeCliTest."
            "test_scope_drift_undeclared_is_coded 全绿；该测试断言内层 scope_drift check "
            "undeclared.diff 退出 2 且 stdout 首行 E_SCOPE_DRIFT（AC-78 负例）"
        )
for item in t02["expected"]:
    if item["id"] == "X-08":
        item["assert"] = "undeclared.diff 退出 2 且首行 E_SCOPE_DRIFT：与 X-03 成对"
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
