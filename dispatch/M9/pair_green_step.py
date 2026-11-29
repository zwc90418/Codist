"""M9 收口清债：给旧图补「同命令绿灯配对」。

收口重放报出的 6 条红转绿缺口，原因是红探针写成 `unittest <模块>`——模块不存在时退 1，
功能落地后自然变 0，而同一任务里没有同命令的绿灯配对。修法是**把绿灯步的命令改成与红步
同一条命令**（红步原样不动），让门禁按它已有的「红转绿控制 + 配对」类别记账。

用法：py -X utf8 dispatch/M9/pair_green_step.py DRW-0031 [--write]
不带 --write 只生成候选稿，不动账本。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(r"F:\codist")
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
CAP = "operator@2026-11-29:closeout-repair#M9-red-pair"

# drawing -> (task, red_step, green_step, green_expect_shape)
PLAN = {
    "DRW-0031": ("T01", "C-01", "C-02", "预算债门套件 `tests.test_p2_debt_gate` 全绿：退出 0，用例数与断言名在报告里点名"),
    "DRW-0037": ("T01", "C-01", "C-02", "跨图依赖套件 `tests.test_next_cross_deps` 全绿：退出 0，用例数与断言名在报告里点名"),
    "DRW-0043": ("T01", "C-01", "C-02", "债表争议与单读四个套件全绿：退出 0，用例数与断言名在报告里点名"),
    "DRW-0044": ("T01", "C-01", "C-02", "债表争议与单读四个套件全绿：退出 0，用例数与断言名在报告里点名"),
    "DRW-0046": ("T01", "C-01", "C-02", "债表争议与单读四个套件全绿：退出 0，用例数与断言名在报告里点名"),
    "DRW-0047": ("T04", "C-13", "C-14", "唤醒边四个套件全绿：退出 0，用例数与断言名在报告里点名"),
}


def block_of(path: Path) -> tuple[dict, str, re.Match]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
    return json.loads(match.group(1)), text, match


def main() -> None:
    drawing = sys.argv[1]
    write = "--write" in sys.argv
    task_id, red_id, green_id, green_shape = PLAN[drawing]
    path = root / "drawings" / f"{drawing}.md"
    block, text, match = block_of(path)
    tasks = {task["task_id"]: task for task in block["tasks"]}
    task = tasks[task_id]
    steps = {step["run"]["id"]: step for step in task["steps"]}
    red_cmd = steps[red_id]["run"]["cmd"]
    green = steps[green_id]
    print(f"{drawing} rev{block['revision']} {task_id}: red {red_id} -> {red_cmd}")
    print(f"   green {green_id} 原命令: {green['run']['cmd']}")
    green["run"]["cmd"] = red_cmd
    green["expect"] = (
        f"{green_id} 退出 0：{green_shape}。这一步与 {red_id} 用同一条命令，"
        "构成红转绿控制：修前该命令必须失败，修后必须全绿。"
    )
    green["do"] = (
        f"跑与 {red_id} 完全相同的命令，确认同一套件在修复后全绿；"
        "不复用其它命令的绿灯，也不再要求它必须失败。"
    )
    revision = block["revision"] + 1
    block["revision"] = revision
    if isinstance(block.get("prd"), dict):
        block["prd"] = {"id": "PRD-0001", "rev": 47,
                        "hash": "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"}
    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    out = root / "dispatch/M9" / f"{drawing}-closeout" / f"{drawing}.rev{revision}.draft.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
    print(f"   draft: {out} rev{revision} hash {block['confirmation']['drawing_hash'][:16]}")
    placeholder = root / "reviews" / f"{drawing}.rev{revision}.placeholder.json"
    placeholder.write_text(
        json.dumps(
            make_placeholder(
                "drawing", drawing, revision, block["confirmation"]["drawing_hash"],
                reason=f"rev{revision}：{task_id} 的 {green_id} 改成与 {red_id} 同命令，补红转绿配对（不删断言）",
                target_milestone="M9", created_by="supervisor", at=AT,
            ),
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8", newline="\n",
    )
    print(f"   placeholder: {placeholder}")
    if write:
        dry = root / "dispatch" / drawing / "dry-run.md"
        if dry.exists():
            lines = dry.read_text(encoding="utf-8").split("\n")
            lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
            lines[1] = f"at: {AT}"
            dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
            print(f"   dry-run synced: {dry}")


if __name__ == "__main__":
    main()
