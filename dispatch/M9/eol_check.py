"""Compare HEAD blob bytes of prd/PRD-0001.md with the bytes the review records bind."""

import hashlib
import io
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

def blob(rev: str) -> bytes:
    return subprocess.run(["git", "show", f"{rev}:prd/PRD-0001.md"], capture_output=True, check=True).stdout

head = blob("HEAD")
work = io.open("prd/PRD-0001.md", "rb").read()
print("HEAD blob sha256 =", hashlib.sha256(head).hexdigest())
print("HEAD CRLF =", head.count(b"\r\n"), "work CRLF =", work.count(b"\r\n"))
print("work sha256      =", hashlib.sha256(work).hexdigest())
for rev in ("37", "39", "40"):
    try:
        rec = json.load(io.open(f"reviews/PRD-0001.rev{rev}.review.json", encoding="utf-8"))
    except FileNotFoundError:
        print(f"rev{rev}: no record")
        continue
    bound = (rec.get("input") or {}).get("artifact", {}).get("sha256")
    print(f"rev{rev}: bound={bound} work_match={bound == hashlib.sha256(work).hexdigest()} head_match={bound == hashlib.sha256(head).hexdigest()}")
