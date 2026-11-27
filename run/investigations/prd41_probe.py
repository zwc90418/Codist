import json
import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
m = re.search(r'^\s*"revision":\s*(\d+),?$', t, re.M)
print("revision matches:", [x.group(0).strip() for x in re.finditer(r'^\s*"revision":.*$', t, re.M)][:5])
print("confirmation block:")
i = t.find('"confirmation"')
print(t[i - 60:i + 500])
print("\ndigest lines:", re.findall(r'^\s*"digest":.*$', t, re.M)[:3])
print("hash lines:", re.findall(r'^\s*"prd_hash":.*$', t, re.M)[:3])
print("schema lines:", re.findall(r'^\s*"schema":.*$', t, re.M)[:3])
