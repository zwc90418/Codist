import pathlib

text = pathlib.Path("dispatch/M8/full-suite-1.out").read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
for i in range(210, 218):
    print(i, repr(lines[i][:120]))
