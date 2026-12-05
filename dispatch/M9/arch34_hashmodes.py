"""Compare the three candidate hash口径 for the ARCH rev34 placeholder (read-only)."""

import hashlib
import io
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import arch_schema, review_placeholder  # noqa: E402

block, _ = arch_schema.parse(io.open("arch/ARCH-0001.md", encoding="utf-8").read())
print("content_digest        =", arch_schema.content_digest(block))
try:
    print("artifact_hash('arch') =", review_placeholder.artifact_hash("arch", block))
except Exception as exc:  # noqa: BLE001
    print("artifact_hash('arch') raised:", exc)
print("placeholder file says = 4e52872e85b0e2cec0f5ed558eddd61a0578dc96e8cb9a4c3964424382a7438b")
print("file sha256           =", hashlib.sha256(io.open("arch/ARCH-0001.md", "rb").read()).hexdigest())
