"""One-off: re-pin PRD rev33 / ARCH rev19 (registered mid-round) in the builder."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

subs = [
    (
        '''PRD = {
    "id": "PRD-0001",
    "rev": 32,
    "hash": "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a",
}''',
        '''PRD = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}''',
    ),
    (
        '''ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 18,
    "hash": "fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a",
}''',
        '''ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}''',
    ),
    (
        'PREREQ = ["prd_registered(PRD-0001,32)", "milestone_confirmed(M7)"]',
        'PREREQ = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M7)"]',
    ),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:60])
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
