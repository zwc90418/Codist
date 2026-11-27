"""Register DRW-0028 rev5 (扩写集: 派工探针 + 评审作答样例).

Adds three paths to T01's declared write set, then amends 4 -> 5.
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
REF = "operator@2026-11-26:unattended-M9#DRW-0028-rev5"

src = root / "drawings/DRW-0028.md"
dst = root / "dispatch/M9/DRAW-M9B/DRW-0028.rev5.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search("```codist-drawing\\r?\\n(\\{.*?\\})\\r?\\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = 5
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
have = {row["path"] for row in modified}
for path, reason in (
    ("src/codist/review_lenses.py",
     "T01 在评审作答提示词里补一份合格作答样例（三镜头字段与 coverage 行取值一次写清），不改任何校验判据（rev5 扩写集，操作员指令）"),
    ("tests/test_worker_contract.py",
     "T01 补派工选组真探针与去冷却的离线用例：瞬态失败重试、终态失败跳过、全失败报错（rev5 扩写集）"),
    ("tests/test_review_lenses.py",
     "T01 补作答样例的回归：提示词含样例且仍拒收结构不合规的作答（rev5 扩写集）"),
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

placeholder = root / "reviews/DRW-0028.rev5.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", 5, digest,
    reason="M9b-3 rev5：按操作员指令恢复派工选组真探针、去掉冷却，并给评审作答提示词补合格样例",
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
                           "--of", "4", "--now", AT, "--json",
                           str(dst.relative_to(root))],
                          cwd=root, capture_output=True, text=True, encoding="utf-8", env=env)
    print("exit", proc.returncode)
    print((proc.stdout or "")[-4000:])
    print((proc.stderr or "")[-1500:], file=sys.stderr)
finally:
    for target, path in saved:
        shutil.move(str(target), str(path))
    print("restored:", [str(p.relative_to(root)) for p in parked])
print("STAGE", stage)
