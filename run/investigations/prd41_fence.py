from pathlib import Path

t = Path(r"F:\codist\prd\PRD-0001.md").read_text(encoding="utf-8")
i = t.find('"schema": "codist/prd@2"')
print(repr(t[i - 600:i + 100]))
print("--- tail ---")
print(repr(t[-500:]))
