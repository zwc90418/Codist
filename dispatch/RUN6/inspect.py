"""对比「实际使用的图纸」与两份冷启动实验图（RUN5/RUN6）的结构与信息密度。

用法：
    py dispatch/RUN6/inspect.py                 # 只比仓库里的真实图纸
    py dispatch/RUN6/inspect.py --run5 <path> --run6 <path>

沙箱路径不入库，所以 RUN5/RUN6 的图纸要显式给；RUN6 的图纸副本在
``dispatch/RUN6/sandbox/DRW-0001.md``（RUN5 的只在沙箱里）。
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re

BLOCK = re.compile(r"```codist-drawing\n(.*?)\n```", re.S)


def load(path: pathlib.Path) -> dict:
    return json.loads(BLOCK.search(path.read_text(encoding="utf-8")).group(1))


def stats(name: str, path: pathlib.Path) -> dict:
    block = load(path)
    tasks = block["tasks"]
    steps = [s for t in tasks for s in t.get("steps", [])]
    deliverables = [d for t in tasks for d in t.get("deliverables", [])]
    acs = len(block["scope"]["ac_refs"])
    texts = [str(s.get("do") or s.get("action") or "") for s in steps]
    cmds = [str((s.get("run") or {}).get("cmd") or "") for s in steps]
    row = {
        "name": name,
        "schema": block["schema"],
        "acs": acs,
        "tasks": len(tasks),
        "steps": len(steps),
        "deliverables": len(deliverables),
        "wiring": len(block.get("architecture", {}).get("wiring") or []),
        "entrypoints": len(block.get("architecture", {}).get("entrypoints") or []),
        "unittest_share": f"{sum(1 for c in cmds if '-m unittest' in c)}/{len(steps)}",
        "red": sum(1 for s in steps if s.get("intent") == "red"),
        "steps_per_ac": round(len(steps) / max(1, acs), 1),
        "deliverables_per_ac": round(len(deliverables) / max(1, acs), 1),
        "unique_step_text": f"{len(set(texts))}/{len(steps)}",
        "avg_do_chars": round(sum(len(t) for t in texts) / max(1, len(steps))),
        "avg_cmd_chars": round(sum(len(c) for c in cmds) / max(1, len(cmds))),
        "has_do": sum(1 for s in steps if s.get("do")),
    }
    return row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run5", default="")
    parser.add_argument("--run6", default="dispatch/RUN6/sandbox/DRW-0001.md")
    args = parser.parse_args(argv)

    targets = [
        ("DRW-0016 实际/M6", pathlib.Path("drawings/DRW-0016.md")),
        ("DRW-0017 实际/M5B", pathlib.Path("drawings/DRW-0017.md")),
        ("DRW-0018 实际/M5C", pathlib.Path("drawings/DRW-0018.md")),
    ]
    if args.run5:
        targets.append(("RUN5 实验", pathlib.Path(args.run5)))
    if args.run6 and pathlib.Path(args.run6).exists():
        targets.append(("RUN6 实验", pathlib.Path(args.run6)))

    rows = [stats(name, path) for name, path in targets]
    keys = list(rows[0])
    for row in rows:
        print(f"--- {row['name']}")
        print("  " + "  ".join(f"{k}={row[k]}" for k in keys[1:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
