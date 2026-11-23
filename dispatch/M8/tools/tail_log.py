import pathlib

path = pathlib.Path("dispatch/DRW-0023/T07/report.md.log")
data = path.read_bytes()[-4000:]
text = data.decode("utf-8", errors="replace")
lines = [line for line in text.splitlines() if line.strip()]
print("size", path.stat().st_size)
for line in lines[-18:]:
    print(line[:200])
