"""把某条 impact@2 记录的 affected 加宽到 `impact check` 的 PRD 候选集下界（只加宽，不缩）。

用法：py -X utf8 dispatch/M8/tools/widen_impact_file.py arch/impacts/PRD-0001.rev37__ARCH-0001.rev31.json
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REC = ROOT / sys.argv[1]
ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows"}
FLOOR = re.compile(r"E_IMPACT_PRD_FLOOR /affected/(\w+): PRD 候选集里的 (\[[^\]]*\]) 不在")


def run_check() -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.impact", "check"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=ENV)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def main() -> int:
    for attempt in range(8):
        code, text = run_check()
        if code == 0:
            print(f"impact check green after {attempt} widening round(s)")
            return 0
        missing: dict[str, list[str]] = {}
        for field, literal in FLOOR.findall(text):
            try:
                items = ast.literal_eval(literal)
            except (ValueError, SyntaxError):
                continue
            missing.setdefault(field, [])
            missing[field].extend(x for x in items if isinstance(x, str))
        if not missing:
            print("no E_IMPACT_PRD_FLOOR parsed; remaining output:")
            print(text[:2000])
            return 1
        doc = json.loads(REC.read_text(encoding="utf-8"))
        for field, items in missing.items():
            current = list(doc["affected"].get(field) or [])
            merged = sorted(set(current) | set(items))
            if merged != current:
                doc["affected"][field] = merged
        REC.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"round {attempt + 1}: widened {[(key, len(value)) for key, value in missing.items()]}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
