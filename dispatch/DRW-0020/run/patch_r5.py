"""One-off: pin the final drawing hash in the builder."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")
old = "d3d18577b5b292a8a97ed9f1caf3ab3e114796395b359df73a54dec5d61cdb55"
new = "2e0dee709abb3a9345059b90e33582aa80c89eefebd72cab0acdb3225503567a"
print("hits", t.count(old))
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
