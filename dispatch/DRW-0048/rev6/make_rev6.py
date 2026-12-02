"""生成 DRW-0048 rev6 候选稿：把 `tests/test_channel_adapter.py` 加进 T04 写集。

依据：run5 按 astra-r3 的 [P1]「live probe 要求 runner 支持 env」改了 `channel_adapter`，
于是 `tests/test_channel_adapter.py` 里两个「不接收 env 的 runner 也能跑 live probe」的旧夹具
与新合同冲突（9/11）。夹具必须跟着合同改（**不是**放宽判据），所以该文件要进 T04 写集。

rev6 只动三处：
  1. T04 交付物 D-06（`tests/test_channel_adapter.py`）；
  2. T04 `declarations.modified` 增该路径；
  3. `confirmation` 重签 + rev6 placeholder。

用法（仓库根）：py -X utf8 dispatch/DRW-0048/rev6/make_rev6.py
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev6" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev6.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"
PATH = "tests/test_channel_adapter.py"

D06 = {
    "id": "D-06",
    "kind": "artifact",
    "name": PATH,
    "shape": "live probe 的新合同要求 runner 支持 `env`：把两个不接受 `env` 的既有夹具补成 `env=None` 签名并保留原断言强度；不改判据、不删用例、不跳过。",
    "infrastructure": {"owner": "T04", "reason": "T04 的 probe 合同变更连带修改该测试夹具"},
    "req_refs": ["REQ-192"],
}

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))
if block["revision"] != 5:
    raise SystemExit(f"expected revision 5, got {block['revision']}")

block["revision"] = 6
t04 = next(item for item in block["tasks"] if item["task_id"] == "T04")
if PATH not in {item["name"] for item in t04["deliverables"]}:
    t04["deliverables"].append(D06)
if PATH not in {entry["path"] for entry in t04["declarations"]["modified"]}:
    t04["declarations"]["modified"].append(
        {"path": PATH, "reason": "T04：probe 合同要求 runner 支持 env，两个旧夹具补签名（断言不减弱）"}
    )

block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 6, digest,
    reason="DRW-0048 rev6：T04 增 tests/test_channel_adapter.py（probe 要求 env-capable runner，旧夹具跟合同改）",
    target_milestone="M10A", created_by="supervisor", at=AT,
)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
               + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": 6, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))
