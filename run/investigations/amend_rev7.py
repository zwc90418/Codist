"""Register DRW-0028 rev7: repair the mojibake in the rev6 declaration row reason.

rev6's row for src/codist/supervisor_loop.py was written through a PowerShell
Get-Content/Set-Content roundtrip that mis-decoded the UTF-8 literal, so the
registered reason text contains private-use characters. rev7 restores the same
row with correct UTF-8 text; nothing else changes.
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
REF = "supervisor@2026-11-27:unattended-M9#DRW-0028-rev7"
REV, OF = 7, 6
PATH = "src/codist/supervisor_loop.py"
REASON = ("T01 修掉 guidance 锁在打开后首次 fstat 失败时泄漏已打开描述符的出口："
          "在 _open_file_fd 内覆盖该失败分支并等量压缩保持不超过 400 行（rev6 扩写集）")
assert not any(0xE000 <= ord(c) <= 0xF8FF for c in REASON)

src = root / "drawings/DRW-0028.md"
dst = root / "dispatch/M9/DRAW-M9B/DRW-0028.rev7.draft.md"
text = io.open(src, encoding="utf-8").read()
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
block["revision"] = REV
t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
modified = t01["declarations"]["modified"]
row = next(row_ for row_ in modified if row_["path"] == PATH)
row["reason"] = REASON
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": REF, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", REV, "hash", digest)
print("row:", json.dumps(row, ensure_ascii=False))

placeholder = root / f"reviews/DRW-0028.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0028", REV, digest,
    reason="M9 rev7：修正 rev6 声明行里被本地编码转坏的 reason 文本，路径与理由不变",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

stage = Path(f"F:/codist-stage-{NOW:%Y%m%d-%H%M%S}")
stage.mkdir(parents=True, exist_ok=True)
parked = [root / "src/codist/supervisor_preview.py", root / "tests/test_supervisor_preview.py"]
saved = []
env = {**os.environ, "PYTHONPATH": str(root / "src")}
try:
    for parked_path in parked:
        target = stage / parked_path.name
        if target.exists():
            raise SystemExit(f"stage already occupied: {target}")
        shutil.move(str(parked_path), str(target))
        saved.append((target, parked_path))
    print("staged out:", [str(p.relative_to(root)) for p in parked])
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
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
if proc.returncode == 0:
    shutil.copyfile(dst, src)
    print("body promoted to", src.relative_to(root), src.stat().st_size, "B")
else:
    print("AMEND FAILED - body NOT promoted")
