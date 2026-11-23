import pathlib

path = pathlib.Path("dispatch/DRW-0023/T07/prompt.md")
text = path.read_text(encoding="utf-8")
for i, line in enumerate(text.splitlines(), 1):
    if "\t" in line or "\x07" in line or "\x0c" in line or "\x08" in line or "\r" in line:
        print(i, repr(line))
