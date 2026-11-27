"""Build the rev24 draft + candidate baseline for M7 T01 capacity.

Writes only under dispatch/C10-M7/; does not touch registered artifacts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist.arch_ratchet import _changes, _reason
from codist.arch_schema import content_digest, parse

ROOT = Path(".")
ARCH = ROOT / "arch/ARCH-0001.md"
BASE = ROOT / "arch/ratchet.json"
REV23 = ROOT / "arch/ratchet-baselines/ARCH-0001.rev23.json"
OUT = ROOT / "dispatch/C10-M7"
CAPS = {
    "src/codist/doctor.py": 1120,
    "src/codist/ledger_shapes.py": 520,
    "src/codist/dispatch.py": 720,
    "src/codist/ledger_core.py": 1120,
    "src/codist/closure.py": 1440,
}
AT = "2026-11-20T13:30:00+08:00"
CAP_REF = "operator@2026-11-20T00:45+08:00:C10-clear-debt#m7-capacity"
REASON = (
    "M7 施工容量：T01 已落地 worker_config；为 T01-T06 / DRW-0021 六任务的"
    "合理增长预先登记审批上限，不改变任何实现判据"
)


def main() -> int:
    baseline = json.loads(BASE.read_text(encoding="utf-8"))
    for path, cap in CAPS.items():
        row = baseline[path]
        assert cap > row["lines"], (path, cap, row["lines"])
        row["approval"] = {
            "by": "supervisor",
            "at": AT,
            "capability_ref": CAP_REF,
            "lines": cap,
        }
    child = baseline
    parent = json.loads(REV23.read_text(encoding="utf-8"))
    changes = _changes(parent, child)
    raw = (json.dumps(child, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    sha = __import__("hashlib").sha256(raw).hexdigest()
    path = "arch/ratchet-baselines/ARCH-0001.rev24.json"
    reason = _reason({"path": path, "sha256": sha}, __import__("hashlib").sha256(REV23.read_bytes()).hexdigest(), changes)

    text = ARCH.read_text(encoding="utf-8")
    block, problems = parse(text)
    assert block is not None and not problems, problems
    block["revision"] = 24
    for module in block["modules"]:
        if module.get("id") == "worker_config":
            module["status"] = "existing"
    worker_line = next(
        index for index, line in enumerate((ROOT / "src/codist/worker_config.py").read_text(encoding="utf-8").splitlines(), 1)
        if line.startswith("_TYPE_MAP")
    )
    block["current_state"].append({
        "claim": "M7 T01 已落地 worker_config：四类类型闭集、写权映射、类型 md 加载与 doctor 漂移检查。",
        "evidence": [{"path": "src/codist/worker_config.py", "line": worker_line, "kind": "code"}],
    })
    block["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": CAP_REF,
        "reason": REASON,
    }

    start = text.index("```codist-arch")
    end = text.index("\n```", start) + 4
    replacement = "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```"
    text = text[:start] + replacement + text[end:]
    marker = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev[0-9]+\.json sha256=[0-9a-f]{64} -->")
    assert len(marker.findall(text)) == 1
    text = marker.sub(
        f"<!-- codist-ratchet-baseline@1 path={path} sha256={sha} -->",
        text,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ARCH-0001.rev24.draft.md").write_bytes(text.encode("utf-8"))
    (OUT / "ARCH-0001.rev24.baseline.json").write_bytes(raw)
    meta = {
        "path": path,
        "sha256": sha,
        "parent_sha256": __import__("hashlib").sha256(REV23.read_bytes()).hexdigest(),
        "changes": changes,
        "reason": reason,
        "arch_hash": content_digest(block),
        "artifact_sha256": __import__("hashlib").sha256(text.encode("utf-8")).hexdigest(),
        "caps": CAPS,
    }
    (OUT / "rev24-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
