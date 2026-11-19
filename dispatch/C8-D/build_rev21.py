"""生成 ARCH rev21：层图修正 + 归层 + 钉 PRD rev34（督导自己的文档编辑工具，不是生产代码）。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"F:\codist")
P = ROOT / "arch" / "ARCH-0001.md"
FENCE = "```codist-arch"
PRD = {
    "id": "PRD-0001",
    "rev": 34,
    "hash": "190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075",
}
RELAYER = {
    "checklist": "service",
    "drawing_relations": "service",
    "drawing_task": "service",
    "review_model": "service",
    "sources_model": "service",
    "drawing_arch_pin": "service",
}
ADD = [
    ("clock", "ledger", "io"),
    ("drawing_inputs", "spec-drawing", "io"),
    ("drawing_readers", "spec-drawing", "io"),
    ("plan_inputs", "plan", "io"),
]
CONFIRMATION = {
    "by": "supervisor",
    "at": "2026-11-19T16:10:00+08:00",
    "capability_ref": "operator@2026-11-19T12:20+08:00:C8-true-debt-fix",
    "reason": (
        "C8：按操作员 2026-11-19 裁定“真债真修、32+4 改错、46 条规模存量不再视为违反（增长仍拒）”"
        "修正层图：service 允许依赖 io（§3 早已写明，机器块漏记）；clock 与两个 IO 入口模块归层；"
        "6 个“读外部状态再判定”的模块由 domain/io 改归 service，使 §2.1 与实际职责一致；"
        "同时钉 PRD rev34。本版不新增需求，不删既有模块、组件、ADR。"
    ),
}


def main() -> None:
    text = P.read_text(encoding="utf-8")
    start = text.index(FENCE) + len(FENCE)
    end = text.index("\n```", start)
    body = text[start:end].lstrip("\n")
    block = json.loads(body)
    assert json.dumps(block, ensure_ascii=False, indent=2) == body, "机器块不能逐字节往返"

    block["revision"] = 21
    block["prd"] = PRD
    block["confirmation"] = CONFIRMATION
    for layer in block["layers"]:
        if layer["id"] == "service":
            layer["depends_on"] = ["domain", "io"]
    seen = {m["id"] for m in block["modules"]}
    for module in block["modules"]:
        if module["id"] in RELAYER:
            module["layer"] = RELAYER[module["id"]]
    for mid, component, layer in ADD:
        assert mid not in seen, mid
        block["modules"].append({"id": mid, "component": component, "layer": layer, "status": "existing"})

    P.write_text(text[:start] + "\n" + json.dumps(block, ensure_ascii=False, indent=2) + text[end:], encoding="utf-8")
    print("revision:", block["revision"], "modules:", len(block["modules"]))


if __name__ == "__main__":
    main()
