"""Compute the ARCH rev35 content digest from arch/ARCH-0001.md (read-only)."""

from pathlib import Path

from codist import arch_schema

text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
block, findings = arch_schema.parse(text)
if block is None:
    raise SystemExit(f"no machine block: {findings}")
print("revision:", block["revision"])
print("modules total:", len(block.get("modules") or []))
print("planned:", sum(1 for m in block["modules"] if m.get("status") == "planned"))
print("digest:", arch_schema.content_digest(block))
