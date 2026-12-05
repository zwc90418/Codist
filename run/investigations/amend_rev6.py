"""Register DRW-0028 rev6: add src/codist/supervisor_loop.py to T01's declared write set.

Reason: R21 review F-03 (reviews/D-aacf89f4f20a45f294ff8d6cc9a990d5.json) found that the
guidance lock leaks the opened fd when the post-open fstat fails. The only honest fix lives
inside supervisor_loop._open_file_fd, which no task in this drawing owns; T01 surfaced it and
must fix it with equal-size replacement (file is exactly 400 lines).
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
REF = "supervisor@2026-11-27:unattended-M9#DRW-0028-rev6"
REV = 6
OF = 5

src = root / "drawings/DRW-0028.md"
dst = root / "dispatch/M9/DRAW-M9B/DRW-0028.rev6.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search("```codist-drawing\\r?\\n(\\{.*?\\})\\r?\\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = REV
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
have = {row["path"] for row in modified}
row = ("src/codist/supervisor_loop.py",
       "T01 淇帀 guidance 閿佸湪鎵撳紑鍚庨娆?fstat 澶辫触鏃舵硠婕忓凡鎵撳紑鎻忚堪绗︾殑鍑哄彛锛氬湪 _open_file_fd 鍐呰鐩栬澶辫触鍒嗘敮骞剁瓑閲忓帇缂╀繚鎸?鈮?00 琛岋紙rev6 鎵╁啓闆嗭級")
if row[0] not in have:
    modified.append({"path": row[0], "reason": row[1]})
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": REF, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", block["revision"], "hash", digest)
print("modified:", [row_["path"] for row_ in modified])

placeholder = root / f"reviews/DRW-0028.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", REV, digest,
    reason="M9 rev6锛歊21 璇勫 F-03锛坓uidance 閿?fstat 澶辫触娉勬紡 fd锛夐渶瑕佹敼 supervisor_loop._open_file_fd锛屾妸璇ユ枃浠剁撼鍏?T01 鍐欓泦",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

stage = Path(f"F:/codist-stage-{NOW:%Y%m%d-%H%M%S}")
stage.mkdir(parents=True, exist_ok=True)
parked = [root / "src/codist/supervisor_preview.py", root / "tests/test_supervisor_preview.py"]
saved = []
env = {**os.environ, "PYTHONPATH": str(root / "src")}
try:
    for path in parked:
        target = stage / path.name
        if target.exists():
            raise SystemExit(f"stage already occupied: {target}")
        shutil.move(str(path), str(target))
        saved.append((target, path))
    print("staged out:", [str(p.relative_to(root)) for p in parked])
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
                           "--of", str(OF), "--now", AT, "--json", str(dst.relative_to(root))],
                          cwd=root, capture_output=True, text=True, encoding="utf-8", env=env)
    print("exit", proc.returncode)
    print((proc.stdout or "")[-6000:])
    print((proc.stderr or "")[-2000:], file=sys.stderr)
finally:
    for target, path in saved:
        shutil.move(str(target), str(path))
    print("restored:", [str(p.relative_to(root)) for p in parked])
print("STAGE", stage)
if proc.returncode == 0:
    shutil.copyfile(dst, src)
    print("body promoted to", src.relative_to(root), src.stat().st_size, "B")
else:
    print("AMEND FAILED - body NOT promoted")
