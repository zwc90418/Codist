"""Normalize prd/PRD-0001.md to LF (repo convention `* text=auto eol=lf`) and report hashes."""

import hashlib
import io
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import canonical, prd_schema  # noqa: E402

PATH = "prd/PRD-0001.md"
raw = io.open(PATH, "rb").read()
norm = raw.replace(b"\r\n", b"\n")
print("before: crlf=", raw.count(b"\r\n"), "sha256=", hashlib.sha256(raw).hexdigest())
if norm != raw:
    io.open(PATH, "wb").write(norm)
    print("normalized")
print("after : crlf=", norm.count(b"\r\n"), "sha256=", hashlib.sha256(norm).hexdigest())
block, findings = prd_schema.parse(norm.decode("utf-8"))
print("parse findings:", findings[:2])
print("revision:", block["revision"])
print("prd_hash:", canonical.prd_hash(block))
