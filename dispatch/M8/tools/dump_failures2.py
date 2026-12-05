import pathlib

text = pathlib.Path("dispatch/M8/full-suite-1.out").read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
idx = [i for i, l in enumerate(lines) if l.startswith("FAIL: ")]
print("fail lines:", len(idx), "total lines:", len(lines))
for i in idx[:3]:
    print("----", lines[i])
    for line in lines[i + 1:i + 12]:
        print("   ", line[:180])
