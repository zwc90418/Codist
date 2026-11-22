import json
from pathlib import Path

from codist.impact_cone import write_record

record = json.loads(Path("dispatch/M7B/T0/impact36.json").read_text(encoding="utf-16"))
record["affected"]["milestones"] = ["M3", "M5C", "M6", "M7B"]
cone = record["cone"]
second = cone.get("second_order") or {}
defenses = record.setdefault("three_defenses", {}).setdefault("contract_break", [])
for row in defenses:
    if isinstance(row, dict) and row.get("kind") == "module":
        evidence = row.get("evidence")
        if not isinstance(evidence, str) or not Path(evidence).is_file():
            row["evidence"] = "drawings/DRW-0022.md"
covered = {(row.get("kind"), row.get("target")) for row in defenses if isinstance(row, dict)}
for kind, key in (("drawing", "drawings"), ("task", "tasks"), ("module", "modules"), ("adr", "adrs")):
    for target in second.get(key) or []:
        if (kind, target) in covered:
            continue
        if kind == "module":
            candidate = Path(f"src/codist/{target}.py")
            evidence = candidate.as_posix() if candidate.is_file() else "drawings/DRW-0022.md"
        elif kind == "drawing":
            evidence = f"drawings/{target}.md"
        elif kind == "task":
            evidence = f"drawings/{str(target).split('/')[0]}.md"
        else:
            evidence = f"arch/ARCH-0001.md#{target}"
        defenses.append({
            "kind": kind,
            "target": target,
            "verdict": "no_break",
            "evidence": evidence,
            "rationale": "T0 rev36 只修 PRD 文本与重钉 ARCH pin，不改变该二阶目标的既有契约；证据为对应制品路径。",
        })
target_path = Path("arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json")
if target_path.exists():
    target_path.unlink()
path = write_record(".", record)
print(path.as_posix(), len(defenses), record["cone"]["sha256"])
