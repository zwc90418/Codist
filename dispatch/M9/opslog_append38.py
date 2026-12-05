"""Append dispatch/M9/opslog-38.md to dispatch/M8/OPS-LOG.md (idempotent)."""

import io

LOG = "dispatch/M8/OPS-LOG.md"
SECTION = "dispatch/M9/opslog-38.md"

log = io.open(LOG, encoding="utf-8").read()
section = io.open(SECTION, encoding="utf-8").read()
marker = "## 38. ARCH rev34 钉版链"
if marker in log:
    print("§38 已存在，跳过")
else:
    if not log.endswith("\n"):
        log += "\n"
    io.open(LOG, "w", encoding="utf-8", newline="\n").write(log + section.lstrip("\n"))
    print("appended", len(section), "chars")
print("lines:", len(io.open(LOG, encoding="utf-8").read().splitlines()))
