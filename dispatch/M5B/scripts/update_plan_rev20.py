"""R1：plan rev20 —— 新增 M5B 修复轮，重钉 PRD rev29 / ARCH rev15。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "docs" / "plan.milestones.json"
PRD_REG = ROOT / "prd" / "REGISTRY.json"
ARCH_REG = ROOT / "arch" / "REGISTRY.json"


def main() -> int:
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    assert json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) == (
        PLAN.read_text(encoding="utf-8").strip()
    ), "round-trip differs"

    prd_hash = [item["prd_hash"] for item in json.loads(PRD_REG.read_text(encoding="utf-8"))["entries"]
                if item["revision"] == 29][-1]
    # ARCH 的现行注册态在账本，不在 arch/REGISTRY.json（那份只有 legacy 引导条目）。
    arch_hash = None
    for line in (ROOT / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        payload = event.get("payload") or {}
        if event.get("type") == "arch.registered" and payload.get("revision") == 15:
            arch_hash = payload.get("arch_hash")
    assert arch_hash, "ARCH rev15 尚未注册"
    assert arch_hash == "7493a4dbd4fc6001aaa042a911ec36ee2c624a263eedb7cdfa27f0245de71659", arch_hash

    milestones = data["milestones"]
    assert not any(item["id"] == "M5B" for item in milestones)
    for item in milestones:
        if item["id"] == "M6":
            item["after"] = ["M5B"]
    m5b = {
        "after": ["M5"],
        "from_state": "图纸静态判据薄弱：8 条评审发现本该机器挡，却要靠人抓",
        "id": "M5B",
        "scope": "修复轮：图纸静态检查与契约格式",
        "to_state": "7 条图纸/架构判据落地；存量图按生效点只读兼容，不被回溯打红",
    }
    index = next(i for i, item in enumerate(milestones) if item["id"] == "M6")
    milestones.insert(index, m5b)

    for number in range(117, 124):
        data["requirement_milestone"][f"REQ-{number:03d}"] = "M5B"

    data["prd"] = {"hash": prd_hash, "id": "PRD-0001", "rev": 29}
    data["arch"] = {"hash": arch_hash, "id": "ARCH-0001", "rev": 15}
    data["scale_hint"]["rationale"] = (
        "123 条 REQ 按平均 17% 推导出 6 个里程碑（ceil(100/17)=6）；X% 只用于推导个数，"
        "不是每个里程碑的硬指标：实际切成 M1 32 / M2 24 / M3 17 / M4 12 / M5 7 / M5B 7 / M6 24 条。"
        "M5B 是 M5 与 M6 之间的修复轮，不改变 M6 的 review 范围。"
    )
    PLAN.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("plan rev20 written; M5B inserted; REQ-117..123 -> M5B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
