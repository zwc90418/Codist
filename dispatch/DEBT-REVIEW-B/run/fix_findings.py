from pathlib import Path

p = Path("dispatch/DEBT-REVIEW-B/run/make_findings.py")
text = p.read_text(encoding="utf-8")
text = text.replace(
    'counts[finding["severity"][1].lower()] += 1',
    'counts[finding["severity"].lower()] += 1',
)
p.write_text(text, encoding="utf-8", newline="\n")
print("ok")
