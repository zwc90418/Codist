"""把回执要引用的核对结果以 UTF-8 直接写盘（修复控制台转码造成的乱码证据）。

控制台里 `py` 的 stdout 用本地代码页，PowerShell 再解码就会出现 U+FFFD；所以凡是
中文证据一律由本脚本 `Path.write_text(..., encoding="utf-8")` 直写，不经 stdout。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from codist import review_schema

ROOT = Path(".")
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
REVIEW = ROOT / "reviews" / "MILESTONES.rev23.review.json"
RUN = ROOT / "dispatch" / "MILESTONES-REV23" / "run"
WORK = ROOT / "dispatch" / "MILESTONES-REV23" / "work"
FENCE = "```codist-milestones\n"


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    raw = DRAFT.read_bytes()
    block = json.loads(re.search(
        r"```codist-milestones\n(.*?)\n```", raw.decode("utf-8"), re.S
    ).group(1))
    plan = json.loads((ROOT / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
    report = json.loads(REVIEW.read_text(encoding="utf-8"))
    problems, _data = review_schema.validate_report(report)
    release = review_schema.check_release_basis(report)

    lines = [
        "# 11 个里程碑（顺序即 id 顺序；req 数为 req_refs 长度）",
        "",
        "| id | title | after | req 数 |",
        "|---|---|---|---|",
    ]
    for item in block["milestones"]:
        lines.append(
            f"| {item['id']} | {item['title']} | {item['after']} | {len(item['req_refs'])} |"
        )
    lines += [
        "",
        f"合计 req 引用 {sum(len(m['req_refs']) for m in block['milestones'])} 条，"
        f"去重后 {len({r for m in block['milestones'] for r in m['req_refs']})} 条。",
        f"prd pin: {json.dumps(block['prd'], ensure_ascii=False)}",
        f"arch pin: {json.dumps(block['arch'], ensure_ascii=False)}",
        f"scale_hint: {json.dumps(block['scale_hint'], ensure_ascii=False)}",
    ]
    write(WORK / "summary.txt", "\n".join(lines) + "\n")

    m7 = next(m for m in block["milestones"] if m["id"] == "M7")
    write(WORK / "m7-final.json",
          json.dumps(m7, ensure_ascii=False, indent=2) + "\n")

    checks = [
        f"draft sha256={hashlib.sha256(raw).hexdigest()}",
        f"draft bytes_len={len(raw)}",
        f"review artifact.sha256={report['input']['artifact']['sha256']}",
        f"review artifact.bytes_len={report['input']['artifact']['bytes_len']}",
        f"sha256 与当前字节一致={report['input']['artifact']['sha256'] == hashlib.sha256(raw).hexdigest()}",
        f"bytes_len 与当前字节一致={report['input']['artifact']['bytes_len'] == len(raw)}",
        f"review 文件字节={len(REVIEW.read_bytes())}（上限 {review_schema.MAX_REPORT_BYTES}）",
        f"brief 字数={len(report['brief'])}（上限 {review_schema.MAX_BRIEF_CHARS}）",
        f"schema 校验 findings={json.dumps(problems, ensure_ascii=False)}",
        f"release_basis findings={json.dumps(release, ensure_ascii=False)}",
        f"mode={report['mode']} stage={report['stage']} conclusion={report['conclusion']} at={report['at']}",
        f"coverage: req_refs={len(report['coverage']['req_refs'])} "
        f"ac_refs={len(report['coverage']['ac_refs'])} "
        f"anchors={len(report['coverage']['anchors'])} tasks={report['coverage']['tasks']}",
        f"plan.milestones.json 仍为 prd rev{plan['prd']['rev']}、"
        f"{len(plan['milestones'])} 个里程碑（未被本任务改写）",
    ]
    write(RUN / "06-review-record-check.txt", "\n".join(checks) + "\n")

    schema_lines = [
        f"validate_report problems={json.dumps(problems, ensure_ascii=False)}",
        f"check_release_basis problems={json.dumps(release, ensure_ascii=False)}",
        f"stage 在闭集内={report['stage'] in review_schema.STAGES}",
        f"reviewer={json.dumps(report['reviewer'], ensure_ascii=False)}",
        "input.pins=" + json.dumps(report["input"]["pins"], ensure_ascii=False),
        "input.materials=" + json.dumps(report["input"]["materials"], ensure_ascii=False),
        "input.artifact=" + json.dumps(report["input"]["artifact"], ensure_ascii=False),
    ]
    write(RUN / "07-review-schema.txt", "\n".join(schema_lines) + "\n")

    for path in (WORK / "summary.txt", WORK / "m7-final.json",
                 RUN / "06-review-record-check.txt", RUN / "07-review-schema.txt"):
        text = path.read_text(encoding="utf-8")
        print(f"{path} U+FFFD={text.count(chr(0xFFFD))} chars={len(text)}")

    enc_lines = ["# 中文证据的 U+FFFD 复核（控制台转码会造替换字符，这里逐个文件数）", ""]
    for rel in ("docs/MILESTONES.draft.md", "reviews/MILESTONES.rev23.review.json",
                "dispatch/MILESTONES-REV23/prompt.md",
                "dispatch/MILESTONES-REV23/review-task-r1.md",
                "dispatch/MILESTONES-REV23/review-task-r2.md",
                "dispatch/MILESTONES-REV23/review-task-r3.md",
                "dispatch/MILESTONES-REV23/codex-r1.md",
                "dispatch/MILESTONES-REV23/codex-r2.md",
                "dispatch/MILESTONES-REV23/codex-r3.md",
                "dispatch/MILESTONES-REV23/run/05-arch-gate.txt",
                "dispatch/MILESTONES-REV23/work/summary.txt"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        enc_lines.append(f"{rel}: U+FFFD={text.count(chr(0xFFFD))} chars={len(text)}")
    write(RUN / "09-encoding-check.txt", "\n".join(enc_lines) + "\n")
    print("problems", problems, "release", release)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
