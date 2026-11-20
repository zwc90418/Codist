"""Build ARCH rev25: M7 worker runtime modules existing + capacity.

Writes only the draft/meta under dispatch/C10-M7/; apply separately.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from codist.arch_ratchet import _changes, _reason
from codist.arch_schema import content_digest, parse

ROOT = Path(".")
ARCH = ROOT / "arch/ARCH-0001.md"
BASE_ARCH = ROOT / "arch/ARCH-0001.rev24.md"
BASE = ROOT / "arch/ratchet.json"
REV24 = ROOT / "arch/ratchet-baselines/ARCH-0001.rev24.json"
OUT = ROOT / "dispatch/C10-M7"
AT = "2026-11-20T18:00:00+08:00"
CAP_REF = "operator@2026-11-20T00:45+08:00:C10-clear-debt#m7-capacity"
REASON = (
    "M7 收口：DRW-0020 T01-T06 与 DRW-0021 T01-T06 的 worker runtime 模块"
    "（worker_runtime / worker_receipt / channel_probe / submit / activation / dry_run / teaching）"
    "从 planned 登记为 existing；teaching 按实现归层从 domain 改为 service（读取文档与债表），"
    "其余组件/层定义不变；并登记本轮文件增长上限。不改变 gap 与实现判据。"
)
MODULES = (
    "worker_runtime",
    "worker_receipt",
    "channel_probe",
    "submit",
    "activation",
    "dry_run",
    "teaching",
)
CLAIMS = {
    "worker_runtime": (
        "src/codist/worker_runtime.py",
        "def check_axes",
        "M7 已落地 worker_runtime：三轴校验、派发事件、单轮预算、角色能力与自评审范围。",
    ),
    "worker_receipt": (
        "src/codist/worker_receipt.py",
        "def check_receipt",
        "M7 已落地 worker_receipt：收据形状、配置绑定、提交前校验收据。",
    ),
    "channel_probe": (
        "src/codist/channel_probe.py",
        "def probe_serial",
        "M7 已落地 channel_probe：worker 与评审共用的优先级串行探针与 deferred 落点。",
    ),
    "submit": (
        "src/codist/submit.py",
        "def submit_gate",
        "DRW-0021/T02 已落地 submit：固定阶段序列、@2 报告与内容哈希、P0/P1/P2、review type 与代码 reviewing。",
    ),
    "activation": (
        "src/codist/activation.py",
        "def activate",
        "DRW-0021/T03 已落地 activation：drawing.activated 幂等键与代码派发激活门。",
    ),
    "dry_run": (
        "src/codist/dry_run.py",
        "def run",
        "DRW-0021/T04 已落地 dry_run：只读 runner、豁免激活与 current、绑定图纸哈希与 at。",
    ),
    "teaching": (
        "src/codist/teaching.py",
        "def require_increment",
        "DRW-0021/T05 已落地 teaching：教学增量、冷启动复跑证据与教学债校验。",
    ),
}


def _find_line(path: Path, needle: str) -> int:
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip().startswith(needle):
            return number
    raise AssertionError(f"{path}: 找不到 {needle!r}")


def main() -> int:
    parent = json.loads(REV24.read_text(encoding="utf-8"))
    child: dict[str, object] = {}
    measured: dict[str, int] = {
        path.as_posix(): len(path.read_text(encoding="utf-8").splitlines())
        for path in sorted((ROOT / "src/codist").glob("*.py"))
    }
    for path, lines in measured.items():
        if lines <= 400:
            continue
        if path in parent:
            row = json.loads(json.dumps(parent[path]))
            before = row["lines"]
            row["lines"] = lines
            row.setdefault("owner", "supervisor")
            if lines > before and lines > 400:
                approval = row.get("approval")
                if not isinstance(approval, dict) or approval.get("lines", 0) < lines:
                    row["approval"] = {
                        "by": "supervisor",
                        "at": AT,
                        "capability_ref": CAP_REF,
                        "lines": max(lines, 800),
                    }
                else:
                    approval["lines"] = max(approval["lines"], lines)
            child[path] = row
        elif lines > 400:
            child[path] = {
                "lines": lines,
                "owner": "supervisor",
                "approval": {
                    "by": "supervisor",
                    "at": AT,
                    "capability_ref": CAP_REF,
                    "lines": max(lines, 800),
                },
            }
    for path in parent:
        if path not in child and not (ROOT / path).is_file():
            child[path] = parent[path]
    child = dict(sorted(child.items()))
    changes = _changes(parent, child)
    raw = (json.dumps(child, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    path = "arch/ratchet-baselines/ARCH-0001.rev25.json"
    reason = _reason(
        {"path": path, "sha256": sha},
        hashlib.sha256(REV24.read_bytes()).hexdigest(),
        changes,
    )

    text = BASE_ARCH.read_text(encoding="utf-8")
    block, problems = parse(text)
    assert block is not None and not problems, problems
    block["revision"] = 25
    for module in block["modules"]:
        if module.get("id") in MODULES:
            module["status"] = "existing"
        if module.get("id") == "teaching":
            module["layer"] = "service"
    for module_id in MODULES:
        module_path, needle, claim = CLAIMS[module_id]
        block["current_state"].append({
            "claim": claim,
            "evidence": [{
                "path": module_path,
                "line": _find_line(ROOT / module_path, needle),
                "kind": "code",
            }],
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
    marker = re.compile(
        r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev[0-9]+\.json sha256=[0-9a-f]{64} -->"
    )
    assert len(marker.findall(text)) == 1
    text = marker.sub(f"<!-- codist-ratchet-baseline@1 path={path} sha256={sha} -->", text)
    (OUT / "ARCH-0001.rev25.draft.md").write_bytes(text.encode("utf-8"))
    (OUT / "ARCH-0001.rev25.baseline.json").write_bytes(raw)
    meta = {
        "path": path,
        "sha256": sha,
        "parent_sha256": hashlib.sha256(REV24.read_bytes()).hexdigest(),
        "changes": changes,
        "reason": reason,
        "arch_hash": content_digest(block),
        "artifact_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
    (OUT / "rev25-meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
