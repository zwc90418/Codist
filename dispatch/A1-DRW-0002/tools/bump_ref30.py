"""Bump EP-09's ref to DRW-0001 rev30 and re-sign the drawing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))
ep09 = next(e for e in block["architecture"]["entrypoints"] if e["id"] == "EP-09")
ep09["ref"]["revision"] = 30
ep09["ref"]["reason"] = (
    "消费既有 codist.plan 入口（DRW-0001 T04 创建）：本图没有 plan 模块"
    "（M2 已移交 DRW-0004），只按 EP-04 的 --check 形式消费；原 --write 步骤改由 "
    "tests.test_plan 覆盖生成与过期判定（operator@2026-11-04T19:18 授权）。"
    "rev30 的 EP-04 仍是同一入口（plan --check），按最新已注册版本取 ref"
)
block.pop("confirmation", None)
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": digest,
}
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.rindex("\n```")
prose = text[:start]
tail = text[end:]
MD.write_text(prose + json.dumps(block, ensure_ascii=False, indent=2) + tail,
              encoding="utf-8", newline="\n")
print("digest", digest)
