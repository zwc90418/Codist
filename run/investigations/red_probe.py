"""Read-only probe: would the red gate verify if report.md cited run/<file>.out?

Usage: py -X utf8 run/investigations/red_probe.py [--fix-cell C-01]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path("F:/codist")
sys.path.insert(0, str(ROOT / "src"))
from codist import code_bundle, worker_receipt  # noqa: E402

TARGET = "DRW-0033/T01"
DRAWING = ROOT / "drawings" / "DRW-0033.md"


def load_block(path):
    text = path.read_text(encoding="utf-8")
    fence = chr(96) * 3
    m = re.search(fence + "codist-drawing\n(.*?)\n" + fence, text, re.S)
    if not m:
        raise SystemExit("no block")
    return json.loads(m.group(1))


block = load_block(DRAWING)
task = block["tasks"][0]
print("task", task["task_id"], task["kind"])
for step in task.get("steps", []):
    run = step.get("run") or {}
    print("  step", step.get("id"), "intent", step.get("intent"), run.get("id"), "expect", run.get("expect_exit"), run.get("cmd"))

receipt = json.loads((ROOT / "run" / "workers" / "1bfad8b809d34e439d8f3cfe9b808705" / "receipt.json").read_text(encoding="utf-8"))
gates = receipt["gates"]
artifact = code_bundle.task_path(TARGET)
report_rel = f"dispatch/{TARGET}/report.md"
orig = (ROOT / report_rel).read_bytes()
print("\nreport.md bytes", len(orig))


def make_read(patched: bytes | None):
    def read(rel, limit=65536):
        if rel == report_rel and patched is not None:
            return patched
        return (ROOT / rel).read_bytes()
    return read


def patch_cell(raw: bytes, gate_id: str) -> bytes:
    lines = raw.decode("utf-8").splitlines(keepends=True)
    out = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and "|" in stripped:
            cells = [c.strip().strip("`") for c in stripped.strip().strip("|").split("|")]
            if cells and cells[0] == gate_id:
                for idx, cell in enumerate(cells):
                    if cell.endswith(".out") and not cell.startswith("run/"):
                        line = line.replace("`" + cell + "`", "`run/" + cell + "`", 1)
                        print(f"  patch {gate_id} col{idx}: {cell} -> run/{cell}")
                out.append(line)
                continue
        out.append(line)
    return "".join(out).encode("utf-8")


for idx, step in enumerate(task.get("steps", [])):
    gate = step.get("run") or {}
    if step.get("intent") != "red" and gate.get("expect_exit") == 0:
        continue
    rg = gates[idx] if idx < len(gates) else None
    print(f"\n== gate {gate.get('id')} expect {gate.get('expect_exit')} receipt={rg}")
    verified, err = worker_receipt._verify_red_evidence(ROOT, TARGET, gate, artifact, rg, read=make_read(None))
    print("  as-is   ->", "PASS" if not err else "FAIL", err or verified)
    patched = patch_cell(orig, gate.get("id"))
    if patched != orig:
        verified2, err2 = worker_receipt._verify_red_evidence(ROOT, TARGET, gate, artifact, rg, read=make_read(patched))
        print("  patched ->", "PASS" if not err2 else "FAIL", err2 or verified2)
    recs, perr = worker_receipt._parse_red_records(ROOT, TARGET, gate, read=make_read(patched))
    print("  parsed rows ->", len(recs), perr)
