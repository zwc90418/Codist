"""ARCH rev49：PRD pin 跟到 rev48、M10 四个 planned 模块与 19 条 REQ 认领。

- prd pin rev47 → rev48（7c555eac…）；
- 新增 planned 模块 grant / review_docs / rebind / inbox；
- 把 REQ-183…REQ-201 分派给 8 个既有组件（每个 REQ 至少一个承载者，冲击锥才能判）；
- target_state 增一行 M10；
- 棘轮表未变：仍出新快照 rev49 并把 marker 指向它（父链要求 rev48 → rev49）。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from codist import arch_ratchet, arch_schema
from codist.canonical import prd_hash
from codist import prd

ROOT = Path(__file__).resolve().parents[2]
ARCH_MD = ROOT / "arch/ARCH-0001.md"
RATCHET = ROOT / "arch/ratchet.json"
REV = 49
CAPABILITY = "operator@2026-11-29:m10-scope-v2#ARCH49"

NEW_MODULES = [
    ("grant", "supervisor", "service"),
    ("review_docs", "review", "service"),
    ("rebind", "tooling", "cli"),
    ("inbox", "tooling", "cli"),
]

CLAIMS = {
    "supervisor": ["REQ-183", "REQ-189", "REQ-199", "REQ-201"],
    "spec-arch": ["REQ-184"],
    "closure": ["REQ-185", "REQ-186", "REQ-195", "REQ-197"],
    "review": ["REQ-187"],
    "gates": ["REQ-188", "REQ-196"],
    "dispatch": ["REQ-190"],
    "tooling": ["REQ-191", "REQ-192", "REQ-193", "REQ-194", "REQ-198"],
    "spec-sources": ["REQ-200"],
}

TARGET_STATEMENT = (
    "M10 0.1.0 发布前收尾：简易修订通道、棘轮额度与配置化行限、证据性质评审与永久豁免、"
    "图纸终态三种依据、文档评审桥、裁决扩展、设计阶段自动派工、显式重派、教学三件与统一授权命令；"
    "19 条 REQ 分派给 8 个既有组件，4 个新模块（grant / review_docs / rebind / inbox）先 planned，"
    "按 M10A/M10B/M10C 逐段转正。"
)


def main() -> None:
    block_prd, problems = prd.read_document(ROOT / "prd/PRD-0001.md")
    if problems or block_prd is None or block_prd["revision"] != 48:
        raise SystemExit(f"PRD rev48 读不出：{problems[:2]}")
    prd_hash_value = prd_hash(block_prd)

    text = ARCH_MD.read_text(encoding="utf-8")
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    if not match:
        raise SystemExit("找不到 codist-arch 围栏")
    block = json.loads(match.group(1))
    if block["revision"] != 48:
        raise SystemExit(f"预期 ARCH rev48，实际 {block['revision']}")

    existing = {m["id"] for m in block["modules"]}
    for name, component, layer in NEW_MODULES:
        if name in existing:
            raise SystemExit(f"模块已存在：{name}")
        block["modules"].append({"id": name, "component": component, "layer": layer, "status": "planned"})

    by_component = {c["id"]: c for c in block["components"]}
    for component_id, reqs in CLAIMS.items():
        refs = set(by_component[component_id].get("req_refs") or [])
        refs.update(reqs)
        by_component[component_id]["req_refs"] = sorted(refs, key=lambda v: int(v.split("-")[1]))

    all_reqs = sorted({r for reqs in CLAIMS.values() for r in reqs}, key=lambda v: int(v.split("-")[1]))
    assert len(all_reqs) == 19, all_reqs
    block["target_state"] = [row for row in block.get("target_state") or [] if row.get("id") != "M10"] + [{
        "id": "M10",
        "statement": TARGET_STATEMENT,
        "modules": [name for name, _, _ in NEW_MODULES],
        "req_refs": all_reqs,
    }]
    block["prd"] = {"id": "PRD-0001", "rev": 48, "hash": prd_hash_value}
    block["revision"] = REV
    block["title"] = "M10 开工：PRD pin 跟到 rev48、四个 planned 模块与 19 条 REQ 认领"
    at = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    block["confirmation"] = {
        "by": "supervisor",
        "at": at,
        "capability_ref": CAPABILITY,
        "reason": (
            "M10 开工（操作员 2026-11-29 拍板 m10-scope-v2）：① PRD pin 由 rev47 换到 rev48；"
            "② 新增 planned 模块 grant / review_docs / rebind / inbox；③ 19 条新 REQ 分派给 8 个既有组件，"
            "使 (PRD rev48, ARCH rev49) 的冲击锥可判；④ target_state 增 M10 行。"
            "层、层间边、ADR、technology、build_buy、current_state、gaps、migrations 零改动。"
        ),
    }
    new_block_text = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: match.start(1)] + new_block_text + text[match.end(1):]

    # 棘轮：内容未变，出新快照并移动 marker，父链 rev48 → rev49。
    raw = RATCHET.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    parent = json.loads((ROOT / "arch/ratchet-baselines/ARCH-0001.rev48.json").read_text(encoding="utf-8-sig"))
    changes = arch_ratchet._changes(parent, json.loads(raw.decode("utf-8-sig")))
    snapshot = ROOT / "arch/ratchet-baselines" / f"ARCH-0001.rev{REV}.json"
    snapshot.write_bytes(raw)
    parent_sha = hashlib.sha256((ROOT / "arch/ratchet-baselines/ARCH-0001.rev48.json").read_bytes()).hexdigest()
    marker = {"path": f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json", "sha256": digest}
    reason = arch_ratchet._reason(marker, parent_sha, changes)
    pattern = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev\d+\.json sha256=[0-9a-f]{64} -->")
    text, count = pattern.subn(f"<!-- codist-ratchet-baseline@1 path={marker['path']} sha256={digest} -->", text)
    if count != 1:
        raise SystemExit(f"marker 替换 {count} 次")

    section = f"""## rev{REV} 变更说明（M10 开工：PRD pin 跟版 + 四个 planned 模块 + 19 条 REQ 认领）

> 触发：M10 要按操作员拍板的需求 v2（`reqdiscuss/codist/2026-11-29-m10-release.md`）在 PRD rev48 上
> 开工；ARCH 若仍钉 rev47，`arch check` 与 `plan --check` 都会红，任何新图纸也无法钉最新一版。
>
> 变更范围（**只动六处**）：① `prd` pin 由 rev47 换到 **rev48**（`{prd_hash_value[:8]}…`）；
> ② 新增 planned 模块 `grant`（supervisor/service）、`review_docs`（review/service）、
> `rebind`（tooling/cli）、`inbox`（tooling/cli）；③ 19 条新 REQ（`REQ-183`…`REQ-201`）按
> 组件职责分派给 8 个既有组件（supervisor / spec-arch / closure / review / gates / dispatch /
> tooling / spec-sources），使冲击锥对 `(PRD rev48, ARCH rev49)` 可判；④ `target_state` 增 M10 行；
> ⑤ 棘轮内容未变，仍出新快照 `arch/ratchet-baselines/ARCH-0001.rev{REV}.json` 并把 marker 指过去；
> ⑥ `confirmation` 按真实墙钟代签并追加本节。
>
> **不动**：`layers`、层间边、`adrs`、`technology`、`build_buy`、`current_state`、`gaps`、`migrations`
> 与既有 155 个模块的 `status` 一字未改；四个新模块标 planned，等 M10A/B/C 各自落盘后再转正。
> 棘轮变更：{json.dumps(changes, ensure_ascii=False)}（理由：{reason}）
"""
    anchor = "# ARCH-0001\n\n"
    if not text.startswith(anchor):
        raise SystemExit("ARCH 文件头不是预期形状")
    text = anchor + section + "\n" + text[len(anchor):]
    ARCH_MD.write_text(text, encoding="utf-8", newline="\n")
    print("ARCH rev49 已写入；arch hash", arch_schema.content_hash(block))
    print("changes", json.dumps(changes, ensure_ascii=False))


if __name__ == "__main__":
    main()
