from pathlib import Path

p = Path("dispatch/A1-DRW-0014/run/04-full-copy.out")
s = p.read_text(encoding="utf-8-sig")
s = s.replace(r"C:\Users\cui\AppData\Local\Temp", r"<TEMP>")
p.write_text(s, encoding="utf-8", newline="\n")
print(s.splitlines()[0])
