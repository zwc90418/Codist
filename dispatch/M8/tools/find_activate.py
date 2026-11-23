import pathlib

root = pathlib.Path("src/codist")
for p in sorted(root.glob("*.py")):
    t = p.read_text(encoding="utf-8")
    for i, l in enumerate(t.splitlines(), 1):
        s = l.lower()
        if "activate" in s or "drawing_activated" in s:
            print(f"{p.name}:{i}: {l.strip()}")
