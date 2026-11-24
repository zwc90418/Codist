"""Append dispatch/M9/opslog-40.md to dispatch/M8/OPS-LOG.md (idempotent)."""

import io

LOG = "dispatch/M8/OPS-LOG.md"
SECTION = "dispatch/M9/opslog-40.md"

log = io.open(LOG, encoding="utf-8").read()
section = io.open(SECTION, encoding="utf-8").read()
if "## 40. M9a 出图" in log:
    print("§40 已存在，跳过")
else:
    if not log.endswith("\n"):
        log += "\n"
    io.open(LOG, "w", encoding="utf-8", newline="\n").write(log + section.lstrip("\n"))
    print("appended", len(section), "chars")
print("lines:", len(io.open(LOG, encoding="utf-8").read().splitlines()))
