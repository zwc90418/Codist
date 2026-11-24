"""D3 机制部分：把 M9 讨论稿的 13 个锚点判进 coverage.json，并把 113 条条款判进 claims.json。

判定是督导的决定，这里只做机械落地：
- 10 个需求锚 ``#02``–``#11`` → ``prd`` → ``REQ-172``…``REQ-181``（一锚一 REQ）；
- ``#01`` / ``#12`` / ``#13`` → ``out_of_scope`` + 一句理由（它们是边界、映射说明、决策记录，不是需求）；
- 条款判定继承所在锚点：需求锚下的条款 ``prd`` 指向同一 REQ，非需求锚下的条款 ``out_of_scope``。

前置：``git mv`` 已把讨论稿移到 ``reqdiscuss/codist/2026-11-24-m9-supervisor.md``，
且已跑 ``py -X utf8 -m codist.claims init --write``（只为新条款建骨架，既有判定原样保留）。

用法：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/d3_write_coverage.py [--apply]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import claims_store  # noqa: E402

DOC = ROOT / "reqdiscuss" / "codist" / "2026-11-24-m9-supervisor.md"
COVERAGE = ROOT / "reqdiscuss" / "codist" / "coverage.json"
CLAIMS = ROOT / "reqdiscuss" / "codist" / "claims.json"
ANCHOR_PREFIX = "codist/2026-11-24-m9-supervisor"

#: 锚点序号 → REQ（#02..#11 依文档顺序一一对应）
REQ_MAP = {
    2: "REQ-172", 3: "REQ-173", 4: "REQ-174", 5: "REQ-175", 6: "REQ-176",
    7: "REQ-177", 8: "REQ-178", 9: "REQ-179", 10: "REQ-180", 11: "REQ-181",
}

REASONS = {
    1: ("非独立需求：本节是来源与排期边界，内含 5 条『明确不做』（逐单唤醒督导复核提示词、"
        "把四层账本落成四份可写状态文件、软预算到点盲目强杀、旧督导失联时死等旧督导澄清、"
        "允许 Worker/Reviewer 调督导管理接口或督导亲自写码自审）。『M1–M8 条款一字不改』"
        "由 rev39 的实际差集承担，不单列 REQ。"),
    12: ("映射说明：规定 rev39 怎么改 rev37 的条款（原地细化 REQ-08/11/169、完全不动 M1–M8、"
         "新增 M9 专属 REQ），本身不是需求；兑现由 rev39 机器块的 diff 与 REQ-172…REQ-181 的 "
         "source_refs 承担。"),
    13: ("决策记录（8 项拍板：队列载体、PRD 代签口径、ARCH 硬拦窄口径、Push 仅 DSH、"
         "claims 不退役改机械迁移、零行为抽模块、治理税、提交时机），非独立需求；"
         "逐条落在 #03/#04/#06/#08/#09 与 REQ-172…REQ-181 的正文里。"),
}


def section_titles(text: str) -> list[str]:
    titles = []
    in_fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            titles.append(line[3:].strip())
    return titles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    titles = section_titles(DOC.read_text(encoding="utf-8"))
    if len(titles) != 13:
        print(f"锚点数量异常：{len(titles)}（应为 13）")
        return 2

    coverage = json.loads(COVERAGE.read_text(encoding="utf-8"))
    anchors = coverage["anchors"]
    added = 0
    for index, title in enumerate(titles, start=1):
        anchor_id = f"{ANCHOR_PREFIX}#{index:02d}"
        entry: dict[str, str] = {"title": title}
        if index in REQ_MAP:
            entry["verdict"] = "prd"
            entry["target"] = REQ_MAP[index]
        else:
            entry["verdict"] = "out_of_scope"
            entry["reason"] = REASONS[index]
        anchors[anchor_id] = entry
        added += 1

    claims = claims_store.load(CLAIMS)
    entries = claims["claims"]
    judged = 0
    for claim_id, entry in entries.items():
        match = re.match(rf"^{re.escape(ANCHOR_PREFIX)}#(\d\d)#", claim_id)
        if not match:
            continue
        index = int(match.group(1))
        if index in REQ_MAP:
            entry["verdict"] = "prd"
            entry["target"] = REQ_MAP[index]
            entry.pop("reason", None)
        else:
            entry["verdict"] = "out_of_scope"
            entry.pop("target", None)
            entry["reason"] = (
                f"随锚点 #{index:02d} 判为非独立需求（边界/映射/决策记录），不承载单独需求。"
            )
        judged += 1

    print(f"coverage 锚点新增/覆盖 {added} 条；claims 条款判定 {judged} 条")
    if not args.apply:
        print("（未写盘；加 --apply 落盘）")
        return 0
    COVERAGE.write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    claims_store.save(CLAIMS, claims)
    print(f"已写 {COVERAGE.as_posix()} 与 {CLAIMS.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
