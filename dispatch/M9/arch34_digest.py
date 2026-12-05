"""Compute ARCH-0001 content digest + placeholder scaffolding (no writes except stdout)."""
import hashlib
import io
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import arch_schema  # noqa: E402

raw = io.open("arch/ARCH-0001.md", "rb").read()
block, findings = arch_schema.parse(raw.decode("utf-8"))
if block is None:
    print("parse failed:", findings)
    raise SystemExit(1)
digest = arch_schema.content_digest(block)
print("file_sha256     =", hashlib.sha256(raw).hexdigest())
print("content_digest  =", digest)
print("revision        =", block["revision"])
print("prd pin         =", block["prd"])
print("confirmation    =", json.dumps(arch_schema.confirmation_of(block), ensure_ascii=False))
