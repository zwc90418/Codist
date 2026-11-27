import re

lines = open(r"dispatch/C10-M7/full-suite-final.out", encoding="utf-16", errors="replace").read().splitlines()
mods = {}
for index, line in enumerate(lines):
    if line.startswith(("FAIL:", "ERROR:")):
        parts = line.split(" ", 2)
        name = parts[2].strip() if len(parts) > 2 else ""
        for nxt in lines[index + 1:index + 5]:
            if "(tests." in nxt:
                module = nxt.split("(tests.")[1].split(".")[0]
                mods.setdefault(module, []).append(name)
                break
for module, names in sorted(mods.items()):
    print(module, len(names), names[:4])

