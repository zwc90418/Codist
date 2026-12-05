"""DRW-0047 rev1 -> rev2（--reason repair）：改写 T01/X-03 口径，解除与既有断言的不可并存。

冲突：X-03 原文要求「传取消信号并确认退出……超时后无残留 runner 线程」，而既有预置用例
tests/test_review_bridge.py:2867-2919 用的是**没有取消接口**的双参 runner，并要求 3 秒内必须返回
timed_out。两轮独立基线评审都据此判 F-01（P1）。修正只改描述、不改任何判据：
有取消接口 → 取消 + 有界等待 + 记录退出；无取消接口 → 有界 join 后返回 + 如实记录残留。
"""

import json
import pathlib
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

root = pathlib.Path(".").resolve()
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

tz = ZoneInfo("Asia/Shanghai")
AT = datetime.now(tz).replace(microsecond=0).isoformat()
CAP = "operator@2026-11-29:unattended-closeout#ARCH48"
REV, OF = 2, 1

NEW_X03 = (
    "硬超时/关闭时：对提供取消接口的 runner 必须传取消信号并有界等待其退出，回执记录 runner_exited；"
    "对没有取消接口的既有 runner，允许在有界 join 后返回（不得挂住调用方），并把是否仍有残留线程如实写进回执。"
    "两种情形都不得让调用方无限等待；既有 F-02 用例（无取消接口的双参 runner，3 秒内必须返回）一字不改。"
)

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("```", start)
block = json.loads(text[start:end])
assert block["drawing_id"] == "DRW-0047" and block["revision"] == OF
block["revision"] = REV
changed = 0
for task in block["tasks"]:
    if task["task_id"] != "T01":
        continue
    for entry in task["expected"]:
        if entry["id"] == "X-03":
            entry["assert"] = NEW_X03
            changed += 1
assert changed == 1, changed
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)

note = (
    "\n> rev2（" + AT + "）：只改 T01/X-03 的口径。原文「确认退出后才返回、超时后无残留线程」与既有预置用例"
    "（`tests/test_review_bridge.py` 的 F-02：无取消接口的双参 runner，3 秒内必须返回 `timed_out`）不可并存，"
    "两轮独立基线评审均判 F-01（P1）。新口径按「有取消接口就取消并等，没有就有界 join 后如实记录残留」分开写，"
    "判据不降级、断言不改。\n"
)
draft_dir = root / "dispatch/M9/DRAW-0047-rev2"
draft_dir.mkdir(parents=True, exist_ok=True)
draft = draft_dir / "DRW-0047.rev2.draft.md"
before = text[: text.index(fence)]
draft.write_text(before + note + text[text.index(fence):start] + "\n" + body + "\n" + text[end:],
                 encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", REV, "hash", digest)

placeholder = root / f"reviews/DRW-0047.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0047", REV, digest,
    reason="rev2：只改 T01/X-03 口径（有取消接口才等退出；无接口则有界 join 并记录残留），解除与既有断言的冲突",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.stat().st_size, "B")

env = dict(PYTHONPATH=str(root / "src"), SYSTEMROOT="C:\\WINDOWS")
proc = subprocess.run(
    [sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
     "--ack-drop-accepted", "--of", str(OF), "--now", AT, "--json", str(draft.relative_to(root))],
    cwd=str(root), capture_output=True, text=True, encoding="utf-8", env=env,
)
print("exit", proc.returncode)
print((proc.stdout or "")[-2500:])
print((proc.stderr or "")[-800:], file=sys.stderr)
if proc.returncode == 0:
    src.write_text(draft.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    print("promoted to", src)
