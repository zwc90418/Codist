"""把 MILESTONES.draft.md 的 arch 引脚从 rev32 换成 rev33（只换这一处）。"""

from pathlib import Path

DRAFT = Path(r"F:\codist\docs\MILESTONES.draft.md")
OLD = (
    '  "arch": {\n'
    '    "id": "ARCH-0001",\n'
    '    "rev": 32,\n'
    '    "hash": "f17ac64e296bacb38b1659447fc5f1174902649baa197d514d136fb848cbb763"\n'
    '  },'
)
NEW = (
    '  "arch": {\n'
    '    "id": "ARCH-0001",\n'
    '    "rev": 33,\n'
    '    "hash": "a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1"\n'
    '  },'
)

text = DRAFT.read_text(encoding="utf-8")
hits = text.count(OLD)
print(f"matches: {hits}")
if hits == 1:
    DRAFT.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("written")
