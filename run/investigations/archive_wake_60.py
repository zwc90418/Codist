import hashlib, json, shutil, sys, time
from pathlib import Path

root = Path(r"F:\codist")
sup = root / "run" / "supervisor"
stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
dest = root / "dispatch" / "M9" / "supervisor-runtime-archive" / (stamp + "-r29-review")
dest.mkdir(parents=True, exist_ok=True)

packet = sup / "wake_packet.json"
raw = packet.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
print("packet sha256:", sha)
archived = dest / "wake_packet.json"
archived.write_bytes(raw)
print("archived sha256:", hashlib.sha256(archived.read_bytes()).hexdigest())

for name in ("heartbeat.json", "budget.json", "stall.json"):
    src = sup / name
    if src.exists():
        shutil.copy2(src, dest / name)
        print("archived:", name)

packet.unlink()
print("deleted:", packet)
print("dest:", dest)
