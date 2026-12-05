"""生成 DRW-0048 rev4 候选稿：把「受保护路径扫描跳过 run/ 运行时临时目录」写进 T04 D-03。

依据：`run/supervisor/wake_packet.json`（2026-11-30T01:31Z）与只读复现
`worker._protected(Path('.').resolve(), [])` 的两个 WinError 5 目录
（`run/t05-tmp-fa24038f/tmpssbavykk`、`run/workers/fa24038f.../gate-temp/tmpa859i3dr`，
owner 为 `cuiqiyu\\CodexSandboxOff`，非管理员无法改 ACL/删除）。

用法（仓库根）：
    py -X utf8 dispatch/DRW-0048/rev4/make_rev4.py

不写账本、不注册；只产出 dispatch/DRW-0048/rev4/DRAW-0048.md + reviews/DRW-0048.rev4.placeholder.json。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema, review_placeholder  # noqa: E402

SOURCE = ROOT / "drawings" / "DRW-0048.md"
OUT = ROOT / "dispatch" / "DRW-0048" / "rev4" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev4.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T00:29+08:00:unattended-delegation#m10a-worker-denylist"

D03_SHAPE = (
    "选组/探通道前消费预检；运行时 arch.line_limit；仅子进程用仓外 TEMP/TMP；"
    "--dispatch-target 读取 T03 清单，与 --target 互斥；受保护路径扫描跳过 `run/` 运行时临时目录，"
    "ACL 不可读的 sandbox 临时目录不得导致拒派。"
)

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))
if block["revision"] != 3:
    raise SystemExit(f"expected revision 3, got {block['revision']}")

block["revision"] = 4

t04 = next(item for item in block["tasks"] if item["task_id"] == "T04")
d03 = next(item for item in t04["deliverables"] if item.get("id") == "D-03")
if d03["name"] != "src/codist/worker.py":
    raise SystemExit(f"unexpected D-03 target {d03['name']}")
d03["shape"] = D03_SHAPE

block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "drawing_hash": "0" * 64,
}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 4, digest,
    reason="DRW-0048 rev4：T04 受保护路径扫描须跳过 run/ 运行时临时目录（sandbox 临时目录 ACL 不可读会拒派）",
    target_milestone="M10A",
    created_by="supervisor",
    at=AT,
)
PLACEHOLDER.parent.mkdir(parents=True, exist_ok=True)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
body = json.dumps(block, ensure_ascii=False, indent=2)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + body + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": block["revision"],
                  "drawing_hash": digest, "placeholder": str(PLACEHOLDER),
                  "capability_ref": CAP, "at": AT}, ensure_ascii=False, indent=2))
