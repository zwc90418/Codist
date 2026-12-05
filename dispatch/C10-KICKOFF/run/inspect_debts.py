"""C10 接手调查用只读探针：核对 7 条债的现状（不写任何受跟踪文件）。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(".")


def blocks(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^```codist-([a-z-]+)\n(.*?)\n```$", text, re.S | re.M):
        try:
            out.append(json.loads(m.group(2)))
        except json.JSONDecodeError:
            pass
    return out


print("== DRW-0002 machine blocks ==")
bs = blocks(Path("drawings/DRW-0002.md"))
print("block count:", len(bs))
for b in bs:
    print("  schema", b.get("schema"), "revision", b.get("revision"))
cur = bs[-1]
t11 = next(t for t in cur["tasks"] if t.get("task_id") == "T11")
print("T11 traces:", json.dumps(t11["traces"], ensure_ascii=False))
print("T11 created[0].reason:", t11["declarations"]["created"][0]["reason"])
print("T11 declares REQ-73 anywhere in task json:",
      "REQ-73" in json.dumps(t11, ensure_ascii=False))

print()
print("== ledger: latest drawing.validated per drawing ==")
latest: dict[str, tuple[int, int]] = {}
for line in Path("ledger/current.jsonl").read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    ev = json.loads(line)
    if ev.get("type") in {"drawing.validated", "drawing.reopened"}:
        oid = ev["object"]["id"]
        rev = ev["object"]["rev"]
        if ev["type"] == "drawing.validated":
            latest[oid] = (rev, ev["seq"])
for did in sorted(latest):
    print(f"  {did}: rev{latest[did][0]} seq{latest[did][1]}")

print()
print("== old drawings: evidence cmds containing unittest discover ==")
total = 0
for n in ("0001", "0002", "0003", "0004", "0014"):
    p = Path(f"drawings/DRW-{n}.md")
    b = blocks(p)[-1]
    hits = 0
    for task in b.get("tasks", []):
        for step in task.get("steps", []):
            cmd = step.get("cmd") or step.get("command") or ""
            if "unittest discover" in cmd:
                hits += 1
    total += hits
    print(f"  DRW-{n} rev{b.get('revision')}: {hits} discover evidence commands")
print("total:", total)

print()
print("== ARCH 2.1 table vs machine block ==")
text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
lines = text.splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("### 2.1 "))
end = next(i for i, l in enumerate(lines) if i > start and l.startswith("## "))
seg = lines[start:end]
rows = [l for l in seg if re.match(r"\| \d+ \|", l)]
table_mods = [re.match(r"\| \d+ \| `([^`]+)`", l).group(1) for l in rows]
arch = blocks(Path("arch/ARCH-0001.md"))[-1]
existing = sorted(m["id"] for m in arch["modules"] if m.get("status") == "existing")
planned = sorted(m["id"] for m in arch["modules"] if m.get("status") == "planned")
print("table rows:", len(rows), "unique:", len(set(table_mods)))
print("machine modules:", len(arch["modules"]), "existing:", len(existing), "planned:", len(planned))
print("existing missing from table:", len(set(existing) - set(table_mods)))
print("table rows not existing:", sorted(set(table_mods) - set(existing)))
print("missing:", sorted(set(existing) - set(table_mods)))
