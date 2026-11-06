"""Extract open TODO items whose due column points at M4 (or text mentions M4)."""

from __future__ import annotations

text = open("docs/TODO.md", encoding="utf-8").read().splitlines()
open_items = [(i, line.strip()) for i, line in enumerate(text, 1) if line.lstrip().startswith("- [ ]")]
print("open - [ ] items:", len(open_items))
print("--- open items mentioning M4 ---")
for i, line in open_items:
    if "M4" in line:
        print(i, line[:220])
print("--- table rows mentioning M4 ---")
for i, line in enumerate(text, 1):
    if line.startswith("|") and "M4" in line:
        print(i, line[:220])
