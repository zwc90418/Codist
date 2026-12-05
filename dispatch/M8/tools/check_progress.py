import pathlib

text = pathlib.Path("docs/PROGRESS.md").read_text(encoding="utf-8")
lines = text.splitlines()
for i, line in enumerate(lines[:12], 1):
    print(i, line)
print("---- drawings section ----")
start = next(i for i, l in enumerate(lines) if l.startswith("## 4."))
end = next(i for i, l in enumerate(lines) if l.startswith("## 5."))
for line in lines[start:end]:
    if line.startswith("| DRW-"):
        print(line)
