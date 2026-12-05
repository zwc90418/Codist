"""run5（04-only, @7）结果归集：调用数、错误码分布、图纸字段覆盖。

用法：python dispatch/RUN5/analyze.py E:\\codist_run5
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1])
MARKER = "=== run5:04 (schema @7) start ==="


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def gate_stats() -> dict[str, object]:
    lines = [line for line in read(ROOT / "run" / "gates.log").splitlines() if line.strip()]
    start = max((i for i, line in enumerate(lines) if line.strip() == MARKER), default=-1)
    calls = [line for line in lines[start + 1 :] if "| exit=" in line]
    nonzero = [line for line in calls if not re.search(r"exit=0$", line)]
    by_cmd: dict[str, int] = {}
    for line in calls:
        parts = [part.strip() for part in line.split("|")]
        cmd = parts[1] if len(parts) > 1 else "?"
        by_cmd[cmd] = by_cmd.get(cmd, 0) + 1
    return {
        "calls": len(calls),
        "nonzero": len(nonzero),
        "nonzero_lines": nonzero,
        "by_cmd": by_cmd,
    }


def log_codes() -> dict[str, int]:
    text = read(ROOT / "run" / "04-drawing.log")
    counts: dict[str, int] = {}
    for code in re.findall(r"\b([EW]_[A-Z][A-Z0-9_]+)\b", text):
        counts[code] = counts.get(code, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


def drawing_shape() -> dict[str, object]:
    path = ROOT / "drawings" / "DRW-0001.rev1.json"
    if not path.exists():
        return {"exists": False}
    block = json.loads(read(path))
    tasks = block.get("tasks") or []
    steps = [step for task in tasks for step in task.get("steps") or []]
    deliverables = [item for task in tasks for item in task.get("deliverables") or []]
    created = [path_ for task in tasks for path_ in task.get("created") or []]
    produces = [item for item in deliverables if "produces" in item]
    infrastructure = [item for item in deliverables if "infrastructure" in item]
    intent = {}
    for step in steps:
        key = step.get("intent", "missing")
        intent[key] = intent.get(key, 0) + 1
    return {
        "exists": True,
        "schema": block.get("schema"),
        "tasks": len(tasks),
        "steps": len(steps),
        "steps_with_do": sum(1 for step in steps if "do" in step),
        "steps_with_expect": sum(1 for step in steps if "expect" in step),
        "intent": intent,
        "deliverables": len(deliverables),
        "with_produces": len(produces),
        "with_infrastructure": len(infrastructure),
        "neither": len(deliverables) - len(produces) - len(infrastructure),
        "created_paths": len(created),
        "ac_refs": len((block.get("scope") or {}).get("ac_refs") or []),
        "req_refs": len((block.get("scope") or {}).get("req_refs") or []),
        "wiring": len((block.get("architecture") or {}).get("wiring") or []),
        "entrypoints": len((block.get("architecture") or {}).get("entrypoints") or []),
    }


def ledger_tail() -> list[dict[str, object]]:
    lines = [line for line in read(ROOT / "ledger" / "current.jsonl").splitlines() if line.strip()]
    return [
        {"seq": event.get("seq"), "type": event.get("type")}
        for event in (json.loads(line) for line in lines)
    ]


def main() -> None:
    result = {
        "gates": gate_stats(),
        "log_codes": log_codes(),
        "drawing": drawing_shape(),
        "ledger": ledger_tail(),
        "registered": read(ROOT / "drawings" / "REGISTRY.json"),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
