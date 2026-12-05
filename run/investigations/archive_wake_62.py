import hashlib
import shutil
import time
from pathlib import Path

root = Path(r"F:\codist")
sup = root / "run" / "supervisor"
stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
dest = root / "dispatch" / "M9" / "supervisor-runtime-archive" / (stamp + "-r30-propose")
dest.mkdir(parents=True, exist_ok=True)
packet = sup / "wake_packet.json"
raw = packet.read_bytes()
print("packet sha256:", hashlib.sha256(raw).hexdigest())
(dest / "wake_packet.json").write_bytes(raw)
print("archived sha256:", hashlib.sha256((dest / "wake_packet.json").read_bytes()).hexdigest())
for name in ("heartbeat.json", "budget.json", "stall.json"):
    src = sup / name
    if src.exists():
        shutil.copy2(src, dest / name)
        print("archived:", name)
packet.unlink()
print("deleted:", packet, "| dest:", dest)
