"""Build + register DRW-0028 rev4 (repair: widen T01 write set to the two read layers).

Steps: build draft -> placeholder -> park created files -> drawing amend --of 3.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
REF = "operator@2026-11-26:unattended-M9#DRW-0028-rev4"

src = root / "drawings/DRW-0028.md"
dst = root / "dispatch/M9/DRAW-M9B/DRW-0028.rev4.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search("```codist-drawing\\r?\\n(\\{.*?\\})\\r?\\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = 4
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
have = {row["path"] for row in modified}
for path, reason in (
    ("src/codist/drawing_inputs.py",
     "T01 让历史快照的读取故障按系统故障上抛：读取入口区分「不存在」与「读不动」，只影响快照路径（rev4 扩写集）"),
    ("src/codist/review_debt.py",
     "T01 把债务清单收成一套读取语义：读取层对读不动的故障原样上抛，缓存只保存一次读取结果（rev4 扩写集）"),
):
    if path not in have:
        modified.append({"path": path, "reason": reason})
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": REF, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)
dst.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", block["revision"], "hash", digest)
print("modified:", [row["path"] for row in modified])

placeholder = root / "reviews/DRW-0028.rev4.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", 4, digest,
    reason="M9b-3 rev4：T01 写集扩到两个读取层（历史快照读取、债务清单读取），把读不动的故障从输入错改按系统故障",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

stage = Path(f"F:/codist-stage-{NOW:%Y%m%d-%H%M%S}")
stage.mkdir(parents=True, exist_ok=True)
parked = [root / "src/codist/supervisor_preview.py", root / "tests/test_supervisor_preview.py"]
saved = []
try:
    for path in parked:
        target = stage / path.name
        if target.exists():
            raise SystemExit(f"stage already occupied: {target}")
        shutil.move(str(path), str(target))
        saved.append((target, path))
    print("staged out:", [str(p.relative_to(root)) for p in parked])
    env = {**os.environ, "PYTHONPATH": str(root / "src")}
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
                           "--of", "3", "--now", AT, "--json",
                           str(dst.relative_to(root))],
                          cwd=root, capture_output=True, text=True, encoding="utf-8", env=env)
    print("exit", proc.returncode)
    print((proc.stdout or "")[-5000:])
    print((proc.stderr or "")[-2000:], file=sys.stderr)
finally:
    for target, path in saved:
        shutil.move(str(target), str(path))
    print("restored:", [str(p.relative_to(root)) for p in parked])
print("STAGE", stage)
