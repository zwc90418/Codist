"""生成 ARCH rev31 评审的 brief（artifact/pins/materials 的哈希快照，供装配 @2 报告用）。"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "M8" / "ARCH31" / "review-brief.json"
MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ratchet.json",
    "arch/ratchet-baselines/ARCH-0001.rev31.json",
    "arch/ratchet-baselines/ARCH-0001.rev30.json",
    "src/codist/arch_ratchet.py",
    "src/codist/arch_review.py",
    "docs/MILESTONES.draft.md",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    text = (ROOT / "arch" / "ARCH-0001.md").read_bytes()
    block = json.loads(re.search(rb"```codist-arch\r?\n(.*?)\r?\n```", text, re.S).group(1).decode("utf-8"))
    if block.get("revision") != 31:
        raise SystemExit(f"ARCH 机器块 revision 是 {block.get('revision')}，不是 31")
    # PRD 钉子用账本里注册的那个 hash（机器块 canonical 哈希），不是文件 sha256
    prd_pin: dict = {}
    for line in (ROOT / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("type") == "prd.registered":
            payload = event.get("payload") or {}
            prd_pin = {"kind": "prd", "id": payload.get("prd_id", "PRD-0001"),
                       "rev": payload.get("revision"), "hash": payload.get("prd_hash")}
    if not prd_pin.get("hash"):
        raise SystemExit("账本里找不到 prd.registered 的 prd_hash")
    brief = {
        "artifact": {
            "kind": "arch", "id": "ARCH-0001", "rev": 31,
            "label": "ARCH-0001 rev31（最后 3 模块转正 + 整份棘轮基线按实测重冻、删全部 approval/due）",
            "path": "arch/ARCH-0001.md", "sha256": sha(ROOT / "arch" / "ARCH-0001.md"),
            "bytes_len": len(text),
        },
        "pins": [prd_pin],
        "rubric": "codist/review-rubric@1",
        "materials": {path: sha(ROOT / path) for path in MATERIALS},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(brief, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
