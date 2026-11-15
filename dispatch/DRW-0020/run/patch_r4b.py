"""One-off: last two reference fixes (r4 leftovers)."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")
n = 0
for old, new in [
    ("§5.2 第 4 行的接线", "§5.2 第 5 行的接线"),
    ("cross-drawing.md 四行各有属主与验收命令", "cross-drawing.md 五行各有属主与验收命令"),
]:
    hits = t.count(old)
    n += hits
    print(old, "->", hits)
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done", n)
