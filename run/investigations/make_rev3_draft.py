"""Build the DRW-0028 rev3 candidate (repair: same projection for preview and dispatch)."""
import io
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402

src, dst = root / "drawings/DRW-0028.md", root / "dispatch/M9/DRAW-M9B/DRW-0028.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search("```codist-drawing\\r?\\n(\\{.*?\\})\\r?\\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = 3
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
have = {row["path"] for row in modified}
for path, reason in (
    ("src/codist/ledger_view.py",
     "T01 让预览与实际派工复用同一 L1/L2 投影规则：为 tier 投影补一个可选的待投影任务参数，删去 service 层重复实现（rev3 扩写集）"),
    ("tests/test_ledger_view.py",
     "T01 为「指定待投影任务」的 tier 投影补离线用例（rev3 扩写集）"),
):
    if path not in have:
        modified.append({"path": path, "reason": reason})
block["confirmation"] = {"by": "supervisor", "at": "2026-11-27T01:05:00+08:00",
                         "capability_ref": "operator@2026-11-26:unattended-M9#DRW-0028-rev3",
                         "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)
dst.write_text(text[:match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("rev", block["revision"], "hash", block["confirmation"]["drawing_hash"])
print("modified:", [row["path"] for row in modified])
