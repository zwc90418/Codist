"""构造 DRW-0056 rev5 候选（repair）：新增 doc_receipt_binding.py 签发单一核算模块。

用法：py -X utf8 dispatch/M10/make-0056-rev5.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist.declarations import drawing_hash  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "drawings" / "DRW-0056.md"
OUT = ROOT / "dispatch" / "M10" / "DRW-0056.rev5.md"
CAP = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev5"
ARCH_REV = 70
ARCH_HASH = "c5d1cf63b6aba9d22083c42c2a3bf6575d8145c849d18c2b9a262feec2b249f9"

SENT_OLD = "四个新模块均 ≤400、零语句分号。"
SENT_NEW = (
    "四个新模块均 ≤400、零语句分号。"
    " rev5（R42 独立调查后）：R39 自评审的六条 P1 不在原处分头修补，改由新 `doc_receipt_binding.py`（≤400）承担"
    "“签发读取凭据所需的全部事实”的单一核算——宿主绑定、三方身份（含收据顶层 `type`）、权威 pins、材料映射、"
    "规范快照地址只在该模块判定，两个入口只能取得成功对象或具体拒因；R39 新增的并行预检随之退役。"
)

T02_OLD = "服务返回成功候选或 fail 及独立失败落点，不发布正式报告；提供只接受宿主受信生效状态的切换接缝，由 T03 接线并退役旧放行路径。"
T02_NEW = (
    T02_OLD
    + " rev5：签发读取凭据的判定权收归 `doc_receipt_binding.py` 一处，`review_checks` 与 `doc_delta` 只适配事实与错误路径，"
    "不得各自决定“哪些事实必须取得”。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    text = SRC.read_text(encoding="utf-8")
    head, rest = text.split("```codist-drawing\n", 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    block.pop("confirmation", None)
    block["revision"] = 5
    block["architecture"]["arch"] = {"arch_id": "ARCH-0001", "revision": ARCH_REV, "hash": ARCH_HASH}

    t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
    t02["deliverables"].append({
        "id": "D-11",
        "kind": "artifact",
        "name": "src/codist/doc_receipt_binding.py",
        "shape": ("签发单一核算：接收本次操作取得的事实（报告/收据/exec/宿主绑定/材料证据/显式预期），"
                  "只有全部必需事实明确且一致才返回不可变 SealedBytes，否则返回具体拒因；"
                  "不读盘、不接收裸 reader、不导入 review_checks；≤400。"),
        "req_refs": ["REQ-208", "REQ-209"],
        "infrastructure": {
            "owner": "T02",
            "reason": ("R42 独立调查认定反复漏检的根因是“签发所需事实被四处各校验一段”；"
                       "把判定权收敛到一处才能一次收敛，分量修补会继续产生新缝。"),
        },
    })
    decl = t02["declarations"]
    for bucket in ("writes", "created"):
        if "src/codist/doc_receipt_binding.py" not in decl[bucket]:
            decl[bucket].append("src/codist/doc_receipt_binding.py")

    for old, new in ((SENT_OLD, SENT_NEW), (T02_OLD, T02_NEW)):
        if old not in head:
            raise SystemExit(f"anchor not found: {old[:24]}…")
        head = head.replace(old, new, 1)
    head = head.replace("# DRW-0056 rev4 候选", "# DRW-0056 rev5 候选", 1)
    head = head.replace("# DRW-0056 rev4", "# DRW-0056 rev5", 1)

    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "capability_ref": CAP,
        "drawing_hash": drawing_hash(block),
    }
    out = head + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail
    print(json.dumps({"revision": block["revision"], "hash": block["confirmation"]["drawing_hash"],
                      "lines": len(out.splitlines())}, ensure_ascii=False))
    if not args.write:
        print("preview only")
        return 0
    OUT.write_text(out, encoding="utf-8", newline="\n")
    print("written", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
