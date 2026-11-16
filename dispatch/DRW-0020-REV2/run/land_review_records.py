"""Land reviews/DRW-00xx.rev2.review.json after the codex delta review passes."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = pathlib.Path.cwd()
NOW = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def sha(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def block_of(name: str) -> dict:
    text = (ROOT / "drawings" / f"{name}.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    return json.loads(match.group(1))


def coverage(block: dict) -> dict:
    reqs, acs, tasks = set(), set(), set()
    for task in block["tasks"]:
        traces = task.get("traces") or {}
        reqs.update(traces.get("req_refs") or [])
        acs.update(traces.get("ac_refs") or [])
        if isinstance(task.get("task_id"), str):
            tasks.add(task["task_id"])
    return {
        "anchors": [],
        "req_refs": sorted(reqs),
        "ac_refs": sorted(acs),
        "tasks": sorted(tasks),
    }


def materials(name: str) -> dict[str, str]:
    paths = [
        f"drawings/{name}.md",
        f"reviews/{name}.rev1.review.json",
        f"dispatch/{name}/review-task-r1.md",
        f"dispatch/{name}/codex-r1.md",
        f"dispatch/DRW-0020-REV2/run/{name}.rev1.md.bak",
        "prd/PRD-0001.md",
        "arch/ARCH-0001.md",
        "reqdiscuss/codist/2026-11-15-m7-worker.md",
    ]
    if name == "DRW-0021":
        paths.append("dispatch/DRW-0021/codex-r1.round1.md")
    return {path: sha(path) for path in paths}


def build(name: str, exits: list[dict]) -> dict:
    block = block_of(name)
    hashes = json.loads((ROOT / "dispatch/DRW-0020-REV2/run/rev2-hashes.json").read_text(encoding="utf-8"))
    record_hash = next(item for item in hashes if item["drawing"] == name)
    assert block["revision"] == 2
    assert block["confirmation"]["drawing_hash"] == record_hash["drawing_hash"]
    artifact_sha = sha(f"drawings/{name}.md")
    assert artifact_sha == record_hash["file_sha256"]
    artifact_bytes = (ROOT / "drawings" / f"{name}.md").stat().st_size
    assert artifact_bytes == record_hash["bytes_len"]
    return {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": "delta",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": name,
                "rev": 2,
                "label": block["title"],
                "sha256": artifact_sha,
                "bytes_len": artifact_bytes,
                "path": f"drawings/{name}.md",
            },
            "pins": [
                {
                    "kind": "prd",
                    "id": block["prd"]["id"],
                    "rev": block["prd"]["rev"],
                    "hash": block["prd"]["hash"],
                },
                {
                    "kind": "arch",
                    "id": block["architecture"]["arch"]["arch_id"],
                    "rev": block["architecture"]["arch"]["revision"],
                    "hash": block["architecture"]["arch"]["hash"],
                },
            ],
            "rubric": "codist/review-rubric@1",
            "materials": materials(name),
        },
        "coverage": coverage(block),
        "findings": [],
        "exits": exits,
        "conclusion": "pass",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": NOW,
        "brief": (
            f"{name} rev2 重出（drawing@7，M7）delta 评审：只核对相对 rev1 的差异。"
            "机器块除 revision 1→2 与 confirmation 外逐字相同；正文差异只有标题/开头版本引用、"
            "开头干跑记录一句与新增《rev2 重出说明》。确认 rev1 自行注册（seq246/247）早于 M7 确认"
            "（seq248）与 03:06 真实干跑，rev2 说明如实记录越权与操作员 C② 裁决，并承诺"
            "「评审 → 干跑 → 督导注册」；未声称 rev2 已干跑/已注册/AC 已通过。confirmation 四键闭集"
            "合规，drawing_hash 重算一致。codex gpt-6-astra 只读评审 "
            + ("r1 直接 pass" if name == "DRW-0020" else "r1 提出 1 条 P2（开头引用块把未落盘干跑写成事实），修后复审 pass")
            + "，P0=0 P1=0 P2=0 P3=0。"
        ),
    }


def main() -> int:
    exits_0020 = [{
        "round": "r1",
        "cmd": "codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=\"high\" -s read-only -C <repo> -o dispatch/DRW-0020/codex-r1.md -",
        "exit": 0,
        "out": "dispatch/DRW-0020/codex-r1.md",
        "result": "VERDICT: pass; P0=0 P1=0 P2=0 P3=0",
    }]
    exits_0021 = [
        {
            "round": "r1",
            "cmd": "codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=\"high\" -s read-only -C <repo> -o dispatch/DRW-0021/codex-r1.md -",
            "exit": 0,
            "out": "dispatch/DRW-0021/codex-r1.round1.md",
            "result": "VERDICT: changes-requested; P0=0 P1=0 P2=1 P3=0（开头引用块把未落盘干跑写成现存事实）",
        },
        {
            "round": "r2",
            "cmd": "codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=\"high\" -s read-only -C <repo> -o dispatch/DRW-0021/codex-r1.md -",
            "exit": 0,
            "out": "dispatch/DRW-0021/codex-r1.md",
            "result": "VERDICT: pass; P0=0 P1=0 P2=0 P3=0（上一轮 P2 已修复）",
        },
    ]
    for name, exits in (("DRW-0020", exits_0020), ("DRW-0021", exits_0021)):
        record = build(name, exits)
        path = ROOT / "reviews" / f"{name}.rev2.review.json"
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {path} bytes={path.stat().st_size} artifact_sha={record['input']['artifact']['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
