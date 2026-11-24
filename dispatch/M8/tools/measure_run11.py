"""RUN11 事实采集：只读沙箱，打印 run.json 需要的可复算字段。

用法：py -X utf8 dispatch/M8/tools/measure_run11.py [--root E:\\codist_run11]

与 RUN10B 的 measure.py 的差异：
- 工具树是 `tool/src`（M8 仍是这个布局），plugin 树是 `plugins/codist`；
- gates.log 前缀是 `RUN11 |`；
- 额外读取沙箱 `run/first-round.json`（worker 按首轮 `--stage list` 的原始输出记账）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

PREFIX = "RUN11 |"


def tree_hash(root: Path) -> tuple[int, str]:
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\n")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
        digest.update(b"\n")
    return len(files), digest.hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def drawing_facts(root: Path) -> dict:
    md = (root / "drawings" / "DRW-0001.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", md, re.S)
    if not match:
        raise SystemExit("E_INPUT: 图纸机器块不存在")
    drawing = json.loads(match.group(1))
    tasks = drawing["tasks"]
    ac_refs = drawing["scope"]["ac_refs"]
    prd_path = root / "prd" / "PRD-0001.rev1.json"
    cases = 0
    if prd_path.is_file():
        machine = json.loads(prd_path.read_text(encoding="utf-8"))["machine"]
        acceptance = {row["ac_id"]: row for row in machine["acceptance"]}
        cases = sum(len(acceptance[ref]["verify"].get("cases", [])) for ref in ac_refs)
    return {
        "id": drawing["drawing_id"],
        "revision": drawing["revision"],
        "hash": None,
        "tasks": len(tasks),
        "steps": sum(len(task.get("steps", [])) for task in tasks),
        "deliverables": sum(len(task.get("deliverables", [])) for task in tasks),
        "acs": len(ac_refs),
        "cases": cases,
        "entrypoints": len(drawing["architecture"]["entrypoints"]),
        "wiring": len(drawing["architecture"]["wiring"]),
    }


def gate_counts(root: Path, run_id: str) -> tuple[int, int, list[int | None]]:
    gates = (root / "run" / "gates.log").read_text(encoding="utf-8-sig", errors="replace")
    prefix = f"{run_id} |"
    calls: list[int | None] = []
    for line in gates.splitlines():
        if not line.startswith(prefix) or "ANNOTATION" in line:
            continue
        match = re.search(r"\| exit=(\d+)", line)
        calls.append(int(match.group(1)) if match else None)
    return len(calls), sum(1 for code in calls if code not in (0, None)), calls


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=r"E:\codist_run11")
    parser.add_argument("--repo", default=r"F:\codist")
    parser.add_argument("--run-id", default="RUN11")
    parser.add_argument("--dispatch", default="dispatch/RUN11")
    args = parser.parse_args(argv)
    root = Path(args.root)
    repo = Path(args.repo)
    if not root.is_dir():
        raise SystemExit(f"E_INPUT: 沙箱不存在 {root}")

    tool_files, tool_hash = tree_hash(root / "tool" / "src")
    plugin_files, plugin_hash = tree_hash(root / "plugins" / "codist")
    facts = drawing_facts(root)
    registry_path = root / "drawings" / "REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.is_file() else {}
    entries = registry.get("entries", registry if isinstance(registry, list) else [])
    registered = None
    if isinstance(entries, list):
        matches = [row for row in entries
                   if isinstance(row, dict) and row.get("drawing_id") == facts["id"]]
        if matches:
            registered = max(matches, key=lambda row: int(row.get("revision") or 0))
    if registered is not None:
        facts["hash"] = registered.get("hash") or registered.get("drawing_hash")

    calls, nonzero, exits = gate_counts(root, args.run_id)
    first_round = None
    first_path = root / "run" / "first-round.json"
    if first_path.is_file():
        first_round = json.loads(first_path.read_text(encoding="utf-8"))

    evidence = []
    for relative in ("run/gates.log", "worker-report.md", "receipt.md", "run/00-freeze-run11.txt"):
        path = root / relative
        if path.is_file():
            evidence.append({"path": f"{args.dispatch}/{relative}", "sha256": file_sha(path)})

    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    print(json.dumps({
        "sandbox_files": {"tool_src": tool_files, "tool_src_tree_sha256": tool_hash,
                          "plugin_files": plugin_files, "plugin_tree_sha256": plugin_hash},
        "registry_entry": registered,
        "drawing": facts,
        "gate_lines": calls,
        "gate_exits": exits,
        "gate_calls": calls,
        "gate_nonzero": nonzero,
        "first_round": first_round,
        "evidence": evidence,
        "repo_head": head,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
