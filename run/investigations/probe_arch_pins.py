import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
t = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
b = json.loads(re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S).group(1))
print("top keys:", sorted(b))
print("architecture:", json.dumps(b.get("architecture"), ensure_ascii=False)[:400])
arch_text = (ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8")
ab = json.loads(re.search(r"```codist-arch\r?\n(\{.*?\})\r?\n```", arch_text, re.S).group(1))
print("ARCH keys:", sorted(ab))
print("ARCH revision:", ab.get("revision"), "| prd pin:", json.dumps(ab.get("prd"), ensure_ascii=False))
print("ARCH confirmation:", json.dumps(ab.get("confirmation"), ensure_ascii=False)[:300])
