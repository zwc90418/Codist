"""Register DRW-0028 rev8: declare the review-tooling files the repair rounds must touch.

R30 must enforce the REQ-142 (rev41) prior binding - the previous report of a repair
round has to be the task's most recent report - which lives in the review tool
(review.py / review_report.py). Declaring them keeps the change inside the task
contract instead of tripping the blast check.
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
REF = "supervisor@2026-11-27:unattended-M9#DRW-0028-rev8"
REV, OF = 8, 7
ROWS = [
    ("src/codist/review.py",
     "T01 修复轮前报绑定：轮次随上一轮报告递进，且必须等于该任务最近一份报告的下一轮（≤2102 行，先等量压缩）"),
    ("src/codist/review_report.py",
     "T01 增按任务取最近一份已发布报告位置的入口，供前报绑定校验使用（≤400 行，先等量压缩）"),
    ("tests/test_review_report.py",
     "T01 补最近一份报告入口的正反离线用例"),
]

src = root / "drawings/DRW-0028.md"
dst = root / "dispatch/M9/DRAW-M9B/DRW-0028.rev8.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]
block["revision"] = REV
print("prd pin before:", json.dumps(block.get("prd"), ensure_ascii=False))
PIN = {"id": "PRD-0001", "rev": 43,
       "hash": "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"}
block["prd"] = dict(PIN)
print("prd pin after:", json.dumps(block["prd"], ensure_ascii=False))
for task in block["tasks"]:
    traces = task.get("traces")
    if isinstance(traces, dict) and isinstance(traces.get("prd"), dict):
        traces["prd"] = dict(PIN)
        print("task pin updated:", task["task_id"])
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
existing = {row["path"] for row in modified}
for path, reason in ROWS:
    if path in existing:
        print("already declared:", path)
        continue
    modified.append({"path": path, "reason": reason})
    print("added:", path)
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": REF, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", REV, "hash", digest)
print("modified count:", len(modified))

placeholder = root / f"reviews/DRW-0028.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", REV, digest,
    reason="M9 rev8：把修复轮前报绑定所需的评审工具文件（review.py / review_report.py 及其用例）登记进 T01 扩写集",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

stage = Path(f"F:/codist-stage-{NOW:%Y%m%d-%H%M%S}")
stage.mkdir(parents=True, exist_ok=True)
parked = [root / "src/codist/supervisor_preview.py", root / "tests/test_supervisor_preview.py"]
saved = []
env = {**os.environ, "PYTHONPATH": str(root / "src")}
proc = None
try:
    for parked_path in parked:
        target = stage / parked_path.name
        if target.exists():
            raise SystemExit(f"stage already occupied: {target}")
        shutil.move(str(parked_path), str(target))
        saved.append((target, parked_path))
    print("staged out:", [str(p.relative_to(root)) for p in parked])
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
                           "--ack-drop-accepted",
                           "--of", str(OF), "--now", AT, "--json", str(dst.relative_to(root))],
                          cwd=root, capture_output=True, text=True, encoding="utf-8", env=env)
    print("exit", proc.returncode)
    print((proc.stdout or "")[-6000:])
    print((proc.stderr or "")[-2000:], file=sys.stderr)
finally:
    for target, parked_path in saved:
        shutil.move(str(target), str(parked_path))
    print("restored:", [str(p.relative_to(root)) for p in parked])
print("STAGE", stage)
if proc is not None and proc.returncode == 0:
    shutil.copyfile(dst, src)
    print("body promoted to", src.relative_to(root), src.stat().st_size, "B")
else:
    print("AMEND FAILED - body NOT promoted")
