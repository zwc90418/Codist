"""R1 修正：REQ-115 statement 超过 300 字上限，压缩后重写。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "prd" / "PRD-0001.md"
MARKER = "```codist-prd"
CLOSE = "\n```"

STATEMENT = (
    "验收契约必须能表达成对判据：验收增加 cases 形态——setup 写在验收级"
    "（可选，0 条以上可移植命令，先于全部 case 执行一次），若干 case 各有唯一编号（cN）、"
    "可移植 cmd 与整数 expect_exit；判据文字必须逐字点名每个编号，缺一条即拒；"
    "setup 退出码必须为 0，失败则不执行任何 case。一条验收不得用单条命令承载两个判据；"
    "command 只承载单条只读判据；manual 只用于机器判不了且写明为什么判不了、谁判、何时判的条目；"
    "cases 验收必须由任务整条认领。"
)


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index(CLOSE, start)
    data = json.loads(text[start:end])
    assert data["revision"] == 29, data["revision"]
    target = next(req for req in data["requirements"] if req["req_id"] == "REQ-115")
    print("old length", len(target["statement"]), "new length", len(STATEMENT))
    assert len(STATEMENT) <= 300
    target["statement"] = STATEMENT
    PATH.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )
    print("rewrote REQ-115")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
