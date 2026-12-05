"""从 codex 流式日志里复原被 `-o` 覆写的 T04 详细回执。

两个坑：
1. 日志是「UTF-8 字节被按 cp936 解码后又写成 UTF-8」的双重编码 —— 先 utf-8 读、
   再 encode('cp936') 得回原始字节、最后 decode('utf-8')。
2. codex 打印顺序是 `*** Begin Patch` … `*** End Patch` … `Success. Updated the
   following files:`，所以必须从最后一个 `*** End Patch` 往回找 `*** Begin Patch`。

只取 `*** Update File: dispatch/DRW-0024/T04/report.md` 那一段的 `+` 行拼回正文。
任何标记缺失都报错退出，不猜。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "dispatch/DRW-0024/T04/report.md.log"
OUT = ROOT / "dispatch/DRW-0024/T04/report-detail.md"
TARGET = "*** Update File: dispatch/DRW-0024/T04/report.md"


def decode(raw: str) -> str:
    fixed: list[str] = []
    for line in raw.split("\n"):
        try:
            fixed.append(line.encode("cp936").decode("utf-8"))
        except (UnicodeEncodeError, UnicodeDecodeError):
            fixed.append(line)
    return "\n".join(fixed)


def main() -> int:
    text = decode(LOG.read_text(encoding="utf-8", errors="strict"))
    end = text.rfind("*** End Patch")
    begin = text.rfind("*** Begin Patch", 0, end) if end >= 0 else -1
    if begin < 0 or end < 0:
        print(f"recover: patch 标记缺失 begin={begin} end={end}", file=sys.stderr)
        return 2
    patch = text[begin:end].split("\n")
    starts = [i for i, ln in enumerate(patch) if ln.strip() == TARGET]
    if not starts:
        print("recover: 最后一个 patch 不是 report.md", file=sys.stderr)
        return 2
    body: list[str] = []
    for line in patch[starts[-1] + 1:]:
        if line.startswith("*** "):
            break
        if line.startswith("+"):
            body.append(line[1:])
        elif line.startswith("@@"):
            continue
        elif line.startswith("-"):
            continue
        else:
            body.append(line)
    text_body = "\n".join(body).strip("\n")
    if "STATUS: done" not in text_body:
        print("recover: 复原正文缺少 STATUS: done，拒绝落盘", file=sys.stderr)
        return 3
    header = (
        "<!-- 复原件：run_worker 的 `-o` 把 worker 最终聊天消息写进 report.md，"
        "覆盖了它自己先落的详细回执。\n"
        "     本文件由 dispatch/M8/tools/t04_recover_report.py 从 report.md.log 的"
        "双重编码 + patch 正文中还原；\n"
        "     仅供审计，权威判据是督导复验与 review-r*.json。 -->\n\n"
    )
    OUT.write_text(header + text_body + "\n", encoding="utf-8", newline="\n")
    print(f"recover: wrote {OUT.relative_to(ROOT).as_posix()} chars={len(text_body)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
