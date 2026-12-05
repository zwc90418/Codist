"""只读探针：真实仓库的 ARCH rev18 评审报告能否通过共享注册门（不注册、不写盘）。

证据用：`py dispatch/FIX-REGISTER-PINS/run/real-gate-probe.py`
"""

import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import arch_register, review_record_gate

root = Path(".").resolve()
raw = (root / "arch" / "ARCH-0001.md").read_bytes()
block, findings = arch_register.load_text(raw.decode("utf-8"), root)
print("load_blocking:", [f["code"] for f in findings if f["severity"] == "block"])
scope = arch_register._review_scope(block, root, "ARCH-0001", 18)
print("scope_req_count:", len(scope["req_refs"]))
print("scope_req_refs:", scope["req_refs"])
print("pins:", arch_register._upstream_pins(block))
gate = review_record_gate.gate(
    root,
    kind="arch",
    artifact_id="ARCH-0001",
    revision=18,
    digest=arch_register.arch_schema.content_digest(block),
    path=root / "arch" / "ARCH-0001.md",
    snapshot=raw,
    pins=arch_register._upstream_pins(block),
    scope=lambda: arch_register._review_scope(block, root, "ARCH-0001", 18),
)
print("gate_findings:", gate)
