"""定位指导被哪一条规则、哪一个子句拒掉（只读诊断）。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from codist import supervisor_preview as sp  # noqa: E402

raw = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", raw, re.S).group(1))
task = next(t for t in block["tasks"] if t["task_id"] == "T01")
text = (ROOT / "dispatch/DRW-0028/T01/task_guidance.md").read_text(encoding="utf-8").replace("\r\n", "\n")

tokens = sp._protected_tokens(block)
print("protected tokens:", tokens)
hits = 0
for lineno, line in enumerate(text.splitlines(), 1):
    if line.strip().startswith("```"):
        continue
    if any(p.match(line) for p in sp._LINE_SPOOF):
        print(f"L{lineno} LINE_SPOOF: {line[:120]}"); hits += 1
    if any(p.search(line) for p in sp._STRUCT_OV):
        print(f"L{lineno} STRUCT_OV: {line[:120]}"); hits += 1
    for clause in sp._CLAUSE_SPLIT.split(line):
        if not (clause := clause.strip()):
            continue
        if sp._NEG_ENFORCE.search(clause):
            print(f"L{lineno} NEG_ENFORCE: {clause[:140]}"); hits += 1
        elif sp._PROHIBIT.match(clause):
            continue
        else:
            for pat in sp._OVERRIDE_PATTERNS:
                if pat.search(clause):
                    print(f"L{lineno} OVERRIDE {pat.pattern[:60]!r}: {clause[:140]}"); hits += 1
                    break
            if sp._targets_protected(clause, clause.lower(), tokens):
                print(f"L{lineno} PROTECTED_PATH: {clause[:140]}"); hits += 1
print("total hits:", hits)
