"""Build rev2 of DRW-0020 / DRW-0021 from rev1 (surgical edit).

Only revision / confirmation / body header + ``## rev2 重出说明`` change; the JSON
block is re-rendered with the exact same serializer that produced rev1, and the
round-trip probe proved byte equality before the edit.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import declarations  # noqa: E402

MARKER = "<!-- codist-drawing:begin -->"
AT = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
CAP = (
    "operator@2026-11-15T23:40+08:00:夜间的这一轮授权"
    "（原文要点：签各类文档包括 PRD；签图纸/里程碑/架构；按最优方式代决）；"
    "reason=重出 rev2：修正注册顺序"
)

COMMON = """## rev2 重出说明

**为什么重出**：rev1（`drawing_hash` 前 8 位 `{prefix}`）由本仓施工 worker 在
`2026-11-16T03:02:{second}+08:00` 自行登记（账本 `drawing.validated` seq{seq}），而 M7 的里程碑确认
（seq248）与 REQ-144 的真实干跑（`dispatch/{name}/dry-run.md`，`{dry_at}`）都发生在这之后。
这越过了「worker 只申请、不自裁」：注册是督导的动作，worker 不得自行注册；顺序也反了——
真实干跑应当先于注册。操作员在 2026-11-16 裁决 C②：把这两张图**重出为 rev2**，按
「出图 → 评审 → 干跑 → 督导注册」重走一遍。

**本版改了什么（相对 rev1）**：只改 `revision: 1 → 2`、`confirmation`（`by` / `at` /
`capability_ref` / `drawing_hash`）与本节正文说明；任务、步骤、AC、`traces`、`architecture`、
`decisions`、`declarations` 与 rev1 **逐字相同**（rev1 已通过真实评审，见
`reviews/{name}.rev1.review.json`，`@2`、pass、0 findings）。不改任何判据、不缩范围、
不迁就评审改任务内容。

**顺序承诺（本版可核）**：rev2 的评审记录 `reviews/{name}.rev2.review.json` 先落盘；
`dispatch/{name}/dry-run.md` 的 `## rev2 干跑` 一节在**注册之前**写入（记录 `at` 早于督导
注册事件，且干跑门按本块 `rev2` 与 `drawing_hash` 前 8 位匹配）；注册仍由督导执行，
本 worker 不跑 `drawing check --stage full`、不写账本、不写 `drawings/REGISTRY.json`。

**confirmation 无 `reason` 键**：`codist/drawing@7` 的 `confirmation` 键闭集是
`{{by, at, drawing_hash, capability_ref}}`（§4.5），所以重出理由写在本节，`capability_ref`
写明授权来源并带 `reason=重出 rev2：修正注册顺序` 的文字；不新增会被 `E_FIELD_UNKNOWN`
拒绝的字段。
"""

EXTRA_0021 = """
**与 rev1 §7.7 的关系**：rev1 §7.7 把 `dispatch/DRW-0021/dry-run.md` 描述为「注册前的静态自检」。
本版更正为：该文件同时保留 rev1 的静态自检与 03:06 的 rev1 干跑，并新增 `## rev2 干跑` 一节，
记录本版按 REQ-144 合同在**注册之前**执行的只读干跑；该更正只澄清记录口径，不改变任何
任务、步骤或 AC 判据。
"""


def build(name: str, seq: int, second: int, dry_at: str) -> dict[str, object]:
    path = pathlib.Path("drawings") / f"{name}.md"
    raw_bytes = path.read_bytes()
    newline = "\r\n" if b"\r\n" in raw_bytes else "\n"
    text = raw_bytes.decode("utf-8").replace("\r\n", "\n")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    raw = match.group(1)
    block = json.loads(raw)
    assert block["drawing_id"] == name
    assert block["revision"] == 1
    old_hash = declarations.drawing_hash(block)

    marker_at = text.index(MARKER)
    body = text[:marker_at]
    rest = text[marker_at:]

    # Header: the document must not keep claiming rev1.
    body = body.replace("（rev1，codist/drawing@7）", "（rev2，codist/drawing@7）", 1)
    body = body.replace(
        f"> 本文件是 `{name}` 的 **rev1**，机器块 `revision: 1`",
        f"> 本文件是 `{name}` 的 **rev2**，机器块 `revision: 2`",
        1,
    )
    if name == "DRW-0021":
        body = body.replace(
            "；rev1 的静态干跑记录在",
            "；rev1 的静态自检与 rev2 的真实干跑记录在",
            1,
        )

    section = COMMON.format(
        prefix=old_hash[:8], second=f"{second:02d}", seq=seq, name=name, dry_at=dry_at
    )
    if name == "DRW-0021":
        section = section + EXTRA_0021
    body = body.rstrip() + "\n\n" + section.rstrip() + "\n\n"
    text = body + rest

    block["revision"] = 2
    new_hash = declarations.drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": CAP,
        "drawing_hash": new_hash,
    }
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: text.index("```codist-drawing\n")] + "```codist-drawing\n" + rendered + "\n```\n"
    path.write_bytes(text.replace("\n", newline).encode("utf-8"))
    data = path.read_bytes()
    result = {
        "drawing": name,
        "revision": 2,
        "drawing_hash": new_hash,
        "old_drawing_hash": old_hash,
        "file_sha256": hashlib.sha256(data).hexdigest(),
        "bytes_len": len(data),
        "title": block["title"],
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    out = [
        build("DRW-0020", 246, 26, "2026-11-16T03:06:30+08:00"),
        build("DRW-0021", 247, 27, "2026-11-16T03:06:37+08:00"),
    ]
    pathlib.Path("dispatch/DRW-0020-REV2/run/rev2-hashes.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
