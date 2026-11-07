"""Check codex review outputs: counts, ids, rule/conclusion shape."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent


def load_json(path: Path) -> object:
    text = path.read_text(encoding="utf-8").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]
    return json.loads(text)


def check(path: Path, key: str, expected: list[str]) -> list[str]:
    data = load_json(path)
    rows = data[key] if isinstance(data, dict) else data
    ids = [row.get("req_id") for row in rows]
    problems = []
    if len(rows) != len(expected):
        problems.append(f"{path.name}: rows {len(rows)} != expected {len(expected)}")
    missing = sorted(set(expected) - set(ids))
    extra = sorted(set(ids) - set(expected))
    if missing:
        problems.append(f"{path.name}: missing {missing}")
    if extra:
        problems.append(f"{path.name}: extra {extra}")
    if len(ids) != len(set(ids)):
        problems.append(f"{path.name}: duplicate ids")
    return problems


reqs = json.loads((OUT / "_reqs.json").read_text(encoding="utf-8"))


def number(req_id):
    return int(req_id.rsplit("-", 1)[-1])


all_ids = [row["req_id"] for row in sorted(reqs, key=lambda r: number(r["req_id"]))]
problems = []
problems += check(OUT / "codex-r2.md", "verdicts", [i for i in all_ids if number(i) <= 54])
problems += check(OUT / "codex-r3.md", "verdicts", [i for i in all_ids if number(i) > 54])
problems += check(OUT / "codex-r4.md", "candidates",
                  [row["req_id"] for row in json.loads((OUT / "_candidates.json").read_text(encoding="utf-8"))])

# shape checks
from importlib import util
sys.path.insert(0, str(OUT.parents[2] / "src"))
from codist.arch_review import ARCH_RULES  # noqa: E402

for name, key in (("codex-r2.md", "verdicts"), ("codex-r3.md", "verdicts")):
    data = load_json(OUT / name)
    for row in data[key]:
        rules = row.get("rules")
        if not isinstance(rules, list) or not rules:
            problems.append(f"{name}: {row.get('req_id')} empty rules")
        else:
            for rule in rules:
                if rule not in ARCH_RULES:
                    problems.append(f"{name}: {row.get('req_id')} bad rule {rule}")
        if row.get("conclusion") not in ("fit", "rejected"):
            problems.append(f"{name}: {row.get('req_id')} bad conclusion")
        if row.get("conclusion") == "rejected":
            debt = row.get("debt")
            ok = row.get("changed") is True or (
                isinstance(debt, dict) and debt.get("owner") and debt.get("due"))
            if not ok:
                problems.append(f"{name}: {row.get('req_id')} rejected without changed/debt")

data = load_json(OUT / "codex-r4.md")
for row in data["candidates"]:
    if row.get("conclusion") not in ("split", "merge", "keep"):
        problems.append(f"r4: {row.get('req_id')} bad conclusion")
    if row.get("conclusion") in ("split", "merge") and not (row.get("owner") and row.get("due")):
        problems.append(f"r4: {row.get('req_id')} split/merge without owner/due")
    if not row.get("reason"):
        problems.append(f"r4: {row.get('req_id')} empty reason")

print("PROBLEMS:", len(problems))
for item in problems:
    print(" -", item)
