"""自查：ARCH-0001 rev18 评审记录（等价入口）。

不修改任何文件；只做 review_schema / review_model / review_store 的只读复核。
退出码 0 = 核心检查全过；1 = 有硬失败。
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import (  # noqa: E402
    arch_schema, review_model, review_placeholder, review_schema, review_store,
)
from codist.canonical import sha256_hex  # noqa: E402

REPORT = ROOT / "reviews" / "ARCH-0001.rev18.review.json"
ARTIFACT = ROOT / "arch" / "ARCH-0001.md"


def main() -> int:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    problems: list[dict[str, str]] = []

    shape, _canonical_from_validate = review_schema.validate_report(report)
    problems.extend(shape)
    problems.extend(review_schema.check_release_basis(report))

    machine = review_model.axes(str(ROOT), "arch", "arch/ARCH-0001.md")
    for key in ("type", "mode", "stage"):
        if report.get(key) != machine[key]:
            problems.append({"code": "E_AXIS", "severity": "block",
                             "path": f"/{key}", "message": f"{report.get(key)!r} != {machine[key]!r}"})

    data = ARTIFACT.read_bytes()
    declared = report["input"]["artifact"]
    if declared["sha256"] != sha256_hex(data) or declared["bytes_len"] != len(data):
        problems.append({"code": "E_STALE", "severity": "block", "path": "/input/artifact",
                         "message": "记录绑定的 sha256/bytes_len 与当前文件不符"})

    for label, expected in sorted(report["input"]["materials"].items()):
        target = ROOT / label
        if not target.is_file():
            problems.append({"code": "E_MATERIAL", "severity": "block", "path": label,
                             "message": "材料不存在"})
            continue
        actual = sha256_hex(target.read_bytes())
        if actual != expected:
            problems.append({"code": "E_MATERIAL", "severity": "block", "path": label,
                             "message": f"材料哈希不符：{actual} != {expected}"})

    for pin in report["input"]["pins"]:
        content = review_store.registered_content_hash(str(ROOT), pin["kind"], pin["id"], pin["rev"])
        if content != pin["hash"]:
            problems.append({"code": "E_PIN", "severity": "block", "path": "/input/pins",
                             "message": f"pin 内容哈希不符：{content} != {pin['hash']}"})

    canonical = review_schema.serialize_report(report)
    if not canonical:
        problems.append({"code": "E_SERIALIZE", "severity": "block", "path": "/",
                         "message": "serialize_report 返回空字节"})
    if canonical and hashlib.sha256(review_schema.serialize_report(report)).digest() != hashlib.sha256(canonical).digest():
        problems.append({"code": "E_DETERMINISM", "severity": "block", "path": "/",
                         "message": "两次序列化字节不同"})

    block, _parse_problems = arch_schema.parse(ARTIFACT.read_text(encoding="utf-8"))
    legacy = review_placeholder.validate_review_record(
        report,
        expect={
            "kind": "arch",
            "id": "ARCH-0001",
            "rev": 18,
            "hash": arch_schema.content_digest(block),
        },
    )

    summary = {
        "ok": not problems,
        "problems": problems,
        "canonical_bytes": len(canonical),
        "artifact_sha256": sha256_hex(data),
        "artifact_bytes": len(data),
        "axes": {key: machine[key] for key in ("type", "mode", "stage")},
        "legacy_placeholder_gate_findings": [item["code"] for item in legacy],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
