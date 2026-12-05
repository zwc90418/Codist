import pathlib

path = pathlib.Path("dispatch/DRW-0023/T07/prompt.md")
text = path.read_text(encoding="utf-8")
for i, line in enumerate(text.splitlines(), 1):
    if 55 <= i <= 74:
        print(i, repr(line))
