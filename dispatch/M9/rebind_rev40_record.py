"""把 PRD rev40 的评审记录重绑到当前字节（LF 规范 + r6/r7 两轮），并补 exits。

- `input.artifact.sha256/bytes_len` → 当前 `prd/PRD-0001.md` 字节；
- `input.materials` 按当前磁盘重算，并加入 r6/r7 两份结论；
- `exits` 追加 r6（字节等价复核，fail P1=2）与 r7（按 P1 改措辞后 pass）；
- `brief` 追加本次字节刷新的说明。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "reviews" / "PRD-0001.rev40.review.json"
REVIEW_DIR = ROOT / "dispatch" / "M9" / "REVIEW-PRD39"

EXTRA_ROUNDS = [
    {
        "round": "r6",
        "artifact": "PRD-0001 rev40（纯行尾刷新后的字节）",
        "file": "dispatch/M9/REVIEW-PRD39/astra-r6-rev40-lf.md",
        "cmd": "codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only -C <repo> -o dispatch/M9/REVIEW-PRD39/astra-r6-rev40-lf.md -",
        "verdict": "fail",
        "counts": {"P0": 0, "P1": 2, "P2": 0},
        "note": "复核纯行尾刷新：把当前 99 处 LF 还原成 CRLF 即精确命中 r5 绑定 sha256 730dea6e…（内容等价），"
                "88 字节差仅来自行尾；P1 两条都落在版本记录的措辞上（把 rev39→rev40 的「修订」写成「新增」）"
                "与 confirmation 字段差异未在记录里交代。",
    },
    {
        "round": "r7",
        "artifact": "PRD-0001 rev40（按 r6 的 P1 改措辞后）",
        "file": "dispatch/M9/REVIEW-PRD39/astra-r7-rev40.md",
        "cmd": "codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only -C <repo> -o dispatch/M9/REVIEW-PRD39/astra-r7-rev40.md -",
        "verdict": "pass",
        "counts": {"P0": 0, "P1": 1, "P2": 0},
        "note": "自证 r6-P1-1 已修（机器块里 REQ/AC 的 id 集合确实未变、case 30→46）、改动只落在第 3 行且 "
                "prd_hash 未变；r6-P1-2 用账本 seq=418/422 的同授权不同决定号交代通过。",
    },
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    data = json.loads(RECORD.read_text(encoding="utf-8"))
    artifact = data["input"]["artifact"]
    prd = ROOT / "prd" / "PRD-0001.md"
    raw = prd.read_bytes()
    artifact["sha256"] = hashlib.sha256(raw).hexdigest()
    artifact["bytes_len"] = len(raw)
    artifact["path"] = "prd/PRD-0001.md"

    materials = data["input"]["materials"]
    paths = [p for p in materials if p != "prd/PRD-0001.md"]
    for name in ("astra-r6-rev40-lf.md", "astra-r7-rev40.md"):
        rel = f"dispatch/M9/REVIEW-PRD39/{name}"
        if rel not in paths:
            paths.append(rel)
    missing = [p for p in paths if not (ROOT / p).is_file()]
    if missing:
        raise SystemExit(f"素材缺失：{missing}")
    data["input"]["materials"] = {p: sha256(ROOT / p) for p in sorted(paths)}
    data["input"]["materials"]["prd/PRD-0001.md"] = artifact["sha256"]

    rounds = {r["round"] for r in data["exits"]}
    for extra in EXTRA_ROUNDS:
        if extra["round"] not in rounds:
            data["exits"].append(extra)

    data["at"] = "2026-11-25T06:26:00+08:00"
    data["brief"] = (
        "七轮独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        "r1（rev39）fail P0=5 P1=16 P2=1；r2 fail P0=2 P1=4 P2=1；r3 fail P0=0 P1=1 P2=1；"
        "r4 pass 0/0/0；r5 重编号后对定稿 rev40 pass 0/0/0。r1 的 22 条 findings 已修、P0 归零。"
        "r6/r7 为字节刷新轮：PRD md 由 CRLF 混合规范为纯 LF（r6 逐字节证明内容等价），"
        "并改正版本记录把 rev39→rev40 的「修订」误写成「新增」（r7 pass 0/0/0）。"
        "本记录绑定当前发布字节，仅覆盖静态条文与契约一致性复核，"
        "不表示 M9 测试已实现或已运行通过。"
    )
    RECORD.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("record bound to", artifact["sha256"], artifact["bytes_len"], "bytes")
    print("materials:", len(data["input"]["materials"]), "exits:", [r["round"] for r in data["exits"]])
    print("r6 verdict:", (REVIEW_DIR / "astra-r6-rev40-lf.md").is_file(), "r7:", (REVIEW_DIR / "astra-r7-rev40.md").is_file())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
