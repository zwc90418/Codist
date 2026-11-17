"""Inspect red steps / field shapes of registered drawings. Read-only helper."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"```codist-drawing\n(.*?)\n```", re.S)


def load(path: str) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    return json.loads(BLOCK.search(text).group(1))


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "red"
    for name in argv[2:]:
        block = load(name)
        print("=" * 70)
        print(name, "rev", block.get("revision"), "schema", block.get("schema"))
        if mode == "red":
            total = 0
            for task in block["tasks"]:
                for step in task.get("steps", []):
                    if step.get("intent") == "red":
                        total += 1
                        if total <= 4:
                            print(f" {task['task_id']} step {step['n']}")
                            print("  do     :", step.get("do"))
                            print("  expect :", step.get("expect"))
                            run = step.get("run", {})
                            print("  run    :", run.get("id"), run.get("cmd"), run.get("expect_exit"))
            print(" red steps:", total)
        elif mode == "wiring":
            for edge in block["architecture"]["wiring"]:
                neg = edge.get("negative", {})
                print(
                    f" {edge['id']}: {edge['from']} -> {edge['to']}\n"
                    f"   e2e={edge.get('e2e', {}).get('cmd')}\n"
                    f"   neg={neg.get('cmd')} exit={neg.get('expect_exit')} code={neg.get('error_code')}"
                )
        elif mode == "deliv":
            for task in block["tasks"]:
                for d in task.get("deliverables", []):
                    print(f" {task['task_id']}/{d['id']} {d['kind']} {d['name']}")
                    if "produces" in d:
                        print("   produces:", json.dumps(d["produces"], ensure_ascii=False))
                    if "infrastructure" in d:
                        print("   infra   :", json.dumps(d["infrastructure"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
