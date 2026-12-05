"""DRW-0044 rev1 -> rev2：只把 PRD/ARCH 引脚对齐到当前 (PRD rev47, ARCH rev48)。

DRW-0044 在 PRD rev44/47 与 ARCH rev48 之前注册，引脚停在 (43,47)，督导的 `_drawing_pin_ok`
要求与当前 PRD/ARCH 完全一致，否则激活即停。任务块、步、交付物、forbidden 均不动；
冲击锥 (43,47)->(47,48) 已在 arch/impacts/PRD-0001.rev47__ARCH-0001.rev48.json 落盘且 complete。
"""
import json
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
CAP = "operator@2026-11-29:unattended-closeout#ARCH48"
REV, OF = 2, 1
PRD = {"id": "PRD-0001", "rev": 47, "hash": "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"}
ARCH = {"arch_id": "ARCH-0001", "revision": 48, "hash": "ff416d9bf411f292f0406902ccad5f172be92268c9415a229ac7335872363673"}

src = root / "drawings/DRW-0044.md"
dst = root / "dispatch/M9/DRAW-0044-rev2/DRW-0044.rev2.draft.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]
print("old pins:", block.get("prd"), (block.get("architecture") or {}).get("arch"))
block["revision"] = REV
block["prd"] = {"id": PRD["id"], "rev": PRD["rev"], "hash": PRD["hash"]}
block["architecture"] = {**(block.get("architecture") or {}), "arch": ARCH}
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)

note = (
    "\n> rev2（" + AT + "）：只对齐权威引脚——PRD 由 rev43 升到 rev47、ARCH 由 rev47 升到 rev48；\n"
    "> 任务块、步、交付物与禁写集零改动，冲击锥 (43,47)->(47,48) 已 complete。\n"
)
before_fence = text[: match.start(0)]
fence_and_gap = text[match.start(0): match.start(1)]
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(before_fence + note + fence_and_gap + body + text[match.end(1):],
               encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", REV, "hash", digest)

placeholder = root / f"reviews/DRW-0044.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0044", REV, digest,
    reason="rev2：只把 PRD/ARCH 引脚对齐到当前权威版本（PRD rev47 / ARCH rev48），任务与禁写集不变",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

env = dict(PYTHONPATH=str(root / "src"), SYSTEMROOT="C:\\WINDOWS")
proc = subprocess.run(
    [sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "align",
     "--ack-drop-accepted", "--of", str(OF), "--now", AT, "--json", str(dst.relative_to(root))],
    cwd=str(root), capture_output=True, text=True, encoding="utf-8", env=env,
)
print("exit", proc.returncode)
print((proc.stdout or "")[-4000:])
print((proc.stderr or "")[-1500:], file=sys.stderr)
if proc.returncode == 0:
    shutil.copyfile(dst, src)
    print("body promoted to", src.relative_to(root), src.stat().st_size, "B")
else:
    print("AMEND FAILED - body NOT promoted")
