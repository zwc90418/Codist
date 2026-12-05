from pathlib import Path
p = Path(r"F:\codist\docs\MILESTONES.draft.md")
t = p.read_text(encoding="utf-8")
reps = [
    ('"rev": 33,\n    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"',
     '"rev": 34,\n    "hash": "190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075"'),
    ('"rev": 19,\n    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"',
     '"rev": 21,\n    "hash": "1462f57565f80976a344d0c82b5567d46d18fa517d85b12184c946a32f42e50b"'),
]
for old, new in reps:
    assert old in t, old[:20]
    t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("pins updated")
