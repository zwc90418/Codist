"""Register ARCH rev35: placeholder + review-debt row. Writes files only, no ledger."""

import json
from pathlib import Path

ARCH_HASH = "95848892128073c1bc539c45d6b92d9ff9534b442265ac4c0f1c8a85dbebb3dd"
AT = "2026-11-25T11:10:45+08:00"

placeholder = {
    "artifact": {"hash": ARCH_HASH, "id": "ARCH-0001", "kind": "arch", "rev": 35},
    "at": AT,
    "created_by": "supervisor",
    "prompt": "此处待开发：ARCH ARCH-0001 rev35 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev35.review.json，或在后续里程碑由机器化评审替代。",
    "reason": "rev35 只把已落盘的 supervisor / supervisor_config 两个模块由 planned 转 existing（src/codist/supervisor.py、src/codist/supervisor_config.py 与 tests/test_supervisor_budget.py 同轮提交），PRD pin 仍 rev40，其余 148 个模块与层/边/ADR/technology 一字未改、零删除。独立复核并入 M9 收口前一次性 astra 批次（与 rev32/rev33/rev34 合并送审）。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
path = Path("reviews/ARCH-0001.rev35.placeholder.json")
path.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", path)

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == 35 for it in debt["items"]):
    raise SystemExit("debt row already present")
debt["items"].append({
    "artifact": {"hash": ARCH_HASH, "id": "ARCH-0001", "kind": "arch", "rev": 35},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "ARCH rev35：supervisor 与 supervisor_config 两个已落盘模块由 planned 转 existing（PRD pin 仍 rev40；其余 148 个模块、层、层间边、ADR、technology、build_buy、target_state 一字未改，零删除）。占位文件 reviews/ARCH-0001.rev35.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次后销账。",
    "status": "placeholder",
    "target_milestone": "M9",
})
debt["updated_at"] = AT
debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("debt items:", len(debt["items"]), "outstanding:", sum(1 for it in debt["items"] if it.get("status") != "reviewed"))
print("prev updated_at sample kept:", debt.get("schema"))
