"""构造 DRW-0056 rev2 候选（repair）：T02 拆分模块 + 补写集；T03 验收测试独立成文件。

用法：
  py -X utf8 dispatch/M10/make-0056-rev2.py --dry
  py -X utf8 dispatch/M10/make-0056-rev2.py --write
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist.declarations import drawing_hash  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "drawings" / "DRW-0056.md"
OUT = ROOT / "dispatch" / "M10" / "DRW-0056.rev2.md"
CAPABILITY = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev2"
AT = "2026-12-03T11:58:00-05:00"

BUDGET_OLD = (
    "实测（`read_text('utf-8').splitlines()` / `Get-Content -Encoding utf8`）与 `arch/ratchet.json` 锚点相同："
    "`review.py` 2090/2090、`review_channel.py` 1402/1402、`review_model.py` 616/616、`milestones.py` 948/948、"
    "`review_checks.py` 1817/1817；生效 `arch.line_limit=400`。"
    "`review.py` 全程净增 ≤0（T01 不写，T03 替换旧分支）；`review_channel.py` 净减 25–50 行（1352–1377）。"
    "新 `doc_review.py` 估算 200–320 行、硬顶 400；新 `review_transport.py` 估算 70–100 行、同一硬顶。"
    "其余既有文件不越原锚（`review_model.py` ≤616、`milestones.py` ≤948、`review_checks.py` ≤1817）；"
    "不调整锚、不申请额度补预算、不靠压行。施工验收复量并执行 "
    "`py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`，检查分层、无环及预算。"
)
BUDGET_NEW = (
    "实测（`read_text('utf-8').splitlines()` / `Get-Content -Encoding utf8`）与 `arch/ratchet.json` 锚点相同："
    "`review.py` 2090/2090、`review_channel.py` 1402/1402、`review_model.py` 616/616、`milestones.py` 948/948、"
    "`review_checks.py` 1817/1817；生效 `arch.line_limit=400`。"
    "`review.py` 全程净增 ≤0（T01 不写，T03 替换旧分支）；`review_channel.py` 净减 25–50 行（1352–1377）。"
    "rev2 结算（R31 复审后）：`review_checks.py` 由实测 1933 回落 ≤1817（S4 快照会话与证明逻辑迁出，不靠压行）；"
    "`doc_review.py` 由实测 495 回落 ≤400（窗口残留代码迁出后删）；`review_store.py` 实测 1202、锚点 1293、净增 ≤0。"
    "新 `doc_snapshot.py` 估算 280–340 行、硬顶 400；新 `doc_delta.py` 估算 300–360 行、同一硬顶。"
    "其余既有文件不越原锚（`review_model.py` ≤616、`milestones.py` ≤948）；不调整锚、不申请额度补预算、不靠压行。"
    "施工验收复量并执行 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`，检查分层、无环及预算。"
)
PROV_OLD = (
    "不改 ARCH：按 `dispatch/DRW-0049/` 先例，在写新源文件之前，由获授权的督导用现有 `arch.module.provisional` "
    "把 `review_transport` 挂 `io`、`doc_review` 挂 `service`，核对实际映射；收口按既有 ARCH 流程登记。"
    "ARCH rev67 的 `review_docs` 是 `planned`，不是 `doc_review`，不借其模块 ID 冒充已注册。"
    "机器块的 `architecture.modules` 只引用 ARCH rev67 已存在的锚（`review_channel`、`review`、`review_checks`）；"
    "临时模块精确列入 `created`、`writes`、交付物和测试。"
)
PROV_NEW = (
    "不改 ARCH：按 `dispatch/DRW-0049/` 先例，在写新源文件之前，由获授权的督导用现有 `arch.module.provisional` "
    "把 `review_transport` 挂 `io`，把 `doc_review`、`doc_snapshot`、`doc_delta` 挂 `service`，核对实际映射；"
    "收口按既有 ARCH 流程登记。ARCH 的 `review_docs` 是 `planned`，不借其模块 ID 冒充已注册。"
    "机器块的 `architecture.modules` 只引用已注册 ARCH 已存在的锚（`review_channel`、`review`、`review_checks`）；"
    "临时模块精确列入 `created`、`writes`、交付物和测试。"
)


def build(text: str) -> tuple[str, dict]:
    head, rest = text.split("```codist-drawing\n", 1)
    block_text, tail = rest.split("\n```", 1)
    block = json.loads(block_text)
    block = copy.deepcopy(block)
    block.pop("confirmation", None)
    block["revision"] = 2

    head = head.replace("# DRW-0056 rev1 候选", "# DRW-0056 rev2 候选", 1)
    head = head.replace(
        "T02 是 feature 职责，机器字段用 `codist/drawing@7` 的合法枚举 `build` 表达新建。候选不签名、不注册。",
        "T02 是 feature 职责，机器字段用 `codist/drawing@7` 的合法枚举 `build` 表达新建。"
        "rev2 为 repair 结算：T02 把单读会话与 S4 跨跳证明拆成独立 service 模块并给执行收据补上游字节绑定；"
        "T03 的 CLI 验收测试独立成文件，避免与 T02 的用例文件互相绑定。候选不签名、不注册。",
        1,
    )
    assert BUDGET_OLD in head, "budget paragraph drift"
    head = head.replace(BUDGET_OLD, BUDGET_NEW, 1)
    assert PROV_OLD in head, "provisional paragraph drift"
    head = head.replace(PROV_OLD, PROV_NEW, 1)

    tasks = block["tasks"]
    t02 = next(t for t in tasks if t["task_id"] == "T02")
    t03 = next(t for t in tasks if t["task_id"] == "T03")

    t02["deliverables"].extend([
        {
            "id": "D-06",
            "kind": "artifact",
            "name": "src/codist/doc_snapshot.py",
            "shape": "操作级唯一材料读入口：单次读盘、缺件/IO 故障/身份冲突三态、注册快照核验与全部机器事实派生；估算 280–340 行，硬顶 400。",
            "req_refs": ["REQ-208"],
            "infrastructure": {
                "owner": "T02",
                "reason": "单读会话是 R31 P1-1 的根治点；不拆文件会继续靠压行挤在 1817 行的 review_checks 里。",
            },
        },
        {
            "id": "D-07",
            "kind": "artifact",
            "name": "src/codist/doc_delta.py",
            "shape": "S4 区间归属、前驱多源对账与跨跳证明；纯内存、不读盘；估算 300–360 行，硬顶 400。",
            "req_refs": ["REQ-208"],
            "infrastructure": {
                "owner": "T02",
                "reason": "判据本身已收敛，抽出后按正常排版展开，消除改一处漏一处的压缩风险。",
            },
        },
        {
            "id": "D-08",
            "kind": "artifact",
            "name": "src/codist/review_store.py",
            "shape": "已注册字节唯一核验接口；实测 1202，锚点 1293，净增 ≤0；补裸 CR 解析视图与 PRD 错误契约。",
            "req_refs": ["REQ-208"],
            "infrastructure": {
                "owner": "T02",
                "reason": "R29/R30 已改此文件但未登记；rev2 补入写集，接口只做字节入/字节出。",
            },
        },
    ])
    decl = t02["declarations"]
    for path in ("src/codist/doc_snapshot.py", "src/codist/doc_delta.py", "src/codist/review_store.py"):
        if path not in decl["writes"]:
            decl["writes"].append(path)
    decl["created"].extend(["src/codist/doc_snapshot.py", "src/codist/doc_delta.py"])
    decl["modified"].append({
        "path": "src/codist/review_store.py",
        "reason": "实测 1202，锚点 1293，净增 ≤0；字节入/字节出单读接口，补裸 CR 与 PRD 错误契约。",
    })
    decl["modified"].append({
        "path": "src/codist/doc_review.py",
        "reason": "回落 ≤400：入口与判答保留，窗口残留与分片计划重建迁出。",
    })
    for row in decl["modified"]:
        if row["path"] == "src/codist/review_checks.py":
            row["reason"] = "实测 1933 → ≤1817；只保留门禁与薄编排，快照会话与 S4 证明迁出。"

    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAPABILITY,
                             "drawing_hash": drawing_hash(block)}
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return head + "```codist-drawing\n" + body + "\n```" + tail, block


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    text, block = build(SRC.read_text(encoding="utf-8"))
    print(json.dumps({
        "revision": block["revision"],
        "drawing_hash": block["confirmation"]["drawing_hash"],
        "lines": len(text.splitlines()),
        "bytes": len(text.encode("utf-8")),
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    if not args.write:
        print("preview only; add --write")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print("written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
