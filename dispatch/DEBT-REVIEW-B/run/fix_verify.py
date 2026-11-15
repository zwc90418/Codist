from pathlib import Path

p = Path("dispatch/DEBT-REVIEW-B/run/verify.py")
text = p.read_text(encoding="utf-8")
lines = text.splitlines()
for i, line in enumerate(lines):
    if "by_sev[finding[" in line:
        lines[i] = (
            '        sev_key = finding["severity"].lower()\n'
            '        by_sev[sev_key] = by_sev.get(sev_key, 0) + 1'
        )
        print("fixed", i + 1)
p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
