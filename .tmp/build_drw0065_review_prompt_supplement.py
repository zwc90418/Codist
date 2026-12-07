"""Describe original dry-run files included in the first-pin stdin material chunks."""

from __future__ import annotations

import hashlib
import json

import register_drw0065 as reg

ROOT = reg.ROOT
PROMPT = ROOT / reg.REVIEW_PROMPT
BEGIN = "<!-- DRW0065_REVIEW_SUPPLEMENT_BEGIN -->"
END = "<!-- DRW0065_REVIEW_SUPPLEMENT_END -->"
SUPPLEMENTAL = (
    reg.DRY_RUN_BINDING,
    "dispatch/DRW-0065/dry-run.md",
    reg.DRY_RUN_ANSWER,
)


def supplement_prompt(text: str, facts: dict, files: dict[str, bytes]) -> bytes:
    if BEGIN in text or END in text:
        start = text.index(BEGIN)
        stop = text.index(END, start) + len(END)
        text = text[:start] + text[stop:].lstrip("\n")
    parts = [
        BEGIN,
        "## 干跑补充输入（分块 stdin 的 supplement 原字节，排除在 MATERIAL_PATHS 之外）",
        "",
        "通读下列三份文件的原字节。requirements/acceptance 的 evidence 使用批准材料。findings 可引用补充路径。",
        "",
    ]
    for row in reg.manifest_for({path: files[path] for path in SUPPLEMENTAL}):
        parts.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    parts.append(END)
    supplement = "\n".join(parts) + "\n\n"
    marker = "material_manifest_sha256: "
    if text.count(marker) != 1:
        raise reg.RegistrationError("E_REVIEW_BINDING", "review prompt manifest marker is not unique")
    text = text.replace(marker, supplement + marker, 1)
    raw = text.encode("utf-8")
    reg.check_review_prompt(raw, facts)
    return raw


def main() -> int:
    candidate = (ROOT / reg.CANDIDATE_PATH).read_bytes()
    block, findings = reg.drawing.parse_document_bytes(candidate)
    if findings or block is None:
        raise reg.RegistrationError("E_REVIEW_BINDING", "invalid candidate")
    facts = reg.require_dry_run_binding(ROOT, candidate, block)
    files = {path: (ROOT / path).read_bytes() for path in SUPPLEMENTAL}
    raw = supplement_prompt(PROMPT.read_text(encoding="utf-8"), facts, files)
    reg.atomic_write(PROMPT, raw)
    print(json.dumps({
        "path": reg.REVIEW_PROMPT, "bytes_len": len(raw), "sha256": reg.sha(raw),
        "supplemental": [{"path": path, "bytes_len": len(data),
                          "sha256": hashlib.sha256(data).hexdigest()} for path, data in files.items()],
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
